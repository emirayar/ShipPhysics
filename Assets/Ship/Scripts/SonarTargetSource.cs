using System.Collections.Generic;
using UnityEngine;

public struct SonarReturn
{
    public Vector3 position;
    public float strength;
}

public struct SonarPing
{
    public Vector3 origin, forward, right;
    public float range, halfAngle, emittedAt, roundTripSeconds;
    public float seaLevel, maximumDepth;
    public Transform vessel;
}

// Future terrain, raycast or acoustic simulation providers implement this contract.
public interface ISonarReturnSource
{
    void CollectReturns(SonarPing ping, List<SonarReturn> returns);
}

[DisallowMultipleComponent]
public sealed class SonarTargetSource : MonoBehaviour, ISonarReturnSource
{
    public OdysseyusOcean ocean;

    public void CollectReturns(SonarPing ping, List<SonarReturn> returns)
    {
        if (!ocean || !ocean.isActiveAndEnabled) return;
        foreach (var target in FindObjectsByType<SonarTarget>(FindObjectsSortMode.None))
        {
            if (!target.isActiveAndEnabled || target.reflectivity <= 0) continue;
            if (ping.vessel && target.transform.IsChildOf(ping.vessel)) continue;
            Vector3 point = target.Position;
            if (!ocean.IsWater(point)) continue;
            returns.Add(new SonarReturn { position = point, strength = target.reflectivity });
        }
    }
}
