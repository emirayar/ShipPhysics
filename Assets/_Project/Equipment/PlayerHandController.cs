using System;
using UnityEngine;
using UnityEngine.InputSystem;

public enum PlayerHandState
{
    Empty,
    ToolOnly,
    ToolTwoHanded,
    CarryOneHandedOnly,
    DualWield,
    CarryTwoHanded
}

[DefaultExecutionOrder(300)]
public sealed class PlayerHandController : MonoBehaviour
{
    [Header("References")]
    public PlayerInteractor interactor;
    public PlayerBackpack backpack;
    public ToolBeltSlot[] slots = new ToolBeltSlot[4];

    [Header("Hand Anchors (under FPS Camera)")]
    public Transform rightHandAnchor;
    public Transform leftHandAnchor;
    public Transform twoHandAnchor;
    public Transform secondaryToolAnchor;

    [Header("Presentation")]
    [Range(0.25f, 1.2f)] public float obstacleClearanceRadius = 0.14f;

    public Tool EquippedTool { get; private set; }
    public CarryableItem CarriedObject { get; private set; }

    public PlayerHandState CurrentState
    {
        get
        {
            if (CarriedObject && CarriedObject.EffectiveHandedness == CarryHandedness.TwoHanded)
                return PlayerHandState.CarryTwoHanded;
            if (EquippedTool && EquippedTool.EffectiveHandedness == CarryHandedness.TwoHanded)
                return PlayerHandState.ToolTwoHanded;
            if (EquippedTool && CarriedObject)
                return PlayerHandState.DualWield;
            if (EquippedTool)
                return PlayerHandState.ToolOnly;
            if (CarriedObject)
                return PlayerHandState.CarryOneHandedOnly;
            return PlayerHandState.Empty;
        }
    }

    public bool CanAct
    {
        get
        {
            if (!interactor || !interactor.player) return false;
            var p = interactor.player;
            if (p.UiOpen) return false;
            if (p.helm && p.helm.IsHelming) return false;
            if (p.ladder && p.ladder.IsClimbing) return false;
            return true;
        }
    }

    public event Action OnStateChanged;
    public event Action<string> OnToastMessage;

    readonly RaycastHit[] castHits = new RaycastHit[24];
    Vector3 rightAnchorBasePos;
    Vector3 leftAnchorBasePos;
    Vector3 twoAnchorBasePos;
    bool anchorsCached;

    void Awake()
    {
        if (!interactor) interactor = GetComponent<PlayerInteractor>();
        if (!backpack) backpack = GetComponent<PlayerBackpack>();
        CacheAnchorBases();
    }

    void CacheAnchorBases()
    {
        if (anchorsCached) return;
        if (rightHandAnchor) rightAnchorBasePos = rightHandAnchor.localPosition;
        if (leftHandAnchor) leftAnchorBasePos = leftHandAnchor.localPosition;
        if (twoHandAnchor) twoAnchorBasePos = twoHandAnchor.localPosition;
        anchorsCached = true;
    }

    public int FindFirstEmptyBeltSlot()
    {
        if (slots == null) return -1;
        for (int i = 0; i < slots.Length; i++)
            if (slots[i] && !slots[i].item) return i;
        return -1;
    }

    public bool PickUpWorldItem(CarryableItem item)
    {
        if (!CanAct || !item || item.state != ToolState.World) return false;

        if (item is Tool newTool)
            return EquipPickedUpTool(newTool);

        return PickUpWorldObject(item);
    }

    bool EquipPickedUpTool(Tool newTool)
    {
        if (CurrentState == PlayerHandState.CarryTwoHanded
            || (newTool.EffectiveHandedness == CarryHandedness.TwoHanded && CarriedObject != null))
            FreeCarrySlotToBackpackOrDrop();

        if (EquippedTool)
        {
            var previous = EquippedTool;
            int free = previous.beltAttachable ? FindFirstEmptyBeltSlot() : -1;
            if (free >= 0)
            {
                slots[free].item = previous;
                EquippedTool = null;
                previous.SetState(ToolState.Belt);
                Toast($"{previous.DisplayName} → Yuva {free + 1}");
            }
            else
            {
                DropItemToWorld(previous);
                EquippedTool = null;
                Toast($"Kemer dolu — {previous.DisplayName} yere bırakıldı");
            }
        }

        EquippedTool = newTool;
        newTool.SetState(ToolState.Equipped);
        UpdateVisuals();
        OnStateChanged?.Invoke();
        return true;
    }

