using System;
using UnityEngine;
using UnityEngine.UIElements;

public sealed class BackpackSlotDragManipulator : PointerManipulator
{
    readonly int slotIndex;
    readonly VisualElement[] allSlots;
    readonly VisualElement dragLayer;
    readonly Func<int, bool> canDrag;
    readonly Func<int, int, bool> canMerge;
    readonly Func<int, string> getGhostTitle;
    readonly Func<int, string> getGhostQty;
    readonly Action<int> onSelect;
    readonly Action<int, int> onDrop;

    bool pointerDown;
    bool dragging;
    int activePointerId = -1;
    Vector2 startPointerPos;
    Vector2 ghostStartLocal;
    VisualElement ghostElement;
    int currentHoverIndex = -1;

    const float DragThreshold = 6f;

    public BackpackSlotDragManipulator(
        int slotIndex,
        VisualElement[] allSlots,
        VisualElement dragLayer,
        Func<int, bool> canDrag,
        Func<int, int, bool> canMerge,
        Func<int, string> getGhostTitle,
        Func<int, string> getGhostQty,
        Action<int> onSelect,
        Action<int, int> onDrop)
    {
        this.slotIndex = slotIndex;
        this.allSlots = allSlots;
        this.dragLayer = dragLayer;
        this.canDrag = canDrag;
        this.canMerge = canMerge;
        this.getGhostTitle = getGhostTitle;
        this.getGhostQty = getGhostQty;
        this.onSelect = onSelect;
        this.onDrop = onDrop;
        activators.Add(new ManipulatorActivationFilter { button = MouseButton.LeftMouse });
    }

    protected override void RegisterCallbacksOnTarget()
    {
        target.RegisterCallback<PointerDownEvent>(OnPointerDown);
        target.RegisterCallback<PointerMoveEvent>(OnPointerMove);
        target.RegisterCallback<PointerUpEvent>(OnPointerUp);
        target.RegisterCallback<PointerCaptureOutEvent>(OnPointerCaptureOut);
    }

    protected override void UnregisterCallbacksFromTarget()
    {
        target.UnregisterCallback<PointerDownEvent>(OnPointerDown);
        target.UnregisterCallback<PointerMoveEvent>(OnPointerMove);
        target.UnregisterCallback<PointerUpEvent>(OnPointerUp);
        target.UnregisterCallback<PointerCaptureOutEvent>(OnPointerCaptureOut);
        CleanupDrag();
    }

    void OnPointerDown(PointerDownEvent evt)
    {
        if (!CanStartManipulation(evt)) return;
        pointerDown = true;
        dragging = false;
        activePointerId = evt.pointerId;
        startPointerPos = evt.position;
        target.CapturePointer(activePointerId);
        onSelect?.Invoke(slotIndex);
        evt.StopPropagation();
    }

    void OnPointerMove(PointerMoveEvent evt)
    {
        if (!pointerDown || evt.pointerId != activePointerId) return;
        if (!dragging)
        {
            if (canDrag == null || !canDrag(slotIndex)) return;
            if (((Vector2)evt.position - startPointerPos).sqrMagnitude < DragThreshold * DragThreshold) return;

            dragging = true;
            target.AddToClassList("inv-slot-dragging");
            CreateGhost();
        }

        if (ghostElement != null)
        {
            Vector2 delta = (Vector2)evt.position - startPointerPos;
            ghostElement.style.translate = new Translate(delta.x, delta.y, 0f);
        }

        UpdateHoverTarget(evt.position);
        evt.StopPropagation();
    }

    void OnPointerUp(PointerUpEvent evt)
    {
        if (!pointerDown || evt.pointerId != activePointerId) return;
        int dropIndex = dragging ? FindSlotAt(evt.position) : -1;
        pointerDown = false;
        if (target.HasPointerCapture(activePointerId))
            target.ReleasePointer(activePointerId);
        activePointerId = -1;

        CleanupDrag();
        if (dropIndex >= 0 && dropIndex != slotIndex)
            onDrop?.Invoke(slotIndex, dropIndex);

        evt.StopPropagation();
    }

    void OnPointerCaptureOut(PointerCaptureOutEvent evt)
    {
        if (!pointerDown && !dragging) return;
        pointerDown = false;
        activePointerId = -1;
        CleanupDrag();
    }

    void CreateGhost()
    {
        if (dragLayer == null) return;
        ghostElement = new VisualElement();
        ghostElement.AddToClassList("drag-ghost");
        ghostElement.pickingMode = PickingMode.Ignore;
        ghostElement.usageHints = UsageHints.DynamicTransform;

        var title = new Label(getGhostTitle != null ? getGhostTitle(slotIndex) : "");
        title.AddToClassList("drag-ghost-title");
        title.pickingMode = PickingMode.Ignore;
        ghostElement.Add(title);

        var qty = new Label(getGhostQty != null ? getGhostQty(slotIndex) : "");
        qty.AddToClassList("drag-ghost-qty");
        qty.pickingMode = PickingMode.Ignore;
        ghostElement.Add(qty);

        ghostStartLocal = dragLayer.WorldToLocal(target.worldBound.position);
        ghostElement.style.left = ghostStartLocal.x;
        ghostElement.style.top = ghostStartLocal.y;
        dragLayer.Add(ghostElement);
        ghostElement.BringToFront();
    }

    int FindSlotAt(Vector2 panelPos)
    {
        if (allSlots == null) return -1;
        for (int i = 0; i < allSlots.Length; i++)
        {
            var s = allSlots[i];
            if (s != null && s.worldBound.Contains(panelPos))
                return i;
        }
        return -1;
    }

    void UpdateHoverTarget(Vector2 panelPos)
    {
        int found = FindSlotAt(panelPos);
        if (found == currentHoverIndex) return;
        ClearHoverHighlights();
        currentHoverIndex = found;
        if (found >= 0 && found != slotIndex && allSlots[found] != null)
        {
            bool merge = canMerge != null && canMerge(slotIndex, found);
            allSlots[found].AddToClassList(merge ? "drop-target-merge" : "drop-target-valid");
        }
    }

    void ClearHoverHighlights()
    {
        if (allSlots == null) return;
        for (int i = 0; i < allSlots.Length; i++)
        {
            if (allSlots[i] == null) continue;
            allSlots[i].RemoveFromClassList("drop-target-valid");
            allSlots[i].RemoveFromClassList("drop-target-merge");
        }
        currentHoverIndex = -1;
    }

    void CleanupDrag()
    {
        dragging = false;
        target.RemoveFromClassList("inv-slot-dragging");
        ClearHoverHighlights();
        if (ghostElement != null)
        {
            ghostElement.RemoveFromHierarchy();
            ghostElement = null;
        }
    }
}
