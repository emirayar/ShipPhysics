using UnityEngine;
using UnityEngine.UIElements;

public sealed class PlayerHUDController : MonoBehaviour
{
    public PanelRenderer panelRenderer;
    public PlayerHandController handController;
    public PlayerInteractor interactor;
    public ShipWalkthroughController player;

    public VisualElement Root { get; private set; }

    int lastVersion = -1;
    VisualElement crosshair;
    VisualElement interactPrompt;
    Label promptKey;
    Label promptLabel;
    Label promptSub;
    VisualElement toastBanner;
    Label toastText;
    VisualElement leftCard;
    Label leftCaption;
    Label leftName;
    Label leftMeta;
    VisualElement rightCard;
    Label rightName;
    Label rightMeta;
    readonly VisualElement[] beltSlots = new VisualElement[4];
    readonly VisualElement[] beltBars = new VisualElement[4];
    readonly Label[] beltNames = new Label[4];

    float toastTimer;
    bool uiDirty = true;

    void OnEnable()
    {
        if (!panelRenderer) panelRenderer = GetComponent<PanelRenderer>();
        if (panelRenderer) panelRenderer.RegisterUIReloadCallback(OnUIReload);

        if (handController)
        {
            handController.OnStateChanged += MarkDirty;
            handController.OnToastMessage += ShowToast;
        }
        if (interactor)
            interactor.OnTargetChanged += OnTargetChanged;
        uiDirty = true;
    }

    void OnDisable()
    {
        if (panelRenderer) panelRenderer.UnregisterUIReloadCallback(OnUIReload);
        if (handController)
        {
            handController.OnStateChanged -= MarkDirty;
            handController.OnToastMessage -= ShowToast;
        }
        if (interactor)
            interactor.OnTargetChanged -= OnTargetChanged;
    }

    void OnUIReload(PanelRenderer renderer, VisualElement root, int version)
    {
        if (version == lastVersion && Root == root) return;
        lastVersion = version;
        Root = root;

        crosshair = root.Q("crosshair");
        interactPrompt = root.Q("interact-prompt");
        promptKey = root.Q<Label>("prompt-key");
        promptLabel = root.Q<Label>("prompt-label");
        promptSub = root.Q<Label>("prompt-sub");
        toastBanner = root.Q("toast-banner");
        toastText = root.Q<Label>("toast-text");

        leftCard = root.Q("left-hand-card");
        leftCaption = root.Q<Label>("left-hand-caption");
        leftName = root.Q<Label>("left-hand-name");
        leftMeta = root.Q<Label>("left-hand-meta");
        rightCard = root.Q("right-hand-card");
        rightName = root.Q<Label>("right-hand-name");
        rightMeta = root.Q<Label>("right-hand-meta");

        for (int i = 0; i < 4; i++)
        {
            beltSlots[i] = root.Q($"belt-slot-{i}");
            beltBars[i] = root.Q($"belt-bar-{i}");
            beltNames[i] = root.Q<Label>($"belt-name-{i}");
        }

        uiDirty = true;
        RefreshAll();
    }

    void MarkDirty() => uiDirty = true;

    void OnTargetChanged(WorldInteractable target, bool adjusting) => uiDirty = true;

    public void ShowToast(string message)
    {
        if (string.IsNullOrEmpty(message)) return;
        if (toastText != null) toastText.text = message;
        if (toastBanner != null) toastBanner.RemoveFromClassList("hidden");
        toastTimer = 2.6f;
    }

    void Update()
    {
        if (Root == null) return;

        bool hideForUi = player && player.UiOpen;
        bool hideForCursor = player && !player.UiOpen && UnityEngine.Cursor.lockState != CursorLockMode.Locked;
        bool shouldHide = hideForUi || (player && player.helm && player.helm.IsHelming);
        Root.EnableInClassList("hidden", shouldHide);
        if (shouldHide) return;

        if (toastTimer > 0f)
        {
            toastTimer -= Time.unscaledDeltaTime;
            if (toastTimer <= 0f && toastBanner != null)
                toastBanner.AddToClassList("hidden");
        }

        if (uiDirty || !hideForCursor)
        {
            RefreshAll();
            uiDirty = false;
        }
    }