    bool PickUpWorldObject(CarryableItem worldObj)
    {
        // Stack directly into matching carried object first
        if (CarriedObject && CarriedObject.definition && worldObj.definition == CarriedObject.definition
            && CarriedObject.definition.IsStackable)
        {
            int maxStack = CarriedObject.definition.maxStackSize;
            int space = maxStack - CarriedObject.quantity;
            if (space > 0)
            {
                int add = Mathf.Min(worldObj.quantity, space);
                CarriedObject.quantity += add;
                worldObj.quantity -= add;
                if (worldObj.quantity <= 0)
                {
                    Destroy(worldObj.gameObject);
                    Toast($"{CarriedObject.DisplayName} x{CarriedObject.quantity}");
                    OnStateChanged?.Invoke();
                    return true;
                }
            }
            if (backpack && backpack.CanAccept(worldObj.definition))
            {
                backpack.TryAdd(worldObj.definition, worldObj.quantity, out int rem);
                if (rem <= 0)
                {
                    Destroy(worldObj.gameObject);
                    Toast($"Fazlası çantaya eklendi: {worldObj.DisplayName}");
                    OnStateChanged?.Invoke();
                    return true;
                }
                worldObj.quantity = rem;
                worldObj.SetHighlighted(false);
                Toast($"Eller ve çanta dolu ({rem} kaldı)");
                OnStateChanged?.Invoke();
                return true;
            }
        }

        if (CarriedObject)
            FreeCarrySlotToBackpackOrDrop();

        if ((worldObj.EffectiveHandedness == CarryHandedness.TwoHanded
            || (EquippedTool && EquippedTool.EffectiveHandedness == CarryHandedness.TwoHanded))
            && EquippedTool)
        {
            var prevTool = EquippedTool;
            int free = prevTool.beltAttachable ? FindFirstEmptyBeltSlot() : -1;
            if (free >= 0)
            {
                slots[free].item = prevTool;
                EquippedTool = null;
                prevTool.SetState(ToolState.Belt);
                Toast($"Eller dolu — {prevTool.DisplayName} → Yuva {free + 1}");
            }
            else
            {
                DropItemToWorld(prevTool);
                EquippedTool = null;
                Toast($"Kemer dolu — {prevTool.DisplayName} yere bırakıldı");
            }
        }

        CarriedObject = worldObj;
        worldObj.SetState(ToolState.Carried);
        UpdateVisuals();
        OnStateChanged?.Invoke();
        return true;
    }

    public bool InteractBeltSlot(int index)
    {
        if (!CanAct || (interactor && interactor.AdjustmentActive)) return false;
        if (slots == null || index < 0 || index >= slots.Length || !slots[index]) return false;

        var slot = slots[index];
        var slotTool = slot.item;
        var handTool = EquippedTool;

        if (!slotTool && !handTool) return false;

        // Drawing a tool while carrying a 2-handed object, or drawing a 2H tool while carrying anything, frees carry first
        if (slotTool && (CurrentState == PlayerHandState.CarryTwoHanded
            || (slotTool.EffectiveHandedness == CarryHandedness.TwoHanded && CarriedObject != null)))
            FreeCarrySlotToBackpackOrDrop();

        // Case 1: Empty slot + EquippedTool -> Holster
        if (!slotTool && handTool)
        {
            if (!handTool.beltAttachable)
            {
                Toast($"{handTool.DisplayName} kemere takılamaz");
                return false;
            }
            slot.item = handTool;
            EquippedTool = null;
            handTool.SetState(ToolState.Belt);
            UpdateVisuals();
            OnStateChanged?.Invoke();
            return true;
        }

        // Case 2: Occupied slot + Empty right hand -> Draw directly to Equipped
        if (slotTool && !handTool)
        {
            EquippedTool = slotTool;
            slot.item = null;
            slotTool.SetState(ToolState.Equipped);
            UpdateVisuals();
            OnStateChanged?.Invoke();
            return true;
        }

        // Case 3: Both occupied -> Swap
        if (!handTool.beltAttachable)
        {
            Toast($"{handTool.DisplayName} kemere takılamaz");
            return false;
        }
        slot.item = handTool;
        EquippedTool = slotTool;
        handTool.SetState(ToolState.Belt);
        slotTool.SetState(ToolState.Equipped);
        Toast($"Yuva {index + 1} değiştirildi: {slotTool.DisplayName}");
        UpdateVisuals();
        OnStateChanged?.Invoke();
        return true;
    }

