using UnityEngine;

[RequireComponent(typeof(ShipBuoyancy))]
public sealed class ShipDrive : MonoBehaviour
{
    public float engineAcceleration = .65f;
    public float reversePower = .45f;
    public float maximumTurnRate = 3f;
    public float throttleResponse = .4f;
    public float Throttle { get; private set; }
    public float Rudder { get; private set; }
    public float Speed { get; private set; }
    public bool ThrottleHeld { get; private set; }
    public bool EmergencyBrake { get; private set; }
    public float steeringRate=.5f;
    [Min(.01f)] public float rudderCenteringRate=1f;
    public bool IsRudderCentering { get; private set; }
    public float brakeDeceleration=2f;
    float heldThrottle;
    float throttleInput, steeringInput;
    ShipBuoyancy buoyancy;

    void Awake() => buoyancy=GetComponent<ShipBuoyancy>();
    public void SetInput(float throttle, float steering)
    {
        throttleInput=Mathf.Clamp(throttle,-1,1);
        steeringInput=Mathf.Clamp(steering,-1,1);
    }
    void FixedUpdate() => Simulate(Time.fixedDeltaTime);
    public void CenterRudder() => IsRudderCentering=true;
    public void ToggleThrottleHold()
    {
        if(EmergencyBrake) return;
        ThrottleHeld=!ThrottleHeld;
        heldThrottle=Throttle;
    }
    public void ToggleEmergencyBrake()
    {
        EmergencyBrake=!EmergencyBrake;
        ThrottleHeld=false;heldThrottle=0;throttleInput=0;Throttle=0;
    }
    public void Simulate(float dt)
    {
        if(!buoyancy) buoyancy=GetComponent<ShipBuoyancy>();
        var body=GetComponent<Rigidbody>();
        var boundary=GetComponent<OceanMapBoundary>();
        if(boundary && boundary.isActiveAndEnabled && boundary.TryReturn(body)) return;
        Throttle=Mathf.MoveTowards(Throttle,EmergencyBrake?0:ThrottleHeld?heldThrottle:throttleInput,throttleResponse*dt);
        if(Mathf.Abs(steeringInput)>.001f)
        {
            IsRudderCentering=false;
            Rudder=Mathf.Clamp(Rudder+steeringInput*steeringRate*dt,-1,1);
        }
        else if(IsRudderCentering)
        {
            Rudder=Mathf.MoveTowards(Rudder,0,rudderCenteringRate*dt);
            if(Rudder==0) IsRudderCentering=false;
        }
        // The imported vessel's bow points along local -X.
        var forward=Vector3.ProjectOnPlane(-(body.rotation*Vector3.right),Vector3.up).normalized;
        var right=Vector3.Cross(Vector3.up,forward);
        Speed=Vector3.Dot(body.linearVelocity,forward);
        if(!buoyancy.ocean || !buoyancy.ocean.isActiveAndEnabled || buoyancy.LiftRatio<.05f) return;
        if(EmergencyBrake)
        {
            Vector3 horizontal=Vector3.ProjectOnPlane(body.linearVelocity,Vector3.up);
            body.AddForce(-horizontal.normalized*Mathf.Min(brakeDeceleration,horizontal.magnitude/Mathf.Max(dt,.001f)),ForceMode.Acceleration);
        }
        float thrust=Throttle*engineAcceleration*(Throttle<0?reversePower:1);
        body.AddForce(forward*(thrust-.012f*Speed*Mathf.Abs(Speed))
            -right*Vector3.Dot(body.linearVelocity,right)*.6f,ForceMode.Acceleration);
        float targetYaw=Rudder*maximumTurnRate*Mathf.Deg2Rad*Mathf.Clamp(Speed/3f,-1,1);
        body.AddTorque(Vector3.up*(targetYaw-body.angularVelocity.y)*.8f,ForceMode.Acceleration);
    }
    public void ResetAfterBoundaryReturn() { Throttle=Rudder=heldThrottle=throttleInput=steeringInput=0; ThrottleHeld=EmergencyBrake=IsRudderCentering=false; Speed=0; }
    void OnDisable() { SetInput(0,0);Throttle=Rudder=0;ThrottleHeld=EmergencyBrake=IsRudderCentering=false; }
}

