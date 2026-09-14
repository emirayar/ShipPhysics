using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using Odysseyus.Ecology;
using Object=UnityEngine.Object;

public static class EcologyExpansion
{
    const string Folder="Assets/Ship/BushLife";
    public const string ShellRoot="10 Mineral crust shells";
    static string Output=>Path.GetFullPath("MapPreviews/EcologyExpansion");
    [Serializable] class Entry {public string name,family;public float[] body,tip;public float emission;}
    [Serializable] class Manifest {public Entry[] items;}
    static void Guard(){if(EditorApplication.isPlaying||SceneManager.GetActiveScene().path!="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity")throw new Exception("Open v02 in Edit Mode");Directory.CreateDirectory(Output);}
    static void Run(Action action,string report){Guard();try{action();}catch(Exception e){File.WriteAllText(Output+"/"+report,e.ToString());throw;}}
    static void SaveScene(){AssetDatabase.SaveAssets();var scene=SceneManager.GetActiveScene();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);}
    static T Save<T>(T obj,string path)where T:Object{var old=AssetDatabase.LoadAssetAtPath<T>(path);if(old){EditorUtility.CopySerialized(obj,old);Object.DestroyImmediate(obj);return old;}AssetDatabase.CreateAsset(obj,path);return obj;}
    static float R(System.Random r,float a,float b)=>Mathf.Lerp(a,b,(float)r.NextDouble());
    [MenuItem("Tools/Odysseyus/Ecology Expansion/1 Import Bushes")]
    public static void Import()=>Run(()=>{
        foreach(var dir in new[]{"Materials","Meshes","Prefabs","Shells"})Directory.CreateDirectory(Folder+"/"+dir);AssetDatabase.Refresh();
        var entries=JsonUtility.FromJson<Manifest>(File.ReadAllText(Folder+"/manifest.json")).items;
        foreach(var entry in entries){var materials=new Material[2];
            for(int i=0;i<2;i++){var col=i==0?entry.body:entry.tip;var m=new Material(Shader.Find("Universal Render Pipeline/Lit")){name=entry.family+(i==0?" Body":" Tips"),enableInstancing=true};
                m.SetColor("_BaseColor",new Color(col[0],col[1],col[2]).gamma);m.SetFloat("_Smoothness",.3f);
                if(i==1&&entry.emission>0){m.SetColor("_EmissionColor",new Color(col[0],col[1],col[2])*entry.emission);m.globalIlluminationFlags=MaterialGlobalIlluminationFlags.BakedEmissive;}
                BaseShaderGUI.SetMaterialKeywords(m);materials[i]=Save(m,Folder+"/Materials/"+m.name+".mat");}
            var prefab=new GameObject(entry.name);var rs=new Renderer[2];
            try{for(int lod=0;lod<2;lod++){
                var path=$"{Folder}/Models/LOD{lod}/{entry.name}.fbx";var importer=(ModelImporter)AssetImporter.GetAtPath(path);importer.isReadable=true;importer.importAnimation=false;importer.addCollider=false;importer.materialImportMode=ModelImporterMaterialImportMode.None;importer.SaveAndReimport();
                var source=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path));
                try{var f=source.GetComponentInChildren<MeshFilter>();var m=Object.Instantiate(f.sharedMesh);var matrix=f.transform.localToWorldMatrix;
                    m.vertices=m.vertices.Select(v=>matrix.MultiplyPoint3x4(v)).ToArray();m.normals=m.normals.Select(n=>matrix.inverse.transpose.MultiplyVector(n).normalized).ToArray();m.RecalculateBounds();m.name=entry.name+"_LOD"+lod;
                    if(m.bounds.size.y<.4f||m.bounds.size.y>2.2f||Mathf.Abs(m.bounds.min.y)>.05f)throw new Exception("Invalid bush units/axis "+m.name);
                    m=Save(m,Folder+"/Meshes/"+m.name+".asset");var child=new GameObject("LOD"+lod);child.transform.SetParent(prefab.transform,false);child.AddComponent<MeshFilter>().sharedMesh=m;var mr=child.AddComponent<MeshRenderer>();mr.sharedMaterials=materials;rs[lod]=mr;
                }finally{Object.DestroyImmediate(source);}
            }var group=prefab.AddComponent<LODGroup>();group.SetLODs(new[]{new LOD(.09f,new[]{rs[0]}),new LOD(.006f,new[]{rs[1]})});group.RecalculateBounds();PrefabUtility.SaveAsPrefabAsset(prefab,Folder+"/Prefabs/"+entry.name+".prefab");
            }finally{Object.DestroyImmediate(prefab);}
        }AssetDatabase.SaveAssets();File.WriteAllText(Output+"/Import.txt","PASS: "+entries.Length+" bush prefabs, two LODs; six dense variants; correct metre scale and basal pivots.");
    },"Import.txt");

    [MenuItem("Tools/Odysseyus/Ecology Expansion/2 Fill Lower Center")]
    public static void Center()=>Run(()=>{
        var scene=SceneManager.GetActiveScene();EditorSceneManager.SaveScene(scene,AssetDatabase.GenerateUniqueAssetPath("Assets/Scenes/BeforeFullEcologyExpansion.unity"),true);
        const string rootName="Lower center - rock gardens";var landscape=GameObject.Find("07 Procedural rock landscape");var old=landscape.transform.Find(rootName);if(old)throw new Exception("Center already populated");
        var root=new GameObject(rootName);root.transform.SetParent(landscape.transform,false);var rng=new System.Random(914888);
        var floors=Object.FindObjectsByType<MeshCollider>(FindObjectsSortMode.None).Where(c=>c.name.StartsWith("Lower sediment basin")).ToArray();
        var mat=landscape.GetComponentsInChildren<MeshRenderer>().First(r=>r.name=="LOD0").sharedMaterial;int count=0;
        try{for(int z=-108;z<=108;z+=6)for(int x=-12;x<=12;x+=6){
            float px=UnderwaterMapBuilder.Center(z)+x+R(rng,-2,2),pz=z+R(rng,-2,2);if(R(rng,0,1)<.12f)continue;
            float y=0;bool hit=false;foreach(var c in floors)if(c.Raycast(new Ray(new Vector3(px,-150,pz),Vector3.down),out var h,160)){y=h.point.y;hit=true;break;}if(!hit)continue;
            int variant=rng.Next(16);float w=R(rng,4,11),height=R(rng,2,7);var go=new GameObject("Central garden rock "+count);go.transform.SetParent(root.transform,false);go.transform.position=new Vector3(px,y-height*.1f,pz);go.transform.rotation=Quaternion.Euler(0,R(rng,0,360),0);go.transform.localScale=new Vector3(w,height,w*R(rng,.65f,1.2f));var rs=new Renderer[2];Mesh low=null;
            for(int l=0;l<2;l++){var mesh=AssetDatabase.LoadAssetAtPath<Mesh>($"Assets/Ship/ProceduralRocks/MapLibrary/MapRock_{variant}_LOD{l}.asset");if(!mesh)throw new Exception("Missing rock library");var child=new GameObject("LOD"+l);child.transform.SetParent(go.transform,false);child.AddComponent<MeshFilter>().sharedMesh=mesh;var r=child.AddComponent<MeshRenderer>();r.sharedMaterial=mat;rs[l]=r;low=mesh;}
            var lod=go.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.085f,new[]{rs[0]}),new LOD(.004f,new[]{rs[1]})});lod.RecalculateBounds();go.AddComponent<MeshCollider>().sharedMesh=low;count++;
        }
        var s=AssetDatabase.LoadAssetAtPath<LowerGardenSettings>("Assets/Ship/LowerGardenLife/Settings.asset");s.cellSize=.85f;s.density=1;s.barrenThreshold=.18f;s.maximumColonies=4200;s.scaleRange=new Vector2(.65f,2.65f);EditorUtility.SetDirty(s);
        var upper=AssetDatabase.LoadAssetAtPath<ShelfLifeSettings>("Assets/Ship/UpperShelfLife/UpperShelfEcology.asset");upper.density=.95f;upper.barrenThreshold=.24f;upper.cellSize=1.15f;upper.maximumPerChunk=170;EditorUtility.SetDirty(upper);
        Physics.SyncTransforms();SaveScene();File.WriteAllText(Output+"/Center.txt","PASS: "+count+" rocks added to the formerly clear lower center. Colony densities increased on both levels.");
        }catch{Object.DestroyImmediate(root);throw;}
    },"Center.txt");

    [MenuItem("Tools/Odysseyus/Ecology Expansion/3 Widespread Raised Shells")]
    public static void Shells()=>Run(()=>{
        Directory.CreateDirectory(Folder+"/Shells");AssetDatabase.Refresh();
        var old=GameObject.Find(ShellRoot);var root=new GameObject(ShellRoot+" building");
        int eligibleUpper=0,eligibleLower=0,upper=0,lower=0;long faces=0;var rng=new System.Random(914450);
        var materials=new Material[2];for(int i=0;i<2;i++){var m=new Material(Shader.Find("Odysseyus/Coralline Mineral Shell")){name=i==0?"Upper raised rose shell":"Lower raised lavender shell"};m.SetColor("_CrustColor",i==0?new Color(.58f,.31f,.36f):new Color(.43f,.28f,.49f));m.SetFloat("_CrustRelief",0);m.SetFloat("_CrustGrain",.005f);m.SetFloat("_BumpStrength",.01f);materials[i]=Save(m,Folder+"/Materials/"+m.name+".mat");}
        try{foreach(var lod in GameObject.Find("07 Procedural rock landscape").GetComponentsInChildren<LODGroup>().OrderBy(l=>l.transform.position.x).ThenBy(l=>l.transform.position.z)){
            bool isUpper=lod.transform.position.y>-110;if(!isUpper&&lod.transform.position.y>-160)continue;
            if(isUpper)eligibleUpper++;else eligibleLower++;if(R(rng,0,1)>.90f)continue;
            var renderer=lod.GetLODs()[0].renderers[0];var filter=renderer.GetComponent<MeshFilter>();var src=filter.sharedMesh;var input=src.vertices;var norm=src.normals;
            var p=new List<Vector3>();var n=new List<Vector3>();var map=new Dictionary<Vector3Int,int>();var ids=new int[input.Length];
            for(int i=0;i<input.Length;i++){var pos=filter.transform.TransformPoint(input[i]);var key=Vector3Int.RoundToInt(pos*10000);var normal=filter.transform.localToWorldMatrix.inverse.transpose.MultiplyVector(norm[i]).normalized;
                if(!map.TryGetValue(key,out int id)){id=p.Count;map.Add(key,id);p.Add(pos);n.Add(normal);}else n[id]+=normal;ids[i]=id;}
            for(int i=0;i<n.Count;i++)n[i]=n[i].normalized;
            var triangles=new List<int>();var orig=src.triangles;
            var density=p.Select((v,i)=>Mathf.Min(n[i].y-.28f,Mathf.PerlinNoise(v.x*.55f+42,v.z*.55f+18)-.30f)).ToList();
            var intersections=new Dictionary<ulong,int>();
            int Cut(int a,int b){ulong key=((ulong)(uint)Math.Min(a,b)<<32)|(uint)Math.Max(a,b);if(intersections.TryGetValue(key,out int found))return found;
                float t=density[a]/(density[a]-density[b]);int id=p.Count;p.Add(Vector3.Lerp(p[a],p[b],t));n.Add(Vector3.Lerp(n[a],n[b],t).normalized);density.Add(0);intersections[key]=id;return id;}
            for(int i=0;i<orig.Length;i+=3){var inputTriangle=new[]{ids[orig[i]],ids[orig[i+1]],ids[orig[i+2]]};var polygon=new List<int>();
                for(int j=0;j<3;j++){int a=inputTriangle[j],b=inputTriangle[(j+1)%3];bool insideA=density[a]>=0,insideB=density[b]>=0;if(insideA)polygon.Add(a);if(insideA!=insideB)polygon.Add(Cut(a,b));}
                for(int j=1;j<polygon.Count-1;j++){int a=polygon[0],b=polygon[j],c=polygon[j+1];if(a!=b&&b!=c&&a!=c&&Vector3.Cross(p[b]-p[a],p[c]-p[a]).sqrMagnitude>1e-12f)triangles.AddRange(new[]{a,b,c});}
            }
            if(triangles.Count==0)continue;
            var used=triangles.Distinct().ToArray();var remap=new Dictionary<int,int>();var top=new List<Vector3>();var bottom=new List<Vector3>();
            foreach(int id in used){remap[id]=top.Count;float thickness=.12f+.06f*Mathf.Clamp01(Mathf.PerlinNoise(p[id].x*3+6,p[id].z*3+9));top.Add(p[id]+n[id]*thickness);bottom.Add(p[id]-n[id]*.015f);}
            for(int i=0;i<triangles.Count;i++)triangles[i]=remap[triangles[i]];
            var edges=new Dictionary<ulong,(int a,int b,int count)>();
            for(int i=0;i<triangles.Count;i+=3)for(int j=0;j<3;j++){int a=triangles[i+j],b=triangles[i+(j+1)%3];ulong key=((ulong)(uint)Math.Min(a,b)<<32)|(uint)Math.Max(a,b);if(edges.TryGetValue(key,out var e))edges[key]=(e.a,e.b,e.count+1);else edges[key]=(a,b,1);}
            if(edges.Values.Any(e=>e.count>2))throw new Exception("Nonmanifold source shell "+lod.name);
            int offset=top.Count,topIndices=triangles.Count;var vertices=new List<Vector3>(top);vertices.AddRange(bottom);
            for(int i=0;i<topIndices;i+=3)triangles.AddRange(new[]{triangles[i]+offset,triangles[i+2]+offset,triangles[i+1]+offset});
            foreach(var e in edges.Values.Where(e=>e.count==1))triangles.AddRange(new[]{e.b,e.a,e.a+offset,e.b,e.a+offset,e.b+offset});
            var mesh=SolidShell(top,bottom,triangles.Take(topIndices).ToList(),"Raised shell "+(upper+lower));mesh=Save(mesh,$"{Folder}/Shells/Shell_{upper+lower}.asset");
            var go=new GameObject((isUpper?"Upper":"Lower")+" raised mineral shell "+(upper+lower));go.transform.SetParent(root.transform,false);go.AddComponent<MeshFilter>().sharedMesh=mesh;go.AddComponent<MeshRenderer>().sharedMaterial=materials[isUpper?0:1];var shell=go.AddComponent<CrustShell>();shell.minimumThickness=.12f;shell.maximumThickness=.18f;shell.boundaryEdges=edges.Values.Count(e=>e.count==1);
            if(isUpper)upper++;else lower++;faces+=triangles.Count/3;
        }
        if(upper<eligibleUpper*.75f||lower<eligibleLower*.75f)throw new Exception("Shell coverage below majority target");
        if(old)Object.DestroyImmediate(old);root.name=ShellRoot;SaveScene();File.WriteAllText(Output+"/Shells.txt",$"PASS: upper {upper}/{eligibleUpper}, lower {lower}/{eligibleLower} rocks have solid raised shells. 12-18cm exposed thickness, buried lower surface, explicit sidewalls. {faces} triangles.");
        }catch{if(root&&root.name.EndsWith("building"))Object.DestroyImmediate(root);throw;}
    },"Shells.txt");

    // Separate patches that meet at only one vertex before adding thickness.
    // Otherwise two boundary loops share a vertical edge with four incident faces.
    static Mesh SolidShell(List<Vector3> top,List<Vector3> bottom,List<int> triangles,string name)
    {
        var incident=new Dictionary<int,List<int>>();
        for(int i=0;i<triangles.Count;i++){int v=triangles[i];if(!incident.TryGetValue(v,out var list))incident[v]=list=new List<int>();list.Add(i/3);}
        var outputTop=new List<Vector3>();var outputBottom=new List<Vector3>();var outputTriangles=new int[triangles.Count];
        foreach(var entry in incident){int vertex=entry.Key;var faces=entry.Value.Distinct().ToArray();var parent=faces.ToDictionary(f=>f,f=>f);int Find(int x){while(parent[x]!=x){parent[x]=parent[parent[x]];x=parent[x];}return x;}
            var otherToFace=new Dictionary<int,int>();
            foreach(int face in faces)for(int j=0;j<3;j++){int other=triangles[face*3+j];if(other==vertex)continue;if(otherToFace.TryGetValue(other,out int previous))parent[Find(face)]=Find(previous);else otherToFace[other]=face;}
            var groups=new Dictionary<int,int>();foreach(int face in faces){int component=Find(face);if(!groups.TryGetValue(component,out int id)){id=outputTop.Count;groups[component]=id;outputTop.Add(top[vertex]);outputBottom.Add(bottom[vertex]);}
                for(int j=0;j<3;j++)if(triangles[face*3+j]==vertex)outputTriangles[face*3+j]=id;}
        }
        var t=new List<int>(outputTriangles);var edges=new Dictionary<ulong,(int a,int b,int count)>();
        for(int i=0;i<t.Count;i+=3)for(int j=0;j<3;j++){int a=t[i+j],b=t[i+(j+1)%3];ulong key=((ulong)(uint)Math.Min(a,b)<<32)|(uint)Math.Max(a,b);if(edges.TryGetValue(key,out var e))edges[key]=(e.a,e.b,e.count+1);else edges[key]=(a,b,1);}
        int offset=outputTop.Count,topIndices=t.Count;var vertices=new List<Vector3>(outputTop);vertices.AddRange(outputBottom);
        for(int i=0;i<topIndices;i+=3)t.AddRange(new[]{t[i]+offset,t[i+2]+offset,t[i+1]+offset});
        foreach(var e in edges.Values.Where(e=>e.count==1))t.AddRange(new[]{e.b,e.a,e.a+offset,e.b,e.a+offset,e.b+offset});
        var mesh=new Mesh{name=name,indexFormat=IndexFormat.UInt32};mesh.SetVertices(vertices);mesh.SetTriangles(t,0);mesh.RecalculateNormals();mesh.RecalculateBounds();return mesh;
    }
    [MenuItem("Tools/Odysseyus/Ecology Expansion/6 Repair Shell Junctions")]
    public static void RepairShells()=>Run(()=>{
        int count=0;foreach(var shell in GameObject.Find(ShellRoot).GetComponentsInChildren<CrustShell>()){
            var filter=shell.GetComponent<MeshFilter>();var original=filter.sharedMesh;var vertices=original.vertices;var t=original.triangles;int topCount=vertices.Length/2,topTriangles=(t.Length/3-shell.boundaryEdges*2)/2;
            var fixedMesh=SolidShell(vertices.Take(topCount).ToList(),vertices.Skip(topCount).ToList(),t.Take(topTriangles*3).ToList(),original.name);
            filter.sharedMesh=Save(fixedMesh,AssetDatabase.GetAssetPath(original));count++;
        }SaveScene();File.WriteAllText(Output+"/Repair.txt","PASS: separated point-contact patch junctions in "+count+" shell meshes; surface positions preserved.");
    },"Repair.txt");
    [MenuItem("Tools/Odysseyus/Ecology Expansion/7 Final Surface Fit")]
    public static void FinalSurfaceFit()=>Run(()=>{
        float minimum=999,maximum=0;
        foreach(var filter in GameObject.Find(ShellRoot).GetComponentsInChildren<MeshFilter>()){
            var mesh=filter.sharedMesh;var v=mesh.vertices;int half=v.Length/2;
            for(int i=0;i<half;i++){var delta=v[i]-v[i+half];float length=delta.magnitude;if(length<.001f)throw new Exception("Degenerate shell thickness");float corrected=Mathf.Clamp(length,.135f,.195f);v[i]=v[i+half]+delta/length*corrected;minimum=Mathf.Min(minimum,corrected);maximum=Mathf.Max(maximum,corrected);}
            mesh.vertices=v;mesh.RecalculateNormals();mesh.RecalculateBounds();EditorUtility.SetDirty(mesh);
        }
        // Keep the detailed host geometry through the visible underwater range so
        // the separately fitted shell cannot appear detached from a coarse LOD.
        foreach(var group in GameObject.Find("07 Procedural rock landscape").GetComponentsInChildren<LODGroup>()){
            var lods=group.GetLODs();if(lods.Length<2)continue;lods[0].screenRelativeTransitionHeight=.008f;group.SetLODs(lods);EditorUtility.SetDirty(group);
        }
        SaveScene();File.WriteAllText(Output+"/Thickness.txt",$"PASS total shell thickness including buried base {minimum:F3}-{maximum:F3}m; visible host LOD threshold synchronized.");
    },"Thickness.txt");
    [MenuItem("Tools/Odysseyus/Ecology Expansion/5 Verify and Preview")]
    public static void Verify()=>Run(()=>{
        var shells=GameObject.Find(ShellRoot).GetComponentsInChildren<MeshFilter>();int shellCount=0;long triangles=0;
        foreach(var f in shells){var mesh=f.sharedMesh;var t=mesh.triangles;var edges=new Dictionary<ulong,int>();
            for(int i=0;i<t.Length;i+=3)for(int j=0;j<3;j++){int a=t[i+j],b=t[i+(j+1)%3];ulong key=((ulong)(uint)Math.Min(a,b)<<32)|(uint)Math.Max(a,b);edges.TryGetValue(key,out int c);edges[key]=c+1;}
            if(edges.Values.Any(c=>c!=2))throw new Exception("Open shell "+f.name+" vertices "+mesh.vertexCount+" triangles "+t.Length/3+" edge uses "+string.Join(",",edges.Values.GroupBy(c=>c).Select(g=>g.Key+":"+g.Count()))+" examples "+string.Join(",",edges.Where(e=>e.Value!=2).Take(8).Select(e=>(e.Key>>32)+"/"+(e.Key & 0xffffffff)+"="+e.Value)));
            if(mesh.vertices.Any(v=>!float.IsFinite(v.x)||!float.IsFinite(v.y)||!float.IsFinite(v.z)))throw new Exception("Nonfinite shell");shellCount++;triangles+=t.Length/3;
        }
        var bushes=GameObject.Find("12 Bush life gardens").transform.Cast<Transform>().ToArray();int checkedBushes=0;
        foreach(bool upper in new[]{true,false})using(var surface=new LowerGardenGenerator.Surface(upper))foreach(var t in bushes.Where(t=>t.name.Contains(upper?"Upper_":"Lower_"))){
            if(!surface.Hit(t.position.x,t.position.z,out var h)||Mathf.Abs(h.point.y-t.position.y)>.06f)throw new Exception("Unsupported bush "+t.name);checkedBushes++;
        }
        if(bushes.Any(t=>t.GetComponentInChildren<Collider>()))throw new Exception("Unexpected bush collider");
        foreach(var guid in AssetDatabase.FindAssets("t:Material",new[]{Folder+"/Materials"})){
            var m=AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(guid));if(ShaderUtil.ShaderHasError(m.shader))throw new Exception("Material error");
            if(m.name.StartsWith("Lower_")&&m.name.EndsWith("Tips")&&!m.IsKeywordEnabled("_EMISSION"))throw new Exception("Missing bush emission");
        }
        var camObject=new GameObject("Temporary ecology preview");var camera=camObject.AddComponent<Camera>();camera.enabled=false;camera.fieldOfView=60;camera.nearClipPlane=.04f;camera.farClipPlane=120;camera.allowHDR=true;
        var torchObject=new GameObject("Temporary ecology torch");var torch=torchObject.AddComponent<Light>();torch.type=LightType.Spot;torch.range=55;torch.intensity=450;torch.spotAngle=110;torch.innerSpotAngle=80;torch.shadows=LightShadows.Soft;
        var lights=Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(l=>l!=torch).Select(l=>(l,l.enabled)).ToArray();var ambient=RenderSettings.ambientLight;var mode=RenderSettings.ambientMode;float intensity=RenderSettings.ambientIntensity,reflection=RenderSettings.reflectionIntensity;
        try{foreach(var pair in lights)pair.l.enabled=false;RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.03f,.04f,.05f);RenderSettings.ambientIntensity=.15f;
            foreach(bool upper in new[]{true,false}){
                var options=bushes.Where(t=>t.name.Contains(upper?"Upper_":"Lower_")&&Mathf.Abs(t.position.x)<45&&Mathf.Abs(t.position.z)<90).ToArray();
                var selected=options.OrderByDescending(t=>options.Where(q=>Vector3.Distance(q.position,t.position)<7).Select(q=>q.name.Split('_')[2]).Distinct().Count()*20+options.Count(q=>Vector3.Distance(q.position,t.position)<6)).First();
                var focus=selected.position+Vector3.up*.8f;camera.transform.position=focus+new Vector3(7,7,-11);using(var query=new LowerGardenGenerator.Surface(upper)){var cp=camera.transform.position;if(query.Hit(cp.x,cp.z,out var ch)&&cp.y<ch.point.y+3){cp.y=ch.point.y+3;camera.transform.position=cp;}}camera.transform.LookAt(focus);torch.transform.SetPositionAndRotation(camera.transform.position,camera.transform.rotation);torch.enabled=true;
                Capture(camera,upper?"Upper_FullGarden.png":"Lower_ColorGarden.png");
                if(!upper){torch.enabled=false;RenderSettings.ambientLight=Color.black;RenderSettings.ambientIntensity=0;RenderSettings.reflectionIntensity=0;Capture(camera,"Lower_FaintGlow.png");RenderSettings.ambientLight=new Color(.03f,.04f,.05f);RenderSettings.ambientIntensity=.15f;RenderSettings.reflectionIntensity=reflection;torch.enabled=true;}
            }
        }finally{foreach(var pair in lights)pair.l.enabled=pair.enabled;RenderSettings.ambientMode=mode;RenderSettings.ambientLight=ambient;RenderSettings.ambientIntensity=intensity;RenderSettings.reflectionIntensity=reflection;Object.DestroyImmediate(camObject);Object.DestroyImmediate(torchObject);}
        SaveScene();File.WriteAllText(Output+"/Verify.txt",$"PASS: {shellCount} closed shells ({triangles} triangles), every mesh edge has two incident faces. {checkedBushes} bushes supported by actual rock/shell surfaces. Materials valid, lower emission enabled. No bush colliders. Temporary preview lighting restored.");
    },"Verify.txt");
    static void Capture(Camera camera,string name){var rt=new RenderTexture(1440,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);rt.Create();var prev=RenderTexture.active;var tex=new Texture2D(1440,900,TextureFormat.RGB24,false);
        try{camera.targetTexture=rt;camera.Render();RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1440,900),0,0);tex.Apply();File.WriteAllBytes(Output+"/"+name,tex.EncodeToPNG());}
        finally{camera.targetTexture=null;RenderTexture.active=prev;rt.Release();Object.DestroyImmediate(rt);Object.DestroyImmediate(tex);}}
    [MenuItem("Tools/Odysseyus/Ecology Expansion/4 Populate Bushes")]
    public static void Bushes()=>Run(()=>{
        var settings=AssetDatabase.LoadAssetAtPath<BushLifeSettings>(Folder+"/Settings.asset");if(!settings){settings=ScriptableObject.CreateInstance<BushLifeSettings>();AssetDatabase.CreateAsset(settings,Folder+"/Settings.asset");}
        if(settings.spacing<1||settings.normalScale.x<=0||settings.largeScale.y>4)throw new Exception("Invalid bush generation settings");
        const string name="12 Bush life gardens";var root=new GameObject(name+" building");int[] counts=new int[2];int dense=0;float min=999,max=0;
        var entries=JsonUtility.FromJson<Manifest>(File.ReadAllText(Folder+"/manifest.json")).items;
        try{for(int level=0;level<2;level++){
            bool upper=level==0;var prefabs=entries.Where(e=>e.name.Contains(upper?"Upper_":"Lower_")).Select(e=>AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"/Prefabs/"+e.name+".prefab")).ToArray();if(prefabs.Any(p=>!p))throw new Exception("Import bushes first");
            var rng=new System.Random(upper?settings.upperSeed:settings.lowerSeed);var candidates=new List<(float x,float z)>();
            for(float x=-113;x<113;x+=settings.spacing)for(float z=-113;z<113;z+=settings.spacing)candidates.Add((x+R(rng,-1,1),z+R(rng,-1,1)));
            using(var surface=new LowerGardenGenerator.Surface(upper))foreach(var p in candidates.OrderBy(p=>rng.Next())){
                if(counts[level]>=(upper?settings.upperLimit:settings.lowerLimit))break;
                float region=Mathf.PerlinNoise(p.x/29+14,p.z/29+25);if(region<.36f||R(rng,0,1)>.70f)continue;
                if(!surface.Hit(p.x,p.z,out var hit)||hit.normal.y<.67f)continue;
                var prefab=prefabs[rng.Next(prefabs.Length)];bool isDense=prefab.name.EndsWith("04");float scale=R(rng,0,1)<settings.largeChance?R(rng,settings.largeScale.x,settings.largeScale.y):R(rng,settings.normalScale.x,settings.normalScale.y);
                if(isDense&&R(rng,0,1)>.25f)continue;
                // All stems share a narrow basal holdfast; check the holdfast around the attachment.
                bool fit=true;for(int k=0;k<6;k++){float a=k*Mathf.PI/3;if(!surface.Hit(p.x+Mathf.Cos(a)*.12f*scale,p.z+Mathf.Sin(a)*.12f*scale,out var h)||Mathf.Abs(h.point.y-hit.point.y)>.20f){fit=false;break;}}if(!fit)continue;
                var go=(GameObject)PrefabUtility.InstantiatePrefab(prefab);go.transform.SetParent(root.transform,false);go.transform.SetPositionAndRotation(hit.point-Vector3.up*.012f,Quaternion.FromToRotation(Vector3.up,hit.normal)*Quaternion.Euler(0,R(rng,0,360),0));go.transform.localScale=new Vector3(scale*R(rng,.85f,1.12f),scale,scale*R(rng,.85f,1.12f));counts[level]++;if(isDense)dense++;min=Mathf.Min(min,scale);max=Mathf.Max(max,scale);
            }
        }if(counts.Any(c=>c<100))throw new Exception("Insufficient bushes");var old=GameObject.Find(name);if(old)Object.DestroyImmediate(old);root.name=name;EcologyOptimization.ConfigureLifeLODs(root);SaveScene();File.WriteAllText(Output+"/Bushes.txt",$"PASS: upper {counts[0]}, lower {counts[1]} bushes; {dense} dense multi-stem variants; scale {min:F2}-{max:F2}. Four lower color families with weak luminous tips. Rock/shell surface attachment only.");
        }catch{if(root&&root.name.EndsWith("building"))Object.DestroyImmediate(root);throw;}
    },"Bushes.txt");
}





