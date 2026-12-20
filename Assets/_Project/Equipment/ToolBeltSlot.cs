using UnityEngine;

public sealed class ToolBeltSlot : WorldInteractable
{
    [Range(0, 3)] public int index;
    public PlayerHandController owner;
    public Transform dockAnchor;
    public Tool item;

    public override string Label
    {
        get
        {
            if (!owner) return $"Yuva {index + 1}";
            var hand = owner.EquippedTool;
            if (!item && hand) return $"Yuva {index + 1} — {hand.DisplayName} tak";
            if (item && !hand) return $"Yuva {index + 1} — {item.DisplayName} kuşan";
            if (item && hand) return $"Yuva {index + 1} — {item.DisplayName} ↔ {hand.DisplayName} değiştir";
            return $"Yuva {index + 1} (Boş)";
        }
    }

    public override bool CanInteract(PlayerInteractor actor)
    {
        if (!owner || !actor || actor.GetComponent<PlayerHandController>() != owner) return false;
        if (item != null) return true;
        return owner.EquippedTool != null && owner.EquippedTool.beltAttachable;
    }

    public override void Interact(PlayerInteractor actor)
    {
        if (CanInteract(actor)) owner.InteractBeltSlot(index);
    }
}
