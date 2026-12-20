using UnityEngine;

/// <summary>
/// Freezes the utility belt's world yaw (heading) when the player looks steeply down at it,
/// matching the proven behavior of the legacy FirstPersonEquipmentPose belt-inspection rig.
/// Player mouse look stays 100% standard FPS (zero camera gimbal/roll or nausea).
/// </summary>
[DefaultExecutionOrder(250)]
public sealed class UtilityBeltRig : MonoBehaviour
{
    public ShipWalkthroughController player;
    [Range(55f, 85f)] public float enterPitch = 70f;
    [Range(45f, 80f)] public float exitPitch = 64f;
    [Range(45f, 120f)] public float maxTurnAngle = 85f;
    [Min(1f)] public float realignSpeed = 14f;

    public bool IsInspectingBelt => inspectingBelt;
    public float BeltHeading => heading;

    float heading;
    float lastShipYaw;
    bool hasShipYaw;
    bool inspectingBelt;

    void OnEnable() => ResetHeading();
    void Start() => ResetHeading();

    public void ResetHeading()
    {
        heading = player ? player.transform.eulerAngles.y : transform.eulerAngles.y;
        inspectingBelt = false;
        hasShipYaw = false;
        transform.rotation = Quaternion.Euler(0f, heading, 0f);
    }

    void LateUpdate()
    {
        if (!player || !player.playerCamera) return;

        // Carry frozen belt heading with the ship when standing on a turning deck.
        if (player.IsOnShip && player.shipPlatform)
        {
            float currentShipYaw = player.shipPlatform.transform.eulerAngles.y;
            if (hasShipYaw)
                heading += Mathf.DeltaAngle(lastShipYaw, currentShipYaw);
            lastShipYaw = currentShipYaw;
            hasShipYaw = true;
        }
        else
        {
            hasShipYaw = false;
        }

        float playerYaw = player.transform.eulerAngles.y;
        Transform eye = player.playerCamera.transform;
        float lookDownAngle = Mathf.Atan2(-eye.forward.y, Vector3.Dot(eye.forward, player.transform.forward)) * Mathf.Rad2Deg;

        bool blocked = player.UiOpen
            || (player.helm && player.helm.IsHelming)
            || (player.ladder && player.ladder.IsClimbing);

        if (blocked)
        {
            inspectingBelt = false;
        }
        else if (inspectingBelt)
        {
            if (lookDownAngle < exitPitch) inspectingBelt = false;
        }
        else if (lookDownAngle >= enterPitch)
        {
            inspectingBelt = true;
        }

        if (!inspectingBelt)
        {
            float delta = Mathf.DeltaAngle(heading, playerYaw);
            if (Mathf.Abs(delta) < 0.05f)
                heading = playerYaw;
            else
                heading = Mathf.LerpAngle(heading, playerYaw, 1f - Mathf.Exp(-realignSpeed * Time.deltaTime));
        }
        else
        {
            float turn = Mathf.DeltaAngle(heading, playerYaw);
            if (Mathf.Abs(turn) > maxTurnAngle)
                heading = playerYaw - Mathf.Sign(turn) * maxTurnAngle;
        }

        transform.rotation = Quaternion.Euler(0f, heading, 0f);
    }
}
