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
using Object=UnityEngine.Object;

public static class LowerGardenGenerator
{
    const string Folder="Assets/Ship/LowerGardenLife", Root="11 Lower rock ecology", ScenePath="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity";
    static string Output=>Path.GetFullPath("MapPreviews/LowerGardenLife");
    static readonly string[] Families={"FanCoral","TubeSponge","FeatherColony","CrownPolyp","LanternTunicate"};
    [Serializable] class MaterialInfo { public string name; public float[] base_color_linear; public float emission_strength; }
    [Serializable] class MaterialList { public MaterialInfo[] items; }
    static void Guard(){if(EditorApplication.isPlaying||SceneManager.GetActiveScene().path!=ScenePath)throw new Exception("Open underwater v02 in Edit Mode");Directory.CreateDirectory(Output);}
    static T Save<T>(T obj,string path) where T:Object {var old=AssetDatabase.LoadAssetAtPath<T>(path);if(old){EditorUtility.CopySerialized(obj,old);Object.DestroyImmediate(obj);return old;}AssetDatabase.CreateAsset(obj,path);return obj;}
    static void Run(Action action,string report){Guard();try{action();}catch(Exception e){File.WriteAllText(Output+"/"+report,e.ToString());throw;}}
    [MenuItem("Tools/Odysseyus/Lower Garden/1 Import and Inspect")]
    public static void Import()=>Run(()=>{
        foreach(var d in new[]{"Meshes","Materials","Prefabs"})Directory.CreateDirectory(Folder+"/"+d);AssetDatabase.Refresh();
        var infos=JsonUtility.FromJson<MaterialList>("{\"items\":"+File.ReadAllText(Folder+"/materials.json")+"}").items;
        var mats=infos.Select(i=>{var m=new Material(Shader.Find("Universal Render Pipeline/Lit")){name=i.name,enableInstancing=true};
            var a=i.base_color_linear;var c=new Color(a[0],a[1],a[2],a[3]).gamma;m.SetColor("_BaseColor",c);m.SetFloat("_Smoothness",.33f);
            if(i.emission_strength>0){m.EnableKeyword("_EMISSION");m.SetColor("_EmissionColor",new Color(a[0],a[1],a[2])*i.emission_strength);m.globalIlluminationFlags=MaterialGlobalIlluminationFlags.BakedEmissive;}
            return Save(m,Folder+"/Materials/"+i.name+".mat");}).ToArray();
        var log=new StringBuilder("PASS import\n");
        for(int f=0;f<5;f++)for(int v=1;v<=3;v++){
            string name=$"LGL_{Families[f]}_{v:00}";var prefab=new GameObject(name);var renderers=new Renderer[2];
            try{for(int l=0;l<2;l++){
                string path=$"{Folder}/Models/LOD{l}/{name}.fbx";var importer=(ModelImporter)AssetImporter.GetAtPath(path);
                importer.isReadable=true;importer.importAnimation=false;importer.addCollider=false;importer.materialImportMode=ModelImporterMaterialImportMode.None;importer.SaveAndReimport();
                var source=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path));
                try{var filter=source.GetComponentInChildren<MeshFilter>();var mesh=Object.Instantiate(filter.sharedMesh);mesh.name=name+"_LOD"+l;
                    var matrix=filter.transform.localToWorldMatrix;
                    mesh.vertices=mesh.vertices.Select(p=>matrix.MultiplyPoint3x4(p)).ToArray();mesh.normals=mesh.normals.Select(n=>matrix.inverse.transpose.MultiplyVector(n).normalized).ToArray();mesh.RecalculateBounds();mesh.RecalculateTangents();
                    if(Mathf.Abs(mesh.bounds.min.y)>.08f||mesh.bounds.size.y<.2f||mesh.bounds.size.y>1.5f)throw new Exception("Axis/pivot/scale incorrect "+name+mesh.bounds);
                    mesh=Save(mesh,Folder+"/Meshes/"+mesh.name+".asset");var child=new GameObject("LOD"+l);child.transform.SetParent(prefab.transform,false);child.AddComponent<MeshFilter>().sharedMesh=mesh;
                    var r=child.AddComponent<MeshRenderer>();r.sharedMaterials=Enumerable.Range(0,mesh.subMeshCount).Select(s=>mats[f*2+Mathf.Min(s,1)]).ToArray();renderers[l]=r;
                    log.AppendLine(mesh.name+" "+mesh.bounds.size+" triangles "+mesh.triangles.Length/3);
                }finally{Object.DestroyImmediate(source);}
            }
            var lod=prefab.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.06f,new[]{renderers[0]}),new LOD(.008f,new[]{renderers[1]})});lod.RecalculateBounds();PrefabUtility.SaveAsPrefabAsset(prefab,Folder+"/Prefabs/"+name+".prefab");
            }finally{Object.DestroyImmediate(prefab);}
        }
        var rockRoot=GameObject.Find("07 Procedural rock landscape");
        var rocks=rockRoot.GetComponentsInChildren<LODGroup>().Where(l=>l.transform.position.y < -160).ToArray();
        log.AppendLine("Lower rocks "+rocks.Length);foreach(var r in rocks.Take(8))log.AppendLine(r.name+" "+r.GetLODs()[0].renderers[0].bounds);
        foreach(var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Where(r=>r.name.Contains("Neralit")))log.AppendLine(r.name+" "+r.bounds);
        AssetDatabase.SaveAssets();File.WriteAllText(Output+"/Import.txt",log.ToString());
    },"Import.txt");
    [MenuItem("Tools/Odysseyus/Lower Garden/4 Finalize Materials")]
    public static void FinalizeMaterials()=>Run(()=>{
        foreach(var guid in AssetDatabase.FindAssets("t:Material",new[]{Folder+"/Materials"})){
            var m=AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(guid));
            if(m.HasProperty("_EmissionColor")&&m.GetColor("_EmissionColor").maxColorComponent>0)m.globalIlluminationFlags=MaterialGlobalIlluminationFlags.BakedEmissive;
            if(m.name=="Neralit rose glass")m.SetColor("_BaseColor",new Color(.92f,.30f,.53f,.68f));
            UnityEditor.BaseShaderGUI.SetMaterialKeywords(m);EditorUtility.SetDirty(m);
        }
        foreach(var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Where(r=>r.transform.position.y < -150 && (r.name=="Sponge finger"||r.name=="Encrusting colony")))r.gameObject.SetActive(false);
        AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());EditorSceneManager.SaveScene(SceneManager.GetActiveScene());
        File.WriteAllText(Output+"/Materials.txt","PASS material keywords validated and old lower life placeholders disabled");
    },"Materials.txt");
    [MenuItem("Tools/Odysseyus/Lower Garden/3 Verify and Render")]
    public static void Verify()=>Run(()=>{
        var root=GameObject.Find(Root);if(!root)throw new Exception("Generate first");
        int tested=0;float worstBase=0,minTip=999;
        using(var surface=new Surface()){
            foreach(var g in root.GetComponentsInChildren<MeshFilter>().Where(f=>f.name.StartsWith("Rose Neralit"))){
                var v=g.sharedMesh.vertices;float height=g.sharedMesh.bounds.size.y;
                foreach(var p in v){var w=g.transform.TransformPoint(p);if(!surface.Hit(w.x,w.z,out var h))throw new Exception("Unsupported Neralit");float d=w.y-h.point.y;
                    if(p.y>height*.65f){if(d<.14f)throw new Exception("Buried crystal body "+g.name);minTip=Mathf.Min(minTip,d);}
                    if(p.y<.01f){worstBase=Mathf.Max(worstBase,Mathf.Abs(d));if(d<-.10f||d>.10f)throw new Exception("Crystal base floats or buried "+d);}
                }tested++;
            }
            foreach(var t in root.transform.Cast<Transform>().Where(t=>t.name.StartsWith("LGL_")))
                if(!surface.Hit(t.position.x,t.position.z,out var h)||Mathf.Abs(t.position.y-h.point.y)>.15f||t.position.y>-150)throw new Exception("Invalid colony anchor "+t.name);
        }
        if(root.GetComponentsInChildren<Collider>().Length!=0)throw new Exception("Unexpected ecology colliders");
        if(Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Any(r=>r.name=="Neralit crystal"))throw new Exception("Old blue crystals still active");
        foreach(var r in root.GetComponentsInChildren<MeshRenderer>())foreach(var m in r.sharedMaterials)if(!m||ShaderUtil.ShaderHasError(m.shader))throw new Exception("Broken material");
        var deposits=root.transform.Find("Neralit clustered deposits");if(deposits.childCount!=4||deposits.Cast<Transform>().Any(t=>t.childCount<6))throw new Exception("Incomplete deposits");
        var camObject=new GameObject("Temporary lower validation camera");var camera=camObject.AddComponent<Camera>();camera.enabled=false;camera.nearClipPlane=.03f;camera.farClipPlane=90;camera.fieldOfView=54;camera.allowHDR=true;
        var lampObject=new GameObject("Temporary lower validation torch");var lamp=lampObject.AddComponent<Light>();lamp.type=LightType.Spot;lamp.range=35;lamp.intensity=150;lamp.spotAngle=105;lamp.innerSpotAngle=75;lamp.shadows=LightShadows.Soft;
        var lights=Object.FindObjectsByType<Light>(FindObjectsSortMode.None).Where(l=>l!=lamp).Select(l=>(l,l.enabled)).ToArray();
        var ambient=RenderSettings.ambientLight;float ai=RenderSettings.ambientIntensity,ri=RenderSettings.reflectionIntensity;var am=RenderSettings.ambientMode;
        try{
            foreach(var pair in lights)pair.l.enabled=false;
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.025f,.035f,.045f);RenderSettings.ambientIntensity=.15f;
            var target=deposits.GetChild(1).position+Vector3.up*.35f;
            camera.transform.position=target+new Vector3(2.3f,1.9f,-3.5f);camera.transform.LookAt(target);lamp.transform.SetPositionAndRotation(camera.transform.position,camera.transform.rotation);Capture(camera,"Neralit_Lit.png");
            lamp.enabled=false;RenderSettings.ambientLight=Color.black;RenderSettings.ambientIntensity=0;RenderSettings.reflectionIntensity=0;Capture(camera,"Neralit_Dark.png");
            lamp.enabled=true;RenderSettings.ambientLight=new Color(.025f,.035f,.045f);RenderSettings.ambientIntensity=.15f;RenderSettings.reflectionIntensity=ri;
            var colonies=root.transform.Cast<Transform>().Where(t=>t.name.StartsWith("LGL_")).ToArray();
            var focus=colonies.OrderByDescending(t=>colonies.Count(q=>Vector3.Distance(q.position,t.position)<5)).First().position;
            camera.transform.position=focus+new Vector3(4,5,-7);camera.transform.LookAt(focus+Vector3.up*.1f);lamp.transform.SetPositionAndRotation(camera.transform.position,camera.transform.rotation);lamp.intensity=350;Capture(camera,"LowerGarden_Lit.png");
            camera.transform.position=focus+new Vector3(13,14,-20);camera.transform.LookAt(focus);camera.farClipPlane=130;lamp.range=65;lamp.intensity=1300;lamp.transform.SetPositionAndRotation(camera.transform.position,camera.transform.rotation);Capture(camera,"LowerGarden_Wide.png");
            File.WriteAllText(Output+"/Verify.txt",$"PASS\n{tested} crystals checked against actual rock geometry. Maximum base offset {worstBase:F4}m; minimum exposed upper body {minTip:F3}m.\n{colonies.Length} colony anchors on lower rock; 4 clustered deposits; no new colliders; no old active blue crystals.\nGarden preview focus {focus}\n");
        }finally{foreach(var pair in lights)pair.l.enabled=pair.enabled;RenderSettings.ambientMode=am;RenderSettings.ambientLight=ambient;RenderSettings.ambientIntensity=ai;RenderSettings.reflectionIntensity=ri;Object.DestroyImmediate(camObject);Object.DestroyImmediate(lampObject);}
    },"Verify.txt");
    static void Capture(Camera camera,string name){var rt=new RenderTexture(1440,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);rt.Create();var prev=RenderTexture.active;var tex=new Texture2D(1440,900,TextureFormat.RGB24,false);
        try{camera.targetTexture=rt;camera.Render();RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1440,900),0,0);tex.Apply();File.WriteAllBytes(Output+"/"+name,tex.EncodeToPNG());}
        finally{camera.targetTexture=null;RenderTexture.active=prev;rt.Release();Object.DestroyImmediate(rt);Object.DestroyImmediate(tex);}}
    public sealed class Surface:IDisposable
    {
        readonly float startY,rayLength;readonly Scene scene;readonly List<MeshCollider> surfaces=new List<MeshCollider>();
        public int Count=>surfaces.Count;
        public Surface(bool upper=false){startY=upper?0:-150;rayLength=upper?110:160;scene=EditorSceneManager.NewPreviewScene();
            var root=GameObject.Find("07 Procedural rock landscape");
            var rs=root.GetComponentsInChildren<LODGroup>().Where(l=>upper?l.transform.position.y > -110:l.transform.position.y < -160).SelectMany(l=>l.GetLODs()[0].renderers)
                .Concat(Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Where(r=>r.name=="Neralit host rock"||r.GetComponent<Odysseyus.Ecology.CrustShell>()));
            foreach(var r in rs){var mf=r.GetComponent<MeshFilter>();if(!mf||(upper?r.bounds.min.y < -110:r.bounds.max.y > -155))continue;
                var go=new GameObject("Lower surface query");SceneManager.MoveGameObjectToScene(go,scene);go.transform.SetPositionAndRotation(r.transform.position,r.transform.rotation);go.transform.localScale=r.transform.lossyScale;
                var c=go.AddComponent<MeshCollider>();c.sharedMesh=mf.sharedMesh;surfaces.Add(c);
            }Physics.SyncTransforms();
        }
        public bool Hit(float x,float z,out RaycastHit hit){hit=default;float closest=rayLength;bool found=false;
            var ray=new Ray(new Vector3(x,startY,z),Vector3.down);
            foreach(var c in surfaces){var b=c.bounds;if(x<b.min.x||x>b.max.x||z<b.min.z||z>b.max.z)continue;
                if(c.Raycast(ray,out var h,closest)){hit=h;closest=h.distance;found=true;}}
            return found;
        }
        public void Dispose()=>EditorSceneManager.ClosePreviewScene(scene);
    }
    static float Random(int x,int z,int seed,int stream){unchecked{uint h=(uint)(x*73856093 ^ z*19349663 ^ seed*83492791 ^ stream*1640531513);h^=h>>16;h*=0x7feb352d;h^=h>>15;h*=0x846ca68b;h^=h>>16;return (h&0xffffff)/16777216f;}}
    static float Noise(float x,float z,float scale,int seed)=>Mathf.PerlinNoise(x/scale+seed*.013f,z/scale+seed*.021f);
    static bool Fit(Surface surface,Vector3 p,Quaternion rotation,Bounds bounds,float scale,float tolerance,out float offset){
        offset=0;float min=999,max=-999;
        // The base footprint, not the full fan canopy, must contact its host rock.
        float rx=Mathf.Min(bounds.extents.x*.55f,.28f)*scale,rz=Mathf.Min(bounds.extents.z*.55f,.28f)*scale;
        foreach(var q in new[]{Vector3.zero,new Vector3(rx,0,0),new Vector3(-rx,0,0),new Vector3(0,0,rz),new Vector3(0,0,-rz)}){
            var w=p+rotation*q;if(!surface.Hit(w.x,w.z,out var h)||h.normal.y<.65f)return false;
            float d=h.point.y-w.y;min=Mathf.Min(min,d);max=Mathf.Max(max,d);
        }
        if(max-min>tolerance)return false;offset=(min+max)*.5f-.015f;return true;
    }
    static Mesh CrystalMesh(int variant){
        var vertices=new List<Vector3>();var triangles=new List<int>();
        void Tri(Vector3 a,Vector3 b,Vector3 c){int n=vertices.Count;vertices.Add(a);vertices.Add(b);vertices.Add(c);triangles.AddRange(new[]{n,n+1,n+2});}
        for(int s=0;s<6;s++){
            float a=s*Mathf.PI/3,b=(s+1)*Mathf.PI/3;
            Vector3 lowA=new Vector3(Mathf.Cos(a),0,Mathf.Sin(a)),lowB=new Vector3(Mathf.Cos(b),0,Mathf.Sin(b));
            var topA=lowA*.82f+Vector3.up*(.70f+.04f*Mathf.Sin(s+variant));var topB=lowB*.82f+Vector3.up*(.70f+.04f*Mathf.Sin(s+1+variant));
            Tri(lowA,topA,lowB);Tri(lowB,topA,topB);Tri(topA,new Vector3(.13f*variant,1,0),topB);Tri(Vector3.zero,lowA,lowB);
        }
        var m=new Mesh{name="Neralit prism "+variant};m.SetVertices(vertices);m.SetTriangles(triangles,0);m.RecalculateNormals();m.RecalculateBounds();return Save(m,Folder+"/Meshes/NeralitPrism"+variant+".asset");
    }
    [MenuItem("Tools/Odysseyus/Lower Garden/2 Generate Demo and Neralit")]
    public static void Generate()=>Run(()=>{
        var scene=SceneManager.GetActiveScene();if(!EditorSceneManager.SaveScene(scene,AssetDatabase.GenerateUniqueAssetPath("Assets/Scenes/Odysseyus_BeforeLowerGarden.unity"),true))throw new Exception("Backup failed");
        var settings=AssetDatabase.LoadAssetAtPath<Odysseyus.Ecology.LowerGardenSettings>(Folder+"/Settings.asset");
        if(!settings){settings=ScriptableObject.CreateInstance<Odysseyus.Ecology.LowerGardenSettings>();AssetDatabase.CreateAsset(settings,Folder+"/Settings.asset");}
        if(settings.cellSize<.7f||settings.maximumColonies>6000||settings.regionSize<=0)throw new Exception("Invalid demo budget");
        var prefabs=Families.SelectMany(f=>Enumerable.Range(1,3).Select(v=>AssetDatabase.LoadAssetAtPath<GameObject>($"{Folder}/Prefabs/LGL_{f}_{v:00}.prefab"))).ToArray();
        if(prefabs.Any(p=>!p))throw new Exception("Import pack first");
        var root=new GameObject(Root+" - building");root.transform.SetParent(GameObject.Find("UNDERWATER MAP v01").transform,false);
        var counts=new int[5];var positions=new List<Vector3>();var clusters=new List<Vector3>();var report=new StringBuilder();int rejected=0,barren=0,crystals=0;
        try{using(var surface=new Surface()){
            // Stable global cells produce patchy habitats independent of traversal order.
            var cells=new List<Vector2Int>();
            for(int x=Mathf.FloorToInt(settings.demoMin.x/settings.cellSize);x<Mathf.CeilToInt(settings.demoMax.x/settings.cellSize);x++)
            for(int z=Mathf.FloorToInt(settings.demoMin.y/settings.cellSize);z<Mathf.CeilToInt(settings.demoMax.y/settings.cellSize);z++)cells.Add(new Vector2Int(x,z));
            cells=cells.OrderBy(c=>Random(c.x,c.y,settings.seed,90)).ToList();
            foreach(var cell in cells){int x=cell.x,z=cell.y;float px=(x+Random(x,z,settings.seed,1))*settings.cellSize,pz=(z+Random(x,z,settings.seed,2))*settings.cellSize;
                if(px<settings.demoMin.x||pz<settings.demoMin.y||px>=settings.demoMax.x||pz>=settings.demoMax.y)continue;
                if(Noise(px,pz,settings.regionSize,settings.seed)<settings.barrenThreshold){barren++;continue;}
                if(Random(x,z,settings.seed,3)>settings.density*Noise(px,pz,12,settings.seed+17))continue;
                if(!surface.Hit(px,pz,out var hit)||hit.normal.y<settings.minimumNormalY)continue;
                float familyNoise=Noise(px,pz,19,settings.seed+49);int family=Mathf.Clamp((int)(familyNoise*7-1+Random(x,z,settings.seed,7)*2),0,4);
                int variant=Mathf.Min(2,(int)(Random(x,z,settings.seed,8)*3));float scale=Mathf.Lerp(settings.scaleRange.x,settings.scaleRange.y,Mathf.Pow(Random(x,z,settings.seed,9),2));
                var rotation=Quaternion.FromToRotation(Vector3.up,hit.normal)*Quaternion.Euler(0,Random(x,z,settings.seed,10)*360,0);
                var prefab=prefabs[family*3+variant];var mesh=prefab.GetComponentsInChildren<MeshFilter>()[0].sharedMesh;
                if(!Fit(surface,hit.point,rotation,mesh.bounds,scale,.13f,out float offset)){rejected++;continue;}
                if(positions.Count>=settings.maximumColonies)break;
                var go=(GameObject)PrefabUtility.InstantiatePrefab(prefab);go.transform.SetParent(root.transform,false);go.transform.SetPositionAndRotation(hit.point+Vector3.up*offset,rotation);go.transform.localScale=Vector3.one*scale;
                positions.Add(go.transform.position);counts[family]++;
            }
            var mineral=new Material(Shader.Find("Universal Render Pipeline/Lit")){name="Neralit rose glass",enableInstancing=true};
            mineral.SetColor("_BaseColor",new Color(.92f,.30f,.53f,.68f));mineral.SetFloat("_Smoothness",.94f);mineral.SetFloat("_Metallic",.08f);
            mineral.SetFloat("_Surface",1);mineral.SetFloat("_Blend",1);mineral.SetFloat("_SrcBlend",(float)BlendMode.One);mineral.SetFloat("_DstBlend",(float)BlendMode.OneMinusSrcAlpha);mineral.SetFloat("_SrcBlendAlpha",1);mineral.SetFloat("_DstBlendAlpha",(float)BlendMode.OneMinusSrcAlpha);mineral.SetFloat("_ZWrite",0);
            mineral.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");mineral.EnableKeyword("_ALPHAPREMULTIPLY_ON");mineral.EnableKeyword("_EMISSION");mineral.SetColor("_EmissionColor",new Color(.028f,.005f,.014f));mineral.SetOverrideTag("RenderType","Transparent");mineral.renderQueue=3000;mineral.SetShaderPassEnabled("ShadowCaster",false);mineral.globalIlluminationFlags=MaterialGlobalIlluminationFlags.BakedEmissive;
            mineral=Save(mineral,Folder+"/Materials/Neralit rose glass.mat");var meshes=Enumerable.Range(0,3).Select(CrystalMesh).ToArray();
            var veins=new GameObject("Neralit clustered deposits");veins.transform.SetParent(root.transform,false);
            var hosts=Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Where(r=>r.name=="Neralit host rock").OrderBy(r=>r.transform.position.z).ToArray();
            for(int site=0;site<hosts.Length;site++){
                var center=hosts[site].bounds.center;if(!surface.Hit(center.x,center.z,out var anchor))throw new Exception("No exposed deposit surface");
                var group=new GameObject("Neralit deposit "+(site+1));group.transform.SetParent(veins.transform,false);group.transform.position=anchor.point;int members=0;
                for(int j=0;j<80&&members<12;j++){
                    float angle=Random(site,j,settings.seed,51)*Mathf.PI*2,rad=Mathf.Sqrt(Random(site,j,settings.seed,52))*.75f;
                    float x=center.x+Mathf.Cos(angle)*rad,z=center.z+Mathf.Sin(angle)*rad;
                    if(!surface.Hit(x,z,out var h)||h.normal.y<.72f||Mathf.Abs(h.point.y-anchor.point.y)>.6f)continue;
                    if(group.transform.Cast<Transform>().Any(t=>Vector2.Distance(new Vector2(t.position.x,t.position.z),new Vector2(x,z))<.20f))continue;
                    float radius=Mathf.Lerp(.10f,.17f,Random(site,j,settings.seed,53)),height=Mathf.Lerp(.45f,1.0f,Random(site,j,settings.seed,54));
                    var rot=Quaternion.FromToRotation(Vector3.up,h.normal)*Quaternion.Euler(0,Random(site,j,settings.seed,55)*360,0);
                    if(!Fit(surface,h.point,rot,new Bounds(Vector3.zero,new Vector3(radius*4,0,radius*4)),1,.07f,out float offset))continue;
                    var go=new GameObject("Rose Neralit "+members);go.transform.SetParent(group.transform,false);go.transform.SetPositionAndRotation(h.point+Vector3.up*offset,rot);go.transform.localScale=new Vector3(radius,height,radius);
                    go.AddComponent<MeshFilter>().sharedMesh=meshes[members%3];var renderer=go.AddComponent<MeshRenderer>();renderer.sharedMaterial=mineral;renderer.shadowCastingMode=ShadowCastingMode.Off;members++;crystals++;
                }
                if(members<6)throw new Exception("Deposit could not fit a visible cluster: "+site+" members "+members);
                clusters.Add(anchor.point);report.AppendLine("Deposit "+site+": "+members+" surface-fitted crystals at "+anchor.point);
            }
            report.AppendLine("Surface proxies "+surface.Count+"; barren cells "+barren+"; rejected uneven footprints "+rejected);
        }
        var old=GameObject.Find(Root);if(old)Object.DestroyImmediate(old);root.name=Root;
        EcologyOptimization.ConfigureLifeLODs(root);
        var gardens=GameObject.Find("03 Seafloor gardens");if(gardens)gardens.SetActive(false);
        foreach(var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Where(r=>r.transform.position.y < -150 && (r.name=="Sponge finger"||r.name=="Encrusting colony")))r.gameObject.SetActive(false);
        foreach(var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Where(r=>r.name=="Neralit crystal"))r.gameObject.SetActive(false);
        if(positions.Count==0||clusters.Count==0)throw new Exception("Empty generation");
        report.AppendLine("Colonies "+positions.Count+" (all on rock), families "+string.Join(",",counts)+"; crystals "+crystals+"; seed "+settings.seed);
        AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
        File.WriteAllText(Output+"/Generate.txt","PASS\n"+report);File.WriteAllLines(Output+"/DepositPositions.txt",clusters.Select(p=>$"{p.x:R}|{p.y:R}|{p.z:R}"));
        Selection.activeGameObject=root;
        }catch{if(root&&root.name.EndsWith("building"))Object.DestroyImmediate(root);throw;}
    },"Generate.txt");
}




