using System.Text;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

public sealed class BackpackUIController : MonoBehaviour
{
    public PanelRenderer panelRenderer;
    public PlayerBackpack backpack;
    public PlayerHandController handController;
    public ShipWalkthroughController player;

    public VisualElement Root { get; private set; }
    public bool IsOpen { get; private set; }
    public int SelectedSlotIndex { get; private set; } = -1;

    int lastVersion = -1;
    int splitAmount = 1;

    VisualElement backdrop;
    VisualElement slotGrid;
    VisualElement dragLayer;
    Label statWeight;
    Label statSlots;
    Button btnClose;

    VisualElement inspectorEmpty;
    VisualElement inspectorContent;
    VisualElement inspBadge;
    Label inspBadgeText;
    Label inspName;
    Label inspTag;
    Label inspDesc;
    Label inspQty;
    Label inspUnitWt;
    Label inspTotalWt;

    Button btnTake;
    Button btnDropOne;
    Button btnDropAll;
    VisualElement splitPanel;
    Button btnSplitDec;
    Button btnSplitInc;
    Label splitAmountLabel;
    Button btnSplit;
    Button btnSplitHalf;
    Button btnMerge;
    Label summaryBeltText;

    VisualElement[] slotElements;
    readonly StringBuilder summarySb = new StringBuilder(128);

    void OnEnable()
    {
        if (!panelRenderer) panelRenderer = GetComponent<PanelRenderer>();
        if (panelRenderer) panelRenderer.RegisterUIReloadCallback(OnUIReload);
        if (backpack) backpack.OnChanged += Refresh;
        if (handController) handController.OnStateChanged += Refresh;
    }

    void OnDisable()
    {
        if (panelRenderer) panelRenderer.UnregisterUIReloadCallback(OnUIReload);
        if (backpack) backpack.OnChanged -= Refresh;
        if (handController) handController.OnStateChanged -= Refresh;
        if (IsOpen) Close();
    }

    void OnUIReload(PanelRenderer renderer, VisualElement root, int version)
    {
        if (version == lastVersion && Root == root) return;
        lastVersion = version;
        Root = root;

        backdrop = root.Q("backpack-backdrop");
        slotGrid = root.Q("slot-grid");
        dragLayer = root.Q("drag-layer");
        statWeight = root.Q<Label>("stat-weight");
        statSlots = root.Q<Label>("stat-slots");
        btnClose = root.Q<Button>("btn-close");

        inspectorEmpty = root.Q("inspector-empty");
        inspectorContent = root.Q("inspector-content");
        inspBadge = root.Q("insp-badge");
        inspBadgeText = root.Q<Label>("insp-badge-text");
        inspName = root.Q<Label>("insp-name");
        inspTag = root.Q<Label>("insp-tag");
        inspDesc = root.Q<Label>("insp-desc");
        inspQty = root.Q<Label>("insp-qty");
        inspUnitWt = root.Q<Label>("insp-unit-wt");
        inspTotalWt = root.Q<Label>("insp-total-wt");

        btnTake = root.Q<Button>("btn-take");
        btnDropOne = root.Q<Button>("btn-drop-one");
        btnDropAll = root.Q<Button>("btn-drop-all");
        splitPanel = root.Q("split-panel");
        btnSplitDec = root.Q<Button>("btn-split-dec");
        btnSplitInc = root.Q<Button>("btn-split-inc");
        splitAmountLabel = root.Q<Label>("split-amount-label");
        btnSplit = root.Q<Button>("btn-split");
        btnSplitHalf = root.Q<Button>("btn-split-half");
        btnMerge = root.Q<Button>("btn-merge");
        summaryBeltText = root.Q<Label>("summary-belt-text");

        if (btnClose != null) btnClose.clicked += Close;
        if (btnTake != null) btnTake.clicked += OnTakeClicked;
        if (btnDropOne != null) btnDropOne.clicked += OnDropOneClicked;
        if (btnDropAll != null) btnDropAll.clicked += OnDropAllClicked;
        if (btnSplitDec != null) btnSplitDec.clicked += () => AdjustSplit(-1);
        if (btnSplitInc != null) btnSplitInc.clicked += () => AdjustSplit(1);
        if (btnSplit != null) btnSplit.clicked += OnSplitClicked;
        if (btnSplitHalf != null) btnSplitHalf.clicked += OnSplitHalfClicked;
        if (btnMerge != null) btnMerge.clicked += OnMergeClicked;

        BuildSlotGrid();
        SetBackdropVisible(IsOpen);
        Refresh();
    }

