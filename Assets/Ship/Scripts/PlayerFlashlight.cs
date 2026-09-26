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
        if (controllingPlayer && Cursor.lockState == CursorLockMode.Locked
            && Keyboard.current != null && Keyboard.current.fKey.wasPressedThisFrame)
            switchedOn = !switchedOn;
        beam.enabled = controllingPlayer && switchedOn
            && !(player.helm && player.helm.ThirdPerson);
    }

    void OnDisable() { if (beam) beam.enabled = false; }

    void OnGUI()
    {
        if (player && player.isActiveAndEnabled)
            GUI.Label(new Rect(18, Screen.height - 60, 300, 24),
                "F: Fener " + (switchedOn ? "AÇIK" : "KAPALI"));
    }
}
