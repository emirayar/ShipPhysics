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
    float throttleInput, steeringInput;
    ShipBuoyancy buoyancy;

    void Awake() => buoyancy=GetComponent<ShipBuoyancy>();
    public void SetInput(float throttle, float steering)
    {
        throttleInput=Mathf.Clamp(throttle,-1,1);
        steeringInput=Mathf.Clamp(steering,-1,1);
    }
    void FixedUpdate() => Simulate(Time.fixedDeltaTime);
    public void Simulate(float dt)
    {
        if(!buoyancy) buoyancy=GetComponent<ShipBuoyancy>();
        var body=GetComponent<Rigidbody>();
        Throttle=Mathf.MoveTowards(Throttle,throttleInput,throttleResponse*dt);
        Rudder=Mathf.MoveTowards(Rudder,steeringInput,1.5f*dt);
        // The imported vessel's bow points along local -X.
        var forward=Vector3.ProjectOnPlane(-(body.rotation*Vector3.right),Vector3.up).normalized;
        var right=Vector3.Cross(Vector3.up,forward);
        Speed=Vector3.Dot(body.linearVelocity,forward);
        if(!buoyancy.ocean || !buoyancy.ocean.isActiveAndEnabled || buoyancy.LiftRatio<.05f) return;
        float thrust=Throttle*engineAcceleration*(Throttle<0?reversePower:1);
        body.AddForce(forward*(thrust-.012f*Speed*Mathf.Abs(Speed))
            -right*Vector3.Dot(body.linearVelocity,right)*.6f,ForceMode.Acceleration);
        float targetYaw=Rudder*maximumTurnRate*Mathf.Deg2Rad*Mathf.Clamp(Speed/3f,-1,1);
        body.AddTorque(Vector3.up*(targetYaw-body.angularVelocity.y)*.8f,ForceMode.Acceleration);
    }
    void OnDisable() { SetInput(0,0);Throttle=Rudder=0; }
}
