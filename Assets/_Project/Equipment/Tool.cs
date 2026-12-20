using UnityEngine;

public enum StarterToolKind { Flashlight, SampleContainer, GeologySet, UtilityWrench, Probe }

public sealed class Tool : CarryableItem
{
    [Header("Tool Settings")]
    public StarterToolKind kind;
    public bool beltAttachable = true;
    public Transform primary;
    public Transform secondary;

    [Header("Belt Dock Offsets")]
    public Vector3 dockPosition;
    public Quaternion dockRotation = Quaternion.identity;
    public Vector3 secondaryDockPosition;
    public Quaternion secondaryDockRotation = Quaternion.identity;
    public Vector3 beltDockLocalOffset;
    public Vector3 beltDockLocalEuler;

    [Header("Equipped Offsets")]
    public Quaternion primaryEquipRotation = Quaternion.identity;
    public Vector3 equipLocalOffset;
    public Vector3 equipLocalEuler;

    [Header("Secondary / Paired Tool Equipped Offsets")]
    public Vector3 secondaryEquipOffset = new Vector3(0.08f, -0.04f, 0.05f);
    public Vector3 secondaryEquipEuler = new Vector3(58f, 24f, -16f);
    public Quaternion secondaryEquipRotation = Quaternion.Euler(-90f, 0f, 0f);

    [Header("Flashlight / Primary Action")]
    public bool switchedOn;
    public Light beam;

    Vector3 primaryBaseScale = Vector3.one;
    Vector3 secondaryBaseScale = Vector3.one;
    Vector3 primaryBaseLocalPos;
    Quaternion primaryBaseLocalRot = Quaternion.identity;
    Vector3 secondaryBaseLocalPos;
    Quaternion secondaryBaseLocalRot = Quaternion.identity;
    Vector3 secondaryFrom;
    Quaternion secondaryRotationFrom = Quaternion.identity;
    float actionAnimElapsed = -1f;
    const float SingleActionDuration = 0.28f;
    const float PairedActionDuration = 0.42f;

    float CurrentActionDuration => secondary ? PairedActionDuration : SingleActionDuration;

    public bool IsActionAnimating => actionAnimElapsed >= 0f;
    public float ActionAnimProgress => actionAnimElapsed >= 0f
        ? Mathf.Clamp01(actionAnimElapsed / CurrentActionDuration)
        : 0f;

    public override bool IsTool => true;
    public override bool CanEquip => true;

    protected override void Awake()
    {
        base.Awake();
        if (primary)
        {
            primaryBaseScale = primary.localScale;
            primaryBaseLocalPos = primary.localPosition;
            primaryBaseLocalRot = primary.localRotation;
        }
        if (secondary)
        {
            secondaryBaseScale = secondary.localScale;
            secondaryBaseLocalPos = secondary.localPosition;
            secondaryBaseLocalRot = secondary.localRotation;
        }
    }

    public string ActiveStatusLabel
    {
        get
        {
            if (kind == StarterToolKind.Flashlight) return switchedOn ? "AÇIK" : "KAPALI";
            if (definition && definition.isPairedTool) return "M1: Kazı";
            return "HAZIR";
        }
    }

    public void UsePrimary()
    {
        if (state != ToolState.Equipped) return;
        if (kind == StarterToolKind.Flashlight)
        {
            switchedOn = !switchedOn;
            if (beam) beam.enabled = switchedOn;
            return;
        }
        actionAnimElapsed = 0f;
    }

    public override void SetState(ToolState value)
    {
        if (secondary)
        {
            secondaryFrom = secondary.position;
            secondaryRotationFrom = secondary.rotation;
        }
        if (value == ToolState.Belt) switchedOn = false;
        if (value != ToolState.Equipped) actionAnimElapsed = -1f;
        base.SetState(value);
        if (beam) beam.enabled = value == ToolState.Equipped && switchedOn;
    }