    void BuildSlotGrid()
    {
        if (slotGrid == null || !backpack) return;
        slotGrid.Clear();
        int count = Mathf.Max(1, backpack.slotCount);
        slotElements = new VisualElement[count];

        for (int i = 0; i < count; i++)
        {
            var card = new VisualElement();
            card.name = $"inv-slot-{i}";
            card.AddToClassList("inv-slot");

            var stripe = new VisualElement();
            stripe.AddToClassList("slot-stripe");
            stripe.pickingMode = PickingMode.Ignore;
            card.Add(stripe);

            var topRow = new VisualElement();
            topRow.AddToClassList("slot-top-row");
            topRow.pickingMode = PickingMode.Ignore;

            var idxLbl = new Label((i + 1).ToString("00"));
            idxLbl.AddToClassList("slot-index");
            idxLbl.pickingMode = PickingMode.Ignore;
            topRow.Add(idxLbl);

            var qtyLbl = new Label();
            qtyLbl.name = "qty";
            qtyLbl.AddToClassList("slot-qty-pill");
            qtyLbl.pickingMode = PickingMode.Ignore;
            topRow.Add(qtyLbl);
            card.Add(topRow);

            var center = new VisualElement();
            center.AddToClassList("slot-center");
            center.pickingMode = PickingMode.Ignore;

            var badge = new VisualElement();
            badge.name = "badge";
            badge.AddToClassList("slot-badge");
            badge.pickingMode = PickingMode.Ignore;
            var badgeText = new Label();
            badgeText.name = "badge-text";
            badgeText.AddToClassList("slot-badge-text");
            badgeText.pickingMode = PickingMode.Ignore;
            badge.Add(badgeText);
            center.Add(badge);

            var nameLbl = new Label();
            nameLbl.name = "name";
            nameLbl.AddToClassList("slot-name");
            nameLbl.pickingMode = PickingMode.Ignore;
            center.Add(nameLbl);
            card.Add(center);

            var bottom = new VisualElement();
            bottom.AddToClassList("slot-bottom-row");
            bottom.pickingMode = PickingMode.Ignore;

            var handLbl = new Label();
            handLbl.name = "hand";
            handLbl.AddToClassList("slot-hand-tag");
            handLbl.pickingMode = PickingMode.Ignore;
            bottom.Add(handLbl);

            var wtLbl = new Label();
            wtLbl.name = "wt";
            wtLbl.AddToClassList("slot-weight");
            wtLbl.pickingMode = PickingMode.Ignore;
            bottom.Add(wtLbl);
            card.Add(bottom);

            var manip = new BackpackSlotDragManipulator(
                i,
                slotElements,
                dragLayer,
                CanDragSlot,
                CanMergeSlots,
                GetSlotTitle,
                GetSlotQtyText,
                SelectSlot,
                OnSlotDropped
            );
            card.AddManipulator(manip);

            slotElements[i] = card;
            slotGrid.Add(card);
        }
    }

    bool CanDragSlot(int index) => backpack && backpack.IsValidIndex(index) && !backpack.Slots[index].IsEmpty;

    bool CanMergeSlots(int fromIdx, int toIdx)
    {
        if (!backpack || !backpack.IsValidIndex(fromIdx) || !backpack.IsValidIndex(toIdx)) return false;
        var a = backpack.Slots[fromIdx];
        var b = backpack.Slots[toIdx];
        return !a.IsEmpty && !b.IsEmpty && a.definition == b.definition
            && a.definition.IsStackable && b.quantity < b.definition.maxStackSize;
    }

    string GetSlotTitle(int index) =>
        backpack && backpack.IsValidIndex(index) && !backpack.Slots[index].IsEmpty
            ? backpack.Slots[index].definition.displayName
            : "";

    string GetSlotQtyText(int index) =>
        backpack && backpack.IsValidIndex(index) && !backpack.Slots[index].IsEmpty
            ? $"x{backpack.Slots[index].quantity}"
            : "";

