using System.Collections.Generic;
using UnityEngine;

[DisallowMultipleComponent]
public sealed class SonarSensor : MonoBehaviour
{
    public Transform transducer, vessel;
    public MonoBehaviour returnSource;
    public OdysseyusOcean ocean;
    [Min(1)] public float range = 250;
    [Range(10, 180)] public float sectorDegrees = 120;
    public bool fullCircle = true;
    public bool powered = true;
    public float HalfAngle => fullCircle ? 180 : sectorDegrees * .5f;
    public void SetPower(bool value) { powered = value; ResetReadings(); }
    public void ToggleMode() { fullCircle = !fullCircle; ResetReadings(); }
    [Min(.1f)] public float pingInterval = 3;
    [Min(1)] public float soundSpeed = 1500;
    [Tooltip("Stretches acoustic travel time for readable gameplay. 1 = physical travel time.")]
    [Min(1)] public float travelTimeScale = 4;
    [Min(.1f)] public float persistence = 5;
    [Range(.1f, 3)] public float gain = 1;
    public const int MaximumEchoes = 32;

    public struct Echo
    {
        public Vector3 position;
        public float strength, receivedAt, range;
        public float lifetime;
        public string contactId;
        public bool neralit;
    }
    public event System.Action<Echo> EchoReceived;
    public float PingPeriod => Mathf.Max(pingInterval, LastRoundTripSeconds + .05f);
    public static float EchoDistance(Vector3 delta, bool neralit) => neralit ? new Vector2(delta.x, delta.z).magnitude : delta.magnitude;
    public static float Visibility(Echo echo, float now)
    {
        float age = Mathf.Max(0, now - echo.receivedAt) / Mathf.Max(.1f, echo.lifetime);
        return age >= 1 ? 0 : Mathf.Exp(-3 * age) * (echo.neralit ? 1 - age : 1);
    }

    readonly List<SonarReturn> returns = new List<SonarReturn>();
    readonly List<Echo> pending = new List<Echo>();
    readonly List<Echo> echoes = new List<Echo>();
    public IReadOnlyList<Echo> Echoes => echoes;
    public int PingCount { get; private set; }
    public float LastPingTime { get; private set; } = -100;
    public float LastRoundTripSeconds { get; private set; } = 1;
    public bool IsOnline => powered && isActiveAndEnabled && transducer && vessel &&
        returnSource && returnSource.isActiveAndEnabled && returnSource is ISonarReturnSource &&
        ocean && ocean.IsWater(transducer.position);
    public Vector3 Forward => vessel ? Vector3.ProjectOnPlane(-vessel.right, Vector3.up).normalized : Vector3.forward;
    public Vector3 Right => Vector3.Cross(Vector3.up, Forward);
    public Vector3 Origin => transducer ? transducer.position : transform.position;

    void OnEnable() => ResetReadings();
    void OnDisable() => ResetReadings();
    public void ResetReadings()
    {
        returns.Clear(); pending.Clear(); echoes.Clear();
        PingCount = 0; LastPingTime = -100;
    }

    void Update() => Advance(Time.time);

    // Explicit time makes travel delay and persistence independently testable.
    public void Advance(float now)
    {
        if (!IsOnline) { ResetReadings(); return; }
        if (now < LastPingTime) ResetReadings();
        if (now - LastPingTime >= PingPeriod) EmitPing(now);
        for (int i = pending.Count - 1; i >= 0; i--)
        {
            if (pending[i].receivedAt > now) continue;
            var echo = pending[i]; pending.RemoveAt(i);
            // A frame hitch must not replay stale contacts or a burst of old beeps.
            if (now - echo.receivedAt >= echo.lifetime) continue;
            int existing = string.IsNullOrEmpty(echo.contactId) ? -1 : echoes.FindIndex(e => e.contactId == echo.contactId);
            if (existing >= 0) echoes[existing] = echo;
            else { if (echoes.Count == MaximumEchoes) echoes.RemoveAt(0); echoes.Add(echo); }
            EchoReceived?.Invoke(echo);
        }
        for (int i = echoes.Count - 1; i >= 0; i--)
            if (now - echoes[i].receivedAt >= echoes[i].lifetime) echoes.RemoveAt(i);
    }

    void EmitPing(float now)
    {
        float safeRange = Mathf.Max(1, range);
        LastPingTime = now; PingCount++;
        LastRoundTripSeconds = 2 * safeRange / Mathf.Max(1, soundSpeed) * Mathf.Max(1, travelTimeScale);
        var ping = new SonarPing {
            origin = Origin, forward = Forward, right = Right, range = safeRange,
            halfAngle = HalfAngle, emittedAt = now,
            roundTripSeconds = LastRoundTripSeconds, vessel = vessel
        };
        returns.Clear();
        ((ISonarReturnSource)returnSource).CollectReturns(ping, returns);
        // Nearest returns have priority if a dense scene exceeds the display capacity.
        returns.Sort((a, b) => EchoDistance(a.position - ping.origin, a.neralit).CompareTo(EchoDistance(b.position - ping.origin, b.neralit)));
        int accepted = 0;
        foreach (var hit in returns)
        {
            Vector3 delta = hit.position - ping.origin;
            float distance = EchoDistance(delta, hit.neralit);
            float bearing = Mathf.Atan2(Vector3.Dot(delta, ping.right), Vector3.Dot(delta, ping.forward)) * Mathf.Rad2Deg;
            if (float.IsNaN(distance) || float.IsInfinity(distance) || float.IsNaN(hit.strength) ||
                (!hit.neralit && distance < .5f) || distance > safeRange || Mathf.Abs(bearing) > ping.halfAngle || hit.strength <= 0) continue;
            pending.Add(new Echo {
                position = hit.position, range = distance,
                strength = Mathf.Clamp01(hit.strength) * Mathf.Lerp(1, .35f, distance / safeRange),
                contactId = hit.contactId, neralit = hit.neralit,
                lifetime = hit.neralit ? PingPeriod : Mathf.Max(.1f, persistence),
                receivedAt = now + LastRoundTripSeconds * distance / safeRange
            });
            if (++accepted >= MaximumEchoes) break;
        }
    }
}
