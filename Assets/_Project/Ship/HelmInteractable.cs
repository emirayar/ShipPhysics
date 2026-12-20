using UnityEngine;

public sealed class HelmInteractable : WorldInteractable
{
    public ShipHelm helm;
    public override string Label => helm && helm.IsHelming ? "Dümeni bırak" : "Dümeni kullan";
    public override bool CanInteract(PlayerInteractor actor) => base.CanInteract(actor) && helm &&
        (helm.IsHelming || helm.CanEnter);
    public override void Interact(PlayerInteractor actor)
    {
        if(helm.IsHelming) helm.Exit(); else helm.Enter();
    }
}
