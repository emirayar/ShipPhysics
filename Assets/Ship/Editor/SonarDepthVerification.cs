using System.Collections.Generic;
using UnityEngine;
using UnityEditor;

public static class SonarDepthVerification
{
    [MenuItem("Tools/Odysseyus/Verify Sonar Depth Limit")]
    public static void Verify()
    {
        if (EditorApplication.isPlaying) throw new System.InvalidOperationException("Use Edit Mode.");
        var ocean = Object.FindAnyObjectByType<OdysseyusOcean>();
        if (!ocean) throw new System.InvalidOperationException("Ocean missing.");
        var objects = new List<GameObject>();
        int checks = 0;
        try
        {
            var vessel = new GameObject("SonarDepthTestVessel"); objects.Add(vessel);
            vessel.transform.position = new Vector3(1000, ocean.SeaLevel - 5, 1000);
            var sensor = vessel.AddComponent<SonarSensor>();
            sensor.vessel = vessel.transform; sensor.transducer = vessel.transform; sensor.ocean = ocean;
            var source = vessel.AddComponent<SonarTargetSource>(); source.ocean = ocean; sensor.returnSource = source;
            foreach (float depth in new[] { 29.9f, 30f, 30.1f, 60f })
            {
                var target = new GameObject("SonarDepthTestTarget"); objects.Add(target);
                target.transform.position = new Vector3(900, ocean.SeaLevel - depth, 1000);
                target.AddComponent<SonarTarget>();
            }
            foreach (bool circle in new[] { false, true })
            {
                sensor.fullCircle = circle;
                sensor.SetMaximumDetectionDepth(30); sensor.Advance(10); sensor.Advance(11);
                Require(sensor.Echoes.Count == 2, "30 m boundary must include 29.9/30 m and exclude 30.1/60 m"); checks++;
                sensor.SetMaximumDetectionDepth(60);
                Require(sensor.Echoes.Count == 0, "Upgrade must clear old readings"); checks++;
                sensor.Advance(20); sensor.Advance(21);
                Require(sensor.Echoes.Count == 4, "60 m upgrade must accept all four targets"); checks++;
                sensor.SetMaximumDetectionDepth(30); sensor.Advance(30); sensor.Advance(31);
                Require(sensor.Echoes.Count == 2, "Restoring depth cap must reject deep targets again"); checks++;
                sensor.range = 50; sensor.ResetReadings(); sensor.Advance(40); sensor.Advance(41);
                Require(sensor.Echoes.Count == 0, "Depth must not bypass distance limit"); checks++;
                sensor.range = 250;
            }
            sensor.SetMaximumDetectionDepth(60); sensor.Advance(50);
            sensor.SetMaximumDetectionDepth(30); sensor.Advance(50); sensor.Advance(51);
            Require(sensor.Echoes.Count == 2, "Changing cap must discard pending deep returns"); checks++;
            Debug.Log("SONAR DEPTH PASS: " + checks + " checks; both modes, boundary, upgrade, range and pending returns.");
        }
        finally { for (int i = objects.Count - 1; i >= 0; i--) if (objects[i]) Object.DestroyImmediate(objects[i]); }
    }
    static void Require(bool condition, string message)
    {
        if (!condition) throw new System.Exception(message);
    }
}