    public bool TryStowCarriedToBackpack()
    {
        if (!CarriedObject) return false;
        if (!backpack)
        {
            Toast("Çanta bulunamadı");
            return false;
        }
        if (!CarriedObject.CanStoreInBackpack || !CarriedObject.definition)
        {
            Toast($"{CarriedObject.DisplayName} çantaya konulamaz");
            return false;
        }

        string name = CarriedObject.DisplayName;
        int startQty = CarriedObject.quantity;
        backpack.TryAdd(CarriedObject.definition, startQty, out int remaining);
        if (remaining == startQty)
        {
            Toast("Çanta dolu!");
            return false;
        }

        if (remaining <= 0)
        {
            Destroy(CarriedObject.gameObject);
            CarriedObject = null;
            Toast($"{name} {(startQty > 1 ? $"x{startQty} " : "")}çantaya koyuldu");
        }
        else
        {
            CarriedObject.quantity = remaining;
            Toast($"Çanta doldu — {remaining} adet elde kaldı");
        }

        OnStateChanged?.Invoke();
        return true;
    }

    void FreeCarrySlotToBackpackOrDrop()
    {
        if (!CarriedObject) return;
        if (backpack && CarriedObject.CanStoreInBackpack && CarriedObject.definition)
        {
            int startQty = CarriedObject.quantity;
            backpack.TryAdd(CarriedObject.definition, startQty, out int remaining);
            if (remaining <= 0)
            {
                string name = CarriedObject.DisplayName;
                Destroy(CarriedObject.gameObject);
                CarriedObject = null;
                Toast($"{name} çantaya kaldırıldı");
                return;
            }
            CarriedObject.quantity = remaining;
        }
        var toDrop = CarriedObject;
        CarriedObject = null;
        DropItemToWorld(toDrop);
        Toast($"{toDrop.DisplayName} yere bırakıldı");
    }

    public bool DropActive()
    {
        if (!CanAct) return false;
        if (CarriedObject)
        {
            var obj = CarriedObject;
            CarriedObject = null;
            DropItemToWorld(obj);
            OnStateChanged?.Invoke();
            return true;
        }
        if (EquippedTool)
        {
            var tool = EquippedTool;
            EquippedTool = null;
            DropItemToWorld(tool);
            OnStateChanged?.Invoke();
            return true;
        }
        return false;
    }

    public bool TakeFromBackpack(int slotIndex, int amount = -1)
    {
        if (!backpack || !backpack.IsValidIndex(slotIndex)) return false;
        var slot = backpack.Slots[slotIndex];
        if (slot.IsEmpty) return false;

        var def = slot.definition;
        if (!def.worldPrefab)
        {
            Toast($"{def.displayName} prefab'ı atanmamış");
            return false;
        }

        int maxTake = def.handedness == CarryHandedness.TwoHanded || !def.IsStackable ? 1 : slot.quantity;
        int takeCount = amount > 0 ? Mathf.Clamp(amount, 1, maxTake) : maxTake;

        // Remove from backpack FIRST so the emptied slot is available if current carried item auto-stows
        backpack.RemoveFromSlot(slotIndex, takeCount, out var removedDef, out int removedCount);

        if (CarriedObject)
            FreeCarrySlotToBackpackOrDrop();

        if ((removedDef.handedness == CarryHandedness.TwoHanded
            || (EquippedTool && EquippedTool.EffectiveHandedness == CarryHandedness.TwoHanded))
            && EquippedTool)
        {
            var prevTool = EquippedTool;
            int free = prevTool.beltAttachable ? FindFirstEmptyBeltSlot() : -1;
            if (free >= 0)
            {
                slots[free].item = prevTool;
                EquippedTool = null;
                prevTool.SetState(ToolState.Belt);
            }
            else
            {
                DropItemToWorld(prevTool);
                EquippedTool = null;
            }
        }

        var go = Instantiate(removedDef.worldPrefab);
        var item = go.GetComponent<CarryableItem>();
        if (!item)
        {
            Destroy(go);
            backpack.TryAdd(removedDef, removedCount, out _);
            return false;
        }
        item.definition = removedDef;
        item.quantity = removedCount;
        item.state = ToolState.World;

        CarriedObject = item;
        item.SetState(ToolState.Carried);
        UpdateVisuals();
        OnStateChanged?.Invoke();
        return true;
    }

