using System.Collections.Generic;
using UnityEngine;

public struct SonarReturn
{
    public Vector3 position;
    public float strength;
    public string contactId;
    public bool neralit;
}

public struct SonarPing
{
    public Vector3 origin, forward, right;
    public float range, halfAngle, emittedAt, roundTripSeconds;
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
    public SonarBathymetry bathymetry;
    readonly Dictionary<string, Region> regions = new Dictionary<string, Region>();
    struct Region { public Vector3 sum; public int count; }

    public void CollectReturns(SonarPing ping, List<SonarReturn> returns)
    {
        if (!ocean || !ocean.isActiveAndEnabled) return;
        foreach (var target in FindObjectsByType<SonarTarget>())
        {
            if (!target.isActiveAndEnabled || target.reflectivity <= 0) continue;
            if (ping.vessel && target.transform.IsChildOf(ping.vessel)) continue;
            Vector3 point = target.Position;
            if (!ocean.IsWater(point)) continue;
            returns.Add(new SonarReturn { position = point, strength = target.reflectivity });
        }
        // One actual deposit region produces one contact, irrespective of specimen count.
        regions.Clear();
        foreach (var deposit in FindObjectsByType<NeralitDeposit>())
        {
            if (!deposit.isActiveAndEnabled || !ocean.IsWater(deposit.transform.position)) continue;
            if (ping.vessel && deposit.transform.IsChildOf(ping.vessel)) continue;
            string id = !string.IsNullOrEmpty(deposit.siteId) ? deposit.layer + "/" + deposit.siteId : deposit.stableId;
            if (string.IsNullOrEmpty(id)) continue;
            regions.TryGetValue(id, out var region);
            region.sum += deposit.transform.position; region.count++; regions[id] = region;
        }
        foreach (var pair in regions)
        {
            Vector3 point = pair.Value.sum / pair.Value.count;
            // Match the chart's horizontal range/depth model. Purity is never exposed.
            if (bathymetry && ocean.SeaLevel - point.y > bathymetry.maximumDepth) continue;
            returns.Add(new SonarReturn { position = point, strength = 1, contactId = pair.Key, neralit = true });
        }
    }
}
