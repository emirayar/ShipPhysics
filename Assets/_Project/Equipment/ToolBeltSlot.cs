using UnityEngine;
public sealed class ToolBeltSlot : WorldInteractable
{
    [Range(0,3)] public int index;
    public PlayerToolBelt owner;
    public Tool item;
    public override string Label => item ? "Yuva "+(index+1)+" dolu — "+item.interactionLabel : "Yuva "+(index+1)+" — taşınan aleti tak";
    public override bool CanInteract(PlayerInteractor actor) => owner && actor.GetComponent<PlayerToolBelt>()==owner && !item && owner.HeldTool && owner.HeldTool.beltAttachable;
    public override void Interact(PlayerInteractor actor) { if(CanInteract(actor))owner.Store(index); }
}
