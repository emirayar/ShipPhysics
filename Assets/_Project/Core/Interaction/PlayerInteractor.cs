using System;
using UnityEngine;
using UnityEngine.InputSystem;

[DefaultExecutionOrder(350)]
public sealed class PlayerInteractor : MonoBehaviour
{
    public ShipWalkthroughController player;
    public float maximumDistance = 3.5f;
    public LayerMask queryMask = ~0;
    public WorldInteractable Target { get; private set; }
    public WorldInteractable AdjustmentTarget { get; private set; }
    public bool AdjustmentActive => AdjustmentTarget;

    public event Action<WorldInteractable, bool> OnTargetChanged;

    readonly RaycastHit[] hits = new RaycastHit[64];
    PlayerHandController hands;
    bool lastAdjustmentActive;

    public Camera ViewCamera => player && player.helm && player.helm.CameraRig
        ? player.helm.CameraRig.Output
        : player ? player.playerCamera : null;

    void Awake() => hands = GetComponent<PlayerHandController>();

    void LateUpdate()
    {
        if (!player || player.UiOpen || !Application.isFocused || Cursor.lockState != CursorLockMode.Locked)
        {
            EndAdjustment();
            SetTarget(null);
            return;
        }

        RefreshTarget();
        bool consumed = AdjustmentActive;
        if (AdjustmentTarget && Target != AdjustmentTarget) EndAdjustment();

        if (player.Controls && player.Controls.Interact.WasPressedThisFrame())
        {
            if (Target) TryInteract();
            else if (player.helm && player.helm.IsHelming) player.helm.Exit();
        }

        consumed |= AdjustmentActive;
        if (AdjustmentTarget && player.Controls)
        {
            float adjustment = player.Controls.ReadInstrumentAdjustment(Time.deltaTime);
            var g = Gamepad.current;
            if (g != null)
            {
                if (g.dpad.right.isPressed) adjustment += 6f * Time.deltaTime;
                if (g.dpad.left.isPressed) adjustment -= 6f * Time.deltaTime;
            }
            if (Mathf.Abs(adjustment) > 0.0001f) AdjustmentTarget.Adjust(adjustment);
        }

        if (!hands) hands = GetComponent<PlayerHandController>();
        if (hands) hands.HandleInput(consumed);

        if (lastAdjustmentActive != AdjustmentActive)
        {
            lastAdjustmentActive = AdjustmentActive;
            OnTargetChanged?.Invoke(Target, AdjustmentActive);
        }
    }

    public void RefreshTarget()
    {
        if (!player || player.UiOpen || (player.ladder && player.ladder.IsClimbing) || !ViewCamera || !ViewCamera.isActiveAndEnabled
            || (player.helm && player.helm.CameraRig && !player.helm.CameraRig.CanInteract))
        {
            EndAdjustment();
            SetTarget(null);
            return;
        }

        var ray = new Ray(ViewCamera.transform.position, ViewCamera.transform.forward);
        Physics.SyncTransforms();
        int count = Physics.RaycastNonAlloc(ray, hits, maximumDistance, queryMask, QueryTriggerInteraction.Ignore);
        if (count == hits.Length)
        {
            SetTarget(null);
            return;
        }

        float nearest = float.MaxValue;
        Collider collider = null;
        for (int i = 0; i < count; i++)
        {
            var hit = hits[i];
            if (hit.collider.transform.IsChildOf(player.transform) && !hit.collider.GetComponent<ToolBeltSlot>()) continue;
            if (player.shipPlatform && player.shipPlatform.physicsHull && hit.collider.transform.IsChildOf(player.shipPlatform.physicsHull.transform)) continue;
            if (hit.distance < nearest)
            {
                nearest = hit.distance;
                collider = hit.collider;
            }
        }

        WorldInteractable target = null;
        if (collider)
        {
            var surface = collider.GetComponent<InteractionSurface>();
            target = surface ? surface.target : collider.GetComponentInParent<WorldInteractable>();
        }
        SetTarget(target && nearest <= target.interactionDistance && target.CanInteract(this) ? target : null);
    }

    public bool TryInteract()
    {
        RefreshTarget();
        return ActivateTarget(Target);
    }

    public bool ActivateTarget(WorldInteractable target)
    {
        if (!target || !target.CanInteract(this)) return false;
        if (target.SupportsAdjustment)
        {
            if (AdjustmentTarget == target) EndAdjustment();
            else AdjustmentTarget = target;
            OnTargetChanged?.Invoke(Target, AdjustmentActive);
            return true;
        }
        EndAdjustment();
        target.Interact(this);
        SetTarget(null);
        return true;
    }

    public void EndAdjustment()
    {
        if (!AdjustmentTarget) return;
        AdjustmentTarget = null;
        lastAdjustmentActive = false;
        OnTargetChanged?.Invoke(Target, false);
    }

    void SetTarget(WorldInteractable target)
    {
        if (Target == target) return;
        if (Target) Target.SetHighlighted(false);
        Target = target;
        if (Target) Target.SetHighlighted(true);
        OnTargetChanged?.Invoke(Target, AdjustmentActive);
    }

    void OnDisable()
    {
        EndAdjustment();
        SetTarget(null);
    }
}
