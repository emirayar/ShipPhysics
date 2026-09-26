using UnityEngine;

// Follow the rendered deck once per frame. Settled items no longer fight the physics solver.
[DefaultExecutionOrder(150), RequireComponent(typeof(CarryableItem))]
public sealed class ShipItemMotion : MonoBehaviour
{
    CarryableItem item;
    ShipMotionProxy support;
    Collider supportCollider;
    Vector3 previousPosition,localPosition,inheritedDropVelocity;
    Quaternion previousRotation,localRotation;
    RigidbodyInterpolation originalInterpolation;
    bool initialized,settled,removeInheritedVelocity;
    float stableTime;
    readonly RaycastHit[] hits=new RaycastHit[32];
    public bool IsSupported => support;
    public bool IsSettled => settled;
    void Awake(){Initialize();}
    void Initialize()
    {
        if(!item)item=GetComponent<CarryableItem>();
        if(!initialized && item.body){originalInterpolation=item.body.interpolation;initialized=true;}
    }
    public void Released(Vector3 velocity)
    {
        Initialize();support=null;supportCollider=null;settled=false;stableTime=0;
        inheritedDropVelocity=velocity;removeInheritedVelocity=true;
        if(item.body)item.body.interpolation=originalInterpolation;
    }
    void LateUpdate(){UpdateSupport();}
    void Detach()
    {
        var body=item.body;
        if(settled){body.isKinematic=false;body.useGravity=true;}
        if(support && support.physicsHull && support.physicsHull.Body)
        {
            inheritedDropVelocity=support.physicsHull.Body.GetPointVelocity(body.position);
            body.linearVelocity+=inheritedDropVelocity;removeInheritedVelocity=true;
        }
        body.interpolation=originalInterpolation;
        settled=false;stableTime=0;support=null;supportCollider=null;
    }
    public void UpdateSupport()
    {
        Initialize();
        if(!item.body)return;
        var body=item.body;
        if(item.state!=ToolState.World || !item.pickupCollider || !item.pickupCollider.enabled)
        {
            support=null;supportCollider=null;settled=false;stableTime=0;
            body.interpolation=originalInterpolation;return;
        }
        if(body.isKinematic&&!settled){support=null;stableTime=0;return;}
        if(support)
        {
            if(!support.isActiveAndEnabled || (settled&&(!supportCollider||!supportCollider.enabled)))
            {Detach();return;}
            var t=support.transform;
            Quaternion delta=t.rotation*Quaternion.Inverse(previousRotation);
            Vector3 position=settled?t.TransformPoint(localPosition):t.position+delta*(body.position-previousPosition);
            Quaternion rotation=settled?t.rotation*localRotation:delta*body.rotation;
            body.interpolation=RigidbodyInterpolation.None;
            body.position=position;body.rotation=rotation;
            transform.SetPositionAndRotation(position,rotation);
            if(!settled){body.linearVelocity=delta*body.linearVelocity;body.angularVelocity=delta*body.angularVelocity;}
            Physics.SyncTransforms();
        }
        var bounds=item.pickupCollider.bounds;
        Vector3 origin=new Vector3(bounds.center.x,bounds.min.y+.06f,bounds.center.z);
        int count=Physics.RaycastNonAlloc(origin,Vector3.down,hits,.16f,~0,QueryTriggerInteraction.Ignore);
        float nearest=float.MaxValue;ShipMotionProxy found=null;Collider contact=null;
        for(int i=0;i<count;i++)
        {
            var hit=hits[i];
            if(hit.collider.transform.IsChildOf(transform)||hit.collider.GetComponentInParent<ShipBuoyancy>()||hit.distance>=nearest)continue;
            nearest=hit.distance;
            found=hit.normal.y>.65f?hit.collider.GetComponentInParent<ShipMotionProxy>():null;
            contact=found?hit.collider:null;
        }
        if(support && found!=support){Detach();return;}
        if(!found){stableTime=0;return;}
        if(!support&&removeInheritedVelocity){body.linearVelocity-=inheritedDropVelocity;removeInheritedVelocity=false;}
        support=found;supportCollider=contact;
        body.interpolation=RigidbodyInterpolation.None;
        previousPosition=support.transform.position;previousRotation=support.transform.rotation;
        if(!settled)
        {
            bool resting=nearest<=.085f&&body.linearVelocity.sqrMagnitude<.09f&&body.angularVelocity.sqrMagnitude<.36f;
            stableTime=resting?stableTime+Time.deltaTime:0;
            if(stableTime>=.12f)
            {
                localPosition=support.transform.InverseTransformPoint(body.position);
                localRotation=Quaternion.Inverse(support.transform.rotation)*body.rotation;
                body.linearVelocity=Vector3.zero;body.angularVelocity=Vector3.zero;
                body.isKinematic=true;settled=true;
            }
        }
    }
    void OnDisable(){if(item&&item.body&&settled&&item.state==ToolState.World)Detach();else{support=null;settled=false;}}
}
