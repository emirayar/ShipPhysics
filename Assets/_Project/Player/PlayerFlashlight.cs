using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(Light))]
public sealed class PlayerFlashlight : MonoBehaviour
{
    public ShipWalkthroughController player;
    public bool switchedOn = true;
    Light beam;

    void Awake() { beam = GetComponent<Light>(); }

    void Update()
    {
        bool controllingPlayer = player && player.isActiveAndEnabled;
        if (controllingPlayer && !player.UiOpen && Cursor.lockState == CursorLockMode.Locked
            && Keyboard.current != null && Keyboard.current.fKey.wasPressedThisFrame)
            switchedOn = !switchedOn;
        beam.enabled = controllingPlayer && switchedOn
            && !(player.helm && player.helm.ThirdPerson);
    }

    void OnDisable() { if (beam) beam.enabled = false; }
}
