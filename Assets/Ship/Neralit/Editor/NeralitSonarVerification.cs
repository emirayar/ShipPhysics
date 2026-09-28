using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;

public static class NeralitSonarVerification
{
    public static string Run()
    {
        if(Application.isPlaying)throw new Exception("Run deterministic checks in Edit Mode");
        var root=new GameObject("TEMP Neralit sonar verification");
        int checks=0;
        Action<bool,string> check=(ok,label)=>{if(!ok)throw new Exception(label);checks++;};
        try
        {
            var ocean=UnityEngine.Object.FindAnyObjectByType<OdysseyusOcean>();
            var device=new GameObject("Device");device.transform.SetParent(root.transform);
            device.transform.position=new Vector3(20000,-4,20000);
            var source=device.AddComponent<SonarTargetSource>();source.ocean=ocean;
            var sensor=device.AddComponent<SonarSensor>();sensor.ocean=ocean;sensor.transducer=device.transform;sensor.vessel=device.transform;sensor.returnSource=source;
            sensor.fullCircle=false;sensor.range=250;sensor.pingInterval=3;
            var depth=device.AddComponent<SonarBathymetry>();depth.enabled=false;depth.maximumDepth=350;source.bathymetry=depth;
            Func<string,Vector3,NeralitDeposit> add=(id,offset)=>{
                var go=new GameObject(id);go.transform.SetParent(root.transform);go.transform.position=device.transform.position+offset;
                var d=go.AddComponent<NeralitDeposit>();d.siteId=id;d.stableId=id+"-"+go.transform.GetSiblingIndex();return d;
            };
            // Ship forward is negative X. Three pieces must resolve to one region at 100 m.
            add("front",new Vector3(-100,-100,-1));add("front",new Vector3(-100,-100,0));add("front",new Vector3(-100,-100,1));
            var rear=add("rear",new Vector3(100,-100,0));
            var beyond=add("beyond",new Vector3(-251,-100,0));
            var deep=add("deep",new Vector3(-50,ocean.SeaLevel-351-device.transform.position.y,0));
            var dry=add("dry",new Vector3(-50,500,0));
            var disabled=add("disabled",new Vector3(-50,-100,0));disabled.enabled=false;
            int events=0;sensor.EchoReceived+=e=>events++;
            sensor.Advance(10);check(sensor.Echoes.Count==0,"Contact before wave arrival");
            float arrival=10+sensor.LastRoundTripSeconds*.4f;
            sensor.Advance(arrival-.001f);check(sensor.Echoes.Count==0,"Early contact");
            sensor.Advance(arrival+.001f);check(sensor.Echoes.Count==1 && events==1,"One echo/event per region");
            var echo=sensor.Echoes[0];check(echo.neralit && Mathf.Abs(echo.range-100)<.01f,"Horizontal distance / red classification");
            check(SonarSensor.Visibility(echo,arrival)>.99f,"Fresh brightness");
            check(SonarSensor.Visibility(echo,arrival+1.5f)<.2f,"Progressive fade");
            check(SonarSensor.Visibility(echo,arrival+3)==0,"Fade ends at next cycle");
            sensor.Advance(13);sensor.Advance(arrival+3.001f);
            check(sensor.Echoes.Count==1 && events==2,"Next ping refreshes instead of duplicating");
            check(SonarSensor.Visibility(sensor.Echoes[0],arrival+3.001f)>.99f,"Rebrightening");
            sensor.SetPower(false);check(sensor.Echoes.Count==0,"Power clears echoes");
            sensor.SetPower(true);sensor.fullCircle=true;sensor.Advance(20);sensor.Advance(21.34f);
            check(sensor.Echoes.Count==2,"360 includes rear; rejects outside/deep/dry/disabled");
            sensor.fullCircle=false;beyond.transform.position=device.transform.position+new Vector3(-250,-100,0);
            sensor.ResetReadings();sensor.Advance(30);sensor.Advance(31.334f);
            check(sensor.Echoes.Count==2,"250 m inclusive boundary");
            beyond.transform.position+=Vector3.left;sensor.ResetReadings();sensor.Advance(40);sensor.Advance(41.334f);
            check(sensor.Echoes.Count==1,"251 m excluded");
            deep.transform.position=new Vector3(device.transform.position.x-50,ocean.SeaLevel-350,device.transform.position.z);
            sensor.ResetReadings();sensor.Advance(50);sensor.Advance(51.334f);
            check(sensor.Echoes.Count==2,"350 m depth inclusive");
            source.enabled=false;sensor.Advance(52);check(!sensor.IsOnline && sensor.Echoes.Count==0,"Offline source clears contacts");
            return "NERALIT SONAR PASS: "+checks+" checks (wave timing, grouping, fade, repeat, sector, range/depth boundaries, power/offline).";
        }
        finally{UnityEngine.Object.DestroyImmediate(root);}
    }
}
