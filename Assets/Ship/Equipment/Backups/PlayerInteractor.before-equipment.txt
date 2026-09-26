using UnityEngine;

[DefaultExecutionOrder(350)]
public sealed class PlayerInteractor : MonoBehaviour
{
    public ShipWalkthroughController player;
    public float maximumDistance=3.5f;
    public LayerMask queryMask=~0;
    public WorldInteractable Target { get; private set; }
    readonly RaycastHit[] hits=new RaycastHit[64];
    public Camera ViewCamera => player && player.helm && player.helm.CameraRig ? player.helm.CameraRig.Output : player.playerCamera;

    void LateUpdate()
    {
        if(!player || !Application.isFocused || Cursor.lockState!=CursorLockMode.Locked)
        { SetTarget(null); return; }
        RefreshTarget();
        if(Target && Target.SupportsAdjustment && player.Controls)
        {
            float adjustment=player.Controls.ReadInstrumentAdjustment(Time.deltaTime);
            if(Mathf.Abs(adjustment)>.0001f)Target.Adjust(adjustment);
        }
        if(player.Controls && player.Controls.Interact.WasPressedThisFrame())
        {
            if(Target) TryInteract();
            // Leaving an already occupied control is a cancellation, not a new interaction.
            else if(player.helm && player.helm.IsHelming) player.helm.Exit();
        }
    }
    public void RefreshTarget()
    {
        if(!player || (player.ladder && player.ladder.IsClimbing) || !ViewCamera || !ViewCamera.isActiveAndEnabled ||
            (player.helm && player.helm.CameraRig && !player.helm.CameraRig.CanInteract)) { SetTarget(null); return; }
        var ray=ViewCamera.ViewportPointToRay(new Vector3(.5f,.5f));
        // Origin at the eye prevents reaching through a wall inside the near clip plane.
        ray.origin=ViewCamera.transform.position;
        Physics.SyncTransforms();
        int count=Physics.RaycastNonAlloc(ray,hits,maximumDistance,queryMask,QueryTriggerInteraction.Ignore);
        if(count==hits.Length) {SetTarget(null);return;}
        float nearest=float.MaxValue;Collider collider=null;
        for(int i=0;i<count;i++)
        {
            var hit=hits[i];
            if(hit.collider.transform.IsChildOf(player.transform)) continue;
            if(player.shipPlatform && player.shipPlatform.physicsHull &&
                hit.collider.transform.IsChildOf(player.shipPlatform.physicsHull.transform)) continue;
            if(hit.distance<nearest) { nearest=hit.distance;collider=hit.collider; }
        }
        WorldInteractable target=null;
        if(collider)
        {
            var surface=collider.GetComponent<InteractionSurface>();
            target=surface ? surface.target : collider.GetComponentInParent<WorldInteractable>();
        }
        SetTarget(target && nearest<=target.interactionDistance && target.CanInteract(this) ? target : null);
    }
    public bool TryInteract()
    {
        RefreshTarget();
        if(!Target) return false;
        Target.Interact(this);
        SetTarget(null);
        return true;
    }
    void SetTarget(WorldInteractable target)
    {
        if(Target==target) return;
        if(Target) Target.SetHighlighted(false);
        Target=target;
        if(Target) Target.SetHighlighted(true);
    }
    void OnDisable() => SetTarget(null);
    void OnGUI()
    {
        if(!player || !ViewCamera || !ViewCamera.isActiveAndEnabled || Cursor.lockState!=CursorLockMode.Locked ||
            (player.helm && player.helm.CameraRig && !player.helm.CameraRig.CanInteract)) return;
        GUI.Label(new Rect(Screen.width/2f-4,Screen.height/2f-10,16,20),"+");
        if(Target)
        {
            float width=Target.SupportsAdjustment?440:310;
            string hint=Target.SupportsAdjustment?(player.Controls && player.Controls.UsingGamepad?"\nD-pad ↑/↓: çevir":"\nFare tekerleği: iki yöne çevir"):"";
            GUI.Box(new Rect(Screen.width/2f-width/2,Screen.height/2f+30,width,hint.Length>0?52:32),(player.Controls && player.Controls.UsingGamepad?"X/□ — ":"E — ")+Target.Label+hint);
        }
    }
}
