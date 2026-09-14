using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Unity.Profiling;
using Object=UnityEngine.Object;

[InitializeOnLoad]
public static class EcologyBenchmark
{
    [Serializable] public class View { public Vector3 position,focus; }
    [Serializable] public class Views { public View[] items; }
    static string Dir=>Path.GetFullPath("MapPreviews/Optimization");
    static Camera camera; static int frame,view,lastFrame=-1; static Views views;
    static readonly List<double> times=new List<double>();
    static ProfilerRecorder main,draw,tri;
    static long draws,triangles; static int samples;
    static EcologyBenchmark(){EditorApplication.playModeStateChanged+=State;}
    [MenuItem("Tools/Odysseyus/Optimization/1 Benchmark Before")]
    static void Before()=>Start("Before");
    [MenuItem("Tools/Odysseyus/Optimization/4 Benchmark After")]
    static void After()=>Start("After");
    static void Start(string label){
        if(EditorApplication.isPlaying||SceneManager.GetActiveScene().path!="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity")throw new Exception("Open v02 in Edit Mode");
        Directory.CreateDirectory(Dir);
        if(label=="Before"){
            var scene=SceneManager.GetActiveScene();EditorSceneManager.SaveScene(scene);
            var backup=AssetDatabase.GenerateUniqueAssetPath("Assets/Scenes/BeforeEcologyOptimization.unity");EditorSceneManager.SaveScene(scene,backup,true);
            File.WriteAllText(Dir+"/Backup.txt",backup);
            var bushes=GameObject.Find("12 Bush life gardens").transform.Cast<Transform>().ToArray();
            views=new Views{items=new View[2]};
            for(int i=0;i<2;i++){
                bool upper=i==0;var options=bushes.Where(t=>t.name.Contains(upper?"Upper_":"Lower_")&&Mathf.Abs(t.position.x)<45&&Mathf.Abs(t.position.z)<90).ToArray();
                var focus=options.OrderByDescending(t=>options.Count(q=>Vector3.Distance(q.position,t.position)<8)).First().position+Vector3.up;
                var p=focus+new Vector3(7,7,-11);using(var surface=new LowerGardenGenerator.Surface(upper)){if(surface.Hit(p.x,p.z,out var h))p.y=Mathf.Max(p.y,h.point.y+3);}
                views.items[i]=new View{position=p,focus=focus};
            }File.WriteAllText(Dir+"/Views.json",JsonUtility.ToJson(views,true));
        }
        File.WriteAllText(Dir+"/"+label+".txt","Editor Play Mode, 1280x720, identical views; frame time includes Editor overhead.\n");
        SessionState.SetString("EcologyBenchmark",label);EditorApplication.isPlaying=true;
    }
    static void State(PlayModeStateChange state){
        if(state==PlayModeStateChange.EnteredPlayMode&&SessionState.GetString("EcologyBenchmark","")!=""){
            views=JsonUtility.FromJson<Views>(File.ReadAllText(Dir+"/Views.json"));
            foreach(var c in Object.FindObjectsByType<Camera>(FindObjectsSortMode.None)){c.enabled=false;if(c.CompareTag("MainCamera"))c.tag="Untagged";}
            camera=new GameObject("Benchmark Camera").AddComponent<Camera>();camera.tag="MainCamera";camera.fieldOfView=60;camera.nearClipPlane=.05f;camera.farClipPlane=150;camera.allowHDR=true;
            camera.targetTexture=new RenderTexture(1280,720,24);camera.targetTexture.Create();
            foreach(var l in Object.FindObjectsByType<Light>(FindObjectsSortMode.None))l.enabled=false;
            var torch=camera.gameObject.AddComponent<Light>();torch.type=LightType.Spot;torch.range=55;torch.intensity=450;torch.spotAngle=110;torch.shadows=LightShadows.Soft;
            RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;RenderSettings.ambientLight=new Color(.03f,.04f,.05f);RenderSettings.ambientIntensity=.15f;
            QualitySettings.vSyncCount=0;Application.targetFrameRate=-1;Application.runInBackground=true;
            main=ProfilerRecorder.StartNew(ProfilerCategory.Internal,"Main Thread",1);
            draw=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Draw Calls Count",1);
            tri=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Triangles Count",1);
            frame=0;view=0;lastFrame=-1;times.Clear();samples=0;draws=triangles=0;SetView();EditorApplication.update+=Tick;
        }
        if(state==PlayModeStateChange.ExitingPlayMode){EditorApplication.update-=Tick;main.Dispose();draw.Dispose();tri.Dispose();SessionState.EraseString("EcologyBenchmark");}
    }
    static void SetView(){camera.transform.position=views.items[view].position;camera.transform.LookAt(views.items[view].focus);}
    static void Tick(){
        if(!camera||!EditorApplication.isPlaying||Time.frameCount==lastFrame)return;lastFrame=Time.frameCount;frame++;
        if(frame>45){times.Add(Time.unscaledDeltaTime*1000);if(draw.Valid)draws+=draw.LastValue;if(tri.Valid)triangles+=tri.LastValue;samples++;}
        if(frame<125)return;
        var label=SessionState.GetString("EcologyBenchmark","");var sorted=times.OrderBy(x=>x).ToArray();
        File.AppendAllText(Dir+"/"+label+".txt",$"{(view==0?"Upper":"Lower")}: median {sorted[sorted.Length/2]:F2} ms; p95 {sorted[(int)(sorted.Length*.95)]:F2} ms; draws {(draw.Valid?draws/samples:-1)}; triangles {(tri.Valid?triangles/samples:-1)}; main last {(main.Valid?main.LastValue/1000000.0:-1):F2} ms\n");
        var previous=RenderTexture.active;RenderTexture.active=camera.targetTexture;var tex=new Texture2D(1280,720,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,1280,720),0,0);tex.Apply();File.WriteAllBytes(Dir+$"/{label}_{view}.png",tex.EncodeToPNG());Object.DestroyImmediate(tex);RenderTexture.active=previous;
        view++;if(view==2){File.AppendAllText(Dir+"/"+label+".txt","COMPLETE\n");EditorApplication.isPlaying=false;return;}
        frame=0;times.Clear();samples=0;draws=triangles=0;SetView();
    }
}