    void OnSlotDropped(int fromIdx, int toIdx)
    {
        if (!backpack) return;
        if (backpack.MoveOrMerge(fromIdx, toIdx))
            SelectSlot(toIdx);
    }

    void Update()
    {
        var k = Keyboard.current;
        if (k == null || !player) return;

        if (k.tabKey.wasPressedThisFrame)
        {
            if (IsOpen) Close();
            else if (!(player.helm && player.helm.IsHelming) && !(player.ladder && player.ladder.IsClimbing))
                Open();
        }
        else if (IsOpen && k.escapeKey.wasPressedThisFrame)
        {
            Close();
        }
    }

    public void Open()
    {
        if (IsOpen) return;
        IsOpen = true;
        if (player) player.SetUiOpen(true);
        SetBackdropVisible(true);

        if (SelectedSlotIndex < 0 && backpack)
        {
            for (int i = 0; i < backpack.Slots.Length; i++)
            {
                if (!backpack.Slots[i].IsEmpty) { SelectedSlotIndex = i; break; }
            }
        }
        Refresh();
    }

    public void Close()
    {
        if (!IsOpen) return;
        IsOpen = false;
        SetBackdropVisible(false);
        if (player) player.SetUiOpen(false);
    }

    void SetBackdropVisible(bool visible)
    {
        if (backdrop != null)
            backdrop.EnableInClassList("hidden", !visible);
    }

    public void SelectSlot(int index)
    {
        if (!backpack || !backpack.IsValidIndex(index)) return;
        SelectedSlotIndex = index;
        var s = backpack.Slots[index];
        splitAmount = !s.IsEmpty && s.quantity >= 2 ? Mathf.Max(1, s.quantity / 2) : 1;
        Refresh();
    }

    void AdjustSplit(int delta)
    {
        if (!backpack || !backpack.IsValidIndex(SelectedSlotIndex)) return;
        var s = backpack.Slots[SelectedSlotIndex];
        if (s.IsEmpty || s.quantity < 2) return;
        splitAmount = Mathf.Clamp(splitAmount + delta, 1, s.quantity - 1);
        if (splitAmountLabel != null) splitAmountLabel.text = splitAmount.ToString();
    }

    void OnTakeClicked()
    {
        if (!handController || SelectedSlotIndex < 0) return;
        if (handController.TakeFromBackpack(SelectedSlotIndex))
            Close();
    }

    void OnDropOneClicked()
    {
        if (!handController || SelectedSlotIndex < 0) return;
        handController.DropFromBackpack(SelectedSlotIndex, 1);
        Refresh();
    }

    void OnDropAllClicked()
    {
        if (!handController || SelectedSlotIndex < 0) return;
        handController.DropFromBackpack(SelectedSlotIndex);
        Refresh();
    }

    void OnSplitClicked()
    {
        if (!backpack || SelectedSlotIndex < 0) return;
        backpack.SplitStack(SelectedSlotIndex, splitAmount);
        SelectSlot(SelectedSlotIndex);
    }

    void OnSplitHalfClicked()
    {
        if (!backpack || SelectedSlotIndex < 0) return;
        backpack.SplitStack(SelectedSlotIndex, -1);
        SelectSlot(SelectedSlotIndex);
    }

    void OnMergeClicked()
    {
        if (!backpack || SelectedSlotIndex < 0) return;
        backpack.MergeAllOf(SelectedSlotIndex);
        Refresh();
    }