    public bool DropFromBackpack(int slotIndex, int amount = -1)
    {
        if (!backpack || !backpack.IsValidIndex(slotIndex)) return false;
        var slot = backpack.Slots[slotIndex];
        if (slot.IsEmpty) return false;

        var def = slot.definition;
        if (!def.worldPrefab)
        {
            Toast($"{def.displayName} prefab'ı atanmamış");
            return false;
        }

        int dropCount = amount > 0 ? Mathf.Clamp(amount, 1, slot.quantity) : slot.quantity;
        backpack.RemoveFromSlot(slotIndex, dropCount, out var removedDef, out int removedCount);

        var go = Instantiate(removedDef.worldPrefab);
        var item = go.GetComponent<CarryableItem>();
        if (!item)
        {
            Destroy(go);
            backpack.TryAdd(removedDef, removedCount, out _);
            return false;
        }
        item.definition = removedDef;
        item.quantity = removedCount;
        item.worldScale = go.transform.lossyScale;
        DropItemToWorld(item);
        OnStateChanged?.Invoke();
        return true;
    }

    public void PrepareForHelm()
    {
        if (EquippedTool)
        {
            var t = EquippedTool;
            int free = t.beltAttachable ? FindFirstEmptyBeltSlot() : -1;
            EquippedTool = null;
            if (free >= 0)
            {
                slots[free].item = t;
                t.SetState(ToolState.Belt);
            }
            else
            {
                DropItemToWorld(t);
            }
        }
        if (CarriedObject)
            FreeCarrySlotToBackpackOrDrop();

        OnStateChanged?.Invoke();
    }

    void DropItemToWorld(CarryableItem item)
    {
        if (!item) return;
        var cam = interactor && interactor.ViewCamera ? interactor.ViewCamera.transform : transform;
        Vector3 forward = Vector3.ProjectOnPlane(cam.forward, Vector3.up).normalized;
        if (forward.sqrMagnitude < 0.05f) forward = transform.forward;

        Vector3 targetPos = cam.position + forward * 0.72f - Vector3.up * 0.35f;
        Vector3 velocity = Vector3.zero;
        var p = interactor ? interactor.player : null;
        if (p && p.IsOnShip && p.shipPlatform && p.shipPlatform.physicsHull && p.shipPlatform.physicsHull.Body)
            velocity = p.shipPlatform.physicsHull.Body.GetPointVelocity(cam.position);

        int mask = interactor ? (int)interactor.queryMask : ~0;
        if (Physics.Linecast(cam.position, targetPos, out var hit, mask, QueryTriggerInteraction.Ignore)
            && !hit.collider.transform.IsChildOf(transform))
        {
            targetPos = hit.point + hit.normal * 0.16f;
        }

        item.Drop(targetPos, Quaternion.LookRotation(forward), velocity);
        if (item.pickupCollider)
        {
            var playerCols = GetComponentsInChildren<Collider>();
            for (int i = 0; i < playerCols.Length; i++)
                if (playerCols[i] != item.pickupCollider)
                    Physics.IgnoreCollision(item.pickupCollider, playerCols[i], true);
        }
    }

