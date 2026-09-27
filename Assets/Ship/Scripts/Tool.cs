using UnityEngine;
public enum StarterToolKind { Flashlight, SampleContainer, GeologySet }
public sealed class Tool : CarryableItem
{
    public StarterToolKind kind;
    public bool beltAttachable=true;
    public Transform primary,secondary;
    public Vector3 dockPosition,secondaryDockPosition;
    public Quaternion dockRotation=Quaternion.identity,secondaryDockRotation=Quaternion.identity;
    public Quaternion primaryEquipRotation=Quaternion.identity;
    public bool switchedOn;
    public Light beam;
    Vector3 secondaryFrom;
    Quaternion secondaryRotationFrom;
    public override bool CanEquip => true;
    public override void SetState(ToolState value)
    {
        if(secondary){secondaryFrom=secondary.position;secondaryRotationFrom=secondary.rotation;}
        if(kind==StarterToolKind.Flashlight && value==ToolState.Equipped && state!=ToolState.Equipped)switchedOn=false;
        base.SetState(value);
        SetLayer(transform,0);
        if(beam)beam.enabled=value==ToolState.Equipped&&switchedOn;
    }
    static void SetLayer(Transform t,int layer){if(layer<0)return;t.gameObject.layer=layer;foreach(Transform child in t)SetLayer(child,layer);}
    public override void Follow(Transform anchor,bool docked=false,Transform secondAnchor=null)
    {
        base.Follow(anchor,docked,secondAnchor);
        primary.localScale=Vector3.one*100;
        primary.localPosition=docked?dockPosition:Vector3.zero;
        primary.localRotation=docked?dockRotation:state==ToolState.Equipped?primaryEquipRotation:Quaternion.identity;
        if(secondary)
        {
            secondary.localScale=Vector3.one*100;
            if(secondAnchor)secondary.SetPositionAndRotation(Vector3.Lerp(secondaryFrom,secondAnchor.position,Blend),Quaternion.Slerp(secondaryRotationFrom,secondAnchor.rotation,Blend));
            else {secondary.localPosition=docked?secondaryDockPosition:Vector3.right*.085f;secondary.localRotation=docked?secondaryDockRotation:Quaternion.identity;}
        }
        if(beam)beam.enabled=state==ToolState.Equipped&&switchedOn;
    }
    public override void Drop(Vector3 position,Quaternion rotation,Vector3 velocity)
    {
        base.Drop(position,rotation,velocity);
        primary.localPosition=Vector3.zero;primary.localRotation=Quaternion.Euler(-90,0,0);primary.localScale=Vector3.one*100;
        if(secondary){secondary.localPosition=Vector3.right*.085f;secondary.localRotation=primary.localRotation;secondary.localScale=Vector3.one*100;}
    }
}
