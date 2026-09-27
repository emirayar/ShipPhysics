using UnityEngine;

[RequireComponent(typeof(Rigidbody))]
public sealed class ShipBuoyancy : MonoBehaviour
{
    public OdysseyusOcean ocean;
    public Vector3[] floatPoints;
    [Min(.1f)] public float equilibriumImmersion = 1.7f;
    [Min(0)] public float verticalDamping = .45f;
    [Min(1)] public float maximumLiftRatio = 2.5f;
    public Vector3 centerOfMass = new Vector3(0,-1.2f,0);
    public Rigidbody Body { get; private set; }
    public float LiftRatio { get; private set; }
    public bool automaticSimulation = true;

    void Awake() { Body=GetComponent<Rigidbody>(); Body.centerOfMass=centerOfMass; }
    void FixedUpdate() { if(automaticSimulation) ApplyBuoyancy(Time.fixedTime); }

    public void ApplyBuoyancy(float time)
    {
        if(!Body) Body=GetComponent<Rigidbody>();
        if(!ocean || !ocean.isActiveAndEnabled || floatPoints==null || floatPoints.Length==0) return;
        float share=Body.mass*Physics.gravity.magnitude/floatPoints.Length;
        float total=0;
        foreach(var local in floatPoints)
        {
            Vector3 point=transform.TransformPoint(local);
            float depth=ocean.SampleHeight(point,time)-point.y;
            if(depth<=0) continue;
            float speed=Body.GetPointVelocity(point).y;
            float ratio=Mathf.Clamp(depth/equilibriumImmersion-speed*verticalDamping,0,maximumLiftRatio);
            float lift=share*ratio;
            Body.AddForceAtPosition(Vector3.up*lift,point,ForceMode.Force);
            total+=lift;
        }
        LiftRatio=total/(Body.mass*Physics.gravity.magnitude);
    }

    void OnDrawGizmosSelected()
    {
        if(floatPoints==null) return;
        foreach(var local in floatPoints)
        {
            var p=transform.TransformPoint(local);
            float height=ocean?ocean.SampleHeight(p,Application.isPlaying?Time.time:0):p.y;
            Gizmos.color=p.y<height?Color.cyan:Color.gray;
            Gizmos.DrawSphere(p,.22f);
            Gizmos.DrawLine(p,new Vector3(p.x,height,p.z));
        }
        Gizmos.color=Color.yellow;
        Gizmos.DrawWireSphere(transform.TransformPoint(centerOfMass),.45f);
    }
}
