using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEngine.Rendering;
using Unity.Profiling;

namespace Odysseyus.Ecology
{
    public class EcologyRenderingTrial:MonoBehaviour
    {
        [Serializable] public class Batch {public Mesh mesh;public Material[] materials;public Matrix4x4[] exact,upright;public Bounds bounds;}
        public Batch[] batches;
        public GameObject exactRoot,uprightRoot;
        public Terrain treeTerrain;
        public Camera testCamera;
        public Vector3 focus;
        public bool runOnPlay;
        [Range(0,4)] public int previewMode;
        public string outputFolder="MapPreviews/RenderingTrial";
        public int count;
        static readonly string[] Names={"ObjectsExact","InstancedExact","ObjectsUpright","TerrainTrees","InstancedUpright"};
        readonly List<double> frames=new List<double>();
        ProfilerRecorder triangleRecorder;
        int step,frame,lastMode=-1;long triangles;bool running;
        int[] order={0,1,2,3,4,4,3,2,1,0};
        void Start(){
            running=runOnPlay;if(!running){SetMode(previewMode);return;}
            Directory.CreateDirectory(outputFolder);File.WriteAllText(outputFolder+"/Results.csv","mode,view,round,count,median_ms,p95_ms,triangles\n");
            File.WriteAllText(outputFolder+"/Progress.txt","RUNNING");
            triangleRecorder=ProfilerRecorder.StartNew(ProfilerCategory.Render,"Triangles Count",1);
            Application.runInBackground=true;QualitySettings.vSyncCount=0;Application.targetFrameRate=-1;SetStep();
        }
        public void SetMode(int mode){
            previewMode=mode;lastMode=mode;exactRoot.SetActive(mode==0);uprightRoot.SetActive(mode==2);
            treeTerrain.drawTreesAndFoliage=mode==3;treeTerrain.enabled=mode==3;
        }
        void SetStep(){
            int mode=order[step%10],view=step/10;
            SetMode(mode);testCamera.transform.position=focus+(view==0?new Vector3(7,7,-11):new Vector3(14,16,-30));testCamera.transform.LookAt(focus);
            frame=0;triangles=0;frames.Clear();
            File.WriteAllText(outputFolder+"/Progress.txt",$"{step+1}/20 {Names[mode]} view {view}");
        }
        void Update(){
            if(!testCamera)return;
            if(lastMode!=previewMode)SetMode(previewMode);
            if(previewMode==1||previewMode==4)foreach(var batch in batches){
                var matrices=previewMode==1?batch.exact:batch.upright;
                for(int sub=0;sub<batch.mesh.subMeshCount;sub++){
                    var p=new RenderParams(batch.materials[sub]){camera=testCamera,worldBounds=batch.bounds,shadowCastingMode=ShadowCastingMode.Off,receiveShadows=true,lightProbeUsage=LightProbeUsage.Off,reflectionProbeUsage=ReflectionProbeUsage.Off};
                    for(int start=0;start<matrices.Length;start+=500)Graphics.RenderMeshInstanced(p,batch.mesh,sub,matrices,Math.Min(500,matrices.Length-start),start);
                }
            }
            if(!running)return;
            frame++;if(frame>60){frames.Add(Time.unscaledDeltaTime*1000);if(triangleRecorder.Valid)triangles+=triangleRecorder.LastValue;}
            if(frame<160)return;
            int mode=order[step%10],view=step/10,round=step%10<5?1:2;
            var sorted=frames.OrderBy(v=>v).ToArray();
            File.AppendAllText(outputFolder+"/Results.csv",string.Format(CultureInfo.InvariantCulture,"{0},{1},{2},{3},{4:F3},{5:F3},{6}\n",Names[mode],view,round,count,sorted[sorted.Length/2],sorted[(int)(sorted.Length*.95)],triangles/frames.Count));
            if(round==1)Capture(Names[mode]+"_"+view);
            step++;if(step<20){SetStep();return;}
            running=false;triangleRecorder.Dispose();File.WriteAllText(outputFolder+"/Progress.txt","COMPLETE");
            #if UNITY_EDITOR
            UnityEditor.EditorApplication.delayCall+=()=>UnityEditor.EditorApplication.isPlaying=false;
            #endif
        }
        void Capture(string name){
            var previous=RenderTexture.active;RenderTexture.active=testCamera.targetTexture;
            var image=new Texture2D(1280,720,TextureFormat.RGB24,false);image.ReadPixels(new Rect(0,0,1280,720),0,0);image.Apply();File.WriteAllBytes(outputFolder+"/"+name+".png",image.EncodeToPNG());Destroy(image);RenderTexture.active=previous;
        }
        void OnDestroy(){triangleRecorder.Dispose();}
    }
}
