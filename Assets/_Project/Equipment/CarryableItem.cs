using UnityEngine;

public enum ToolState { World, Carried, Belt, Equipped }

public class CarryableItem : WorldInteractable
{
    [Header("Item Data")]
    public ItemDefinitionSO definition;
    public CarryHandedness handedness = CarryHandedness.OneHanded;
    [Min(1)] public int quantity = 1;

    [Header("Physics & Presentation")]
    public ToolState state = ToolState.World;
    public Rigidbody body;
    public Collider pickupCollider;
    public Vector3 worldScale = Vector3.one;
    [Min(0.01f)] public float presentationTime = 0.18f;

    [Header("Hold Offsets")]
    public Vector3 carryLocalOffset = Vector3.zero;
    public Vector3 carryLocalEuler = Vector3.zero;

    protected Vector3 fromPosition;
    protected Quaternion fromRotation;
    protected float changedAt = -100f;

    public virtual bool IsTool => false;
    public virtual bool CanEquip => false;
    public CarryHandedness EffectiveHandedness => definition ? definition.handedness : handedness;
    public bool CanStoreInBackpack => definition
        ? (definition.category == ItemCategory.WorldObject && definition.canStoreInBackpack)
        : !IsTool;
    public string DisplayName => definition ? definition.displayName : interactionLabel;

    protected virtual void Awake()
    {
        if (!body) body = GetComponent<Rigidbody>();
        if (!pickupCollider) pickupCollider = GetComponent<Collider>();
        if (state == ToolState.World && worldScale == Vector3.one && transform.lossyScale != Vector3.zero)
            worldScale = transform.lossyScale;
    }

    void Start()
    {
        if (!GetComponent<ShipItemMotion>())
            gameObject.AddComponent<ShipItemMotion>();
    }

    public override string Label
    {
        get
        {
            string handTag = EffectiveHandedness == CarryHandedness.TwoHanded ? " [2 El]" : " [1 El]";
            if (IsTool)
                return DisplayName + (EffectiveHandedness == CarryHandedness.TwoHanded ? " [2 El]" : "") + " — kuşan";
            string qty = quantity > 1 ? $" (x{quantity})" : "";
            return DisplayName + qty + handTag + " — taşı";
        }
    }

    public override bool CanInteract(PlayerInteractor actor) =>
        base.CanInteract(actor) && state == ToolState.World && actor.GetComponent<PlayerHandController>();

    public override void Interact(PlayerInteractor actor)
    {
        var hands = actor.GetComponent<PlayerHandController>();
        if (hands) hands.PickUpWorldItem(this);
    }

    public virtual void SetState(ToolState value)
    {
        if (state == ToolState.World && value != ToolState.World)
            worldScale = transform.lossyScale;

        fromPosition = transform.position;
        fromRotation = transform.rotation;
        changedAt = Time.time;
        state = value;

        if (value != ToolState.World) SetHighlighted(false);

        if (body)
        {
            if (value != ToolState.World && !body.isKinematic)
            {
                body.linearVelocity = Vector3.zero;
                body.angularVelocity = Vector3.zero;
            }
            body.isKinematic = value != ToolState.World;
            body.useGravity = value == ToolState.World;
        }
        if (pickupCollider) pickupCollider.enabled = value == ToolState.World;
    }

    protected float Blend => Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((Time.time - changedAt) / Mathf.Max(0.01f, presentationTime)));

    public virtual void Follow(Transform anchor, bool docked = false, Transform secondAnchor = null)
    {
        if (!anchor) return;
        if (transform.parent != anchor) transform.SetParent(anchor, true);

        var s = anchor.lossyScale;
        float sx = Mathf.Abs(s.x) > 0.0001f ? worldScale.x / s.x : worldScale.x;
        float sy = Mathf.Abs(s.y) > 0.0001f ? worldScale.y / s.y : worldScale.y;
        float sz = Mathf.Abs(s.z) > 0.0001f ? worldScale.z / s.z : worldScale.z;
        transform.localScale = new Vector3(sx, sy, sz);

        Vector3 targetPos = docked ? anchor.position : anchor.TransformPoint(carryLocalOffset);
        Quaternion targetRot = docked ? anchor.rotation : anchor.rotation * Quaternion.Euler(carryLocalEuler);
        transform.SetPositionAndRotation(
            Vector3.Lerp(fromPosition, targetPos, Blend),
            Quaternion.Slerp(fromRotation, targetRot, Blend)
        );
    }

    public virtual void Drop(Vector3 position, Quaternion rotation, Vector3 velocity)
    {
        transform.SetParent(null, true);
        transform.localScale = worldScale;
        transform.SetPositionAndRotation(position, rotation);
        SetState(ToolState.World);

        if (body)
        {
            body.linearVelocity = velocity;
            body.angularVelocity = Vector3.zero;
        }
        var motion = GetComponent<ShipItemMotion>();
        if (motion) motion.Released(velocity);
    }
}
