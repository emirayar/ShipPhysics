using UnityEngine;
using UnityEngine.InputSystem;

[RequireComponent(typeof(CharacterController))]
public sealed class ShipWalkthroughController : MonoBehaviour
{
    public Camera playerCamera;
    public Camera overviewCamera;
    public float walkSpeed = 3.2f;
    public float sprintSpeed = 5.5f;
    public float sensitivity = 0.12f;
    CharacterController controller;
    Vector3 spawn;
    Quaternion spawnRotation;
    float pitch, verticalSpeed;
    bool overview;

    void Awake()
    {
        controller = GetComponent<CharacterController>();
        spawn = transform.position;
        spawnRotation = transform.rotation;
        SetOverview(false);
    }

    void Update()
    {
        var keyboard = Keyboard.current;
        var mouse = Mouse.current;
        if (keyboard == null || mouse == null) return;
        if (keyboard.tabKey.wasPressedThisFrame) SetOverview(!overview);
        if (keyboard.escapeKey.wasPressedThisFrame) UnlockCursor();
        if (!overview && mouse.leftButton.wasPressedThisFrame) LockCursor();
        if (keyboard.rKey.wasPressedThisFrame || transform.position.y < -5f) ResetPosition();
        if (overview) return;
        if (Cursor.lockState == CursorLockMode.Locked)
        {
            Vector2 look = mouse.delta.ReadValue() * sensitivity;
            transform.Rotate(0f, look.x, 0f);
            pitch = Mathf.Clamp(pitch - look.y, -85f, 85f);
            playerCamera.transform.localRotation = Quaternion.Euler(pitch, 0f, 0f);
        }
        Vector2 input = Vector2.zero;
        if (Cursor.lockState == CursorLockMode.Locked)
        {
            input.x = (keyboard.dKey.isPressed ? 1 : 0) - (keyboard.aKey.isPressed ? 1 : 0);
            input.y = (keyboard.wKey.isPressed ? 1 : 0) - (keyboard.sKey.isPressed ? 1 : 0);
        }
        input = Vector2.ClampMagnitude(input, 1f);
        if (controller.isGrounded && verticalSpeed < 0f) verticalSpeed = -2f;
        if (controller.isGrounded && keyboard.spaceKey.wasPressedThisFrame && Cursor.lockState == CursorLockMode.Locked)
            verticalSpeed = Mathf.Sqrt(2f * 9.81f * 0.6f);
        verticalSpeed -= 9.81f * Time.deltaTime;
        var velocity = (transform.right * input.x + transform.forward * input.y) * (keyboard.leftShiftKey.isPressed ? sprintSpeed : walkSpeed);
        velocity.y = verticalSpeed;
        controller.Move(velocity * Time.deltaTime);
    }

    public void ResetPosition()
    {
        controller.enabled = false;
        transform.SetPositionAndRotation(spawn, spawnRotation);
        controller.enabled = true;
        verticalSpeed = pitch = 0f;
        playerCamera.transform.localRotation = Quaternion.identity;
    }

    public void SetOverview(bool value)
    {
        overview = value;
        playerCamera.gameObject.SetActive(!value);
        overviewCamera.gameObject.SetActive(value);
        if (value) UnlockCursor(); else LockCursor();
    }

    static void LockCursor() { Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false; }
    static void UnlockCursor() { Cursor.lockState = CursorLockMode.None; Cursor.visible = true; }
    void OnDisable() { UnlockCursor(); }
    void OnApplicationFocus(bool focused) { if (!focused) UnlockCursor(); }

    void OnGUI()
    {
        GUI.Box(new Rect(16, 16, 580, 76), "ODYSSEYUS / SHIP WALKTHROUGH");
        GUI.Label(new Rect(28, 42, 560, 22), "WASD: Move   Mouse: Look   Shift: Run   Space: Jump   R: Reset");
        GUI.Label(new Rect(28, 64, 560, 22), "Tab: Ship overview / FPS   Esc: Release cursor   Click: Resume");
        if (!overview && Cursor.lockState == CursorLockMode.Locked)
            GUI.Label(new Rect(Screen.width / 2f - 4, Screen.height / 2f - 10, 16, 20), "+");
    }
}