    public void RefreshAll()
    {
        if (Root == null) return;

        // Crosshair & Interaction Prompt
        var target = interactor ? interactor.Target : null;
        bool adjusting = interactor && interactor.AdjustmentActive;
        bool showPrompt = target != null && (!player || !player.UiOpen);

        if (crosshair != null)
            crosshair.EnableInClassList("crosshair-active", showPrompt);

        if (interactPrompt != null)
        {
            interactPrompt.EnableInClassList("hidden", !showPrompt);
            if (showPrompt)
            {
                if (promptKey != null)
                    promptKey.text = target is ToolBeltSlot ? "E / M1" : "E";
                if (promptLabel != null)
                    promptLabel.text = target.Label;
                if (promptSub != null)
                {
                    if (target.SupportsAdjustment)
                    {
                        promptSub.text = adjusting ? "Fare tekerleği: Ayarla · E: Bitir" : "Ayarı başlat";
                        promptSub.RemoveFromClassList("hidden");
                    }
                    else
                    {
                        promptSub.AddToClassList("hidden");
                    }
                }
            }
        }

        if (!handController) return;

        // Left hand / Right hand cards (including 2H / paired tools)
        var carried = handController.CarriedObject;
        var tool = handController.EquippedTool;
        bool isTwoHCarry = carried && carried.EffectiveHandedness == CarryHandedness.TwoHanded;
        bool isTwoHTool = tool && tool.EffectiveHandedness == CarryHandedness.TwoHanded;
        bool isPairedTool = isTwoHTool && tool.definition && tool.definition.isPairedTool;

        if (isTwoHTool)
        {
            if (leftCard != null)
            {
                leftCard.EnableInClassList("hand-card-active", true);
                leftCard.EnableInClassList("hand-card-twohand", false);
            }
            if (leftCaption != null) leftCaption.text = isPairedTool ? "SOL EL · EŞLİ ALET" : "SOL EL · 2 EL";
            if (leftName != null)
                leftName.text = (tool.definition && !string.IsNullOrEmpty(tool.definition.secondaryHandLabel))
                    ? tool.definition.secondaryHandLabel
                    : tool.DisplayName;
            if (leftMeta != null)
                leftMeta.text = isPairedTool ? "2 EL · M1: Kazı" : "2 EL · M1: Kullan";

            if (rightCard != null) rightCard.EnableInClassList("hand-card-active", true);
            if (rightName != null) rightName.text = tool.DisplayName;
            if (rightMeta != null) rightMeta.text = $"2 EL · {tool.ActiveStatusLabel}";
        }
        else
        {
            if (leftCard != null)
            {
                leftCard.EnableInClassList("hand-card-active", carried && !isTwoHCarry);
                leftCard.EnableInClassList("hand-card-twohand", isTwoHCarry);
            }
            if (leftCaption != null) leftCaption.text = "SOL EL · TAŞINAN";
            if (leftName != null)
                leftName.text = carried ? carried.DisplayName : "Boş";
            if (leftMeta != null)
            {
                if (!carried) leftMeta.text = "—";
                else
                {
                    string handTag = isTwoHCarry ? "2 EL" : "1 EL";
                    string qty = carried.quantity > 1 ? $"x{carried.quantity} · " : "";
                    string stow = carried.CanStoreInBackpack ? "Q: Çanta" : "Çantaya sığmaz";
                    leftMeta.text = $"{qty}{handTag} · {stow}";
                }
            }

            if (rightCard != null)
                rightCard.EnableInClassList("hand-card-active", tool != null);
            if (rightName != null)
                rightName.text = tool ? tool.DisplayName : (isTwoHCarry ? "Meşgul (2 El)" : "Boş");
            if (rightMeta != null)
            {
                if (tool) rightMeta.text = $"M1: Kullan · {tool.ActiveStatusLabel}";
                else if (isTwoHCarry) rightMeta.text = "İki elle taşınıyor";
                else rightMeta.text = "—";
            }
        }

        // 4 Belt Slots
        var slots = handController.slots;
        for (int i = 0; i < 4; i++)
        {
            var s = slots != null && i < slots.Length ? slots[i] : null;
            var t = s ? s.item : null;
            bool filled = t != null;

            if (beltSlots[i] != null)
                beltSlots[i].EnableInClassList("belt-slot-filled", filled);
            if (beltNames[i] != null)
            {
                beltNames[i].text = filled ? t.DisplayName : "Boş";
                beltNames[i].EnableInClassList("belt-name-filled", filled);
            }
            if (beltBars[i] != null)
            {
                Color barColor = filled && t.definition ? t.definition.badgeColor
                    : (filled ? new Color(0.94f, 0.66f, 0.29f, 1f) : new Color(0f, 0f, 0f, 0f));
                beltBars[i].style.backgroundColor = barColor;
            }
        }
    }
}