    public override void Follow(Transform anchor, bool docked = false, Transform secondAnchor = null)
    {
        if (!anchor) return;
        if (transform.parent != anchor) transform.SetParent(anchor, true);

        var s = anchor.lossyScale;
        float sx = Mathf.Abs(s.x) > 0.0001f ? worldScale.x / s.x : worldScale.x;
        float sy = Mathf.Abs(s.y) > 0.0001f ? worldScale.y / s.y : worldScale.y;
        float sz = Mathf.Abs(s.z) > 0.0001f ? worldScale.z / s.z : worldScale.z;
        transform.localScale = new Vector3(sx, sy, sz);

        Vector3 primaryAnimPos = Vector3.zero;
        Quaternion primaryAnimRot = Quaternion.identity;
        Vector3 secondaryAnimPos = Vector3.zero;
        Quaternion secondaryAnimRot = Quaternion.identity;

        if (!docked && state == ToolState.Equipped && actionAnimElapsed >= 0f)
        {
            actionAnimElapsed += Time.deltaTime;
            float duration = CurrentActionDuration;
            float t = Mathf.Clamp01(actionAnimElapsed / duration);

            if (secondary)
            {
                // Synchronized two-handed hammer + chisel mining strike
                if (t < 0.34f)
                {
                    float w = Mathf.SmoothStep(0f, 1f, t / 0.34f);
                    primaryAnimPos = new Vector3(0.045f * w, 0.065f * w, -0.05f * w);
                    primaryAnimRot = Quaternion.Euler(-34f * w, 8f * w, -12f * w);
                    secondaryAnimPos = new Vector3(0.075f * w, -0.01f * w, 0.07f * w);
                    secondaryAnimRot = Quaternion.Euler(8f * w, 14f * w, 0f);
                }
                else if (t < 0.58f)
                {
                    float st = Mathf.SmoothStep(0f, 1f, (t - 0.34f) / 0.24f);
                    primaryAnimPos = Vector3.Lerp(
                        new Vector3(0.045f, 0.065f, -0.05f),
                        new Vector3(-0.15f, -0.04f, 0.09f),
                        st);
                    primaryAnimRot = Quaternion.Euler(
                        Mathf.Lerp(-34f, 46f, st),
                        Mathf.Lerp(8f, -22f, st),
                        Mathf.Lerp(-12f, 18f, st));

                    float imp = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01((t - 0.44f) / 0.14f));
                    secondaryAnimPos = new Vector3(0.075f, -0.01f - 0.015f * imp, 0.07f + 0.065f * imp);
                    secondaryAnimRot = Quaternion.Euler(8f + 12f * imp, 14f, -6f * imp);
                }
                else
                {
                    float r = Mathf.SmoothStep(0f, 1f, (t - 0.58f) / 0.42f);
                    primaryAnimPos = Vector3.Lerp(new Vector3(-0.15f, -0.04f, 0.09f), Vector3.zero, r);
                    primaryAnimRot = Quaternion.Slerp(Quaternion.Euler(46f, -22f, 18f), Quaternion.identity, r);
                    secondaryAnimPos = Vector3.Lerp(new Vector3(0.075f, -0.025f, 0.135f), Vector3.zero, r);
                    secondaryAnimRot = Quaternion.Slerp(Quaternion.Euler(20f, 14f, -6f), Quaternion.identity, r);
                }
            }
            else
            {
                float pulse = Mathf.Sin(t * Mathf.PI);
                primaryAnimPos = new Vector3(-0.02f * pulse, -0.045f * pulse, 0.09f * pulse);
                primaryAnimRot = Quaternion.Euler(28f * pulse, -8f * pulse, 0f);
            }

            if (t >= 1f) actionAnimElapsed = -1f;
        }

        Vector3 localOff = docked ? beltDockLocalOffset : equipLocalOffset;
        Vector3 localEul = docked ? beltDockLocalEuler : equipLocalEuler;
        Vector3 targetPos = anchor.TransformPoint(localOff + primaryAnimPos);
        Quaternion targetRot = anchor.rotation * Quaternion.Euler(localEul) * primaryAnimRot;

        transform.SetPositionAndRotation(
            Vector3.Lerp(fromPosition, targetPos, Blend),
            Quaternion.Slerp(fromRotation, targetRot, Blend)
        );

        if (primary)
        {
            primary.localScale = primaryBaseScale;
            primary.localPosition = docked ? dockPosition : Vector3.zero;
            primary.localRotation = docked
                ? dockRotation
                : (state == ToolState.Equipped ? primaryEquipRotation : primaryBaseLocalRot);
        }

        if (secondary)
        {
            secondary.localScale = secondaryBaseScale;
            if (!docked && secondAnchor)
            {
                Vector3 secTargetPos = secondAnchor.TransformPoint(secondaryEquipOffset + secondaryAnimPos);
                Quaternion secTargetRot = secondAnchor.rotation * Quaternion.Euler(secondaryEquipEuler) * secondaryAnimRot * secondaryEquipRotation;
                secondary.SetPositionAndRotation(
                    Vector3.Lerp(secondaryFrom, secTargetPos, Blend),
                    Quaternion.Slerp(secondaryRotationFrom, secTargetRot, Blend)
                );
            }
            else
            {
                secondary.localPosition = docked ? secondaryDockPosition : secondaryBaseLocalPos;
                secondary.localRotation = docked ? secondaryDockRotation : secondaryBaseLocalRot;
            }
        }

        if (beam) beam.enabled = state == ToolState.Equipped && switchedOn;
    }

    public override void Drop(Vector3 position, Quaternion rotation, Vector3 velocity)
    {
        if (beam) beam.enabled = false;
        actionAnimElapsed = -1f;
        base.Drop(position, rotation, velocity);
        if (primary)
        {
            primary.localPosition = primaryBaseLocalPos;
            primary.localRotation = primaryBaseLocalRot;
            primary.localScale = primaryBaseScale;
        }
        if (secondary)
        {
            secondary.localPosition = secondaryBaseLocalPos;
            secondary.localRotation = secondaryBaseLocalRot;
            secondary.localScale = secondaryBaseScale;
        }
    }
}
