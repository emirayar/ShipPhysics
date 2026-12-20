using System;
using UnityEngine;

[Serializable]
public sealed class InventorySlotData
{
    public ItemDefinitionSO definition;
    public int quantity;

    public bool IsEmpty => !definition || quantity <= 0;

    public void Clear()
    {
        definition = null;
        quantity = 0;
    }

    public void Set(ItemDefinitionSO def, int qty)
    {
        definition = def;
        quantity = def && qty > 0 ? qty : 0;
        if (quantity <= 0) definition = null;
    }
}

public sealed class PlayerBackpack : MonoBehaviour
{
    [Min(1)] public int slotCount = 16;
    [Min(1f)] public float maxWeightKg = 25f;
    [SerializeField] InventorySlotData[] slots;

    public InventorySlotData[] Slots
    {
        get
        {
            EnsureInitialized();
            return slots;
        }
    }

    public event Action OnChanged;

    public float TotalWeightKg
    {
        get
        {
            EnsureInitialized();
            float total = 0f;
            for (int i = 0; i < slots.Length; i++)
            {
                var s = slots[i];
                if (s != null && !s.IsEmpty)
                    total += s.definition.weightKg * s.quantity;
            }
            return total;
        }
    }

    public int UsedSlotCount
    {
        get
        {
            EnsureInitialized();
            int used = 0;
            for (int i = 0; i < slots.Length; i++)
                if (slots[i] != null && !slots[i].IsEmpty) used++;
            return used;
        }
    }

    void Awake() => EnsureInitialized();

    void EnsureInitialized()
    {
        int targetCount = Mathf.Max(1, slotCount);
        if (slots != null && slots.Length == targetCount)
        {
            for (int i = 0; i < slots.Length; i++)
                if (slots[i] == null) slots[i] = new InventorySlotData();
            return;
        }

        var old = slots;
        slots = new InventorySlotData[targetCount];
        for (int i = 0; i < targetCount; i++)
            slots[i] = old != null && i < old.Length && old[i] != null ? old[i] : new InventorySlotData();
    }

    public bool IsValidIndex(int index)
    {
        EnsureInitialized();
        return index >= 0 && index < slots.Length;
    }

    public bool CanAccept(ItemDefinitionSO def)
    {
        return def && def.category == ItemCategory.WorldObject && def.canStoreInBackpack;
    }

    public int FindFirstEmptySlot()
    {
        EnsureInitialized();
        for (int i = 0; i < slots.Length; i++)
            if (slots[i].IsEmpty) return i;
        return -1;
    }

    public int CountMatchingStacks(ItemDefinitionSO def)
    {
        if (!def) return 0;
        EnsureInitialized();
        int count = 0;
        for (int i = 0; i < slots.Length; i++)
            if (!slots[i].IsEmpty && slots[i].definition == def) count++;
        return count;
    }

    public bool TryAdd(ItemDefinitionSO def, int amount, out int remaining)
    {
        remaining = amount;
        if (!CanAccept(def) || amount <= 0) return false;
        EnsureInitialized();

        int maxStack = Mathf.Max(1, def.maxStackSize);
        bool changed = false;

        // First fill existing partial stacks
        if (maxStack > 1)
        {
            for (int i = 0; i < slots.Length && remaining > 0; i++)
            {
                var s = slots[i];
                if (s.IsEmpty || s.definition != def || s.quantity >= maxStack) continue;
                int add = Mathf.Min(remaining, maxStack - s.quantity);
                s.quantity += add;
                remaining -= add;
                changed = true;
            }
        }

        // Then fill empty slots
        for (int i = 0; i < slots.Length && remaining > 0; i++)
        {
            var s = slots[i];
            if (!s.IsEmpty) continue;
            int add = Mathf.Min(remaining, maxStack);
            s.Set(def, add);
            remaining -= add;
            changed = true;
        }

        if (changed) OnChanged?.Invoke();
        return changed;
    }

    public bool MoveOrMerge(int fromIndex, int toIndex)
    {
        if (!IsValidIndex(fromIndex) || !IsValidIndex(toIndex) || fromIndex == toIndex) return false;
        var from = slots[fromIndex];
        var to = slots[toIndex];
        if (from.IsEmpty) return false;

        if (to.IsEmpty)
        {
            to.Set(from.definition, from.quantity);
            from.Clear();
            OnChanged?.Invoke();
            return true;
        }

        if (to.definition == from.definition && to.definition.maxStackSize > 1 && to.quantity < to.definition.maxStackSize)
        {
            int space = to.definition.maxStackSize - to.quantity;
            int move = Mathf.Min(from.quantity, space);
            to.quantity += move;
            from.quantity -= move;
            if (from.quantity <= 0) from.Clear();
            OnChanged?.Invoke();
            return true;
        }

        // Swap stacks
        var tmpDef = to.definition;
        int tmpQty = to.quantity;
        to.Set(from.definition, from.quantity);
        from.Set(tmpDef, tmpQty);
        OnChanged?.Invoke();
        return true;
    }

    public bool SplitStack(int slotIndex, int splitAmount = -1)
    {
        if (!IsValidIndex(slotIndex)) return false;
        var source = slots[slotIndex];
        if (source.IsEmpty || source.quantity < 2) return false;

        int freeIndex = FindFirstEmptySlot();
        if (freeIndex < 0) return false;

        int move = splitAmount > 0 ? Mathf.Clamp(splitAmount, 1, source.quantity - 1) : source.quantity / 2;
        if (move <= 0 || move >= source.quantity) return false;

        slots[freeIndex].Set(source.definition, move);
        source.quantity -= move;
        OnChanged?.Invoke();
        return true;
    }

    public bool MergeAllOf(int targetSlotIndex)
    {
        if (!IsValidIndex(targetSlotIndex)) return false;
        var target = slots[targetSlotIndex];
        if (target.IsEmpty || target.definition.maxStackSize <= 1) return false;

        int maxStack = target.definition.maxStackSize;
        bool changed = false;

        for (int i = 0; i < slots.Length && target.quantity < maxStack; i++)
        {
            if (i == targetSlotIndex) continue;
            var other = slots[i];
            if (other.IsEmpty || other.definition != target.definition) continue;
            int move = Mathf.Min(other.quantity, maxStack - target.quantity);
            target.quantity += move;
            other.quantity -= move;
            if (other.quantity <= 0) other.Clear();
            changed = true;
        }

        if (changed) OnChanged?.Invoke();
        return changed;
    }

    public bool RemoveFromSlot(int slotIndex, int amount, out ItemDefinitionSO removedDef, out int removedCount)
    {
        removedDef = null;
        removedCount = 0;
        if (!IsValidIndex(slotIndex) || amount <= 0) return false;
        var s = slots[slotIndex];
        if (s.IsEmpty) return false;

        removedDef = s.definition;
        removedCount = Mathf.Min(amount, s.quantity);
        s.quantity -= removedCount;
        if (s.quantity <= 0) s.Clear();
        OnChanged?.Invoke();
        return true;
    }

    public void NotifyChanged() => OnChanged?.Invoke();
}
