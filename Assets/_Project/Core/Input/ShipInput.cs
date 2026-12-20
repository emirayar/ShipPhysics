using UnityEngine;
using UnityEngine.InputSystem;

[DefaultExecutionOrder(-500)]
public sealed class ShipInput : MonoBehaviour
{
    public InputActionAsset actions;
    public InputActionAsset RuntimeActions { get; private set; }
    public InputAction Move, Look, Jump, Sprint, SwimUp, SwimDown, Interact;
    public InputAction Throttle, Rudder, CenterRudder, ToggleCamera, Zoom;
    public InputAction ReleaseCursor, Resume, ResetPlayer, DiveTest;
    public InputAction AdjustInstrument;
    public float ReadInstrumentAdjustment(float dt)
    {
        float value=AdjustInstrument.ReadValue<float>();
        return AdjustInstrument.activeControl?.device is Gamepad ? value*6f*dt : (Mathf.Abs(value)>.001f?Mathf.Sign(value):0f);
    }
    InputActionMap walking, helm;
    bool helming;
    public bool UsingGamepad {get;private set;}
    public Vector2 ReadLook(float mouseSensitivity,float stickDegreesPerSecond,float dt)
    {
        var value=Look.ReadValue<Vector2>();
        return Look.activeControl?.device is Gamepad ? value*stickDegreesPerSecond*dt : value*mouseSensitivity;
    }
    public float ReadZoom(float dt) => Zoom.ReadValue<float>()*(Zoom.activeControl?.device is Gamepad ? 120f*dt : 1f);
    public bool GamepadPause => ReleaseCursor.activeControl?.device is Gamepad;
    void OnAction(InputAction.CallbackContext ctx)
    {
        if(ctx.performed && ctx.control.EvaluateMagnitude()>.1f)UsingGamepad=ctx.control.device is Gamepad;
    }
    void Awake()
    {
        if(!actions){Debug.LogError("ShipInput: assign OdysseyusControls.inputactions.",this);enabled=false;return;}
        RuntimeActions=Instantiate(actions);
        var common=RuntimeActions.FindActionMap("Common",true);
        AdjustInstrument=common.AddAction("AdjustInstrument",InputActionType.Value);
        AdjustInstrument.AddBinding("<Mouse>/scroll/y");
        AdjustInstrument.AddCompositeBinding("1DAxis").With("Negative","<Gamepad>/dpad/down").With("Positive","<Gamepad>/dpad/up");
        foreach(var map in RuntimeActions.actionMaps)map.actionTriggered+=OnAction;
        walking=RuntimeActions.FindActionMap("Player",true);
        helm=RuntimeActions.FindActionMap("Helm",true);
        Move=walking.FindAction("Move",true);Jump=walking.FindAction("Jump",true);
        Sprint=walking.FindAction("Sprint",true);SwimUp=walking.FindAction("SwimUp",true);SwimDown=walking.FindAction("SwimDown",true);
        Look=RuntimeActions.FindAction("Common/Look",true);Interact=RuntimeActions.FindAction("Common/Interact",true);
        ReleaseCursor=RuntimeActions.FindAction("Common/ReleaseCursor",true);Resume=RuntimeActions.FindAction("Common/Resume",true);
        ResetPlayer=RuntimeActions.FindAction("Common/ResetPlayer",true);DiveTest=RuntimeActions.FindAction("Common/DiveTest",true);
        Throttle=helm.FindAction("Throttle",true);Rudder=helm.FindAction("Rudder",true);
        CenterRudder=helm.FindAction("CenterRudder",true);ToggleCamera=helm.FindAction("ToggleCamera",true);Zoom=helm.FindAction("Zoom",true);
    }
    void OnEnable()
    {
        if(!RuntimeActions)return;
        RuntimeActions.FindActionMap("Common",true).Enable();
        SetHelming(helming);
    }
    public void SetHelming(bool value)
    {
        helming=value;
        if(!RuntimeActions || !isActiveAndEnabled)return;
        if(value){walking.Disable();helm.Enable();}
        else {helm.Disable();walking.Enable();}
    }
    void OnDisable(){if(RuntimeActions)RuntimeActions.Disable();}
    void OnDestroy(){if(RuntimeActions){foreach(var map in RuntimeActions.actionMaps)map.actionTriggered-=OnAction;Destroy(RuntimeActions);}}
}
