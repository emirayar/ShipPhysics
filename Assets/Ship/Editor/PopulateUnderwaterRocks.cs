using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;

// Uses a small shared mesh library rather than allocating unique meshes for every instance.
public static class PopulateUnderwaterRocks
{
    const string Folder="Assets/Ship/ProceduralRocks/MapLibrary";
    const string RootName="07 Procedural rock landscape";
    static Mesh[] high,low;
    static Material basalt,weathered;
    static System.Random rng;
    static float R(float a,float b)=>Mathf.Lerp(a,b,(float)rng.NextDouble());
    static float Deep(float y)=>-1.5f+(y+1.5f)*3.1f;
    static float Ground(float x,float z,bool upper)=>Deep(upper?UnderwaterMapBuilder.Top(x,z):UnderwaterMapBuilder.Floor(x,z));
    static Transform Group(string n,Transform parent){var g=new GameObject(n);g.transform.SetParent(parent,false);return g.transform;}
    static GameObject Place(string name,Vector3 position,Vector3 size,Transform parent,int variant,bool collision=true)
    {
        var go=new GameObject(name);go.transform.SetParent(parent,false);go.transform.position=position;go.transform.localScale=size;go.transform.rotation=Quaternion.Euler(0,R(0,360),0);
        Material mat=R(0,1)<.13f?weathered:basalt;
        Renderer Child(string n,Mesh mesh){var g=new GameObject(n);g.transform.SetParent(go.transform,false);g.AddComponent<MeshFilter>().sharedMesh=mesh;var r=g.AddComponent<MeshRenderer>();r.sharedMaterial=mat;return r;}
        var a=Child("LOD0",high[variant]);var b=Child("LOD1",low[variant]);
        var lod=go.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.085f,new[]{a}),new LOD(.004f,new[]{b})});lod.RecalculateBounds();
        if(collision)go.AddComponent<MeshCollider>().sharedMesh=low[variant];return go;
    }
    [MenuItem("Tools/Odysseyus/Procedural Rocks/Populate Working Underwater Map")]
    public static void Build()
    {
        var scene=SceneManager.GetActiveScene();
        if(EditorApplication.isPlaying||scene.path!=UnderwaterMapBuilder.ScenePath)throw new InvalidOperationException("Open the working underwater map copy in Edit Mode.");
        if(GameObject.Find(RootName)||AssetDatabase.IsValidFolder(Folder))throw new InvalidOperationException("Population already exists. Preserve edits.");
        var root=GameObject.Find("UNDERWATER MAP v01");if(!root)throw new Exception("Map missing");
        if(!EditorSceneManager.SaveScene(scene,AssetDatabase.GenerateUniqueAssetPath("Assets/Scenes/Odysseyus_UnderwaterMap_BeforeProceduralRocks.unity"),true))throw new Exception("Backup failed");
        AssetDatabase.CreateFolder("Assets/Ship/ProceduralRocks","MapLibrary");rng=new System.Random(912611);
        basalt=AssetDatabase.LoadAssetAtPath<Material>("Assets/Ship/ProceduralRocks/Basalt_Shared.mat");weathered=AssetDatabase.LoadAssetAtPath<Material>("Assets/Ship/ProceduralRocks/Weathered_Shared.mat");
        high=new Mesh[16];low=new Mesh[16];
        var temp=new GameObject("Temporary generator");var generator=temp.AddComponent<ProceduralUnderwaterRock>();generator.size=Vector3.one;
        for(int i=0;i<16;i++)
        {
            generator.seed=401+i*137;generator.irregularity=.65f+.025f*(i%10);generator.fracture=.62f+.035f*(i%9);
            high[i]=generator.CreateMesh(4);low[i]=generator.CreateMesh(2);high[i].name="MapRock_"+i+"_LOD0";low[i].name="MapRock_"+i+"_LOD1";
            AssetDatabase.CreateAsset(high[i],Folder+"/"+high[i].name+".asset");AssetDatabase.CreateAsset(low[i],Folder+"/"+low[i].name+".asset");
        }
        UnityEngine.Object.DestroyImmediate(temp);
        var landscape=Group(RootName,root.transform);Undo.RegisterCreatedObjectUndo(landscape.gameObject,"Populate procedural rocks");
        var upper=Group("Upper shelf - varied boulders",landscape);var lower=Group("Lower basin - varied boulders",landscape);var large=Group("Large landmarks - 15 to 60 metres",landscape);var rubble=Group("Talus fans and small fragments",landscape);
        var previous=Group("Previous rock instances - preserved disabled",landscape);
        var names=new HashSet<string>{"Upper terrace","Shelf rubble","Basin rubble","Terraced ridge crest","Garden outcrop","Upper landmark spire"};
        var old=root.GetComponentsInChildren<MeshRenderer>();int replaced=0;
        foreach(var r in old)
        {
            if(!names.Contains(r.name))continue;
            var p=r.transform.position;bool isUpper=p.y>-160;var sz=r.bounds.size;
            sz=new Vector3(Mathf.Clamp(sz.x*R(.8f,1.15f),.35f,20),Mathf.Clamp(sz.y*R(.72f,1.2f),.3f,22),Mathf.Clamp(sz.z*R(.8f,1.15f),.35f,20));
            // Keep a clear corridor on both levels. Structural shelf/ceiling meshes are untouched.
            float clearance=isUpper?UnderwaterMapBuilder.Width(p.z)+3:12;
            if(Mathf.Abs(p.x-UnderwaterMapBuilder.Center(p.z))-Mathf.Max(sz.x,sz.z)*.5f<clearance)continue;
            p.y=Ground(p.x,p.z,isUpper)-sz.y*.12f;
            Place((isUpper?"Shelf":"Basin")+" boulder "+replaced,p,sz,isUpper?upper:lower,rng.Next(16),sz.magnitude>2);
            Undo.SetTransformParent(r.transform,previous,"Preserve previous rock");r.gameObject.SetActive(false);replaced++;
        }
        previous.gameObject.SetActive(false);
        // Deliberately composed large silhouettes; centres are outside the rift and the lower route.
        var sites=new[]{
            new Vector3(-67,26,-73),new Vector3(63,33,-25),new Vector3(-69,38,38),new Vector3(67,27,86),
            new Vector3(-92,49,102),new Vector3(98,43,-98),new Vector3(-87,25,-6),new Vector3(93,32,39)};
        int landmarks=0;
        foreach(var site in sites)
        {
            float x=site.x,z=site.z,h=site.y;bool flat=landmarks%3==0;
            var size=new Vector3(flat?R(27,36):R(18,27),flat?h*.62f:h,R(18,30));
            size.y=Mathf.Min(size.y,Mathf.Max(8,(-36.5f-Ground(x,z,true))/.86f));
            Place("Upper landmark "+(++landmarks),new Vector3(x,Ground(x,z,true)-size.y*.14f,z),size,large,rng.Next(16));
        }
        for(int i=0;i<10;i++)
        {
            float z=-102+i*22,x=(i%2==0?-1:1)*R(42,69);var size=new Vector3(R(18,31),i%3==0?R(42,60):R(17,32),R(16,27));
            Place("Deep monolith "+i,new Vector3(x,Ground(x,z,false)-size.y*.14f,z),size,large,rng.Next(16));landmarks++;
            // Rubble around the base ties large formations into the sediment.
            for(int j=0;j<11;j++)
            {
                float a=R(0,Mathf.PI*2),rad=R(9,21),px=x+Mathf.Cos(a)*rad,pz=z+Mathf.Sin(a)*rad;
                if(Mathf.Abs(px-UnderwaterMapBuilder.Center(pz))<17)continue;
                float w=R(.7f,3.5f);var s=new Vector3(w,R(.4f,1.9f),w*R(.7f,1.5f));
                Place("Talus fragment",new Vector3(px,Ground(px,pz,false)-s.y*.14f,pz),s,rubble,rng.Next(16),w>1.5f);
            }
        }
        Physics.SyncTransforms();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
        Debug.Log("PROCEDURAL MAP: replaced "+replaced+" old rocks; "+landmarks+" large landmarks; 16 shared seed shapes; 2 shared materials. Geological depths retained.");
        VerifyAndRender();
    }
    [MenuItem("Tools/Odysseyus/Procedural Rocks/Verify Populated Map")]
    public static void VerifyAndRender()
    {
        if(SceneManager.GetActiveScene().path!=UnderwaterMapBuilder.ScenePath)throw new InvalidOperationException("Wrong scene");
        var root=GameObject.Find(RootName);if(!root)throw new Exception("Population missing");Physics.SyncTransforms();
        for(int z=-90;z<=50;z+=5)
        {
            var p=new Vector3(UnderwaterMapBuilder.Center(z),-190,z);
            foreach(var c in Physics.OverlapSphere(p,2))if(c.transform.IsChildOf(root.transform))throw new Exception("New rock blocks lower route at "+z);
        }
        if(Physics.SphereCast(new Vector3(UnderwaterMapBuilder.Center(-35),-35,-35),1.2f,Vector3.down,out var hit,155))throw new Exception("Descent blocked by "+hit.collider.name);
        foreach(var r in root.GetComponentsInChildren<MeshRenderer>())if(!r.sharedMaterial||!r.GetComponent<MeshFilter>().sharedMesh)throw new Exception("Missing asset");
        UnderwaterMapBuilder.RenderPreviews();
        Selection.activeGameObject=root;var camera=GameObject.Find("Map Preview - Upper Rift").transform;
        if(SceneView.lastActiveSceneView)SceneView.lastActiveSceneView.LookAt(camera.position+camera.forward*50,camera.rotation,50,false,true);
        Debug.Log("PROCEDURAL MAP PASS: 29 route-clearance checks, open descent, material and mesh references valid. Rendered both depth levels.");
    }
    [MenuItem("Tools/Odysseyus/Procedural Rocks/Finish Map Rock Placement")]
    public static void Finish()
    {
        if(SceneManager.GetActiveScene().path!=UnderwaterMapBuilder.ScenePath)throw new Exception("Wrong scene");
        var root=GameObject.Find(RootName);if(!root)throw new Exception("Map rocks missing");
        var remap=new Dictionary<Material,Material>();int count=0;float shallowest=999;
        foreach(var lod in root.GetComponentsInChildren<LODGroup>())
        {
            var p=lod.transform.position;bool upper=p.y>-160;var r=lod.GetLODs()[0].renderers[0];var bounds=r.bounds;float ground=Ground(p.x,p.z,upper);
            for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++)ground=Mathf.Min(ground,Ground(p.x+x*bounds.size.x*.32f,p.z+z*bounds.size.z*.32f,upper));
            p.y=ground-bounds.size.y*.08f;lod.transform.position=p;count++;
            foreach(var renderer in lod.GetComponentsInChildren<MeshRenderer>())
            {
                var original=renderer.sharedMaterial;
                if(!remap.TryGetValue(original,out var material))
                {
                    string path=Folder+"/"+original.name+"_Landscape.mat";material=AssetDatabase.LoadAssetAtPath<Material>(path);
                    if(!material){material=new Material(original){name=original.name+"_Landscape"};material.SetFloat("_Tiling",.30f);material.SetFloat("_MacroVariation",.85f);AssetDatabase.CreateAsset(material,path);}
                    remap.Add(original,material);
                }
                renderer.sharedMaterial=material;
            }
            if(lod.name.StartsWith("Upper landmark"))shallowest=Mathf.Min(shallowest,-1.5f-r.bounds.max.y);
        }
        Physics.SyncTransforms();EditorSceneManager.SaveScene(SceneManager.GetActiveScene());VerifyAndRender();Debug.Log("PLACEMENT FINISH: "+count+" rocks seated; shallowest upper landmark top="+shallowest+"m. Two landscape materials.");
    }
}
