using UnityEngine;

public enum ItemCategory
{
    Tool,
    WorldObject
}

public enum CarryHandedness
{
    OneHanded,
    TwoHanded
}

[CreateAssetMenu(menuName = "NERALIT/Item Definition", fileName = "Item_New")]
public sealed class ItemDefinitionSO : ScriptableObject
{
    [Header("Identity")]
    public string itemId = "item_id";
    public string displayName = "Yeni Eşya";
    [TextArea(2, 4)] public string description;
    public string iconCode = "IT";
    public Color badgeColor = new Color(0.94f, 0.66f, 0.29f, 1f);

    [Header("Classification & Handling")]
    public ItemCategory category = ItemCategory.WorldObject;
    public CarryHandedness handedness = CarryHandedness.OneHanded;
    [Min(0.01f)] public float weightKg = 0.5f;
    public bool canStoreInBackpack = true;
    [Min(1)] public int maxStackSize = 1;

    [Header("Paired / Two-Handed Tool")]
    public bool isPairedTool;
    public string secondaryHandLabel;

    [Header("World Representation")]
    public GameObject worldPrefab;

    public bool IsStackable => maxStackSize > 1;
}
