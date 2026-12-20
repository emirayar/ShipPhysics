using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// Optional in-game inspection tools. F8 restores the existing ship/player controls.
[DefaultExecutionOrder(1000)]
public sealed class WorldScaleInspection : MonoBehaviour
{
    [System.Serializable] public class Landmark { public string name; public Vector3 position, forward; }
    public Landmark[] landmarks;
    public ShipWalkthroughController player;
    public OdysseyusOcean ocean;
    public float speed = 30f;
    public bool IsInspecting { get; private set; }
    public Camera InspectionCamera { get; private set; }
    public int CurrentLandmark { get; private set; }
    public bool clearVisibility = true;
    public bool collision = true;
    Camera[] previousCameras;
    bool[] cameraStates;
    AudioListener[] listeners;
    bool[] listenerStates;
    Behaviour[] controls;
    bool[] controlStates;
    Light inspectionLight;
    bool savedFog;
    AmbientMode savedAmbientMode;
    Color savedAmbient;
    float pitch, yaw;
    CursorLockMode savedCursor;
    bool savedCursorVisible;
    Renderer oceanRenderer;
    bool oceanRendererState;

    void Update()
    {
        var k = Keyboard.current; var m = Mouse.current;
        if (k == null) return;
        if (k.f8Key.wasPressedThisFrame) { if (IsInspecting) Exit(); else Enter(2); }
        if (!IsInspecting) return;
        if (k.escapeKey.wasPressedThisFrame) { Cursor.lockState = CursorLockMode.None; Cursor.visible = true; }
        if (m != null && m.rightButton.wasPressedThisFrame) { Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false; }
        if (k.digit1Key.wasPressedThisFrame) JumpTo(0);
        if (k.digit2Key.wasPressedThisFrame) JumpTo(1);
        if (k.digit3Key.wasPressedThisFrame) JumpTo(2);
        if (k.digit4Key.wasPressedThisFrame) JumpTo(3);
        if (k.digit5Key.wasPressedThisFrame) JumpTo(4);
        if (k.fKey.wasPressedThisFrame) clearVisibility = !clearVisibility;
        if (k.cKey.wasPressedThisFrame) collision = !collision;
        if (k.lKey.wasPressedThisFrame) inspectionLight.enabled = !inspectionLight.enabled;
        if (Cursor.lockState != CursorLockMode.Locked) return;
        if (m != null)
        {
            var delta = m.delta.ReadValue(); yaw += delta.x * .12f; pitch = Mathf.Clamp(pitch - delta.y * .12f, -89f, 89f);
            InspectionCamera.transform.rotation = Quaternion.Euler(pitch, yaw, 0);
            float scroll = m.scroll.ReadValue().y;
            if (Mathf.Abs(scroll) > .01f) speed = Mathf.Clamp(speed * Mathf.Pow(1.2f, Mathf.Sign(scroll)), 1f, 600f);
        }
        var t = InspectionCamera.transform;
        Vector3 direction = t.forward * ((k.wKey.isPressed ? 1 : 0) - (k.sKey.isPressed ? 1 : 0))
            + t.right * ((k.dKey.isPressed ? 1 : 0) - (k.aKey.isPressed ? 1 : 0))
            + Vector3.up * ((k.eKey.isPressed || k.spaceKey.isPressed ? 1 : 0) - (k.qKey.isPressed || k.leftCtrlKey.isPressed ? 1 : 0));
        TryMove(Vector3.ClampMagnitude(direction, 1) * speed * (k.leftShiftKey.isPressed ? 4 : 1) * Time.unscaledDeltaTime);
    }

    public void Enter(int landmark = 2)
    {
        if (IsInspecting) { JumpTo(landmark); return; }
        if (!player || landmarks == null || landmarks.Length == 0) return;
        if (player.helm && player.helm.IsHelming) player.helm.Exit();
        if (player.ladder && player.ladder.IsClimbing) player.ladder.Release();
        previousCameras = FindObjectsByType<Camera>(FindObjectsInactive.Include);
        cameraStates = new bool[previousCameras.Length];
        for (int i = 0; i < previousCameras.Length; i++) { cameraStates[i] = previousCameras[i].enabled; previousCameras[i].enabled = false; }
        listeners = FindObjectsByType<AudioListener>(FindObjectsInactive.Include); listenerStates = new bool[listeners.Length];
        for (int i = 0; i < listeners.Length; i++) { listenerStates[i] = listeners[i].enabled; listeners[i].enabled = false; }
        controls = new Behaviour[] { player, player.GetComponent<PlayerInteractor>(), player.GetComponent<ShipInput>() };
        controlStates = new bool[controls.Length];
        savedCursor = Cursor.lockState; savedCursorVisible = Cursor.visible;
        for (int i = 0; i < controls.Length; i++) if (controls[i]) { controlStates[i] = controls[i].enabled; controls[i].enabled = false; }
        savedFog = RenderSettings.fog; savedAmbientMode = RenderSettings.ambientMode; savedAmbient = RenderSettings.ambientLight;
        oceanRenderer = ocean ? ocean.GetComponent<Renderer>() : null;
        oceanRendererState = oceanRenderer && oceanRenderer.enabled;
        if (!InspectionCamera)
        {
            var go = new GameObject("World V02 Inspection Camera"); go.transform.SetParent(transform);
            InspectionCamera = go.AddComponent<Camera>(); InspectionCamera.CopyFrom(player.playerCamera);
            InspectionCamera.GetUniversalAdditionalCameraData().renderPostProcessing = false;
            go.AddComponent<AudioListener>();
            var lightObject = new GameObject("Inspection Fill Light"); lightObject.transform.SetParent(go.transform, false);
            inspectionLight = lightObject.AddComponent<Light>(); inspectionLight.type = LightType.Directional;
            inspectionLight.intensity = 1.15f; inspectionLight.color = new Color(.80f,.88f,1); inspectionLight.shadows = LightShadows.None;
        }
        InspectionCamera.gameObject.SetActive(true); InspectionCamera.enabled = true;
        InspectionCamera.GetComponent<AudioListener>().enabled = true;
        InspectionCamera.nearClipPlane = .1f; InspectionCamera.farClipPlane = 18000; InspectionCamera.fieldOfView = 65;
        IsInspecting = true; Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false; JumpTo(landmark);
    }

