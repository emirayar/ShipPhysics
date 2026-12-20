using UnityEngine;
using UnityEngine.InputSystem;
[DefaultExecutionOrder(300)]
public sealed class PlayerToolBelt : MonoBehaviour
{
    public PlayerInteractor interactor;
    public ToolBeltSlot[] slots=new ToolBeltSlot[4];
    public GameObject character;
    public AnimationClip poseClip;
    public Transform flashlightHand,sampleHand,hammerHand,chiselHand,carryAnchor;
    public Key equipKey=Key.Q;
    [Range(.4f,1.5f)] public float carryDistance=.85f;
    public Vector2 carryOffset=new Vector2(.035f,-.045f);
    public CarryableItem Held {get;private set;}
    public Tool HeldTool => Held as Tool;
    public int SelectedSlot {get;private set;}=-1;
    public bool Equipped => HeldTool&&Held.state==ToolState.Equipped;
    public bool CanUseTools => interactor&&interactor.player&&!(interactor.player.helm&&interactor.player.helm.IsHelming)&&!(interactor.player.ladder&&interactor.player.ladder.IsClimbing);
    [Range(.3f,1.2f)] public float pickupDuration=.52f;
    float pickupElapsed=-1;
    CarryableItem pendingPickup;
    Vector3 pendingVelocity,pendingAngularVelocity;
    bool pendingKinematic,pendingGravity;
    public bool IsPickingUp => pickupElapsed>=0;
    public float PickupProgress => IsPickingUp?Mathf.Clamp01(pickupElapsed/pickupDuration):0;
    public Vector3 PickupWorldPoint {get;private set;}
    readonly RaycastHit[] carryHits=new RaycastHit[32];
    public bool PickUp(CarryableItem item)
    {
        if(IsPickingUp||!CanUseTools||!item||item.state!=ToolState.World)return false;
        if(Held)DropHeld();
        pendingPickup=item;pickupElapsed=0;
        PickupWorldPoint=item.pickupCollider?item.pickupCollider.bounds.center:item.transform.position;
        if(item.body){pendingKinematic=item.body.isKinematic;pendingGravity=item.body.useGravity;pendingVelocity=item.body.linearVelocity;pendingAngularVelocity=item.body.angularVelocity;item.body.isKinematic=true;}
        return true;
    }
    public bool Store(int index)
    {
        var tool=HeldTool;
        if(IsPickingUp||!CanUseTools||index<0||index>=slots.Length||!slots[index]||slots[index].item||!tool||!tool.beltAttachable)return false;
        slots[index].item=tool;Held=null;tool.SetState(ToolState.Belt);UpdateVisuals();return true;
    }
    public bool SelectSlot(int index)
    {
        if(IsPickingUp||!CanUseTools||interactor.AdjustmentActive||index<0||index>=slots.Length||!slots[index]||!slots[index].item)return false;
        int free=-1;for(int i=0;i<slots.Length;i++)if(!slots[i].item){free=i;break;}
        if(Held){if(free>=0&&HeldTool&&HeldTool.beltAttachable)Store(free);else DropHeld();}
        Held=slots[index].item;slots[index].item=null;SelectedSlot=index;Held.SetState(ToolState.Carried);UpdateVisuals();return true;
    }
    public bool ToggleEquip()
    {
        if(!CanUseTools||interactor.AdjustmentActive||!HeldTool)return false;
        Held.SetState(Equipped?ToolState.Carried:ToolState.Equipped);UpdateVisuals();return true;
    }
    public void PrepareForHelm()
    {
        // Resolve any interrupted pickup before freeing the hands.
        CancelPickup();
        if(!Held)return;
        if(HeldTool && HeldTool.beltAttachable)
            for(int i=0;i<slots.Length;i++)
                if(slots[i] && !slots[i].item && Store(i))return;
        DropHeld();
    }
    public void DropHeld()
    {
        if(!Held)return;
        var camera=interactor.ViewCamera.transform;
        Vector3 forward=Vector3.ProjectOnPlane(camera.forward,Vector3.up).normalized;
        if(forward.sqrMagnitude<.1f)forward=transform.forward;
        Vector3 position=camera.position+forward*.65f-Vector3.up*.3f,velocity=Vector3.zero;
        var p=interactor.player;
        if(p.IsOnShip&&p.shipPlatform&&p.shipPlatform.physicsHull&&p.shipPlatform.physicsHull.Body)velocity=p.shipPlatform.physicsHull.Body.GetPointVelocity(camera.position);
        if(Physics.Linecast(camera.position,position,out var hit,interactor.queryMask,QueryTriggerInteraction.Ignore)&&!hit.collider.transform.IsChildOf(transform))position=hit.point+hit.normal*.15f;
        Held.Drop(position,Quaternion.LookRotation(forward),velocity);
        if(Held.pickupCollider)foreach(var col in GetComponentsInChildren<Collider>())if(col!=Held.pickupCollider)Physics.IgnoreCollision(Held.pickupCollider,col,true);
        Held=null;
    }
    public void HandleInput(bool gamepadConsumed)
    {
        if(IsPickingUp||!CanUseTools)return;
        var k=Keyboard.current;var g=Gamepad.current;
        if(!interactor.AdjustmentActive)
        {
            int index=-1;
            if(k!=null){if(k.digit1Key.wasPressedThisFrame)index=0;else if(k.digit2Key.wasPressedThisFrame)index=1;else if(k.digit3Key.wasPressedThisFrame)index=2;else if(k.digit4Key.wasPressedThisFrame)index=3;}
            if(g!=null&&!gamepadConsumed){if(g.dpad.up.wasPressedThisFrame)index=0;else if(g.dpad.right.wasPressedThisFrame)index=1;else if(g.dpad.down.wasPressedThisFrame)index=2;else if(g.dpad.left.wasPressedThisFrame)index=3;}
            if(index>=0)SelectSlot(index);
            if((k!=null&&k[equipKey].wasPressedThisFrame)||(g!=null&&g.buttonNorth.wasPressedThisFrame))ToggleEquip();
            if((k!=null&&k.gKey.wasPressedThisFrame)||(g!=null&&g.rightStickButton.wasPressedThisFrame))DropHeld();
            if(Equipped&&HeldTool.kind==StarterToolKind.Flashlight&&((k!=null&&k.fKey.wasPressedThisFrame)||(g!=null&&g.rightTrigger.wasPressedThisFrame)))HeldTool.switchedOn=!HeldTool.switchedOn;
        }
        UpdateVisuals();
    }
    void LateUpdate(){AdvancePickup(Time.deltaTime);UpdateVisuals();}
    public void AdvancePickup(float dt)
    {
        if(!IsPickingUp)return;
        if(!CanUseTools){CancelPickup();return;}
        pickupElapsed+=Mathf.Max(0,dt);
        if(pendingPickup)
        {
            PickupWorldPoint=pendingPickup.pickupCollider?pendingPickup.pickupCollider.bounds.center:pendingPickup.transform.position;
            if(Vector3.Distance(interactor.ViewCamera.transform.position,PickupWorldPoint)>interactor.maximumDistance+.25f){CancelPickup();return;}
            if(PickupProgress>=.38f)
            {
                Held=pendingPickup;pendingPickup=null;
                Held.SetState(ToolState.Carried);UpdateVisuals();
            }
        }
        else if(!Held){CancelPickup();return;}
        if(PickupProgress>=1)pickupElapsed=-1;
    }
    void CancelPickup()
    {
        if(pendingPickup&&pendingPickup.body)
        {
            var body=pendingPickup.body;body.isKinematic=pendingKinematic;body.useGravity=pendingGravity;
            if(!body.isKinematic){body.linearVelocity=pendingVelocity;body.angularVelocity=pendingAngularVelocity;}
        }
        pendingPickup=null;pickupElapsed=-1;
    }
    void OnDisable(){CancelPickup();}
    public void UpdateVisuals()
    {
        foreach(var slot in slots)if(slot&&slot.item)slot.item.Follow(slot.transform,true);
        if(!Held||!interactor.ViewCamera)return;
        if(!Equipped)
        {
            var eye=interactor.ViewCamera.transform;
            float distance=carryDistance;
            int count=Physics.SphereCastNonAlloc(eye.position,.15f,eye.forward,carryHits,carryDistance,interactor.queryMask,QueryTriggerInteraction.Ignore);
            for(int i=0;i<count;i++){var hit=carryHits[i];if(hit.collider.transform.IsChildOf(transform)||hit.collider.GetComponentInParent<CarryableItem>()==Held)continue;
                if(interactor.player.shipPlatform&&interactor.player.shipPlatform.physicsHull&&hit.collider.transform.IsChildOf(interactor.player.shipPlatform.physicsHull.transform))continue;
                distance=Mathf.Min(distance,Mathf.Max(.3f,hit.distance-.1f));}
            carryAnchor.SetPositionAndRotation(eye.TransformPoint(new Vector3(carryOffset.x,carryOffset.y,distance)),eye.rotation*(HeldTool?Quaternion.Euler(-90,0,0):Quaternion.identity));
            Held.Follow(carryAnchor);return;
        }
        var first=HeldTool.kind==StarterToolKind.Flashlight?flashlightHand:HeldTool.kind==StarterToolKind.SampleContainer?sampleHand:hammerHand;
        Held.Follow(first,false,HeldTool.kind==StarterToolKind.GeologySet?chiselHand:null);
    }
    void OnGUI()
    {
        if(!interactor||!interactor.player||Cursor.lockState!=CursorLockMode.Locked)return;
        bool pad=interactor.player.Controls&&interactor.player.Controls.UsingGamepad;
        string state=IsPickingUp?"Eşya alınıyor…":Held?Held.interactionLabel+(Equipped?" · KUŞANILDI":" · TAŞINIYOR — nişangâh önünde"):"Eller boş";
        GUI.Box(new Rect(18,Screen.height-112,800,94),state);
        string equip=Held&&!HeldTool?"Bu nesne yalnızca taşınabilir":pad?"Y/△: Kuşan / taşımaya dön":"Q: Kuşan / taşımaya dön";
        GUI.Label(new Rect(28,Screen.height-86,780,22),equip+(pad?" · R3: Bırak · RT: Kuşanılmış fener":" · G: Bırak · F: Kuşanılmış fener"));
        string text="";for(int i=0;i<slots.Length;i++)text+=(i+1)+": "+(slots[i]&&slots[i].item?slots[i].item.interactionLabel:"Boş")+"    ";
        GUI.Label(new Rect(28,Screen.height-64,780,22),text);
        GUI.Label(new Rect(28,Screen.height-42,780,22),interactor.AdjustmentActive?"SONAR AYARI · Yön tuşları kemeri değiştirmez":pad?"Kemer: ↑1 · →2 · ↓3 · ←4":"Kemer: 1–2–3–4 · Aşağı bakıp yuvaya yönel + E: Tak");
    }
}
