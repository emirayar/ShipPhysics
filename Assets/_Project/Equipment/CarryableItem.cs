using UnityEngine;
public enum ToolState { World, Carried, Belt, Equipped }
public class CarryableItem : WorldInteractable
{
    public ToolState state=ToolState.World;
    public Rigidbody body;
    public Collider pickupCollider;
    public Vector3 worldScale=Vector3.one;
    [Min(.01f)] public float presentationTime=.24f;
    protected Vector3 fromPosition;
    protected Quaternion fromRotation;
    protected float changedAt=-100;
    void Start(){if(!GetComponent<ShipItemMotion>())gameObject.AddComponent<ShipItemMotion>();}
    public virtual bool CanEquip => false;
    public override string Label => interactionLabel+" — taşı";
    public override bool CanInteract(PlayerInteractor actor) => base.CanInteract(actor)&&state==ToolState.World&&actor.GetComponent<PlayerToolBelt>();
    public override void Interact(PlayerInteractor actor) => actor.GetComponent<PlayerToolBelt>().PickUp(this);
    public virtual void SetState(ToolState value)
    {
        if(state==ToolState.World && value==ToolState.Carried)worldScale=transform.lossyScale;
        fromPosition=transform.position;fromRotation=transform.rotation;changedAt=Time.time;
        state=value;
        if(body){body.isKinematic=value!=ToolState.World;body.useGravity=value==ToolState.World;}
        if(pickupCollider)pickupCollider.enabled=value==ToolState.World;
    }
    protected float Blend => Mathf.SmoothStep(0,1,Mathf.Clamp01((Time.time-changedAt)/presentationTime));
    public virtual void Follow(Transform anchor,bool docked=false,Transform secondAnchor=null)
    {
        if(!anchor)return;
        if(transform.parent!=anchor)transform.SetParent(anchor,true);
        var s=anchor.lossyScale;
        transform.localScale=new Vector3(worldScale.x/s.x,worldScale.y/s.y,worldScale.z/s.z);
        transform.SetPositionAndRotation(Vector3.Lerp(fromPosition,anchor.position,Blend),Quaternion.Slerp(fromRotation,anchor.rotation,Blend));
    }
    public virtual void Drop(Vector3 position,Quaternion rotation,Vector3 velocity)
    {
        transform.SetParent(null,true);transform.localScale=worldScale;
        transform.SetPositionAndRotation(position,rotation);
        SetState(ToolState.World);
        if(body){body.linearVelocity=velocity;body.angularVelocity=Vector3.zero;}
        var motion=GetComponent<ShipItemMotion>();if(motion)motion.Released(velocity);
    }
}
