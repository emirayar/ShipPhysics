using UnityEngine;
using UnityEngine.InputSystem;
[DefaultExecutionOrder(350)]
public sealed class PlayerInteractor : MonoBehaviour
{
    public ShipWalkthroughController player;
    public float maximumDistance=3.5f;
    public LayerMask queryMask=~0;
    public WorldInteractable Target {get;private set;}
    public WorldInteractable AdjustmentTarget {get;private set;}
    public bool AdjustmentActive => AdjustmentTarget;
    readonly RaycastHit[] hits=new RaycastHit[64];
    PlayerToolBelt belt;
    public Camera ViewCamera => player && player.helm && player.helm.CameraRig ? player.helm.CameraRig.Output : player ? player.playerCamera : null;
    void Awake(){belt=GetComponent<PlayerToolBelt>();}
    void LateUpdate()
    {
        if(!player || !Application.isFocused || Cursor.lockState!=CursorLockMode.Locked)
        {EndAdjustment();SetTarget(null);return;}
        RefreshTarget();
        bool consumed=AdjustmentActive;
        if(AdjustmentTarget && Target!=AdjustmentTarget)EndAdjustment();
        if(player.Controls && player.Controls.Interact.WasPressedThisFrame())
        {
            if(Target)TryInteract();
            else if(player.helm && player.helm.IsHelming)player.helm.Exit();
        }
        consumed|=AdjustmentActive;
        if(AdjustmentTarget && player.Controls)
        {
            float adjustment=player.Controls.ReadInstrumentAdjustment(Time.deltaTime);
            var g=Gamepad.current;
            if(g!=null){if(g.dpad.right.isPressed)adjustment+=6*Time.deltaTime;if(g.dpad.left.isPressed)adjustment-=6*Time.deltaTime;}
            if(Mathf.Abs(adjustment)>.0001f)AdjustmentTarget.Adjust(adjustment);
        }
        if(!belt)belt=GetComponent<PlayerToolBelt>();
        if(belt)belt.HandleInput(consumed);
    }
    public void RefreshTarget()
    {
        if(!player || (player.ladder&&player.ladder.IsClimbing) || !ViewCamera || !ViewCamera.isActiveAndEnabled ||
          (player.helm&&player.helm.CameraRig&&!player.helm.CameraRig.CanInteract)){EndAdjustment();SetTarget(null);return;}
        var ray=new Ray(ViewCamera.transform.position,ViewCamera.transform.forward);
        Physics.SyncTransforms();
        int count=Physics.RaycastNonAlloc(ray,hits,maximumDistance,queryMask,QueryTriggerInteraction.Ignore);
        if(count==hits.Length){SetTarget(null);return;}
        float nearest=float.MaxValue;Collider collider=null;
        for(int i=0;i<count;i++)
        {
            var hit=hits[i];
            // Physical belt slots are deliberate exceptions to ignoring the player's own body.
            if(hit.collider.transform.IsChildOf(player.transform)&&!hit.collider.GetComponent<ToolBeltSlot>())continue;
            if(player.shipPlatform&&player.shipPlatform.physicsHull&&hit.collider.transform.IsChildOf(player.shipPlatform.physicsHull.transform))continue;
            if(hit.distance<nearest){nearest=hit.distance;collider=hit.collider;}
        }
        WorldInteractable target=null;
        if(collider){var surface=collider.GetComponent<InteractionSurface>();target=surface?surface.target:collider.GetComponentInParent<WorldInteractable>();}
        SetTarget(target&&nearest<=target.interactionDistance&&target.CanInteract(this)?target:null);
    }
    public bool TryInteract()
    {
        RefreshTarget();return ActivateTarget(Target);
    }
    public bool ActivateTarget(WorldInteractable target)
    {
        if(!belt)belt=GetComponent<PlayerToolBelt>();
        if((belt&&belt.IsPickingUp)||!target||!target.CanInteract(this))return false;
        if(target.SupportsAdjustment)
        {
            if(AdjustmentTarget==target)EndAdjustment();else AdjustmentTarget=target;
            return true;
        }
        EndAdjustment();target.Interact(this);SetTarget(null);return true;
    }
    public void EndAdjustment(){AdjustmentTarget=null;}
    void SetTarget(WorldInteractable target)
    {
        if(Target==target)return;
        if(Target)Target.SetHighlighted(false);Target=target;if(Target)Target.SetHighlighted(true);
    }
    void OnDisable(){EndAdjustment();SetTarget(null);}
    void OnGUI()
    {
        if(!player||!ViewCamera||!ViewCamera.isActiveAndEnabled||Cursor.lockState!=CursorLockMode.Locked||
          (player.helm&&player.helm.CameraRig&&!player.helm.CameraRig.CanInteract))return;
        GUI.Label(new Rect(Screen.width/2f-4,Screen.height/2f-10,16,20),"+");
        if(Target)
        {
            bool pad=player.Controls&&player.Controls.UsingGamepad;
            string hint="";
            if(Target.SupportsAdjustment)hint=AdjustmentActive?(pad?"\nD-pad ↑/→ + · ↓/← − · X/□: Bitir · Bakışı çevir: Çık":"\nFare tekerleği: Ayarla · E: Bitir · Bakışı çevir: Çık"):"\nAyarı başlat";
            GUI.Box(new Rect(Screen.width/2f-270,Screen.height/2f+30,540,hint.Length>0?56:32),(pad?"X/□ — ":"E — ")+Target.Label+hint);
        }
    }
}