    public void JumpTo(int index)
    {
        if (!IsInspecting || index < 0 || index >= landmarks.Length) return;
        CurrentLandmark = index; var p = landmarks[index];
        if (oceanRenderer) oceanRenderer.enabled = index != 1 && oceanRendererState;
        InspectionCamera.transform.SetPositionAndRotation(p.position, Quaternion.LookRotation(p.forward, Vector3.up));
        InspectionCamera.nearClipPlane = index == 1 ? 5f : .1f;
        var e = InspectionCamera.transform.eulerAngles; yaw = e.y; pitch = Mathf.DeltaAngle(0, e.x);
        speed = index == 1 ? 300 : index == 3 ? 3 : index == 4 ? 30 : 25;
    }

    public void TryMove(Vector3 delta)
    {
        if (!IsInspecting || delta.sqrMagnitude < .0000001f) return;
        var p = InspectionCamera.transform.position;
        if (collision && Physics.SphereCast(p, .3f, delta.normalized, out var hit, delta.magnitude + .1f, ~0, QueryTriggerInteraction.Ignore))
            delta = delta.normalized * Mathf.Max(0, hit.distance - .1f);
        InspectionCamera.transform.position = p + delta;
    }

    void LateUpdate()
    {
        if (!IsInspecting) return;
        RenderSettings.fog = !clearVisibility && savedFog;
        RenderSettings.ambientMode = AmbientMode.Flat; RenderSettings.ambientLight = new Color(.22f,.25f,.28f);
        if (clearVisibility && ocean)
            Shader.SetGlobalVector("_WaterParams", new Vector4(ocean.SeaLevel, ocean.waterDepth, ocean.visibilityDensity, 0));
    }

    public void Exit()
    {
        if (!IsInspecting) return;
        IsInspecting = false;
        if (InspectionCamera) InspectionCamera.gameObject.SetActive(false);
        for (int i = 0; i < previousCameras.Length; i++) if (previousCameras[i]) previousCameras[i].enabled = cameraStates[i];
        for (int i = 0; i < listeners.Length; i++) if (listeners[i]) listeners[i].enabled = listenerStates[i];
        for (int i = 0; i < controls.Length; i++) if (controls[i]) controls[i].enabled = controlStates[i];
        RenderSettings.fog = savedFog; RenderSettings.ambientMode = savedAmbientMode; RenderSettings.ambientLight = savedAmbient;
        if (oceanRenderer) oceanRenderer.enabled = oceanRendererState;
        if (player && player.enabled) player.ResetPosition();
        Cursor.lockState = savedCursor; Cursor.visible = savedCursorVisible;
    }
    void OnDisable() { Exit(); }

    void OnGUI()
    {
        if (!IsInspecting)
        {
            if (player && player.UiOpen) return;
            GUI.Label(new Rect(18, Screen.height - 35, 600, 25), "F8: Dunya / magara olcek incelemesi");
            return;
        }
        GUI.Box(new Rect(12, 12, 760, 126), "ODYSSEYUS / WORLD V02 - 1 Unity unit = 1 metre");
        var p = InspectionCamera.transform.position;
        GUI.Label(new Rect(26, 38, 730, 25), $"{landmarks[CurrentLandmark].name}    Derinlik: {Mathf.Max(0, (ocean ? ocean.SeaLevel : 0)-p.y):F0} m    Hiz: {speed:F0} m/s");
        GUI.Label(new Rect(26, 61, 730, 25), "1 Gemi (60 m) | 2 Dunya (10 km) | 3 Ust giris | 4 Giris / insan olcegi | 5 Buyuk salon");
        GUI.Label(new Rect(26, 84, 730, 25), $"WASD + Q/E: hareket | Shift: hizlan | Tekerlek: hiz | F: gorus ({(clearVisibility ? "net" : "su")}) | C: carpisma | L: isik");
        GUI.Label(new Rect(26, 107, 730, 25), $"F8: gemiye don | Esc: fareyi birak | Sag tik: bakis    Carpisma: {(collision ? "ACIK" : "KAPALI")}");
        if (Physics.Raycast(p, InspectionCamera.transform.forward, out var hit, 15000, ~0, QueryTriggerInteraction.Ignore))
            GUI.Label(new Rect(Screen.width/2-80, Screen.height/2+16, 200, 25), $"Yuzey: {hit.distance:F1} m");
        GUI.Label(new Rect(Screen.width/2-5, Screen.height/2-10, 20, 20), "+");
    }
}
