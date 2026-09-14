using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using Odysseyus.Ecology;
using Object=UnityEngine.Object;

public static class EcologyRenderingTrialBuilder
{
    const string ScenePath="Assets/Scenes/Odysseyus_Ecology_RenderingTrial.unity";
    const string Folder="Assets/Ship/RenderingTrial";
    [MenuItem("Tools/Odysseyus/Rendering Trial/1 Prepare")]
    static void Prepare(){
        var scene=SceneManager.GetActiveScene();if(EditorApplication.isPlaying||scene.path!="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity"||scene.isDirty)throw new Exception("Open saved v02 first");
        if(File.Exists(ScenePath))throw new Exception("Trial already exists; open it rather than overwrite");
        Directory.CreateDirectory(Folder);Directory.CreateDirectory("MapPreviews/RenderingTrial");AssetDatabase.Refresh();
        EditorSceneManager.SaveScene(scene,ScenePath,true);EditorSceneManager.OpenScene(ScenePath);
        var view=JsonUtility.FromJson<EcologyBenchmark.Views>(File.ReadAllText("MapPreviews/Optimization/Views.json")).items[1];
        var sources=new[]{"11 Lower rock ecology","12 Bush life gardens"}.Select(GameObject.Find).SelectMany(g=>g.GetComponentsInChildren<LODGroup>()).Where(g=>g.transform.position.y<-150&&Vector2.Distance(new Vector2(g.transform.position.x,g.transform.position.z),new Vector2(view.focus.x,view.focus.z))<32).OrderBy(g=>g.name).ThenBy(g=>g.transform.position.x).ToArray();
        var data=new List<(Mesh mesh,Material[] mats,Matrix4x4 matrix,Vector3 position,Quaternion rotation,Vector3 scale)>();
        foreach(var group in sources){var r=group.GetLODs()[0].renderers.Single();var t=r.transform;data.Add((r.GetComponent<MeshFilter>().sharedMesh,r.sharedMaterials,t.localToWorldMatrix,t.position,t.rotation,t.lossyScale));}
        foreach(string name in new[]{"09 Upper shelf ecology","11 Lower rock ecology","12 Bush life gardens"})GameObject.Find(name).SetActive(false);
        var culler=Object.FindFirstObjectByType<EcologyDistanceCulling>();if(culler)culler.enabled=false;
        // Identical background for every method; distance LOD stays fixed in this trial.
        foreach(var g in GameObject.Find("07 Procedural rock landscape").GetComponentsInChildren<LODGroup>())g.ForceLOD(0);
        foreach(var c in Object.FindObjectsByType<Camera>(FindObjectsSortMode.None)){c.enabled=false;if(c.CompareTag("MainCamera"))c.tag="Untagged";}
        foreach(var light in Object.FindObjectsByType<Light>(FindObjectsSortMode.None))light.enabled=false;
        var root=new GameObject("ECOLOGY RENDERING TRIAL");var test=root.AddComponent<EcologyRenderingTrial>();test.focus=view.focus;test.count=data.Count;
        test.exactRoot=new GameObject("Objects exact transforms");test.exactRoot.transform.SetParent(root.transform);test.uprightRoot=new GameObject("Objects upright transforms");test.uprightRoot.transform.SetParent(root.transform);
        var cameraObject=new GameObject("Trial Camera");cameraObject.transform.SetParent(root.transform);test.testCamera=cameraObject.AddComponent<Camera>();test.testCamera.tag="MainCamera";test.testCamera.fieldOfView=60;test.testCamera.nearClipPlane=.05f;test.testCamera.farClipPlane=100;test.testCamera.allowHDR=true;
        test.testCamera.transform.position=view.position;test.testCamera.transform.LookAt(view.focus);
        var target=new RenderTexture(1280,720,24){name="Rendering Trial 720p"};AssetDatabase.CreateAsset(target,Folder+"/Target.renderTexture");test.testCamera.targetTexture=target;
        var torch=cameraObject.AddComponent<Light>();torch.type=LightType.Spot;torch.range=55;torch.intensity=450;torch.spotAngle=110;torch.shadows=LightShadows.Soft;
        RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.03f,.04f,.05f);RenderSettings.ambientIntensity=.15f;
        var materials=new Dictionary<Material,Material>();
        Material Copy(Material src){if(materials.TryGetValue(src,out var m))return m;m=new Material(src){enableInstancing=true};AssetDatabase.CreateAsset(m,Folder+"/Material_"+materials.Count+".mat");materials.Add(src,m);return m;}
        var batches=new List<EcologyRenderingTrial.Batch>();var prototypes=new List<TreePrototype>();var trees=new List<TreeInstance>();float maxTilt=0,maxXZ=0;
        var terrainData=new TerrainData{heightmapResolution=33,size=new Vector3(256,400,256)};AssetDatabase.CreateAsset(terrainData,Folder+"/Trees.asset");
        var terrainObject=Terrain.CreateTerrainGameObject(terrainData);terrainObject.name="Terrain tree backend";terrainObject.transform.SetParent(root.transform);terrainObject.transform.position=new Vector3(-128,-350,-128);Object.DestroyImmediate(terrainObject.GetComponent<TerrainCollider>());
        test.treeTerrain=terrainObject.GetComponent<Terrain>();test.treeTerrain.drawHeightmap=false;test.treeTerrain.treeDistance=500;test.treeTerrain.treeBillboardDistance=500;test.treeTerrain.treeMaximumFullLODCount=10000;
        foreach(var group in data.GroupBy(d=>d.mesh)){
            var first=group.First();var mats=first.mats.Select(Copy).ToArray();var exact=new List<Matrix4x4>();var upright=new List<Matrix4x4>();var bounds=new Bounds(first.position,Vector3.zero);
            var prefab=new GameObject("Tree prototype "+prototypes.Count);var child=new GameObject("LOD0");child.transform.SetParent(prefab.transform);child.AddComponent<MeshFilter>().sharedMesh=first.mesh;var mr=child.AddComponent<MeshRenderer>();mr.sharedMaterials=mats;mr.shadowCastingMode=ShadowCastingMode.Off;mr.lightProbeUsage=LightProbeUsage.Off;mr.reflectionProbeUsage=ReflectionProbeUsage.Off;var lod=prefab.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.00001f,new Renderer[]{mr})});lod.RecalculateBounds();
            var asset=PrefabUtility.SaveAsPrefabAsset(prefab,Folder+"/Prototype_"+prototypes.Count+".prefab");Object.DestroyImmediate(prefab);int prototype=prototypes.Count;prototypes.Add(new TreePrototype{prefab=asset,bendFactor=0});
            foreach(var d in group){
                float yaw=d.rotation.eulerAngles.y,width=(d.scale.x+d.scale.z)*.5f;var scale=new Vector3(width,d.scale.y,width);var rotation=Quaternion.Euler(0,yaw,0);var common=Matrix4x4.TRS(d.position,rotation,scale);exact.Add(d.matrix);upright.Add(common);
                maxTilt=Mathf.Max(maxTilt,Vector3.Angle(d.rotation*Vector3.up,Vector3.up));maxXZ=Mathf.Max(maxXZ,Mathf.Abs(d.scale.x-d.scale.z));
                for(int variant=0;variant<2;variant++){var go=new GameObject(first.mesh.name);go.transform.SetParent((variant==0?test.exactRoot:test.uprightRoot).transform);go.transform.SetPositionAndRotation(d.position,variant==0?d.rotation:rotation);go.transform.localScale=variant==0?d.scale:scale;go.AddComponent<MeshFilter>().sharedMesh=first.mesh;var r=go.AddComponent<MeshRenderer>();r.sharedMaterials=mats;r.shadowCastingMode=ShadowCastingMode.Off;r.lightProbeUsage=LightProbeUsage.Off;r.reflectionProbeUsage=ReflectionProbeUsage.Off;bounds.Encapsulate(r.bounds);}
                var local=d.position-terrainObject.transform.position;trees.Add(new TreeInstance{position=new Vector3(local.x/256,local.y/400,local.z/256),prototypeIndex=prototype,widthScale=width,heightScale=d.scale.y,rotation=yaw*Mathf.Deg2Rad,color=Color.white,lightmapColor=Color.white});
            }
            batches.Add(new EcologyRenderingTrial.Batch{mesh=first.mesh,materials=mats,exact=exact.ToArray(),upright=upright.ToArray(),bounds=bounds});
        }
        terrainData.treePrototypes=prototypes.ToArray();terrainData.SetTreeInstances(trees.ToArray(),false);test.treeTerrain.Flush();test.batches=batches.ToArray();test.SetMode(0);test.runOnPlay=true;
        var positions=terrainData.treeInstances;float error=0;for(int i=0;i<positions.Length;i++)error=Mathf.Max(error,Vector3.Distance(Vector3.Scale(positions[i].position,terrainData.size)+terrainObject.transform.position,Vector3.Scale(trees[i].position,terrainData.size)+terrainObject.transform.position));
        File.WriteAllText("MapPreviews/RenderingTrial/Setup.txt",$"{data.Count} instances, {batches.Count} shared prototypes; LOD0 meshes and cloned shared materials identical across backends. Fixed rock background. Terrain position roundtrip max {error}m. Original pose max tilt {maxTilt}deg, max X/Z scale difference {maxXZ}. Exact pair retains full transforms. Upright trio uses yaw and shared X/Z width. No tree colliders. v02 was copied without modification.\n");
        AssetDatabase.SaveAssets();EditorSceneManager.SaveScene(SceneManager.GetActiveScene());Selection.activeGameObject=root;
    }
    [MenuItem("Tools/Odysseyus/Rendering Trial/2 Run")]
    static void Run(){if(EditorApplication.isPlaying||SceneManager.GetActiveScene().path!=ScenePath)throw new Exception("Open trial scene in Edit Mode");EditorApplication.ExecuteMenuItem("Window/General/Game");EditorApplication.isPlaying=true;}
}
