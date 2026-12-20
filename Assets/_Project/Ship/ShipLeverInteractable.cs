using UnityEngine;

[DefaultExecutionOrder(310)]
public sealed class ShipLeverInteractable : WorldInteractable
{
    public enum LeverAction { EmergencyBrake, ThrottleHold }
    public LeverAction action;
    public ShipDrive drive;
    public Transform ship;
    public Transform[] movingParts;
    Vector3[] originalPositions;
    Quaternion[] originalRotations;
    Vector3 pivot;
    float angle;
    public bool Active => action==LeverAction.EmergencyBrake ? drive.EmergencyBrake : drive.ThrottleHeld;
    public override string Label => action==LeverAction.EmergencyBrake ?
        (Active?"Acil freni bırak":"Acil fren uygula") : (Active?"Gaz sabitlemeyi kapat":"Mevcut gazı sabitle");
    public override bool CanInteract(PlayerInteractor actor) => base.CanInteract(actor) && drive &&
        (action==LeverAction.EmergencyBrake || !drive.EmergencyBrake);
    public override void Interact(PlayerInteractor actor)
    {
        if(action==LeverAction.EmergencyBrake) drive.ToggleEmergencyBrake(); else drive.ToggleThrottleHold();
    }
    void Start()
    {
        originalPositions=new Vector3[movingParts.Length];originalRotations=new Quaternion[movingParts.Length];
        for(int i=0;i<movingParts.Length;i++)
        {
            originalPositions[i]=ship.InverseTransformPoint(movingParts[i].position);
            originalRotations[i]=Quaternion.Inverse(ship.rotation)*movingParts[i].rotation;
        }
        pivot=ship.InverseTransformPoint(transform.position)-Vector3.up*.1f;
    }
    void LateUpdate()
    {
        angle=Mathf.MoveTowards(angle,Active?30:0,120*Time.deltaTime);
        var rotation=Quaternion.AngleAxis(angle,Vector3.forward);
        for(int i=0;i<movingParts.Length;i++) movingParts[i].SetPositionAndRotation(
            ship.TransformPoint(pivot+rotation*(originalPositions[i]-pivot)),ship.rotation*rotation*originalRotations[i]);
    }
}