    public void Refresh()
    {
        if (Root == null || !backpack) return;

        if (statWeight != null)
            statWeight.text = $"{backpack.TotalWeightKg:F1} / {backpack.maxWeightKg:F1} kg";
        if (statSlots != null)
            statSlots.text = $"{backpack.UsedSlotCount} / {backpack.slotCount}";

        var slots = backpack.Slots;
        if (slotElements == null || slotElements.Length != slots.Length)
            BuildSlotGrid();

        for (int i = 0; i < slots.Length; i++)
        {
            var data = slots[i];
            var el = slotElements[i];
            if (el == null) continue;

            bool filled = !data.IsEmpty;
            el.EnableInClassList("inv-slot-selected", i == SelectedSlotIndex);

            var stripe = el.Q(className: "slot-stripe");
            var qty = el.Q<Label>("qty");
            var badge = el.Q("badge");
            var badgeText = el.Q<Label>("badge-text");
            var nameLbl = el.Q<Label>("name");
            var handLbl = el.Q<Label>("hand");
            var wtLbl = el.Q<Label>("wt");

            if (!filled)
            {
                if (stripe != null) stripe.style.backgroundColor = Color.clear;
                if (qty != null) qty.style.display = DisplayStyle.None;
                if (badge != null) badge.style.display = DisplayStyle.None;
                if (nameLbl != null) nameLbl.text = "";
                if (handLbl != null) handLbl.text = "";
                if (wtLbl != null) wtLbl.text = "";
                continue;
            }

            var def = data.definition;
            if (stripe != null) stripe.style.backgroundColor = def.badgeColor;
            if (qty != null)
            {
                qty.style.display = def.IsStackable || data.quantity > 1 ? DisplayStyle.Flex : DisplayStyle.None;
                qty.text = $"x{data.quantity}";
            }
            if (badge != null)
            {
                badge.style.display = DisplayStyle.Flex;
                badge.style.backgroundColor = def.badgeColor;
            }
            if (badgeText != null) badgeText.text = string.IsNullOrEmpty(def.iconCode) ? "IT" : def.iconCode;
            if (nameLbl != null) nameLbl.text = def.displayName;
            if (handLbl != null) handLbl.text = def.handedness == CarryHandedness.TwoHanded ? "2 EL" : "1 EL";
            if (wtLbl != null) wtLbl.text = $"{def.weightKg * data.quantity:F1} kg";
        }

        // Inspector
        bool hasValidSel = backpack.IsValidIndex(SelectedSlotIndex) && !slots[SelectedSlotIndex].IsEmpty;
        if (inspectorEmpty != null) inspectorEmpty.EnableInClassList("hidden", hasValidSel);
        if (inspectorContent != null) inspectorContent.EnableInClassList("hidden", !hasValidSel);

        if (hasValidSel)
        {
            var sel = slots[SelectedSlotIndex];
            var def = sel.definition;
            if (inspBadge != null) inspBadge.style.backgroundColor = def.badgeColor;
            if (inspBadgeText != null) inspBadgeText.text = string.IsNullOrEmpty(def.iconCode) ? "IT" : def.iconCode;
            if (inspName != null) inspName.text = def.displayName;
            if (inspTag != null) inspTag.text = def.handedness == CarryHandedness.TwoHanded ? "İki Elle Taşınır" : "Tek Elle Taşınır";
            if (inspDesc != null) inspDesc.text = string.IsNullOrEmpty(def.description) ? "Taşınabilir saha nesnesi." : def.description;
            if (inspQty != null) inspQty.text = $"{sel.quantity} / {def.maxStackSize}";
            if (inspUnitWt != null) inspUnitWt.text = $"{def.weightKg:F2} kg";
            if (inspTotalWt != null) inspTotalWt.text = $"{def.weightKg * sel.quantity:F2} kg";

            bool canSplit = sel.quantity >= 2 && backpack.FindFirstEmptySlot() >= 0;
            splitAmount = sel.quantity >= 2 ? Mathf.Clamp(splitAmount, 1, sel.quantity - 1) : 1;
            if (splitPanel != null) splitPanel.EnableInClassList("hidden", sel.quantity < 2);
            if (splitAmountLabel != null) splitAmountLabel.text = splitAmount.ToString();
            btnSplit?.SetEnabled(canSplit);
            btnSplitHalf?.SetEnabled(canSplit);

            bool canMerge = def.IsStackable && sel.quantity < def.maxStackSize && backpack.CountMatchingStacks(def) > 1;
            btnMerge?.SetEnabled(canMerge);
        }

        // Belt & Right Hand Summary
        if (summaryBeltText != null && handController)
        {
            summarySb.Clear();
            for (int i = 0; i < 4; i++)
            {
                var bs = handController.slots != null && i < handController.slots.Length ? handController.slots[i] : null;
                summarySb.Append(i + 1).Append(": ").Append(bs && bs.item ? bs.item.DisplayName : "Boş").Append("   ·   ");
            }
            summarySb.Append("Sağ El: ").Append(handController.EquippedTool ? handController.EquippedTool.DisplayName : "Boş");
            summaryBeltText.text = summarySb.ToString();
        }
    }
}
