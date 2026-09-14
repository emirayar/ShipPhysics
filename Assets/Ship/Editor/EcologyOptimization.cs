using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using Odysseyus.Ecology;
using Object=UnityEngine.Object;

public static class EcologyOptimization
{
    const string Folder="Assets/Ship/EcologyOptimization";
    static string Dir=>Path.GetFullPath("MapPreviews/Optimization");
    static void Guard(){if(EditorApplication.isPlaying||SceneManager.GetActiveScene().path!="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity")throw new Exception("Open v02 in Edit Mode");Directory.CreateDirectory(Dir);}
    [MenuItem("Tools/Odysseyus/Optimization/2 Reduce Habitat Density")]
    public static void Density(){
        Guard();if(GameObject.Find("Ecology optimization v1"))throw new Exception("Already optimized; restore backup before repeating density reduction.");
        var upper=AssetDatabase.LoadAssetAtPath<ShelfLifeSettings>("Assets/Ship/UpperShelfLife/UpperShelfEcology.asset");
        upper.cellSize=1.35f;upper.density=.85f;upper.barrenThreshold=.29f;upper.maximumPerChunk=100;upper.visibleDistance=65;EditorUtility.SetDirty(upper);
        var lower=AssetDatabase.LoadAssetAtPath<LowerGardenSettings>("Assets/Ship/LowerGardenLife/Settings.asset");lower.cellSize=1.3f;lower.density=.75f;lower.barrenThreshold=.30f;lower.maximumColonies=2000;lower.scaleRange=new Vector2(.65f,1.85f);EditorUtility.SetDirty(lower);
        var bush=AssetDatabase.LoadAssetAtPath<BushLifeSettings>("Assets/Ship/BushLife/Settings.asset");bush.spacing=4.2f;bush.upperLimit=280;bush.lowerLimit=550;bush.largeChance=.08f;bush.normalScale=new Vector2(.65f,1.35f);bush.largeScale=new Vector2(1.5f,2.1f);EditorUtility.SetDirty(bush);
        var report=new StringBuilder();
        foreach(string name in new[]{"11 Lower rock ecology","12 Bush life gardens"}){
            var root=GameObject.Find(name);var items=root.transform.Cast<Transform>().Where(t=>t.GetComponent<LODGroup>()).ToArray();int kept=0,dense=0;
            foreach(var t in items){
                var p=t.position;float patch=ShelfHabitat.Noise(p.x/22,p.z/22,441,7);bool isBush=name.StartsWith("12");bool isDense=t.name.EndsWith("04");
                float probability=Mathf.Lerp(.10f,isBush?.66f:.82f,Mathf.SmoothStep(0,1,Mathf.InverseLerp(.30f,.70f,patch)));
                if(isDense)probability*=.35f;
                float random=ShelfHabitat.Random(Mathf.RoundToInt(p.x*100),Mathf.RoundToInt(p.z*100),442,isBush?2:3);
                if(random>probability){Object.DestroyImmediate(t.gameObject);continue;}
                float limit=isDense?1.8f:2.1f;if(t.localScale.y>limit)t.localScale*=limit/t.localScale.y;
                kept++;if(isDense)dense++;
            }report.AppendLine($"{name}: {items.Length} -> {kept}, dense bushes {dense}");
        }
        AssetDatabase.SaveAssets();UpperShelfLifeGenerator.Generate();
        new GameObject("Ecology optimization v1");EditorSceneManager.SaveScene(SceneManager.GetActiveScene());File.WriteAllText(Dir+"/Density.txt",report.ToString());
    }
    public static void ConfigureLifeLODs(GameObject root){
        foreach(var group in root.GetComponentsInChildren<LODGroup>()){
            var lods=group.GetLODs();if(lods.Length!=2)continue;
            lods[0].screenRelativeTransitionHeight=.16f;lods[1].screenRelativeTransitionHeight=.025f;group.SetLODs(lods);
            foreach(var r in group.GetComponentsInChildren<Renderer>()){r.shadowCastingMode=ShadowCastingMode.Off;r.lightProbeUsage=LightProbeUsage.Off;r.reflectionProbeUsage=ReflectionProbeUsage.Off;}
        }
        RefreshCulling();
    }
    public static void RefreshCulling(){
        var manager=Object.FindFirstObjectByType<EcologyDistanceCulling>();if(!manager)return;
        manager.rocks=GameObject.Find("07 Procedural rock landscape").GetComponentsInChildren<LODGroup>();
        manager.life=new[]{"11 Lower rock ecology","12 Bush life gardens"}.Select(GameObject.Find).Where(g=>g).SelectMany(g=>g.GetComponentsInChildren<LODGroup>()).ToArray();EditorUtility.SetDirty(manager);
    }
    [MenuItem("Tools/Odysseyus/Optimization/5 Verify")]
    public static void Verify(){
        Guard();var shells=GameObject.Find(EcologyExpansion.ShellRoot).GetComponentsInChildren<CrustShell>();
        var rocks=GameObject.Find("07 Procedural rock landscape").GetComponentsInChildren<LODGroup>();long triangles=0;
        foreach(var shell in shells){
            int index=int.Parse(shell.name.Split(' ').Last());var original=AssetDatabase.LoadAssetAtPath<Mesh>($"Assets/Ship/BushLife/Shells/Shell_{index}.asset");
            var rendered=shell.GetComponent<MeshFilter>().sharedMesh;var source=original.triangles;int top=(source.Length-shell.boundaryEdges*6)/2;
            if(!rendered.vertices.SequenceEqual(original.vertices)||!rendered.triangles.SequenceEqual(source.Take(top).Concat(source.Skip(top*2))))throw new Exception("Exposed shell geometry changed "+index);
            var edges=new Dictionary<ulong,int>();for(int i=0;i<source.Length;i+=3)for(int j=0;j<3;j++){int a=source[i+j],b=source[i+(j+1)%3];ulong key=((ulong)(uint)Math.Min(a,b)<<32)|(uint)Math.Max(a,b);edges.TryGetValue(key,out int n);edges[key]=n+1;}
            if(edges.Values.Any(n=>n!=2))throw new Exception("Open source shell "+index);
            var renderer=shell.GetComponent<Renderer>();var host=rocks.Where(g=>g.GetLODs()[0].renderers.Contains(renderer)).ToArray();
            if(host.Length!=1||host[0].GetLODs()[1].renderers.Contains(renderer))throw new Exception("Shell LOD ownership "+index);triangles+=rendered.triangles.Length/3;
        }
        var bushes=GameObject.Find("12 Bush life gardens").transform.Cast<Transform>().ToArray();
        foreach(bool upper in new[]{true,false})using(var surface=new LowerGardenGenerator.Surface(upper))foreach(var t in bushes.Where(t=>t.name.Contains(upper?"Upper_":"Lower_")))
            if(!surface.Hit(t.position.x,t.position.z,out var hit)||Mathf.Abs(hit.point.y-t.position.y)>.06f)throw new Exception("Unsupported bush "+t.name);
        var manager=Object.FindFirstObjectByType<EcologyDistanceCulling>();
        if(!manager||manager.rocks.Length!=rocks.Length||manager.life.Any(g=>!g)||manager.rocks.Any(g=>!g))throw new Exception("Stale culling bindings");
        if(manager.life.Any(g=>g.GetComponentsInChildren<Collider>().Length>0))throw new Exception("Decorative collider");
        if(manager.life.SelectMany(g=>g.GetComponentsInChildren<Renderer>()).Any(r=>r.shadowCastingMode!=ShadowCastingMode.Off||r.forceRenderingOff))throw new Exception("Unexpected renderer state after Play Mode");
        int crystals=GameObject.Find("11 Lower rock ecology").GetComponentsInChildren<MeshRenderer>().Count(r=>r.name.StartsWith("Rose Neralit"));if(crystals!=48)throw new Exception("Mineral count changed");
        EditorSceneManager.SaveScene(SceneManager.GetActiveScene());
        File.WriteAllText(Dir+"/Validation.txt",$"PASS: {shells.Length} watertight source shells; exposed top vertices and all sidewall triangles preserved exactly ({triangles} rendered triangles); one synchronized host LOD per shell. {bushes.Length} bush anchors supported. {manager.rocks.Length} rock and {manager.life.Length} life culling bindings valid; no new decoration colliders; visibility restored after Play Mode. 48 Neralit crystals retained. Saved v02.\n");
    }
    [MenuItem("Tools/Odysseyus/Optimization/3 Optimize Renderers")]
    public static void Renderers(){
        Guard();Directory.CreateDirectory(Folder+"/Shells");AssetDatabase.Refresh();
        var landscape=GameObject.Find("07 Procedural rock landscape");var rocks=landscape.GetComponentsInChildren<LODGroup>().OrderBy(l=>l.transform.position.x).ThenBy(l=>l.transform.position.z).ToArray();
        var shells=GameObject.Find(EcologyExpansion.ShellRoot).GetComponentsInChildren<CrustShell>().OrderBy(s=>int.Parse(s.name.Split(' ').Last())).ToArray();
        var rng=new System.Random(914450);var hosts=new List<LODGroup>();
        foreach(var rock in rocks){float y=rock.transform.position.y;if(y<=-110&&y>-160)continue;if(rng.NextDouble()>.90)continue;hosts.Add(rock);}
        if(hosts.Count!=shells.Length)throw new Exception($"Shell host replay mismatch: {hosts.Count}/{shells.Length}");
        // Validate the replay before changing any references.
        for(int i=0;i<shells.Length;i++){
            var bounds=hosts[i].GetLODs()[0].renderers[0].bounds;bounds.Expand(.5f);var shellBounds=shells[i].GetComponent<Renderer>().bounds;
            if(!bounds.Contains(shellBounds.min)||!bounds.Contains(shellBounds.max))throw new Exception("Shell host bounds mismatch "+i);
        }
        long original=0,optimized=0;
        for(int i=0;i<shells.Length;i++){
            var filter=shells[i].GetComponent<MeshFilter>();var src=AssetDatabase.LoadAssetAtPath<Mesh>($"Assets/Ship/BushLife/Shells/Shell_{i}.asset");
            var tris=src.triangles;int topIndices=(tris.Length-shells[i].boundaryEdges*6)/2;
            if(topIndices<3||topIndices%3!=0)throw new Exception("Invalid shell layout");
            // The bottom cap lies inside its host rock. Retain source closed meshes;
            // the rendering copy needs the exposed top and all raised sidewalls only.
            var mesh=Object.Instantiate(src);mesh.name=src.name+" exposed surface";
            mesh.triangles=tris.Take(topIndices).Concat(tris.Skip(topIndices*2)).ToArray();mesh.RecalculateBounds();
            string path=$"{Folder}/Shells/Exposed_{i}.asset";var old=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if(old){EditorUtility.CopySerialized(mesh,old);Object.DestroyImmediate(mesh);mesh=old;}else AssetDatabase.CreateAsset(mesh,path);
            filter.sharedMesh=mesh;original+=tris.Length/3;optimized+=mesh.triangles.Length/3;
            var r=filter.GetComponent<Renderer>();r.shadowCastingMode=ShadowCastingMode.Off;
            var lods=hosts[i].GetLODs();lods[0].renderers=new[]{lods[0].renderers[0],r};hosts[i].SetLODs(lods);
        }
        foreach(var group in rocks){var lods=group.GetLODs();lods[0].screenRelativeTransitionHeight=.07f;lods[1].screenRelativeTransitionHeight=.004f;group.SetLODs(lods);group.RecalculateBounds();}
        int life=0;
        foreach(string name in new[]{"11 Lower rock ecology","12 Bush life gardens"})foreach(var group in GameObject.Find(name).GetComponentsInChildren<LODGroup>()){
            var lods=group.GetLODs();lods[0].screenRelativeTransitionHeight=.16f;lods[1].screenRelativeTransitionHeight=.025f;group.SetLODs(lods);group.RecalculateBounds();
            foreach(var r in group.GetComponentsInChildren<Renderer>()){r.shadowCastingMode=ShadowCastingMode.Off;r.lightProbeUsage=LightProbeUsage.Off;r.reflectionProbeUsage=ReflectionProbeUsage.Off;}life++;
        }
        foreach(var chunk in Object.FindObjectsByType<ShelfLifeChunk>(FindObjectsSortMode.None))chunk.visibleDistance=65;
        // Shared materials already use the project's GPU Resident Drawer. Avoid
        // material clones or giant combined world meshes that would defeat culling.
        RefreshCulling();AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());EditorSceneManager.SaveScene(SceneManager.GetActiveScene());
        File.WriteAllText(Dir+"/Renderers.txt",$"PASS: {shells.Length} shells paired with host LOD0; rock LOD0 .008 -> .07. Exposed shell triangles {original} -> {optimized}. Closed source assets preserved. {life} life LODGroups .16/.025, shadows disabled. Upper chunks culled at 65m.\n");
    }
}