    public void HandleInput(bool gamepadConsumed)
    {
        if (!CanAct) return;
        var k = Keyboard.current;
        var g = Gamepad.current;
        var m = Mouse.current;

        if (!interactor.AdjustmentActive)
        {
            int index = -1;
            if (k != null)
            {
                if (k.digit1Key.wasPressedThisFrame) index = 0;
                else if (k.digit2Key.wasPressedThisFrame) index = 1;
                else if (k.digit3Key.wasPressedThisFrame) index = 2;
                else if (k.digit4Key.wasPressedThisFrame) index = 3;
            }
            if (g != null && !gamepadConsumed)
            {
                if (g.dpad.up.wasPressedThisFrame) index = 0;
                else if (g.dpad.right.wasPressedThisFrame) index = 1;
                else if (g.dpad.down.wasPressedThisFrame) index = 2;
                else if (g.dpad.left.wasPressedThisFrame) index = 3;
            }
            if (index >= 0) InteractBeltSlot(index);

            if ((k != null && k.qKey.wasPressedThisFrame) || (g != null && g.buttonNorth.wasPressedThisFrame))
                TryStowCarriedToBackpack();

            if ((k != null && k.gKey.wasPressedThisFrame) || (g != null && g.rightStickButton.wasPressedThisFrame))
                DropActive();

            bool primaryClick = (m != null && m.leftButton.wasPressedThisFrame) || (g != null && g.rightTrigger.wasPressedThisFrame);
            if (primaryClick)
            {
                if (interactor.Target is ToolBeltSlot aimedSlot)
                    interactor.ActivateTarget(aimedSlot);
                else if (EquippedTool)
                {
                    EquippedTool.UsePrimary();
                    OnStateChanged?.Invoke();
                }
            }
        }

        UpdateVisuals();
    }

    void LateUpdate() => UpdateVisuals();

    public void UpdateVisuals()
    {
        CacheAnchorBases();

        if (slots != null)
        {
            for (int i = 0; i < slots.Length; i++)
            {
                var s = slots[i];
                if (s && s.item)
                    s.item.Follow(s.dockAnchor ? s.dockAnchor : s.transform, true);
            }
        }

        if (EquippedTool && rightHandAnchor)
        {
            ApplySafeAnchorPullback(rightHandAnchor, rightAnchorBasePos, EquippedTool);
            EquippedTool.Follow(rightHandAnchor, false, EquippedTool.secondary ? secondaryToolAnchor : null);
        }

        if (CarriedObject)
        {
            bool twoH = CarriedObject.EffectiveHandedness == CarryHandedness.TwoHanded;
            var anchor = twoH ? twoHandAnchor : leftHandAnchor;
            var basePos = twoH ? twoAnchorBasePos : leftAnchorBasePos;
            if (anchor)
            {
                ApplySafeAnchorPullback(anchor, basePos, CarriedObject);
                CarriedObject.Follow(anchor, false, null);
            }
        }
    }

    void ApplySafeAnchorPullback(Transform anchor, Vector3 baseLocalPos, CarryableItem ignoreItem)
    {
        if (!interactor || !interactor.ViewCamera) return;
        var eye = interactor.ViewCamera.transform;
        Vector3 desiredWorld = eye.TransformPoint(baseLocalPos);
        Vector3 dir = desiredWorld - eye.position;
        float dist = dir.magnitude;
        if (dist < 0.05f) { anchor.localPosition = baseLocalPos; return; }

        int mask = (int)interactor.queryMask;
        int count = Physics.SphereCastNonAlloc(eye.position, obstacleClearanceRadius, dir / dist, castHits, dist, mask, QueryTriggerInteraction.Ignore);
        float safeDist = dist;
        for (int i = 0; i < count; i++)
        {
            var hit = castHits[i];
            if (hit.collider.transform.IsChildOf(transform)) continue;
            if (ignoreItem && hit.collider.transform.IsChildOf(ignoreItem.transform)) continue;
            if (interactor.player && interactor.player.shipPlatform && interactor.player.shipPlatform.physicsHull
                && hit.collider.transform.IsChildOf(interactor.player.shipPlatform.physicsHull.transform)) continue;
            safeDist = Mathf.Min(safeDist, Mathf.Max(0.24f, hit.distance - 0.04f));
        }

        if (safeDist < dist - 0.001f)
            anchor.localPosition = eye.InverseTransformPoint(eye.position + (dir / dist) * safeDist);
        else
            anchor.localPosition = baseLocalPos;
    }

    public void Toast(string message)
    {
        if (!string.IsNullOrEmpty(message))
            OnToastMessage?.Invoke(message);
    }

    public void ForceNotifyState() => OnStateChanged?.Invoke();
}
