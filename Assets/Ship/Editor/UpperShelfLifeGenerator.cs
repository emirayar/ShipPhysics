using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;
using Odysseyus.Ecology;

public static class UpperShelfLifeGenerator
{
    const string Folder="Assets/Ship/UpperShelfLife";
    const string RootName="09 Upper shelf ecology";
    const string ScenePath="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity";
    static string Output=>Path.GetFullPath("MapPreviews/UpperShelfLife");
    static void Guard(){if(EditorApplication.isPlaying||SceneManager.GetActiveScene().path!=ScenePath)throw new Exception("Open underwater v02 in Edit Mode.");}
    static T Save<T>(T asset,string path) where T:UnityEngine.Object
    {
        var existing=AssetDatabase.LoadAssetAtPath<T>(path);
        if(existing){EditorUtility.CopySerialized(asset,existing);UnityEngine.Object.DestroyImmediate(asset);return existing;}
        AssetDatabase.CreateAsset(asset,path);return asset;
    }
    [MenuItem("Tools/Odysseyus/Upper Shelf Life/1 Import Pack")]
    public static void Import()
    {
        Directory.CreateDirectory(Output);
        try
        {
            foreach(var dir in new[]{"Materials","Prefabs","Meshes","Generated"})Directory.CreateDirectory(Folder+"/"+dir);
            AssetDatabase.Refresh();
            string[] tex={"Sponge_PaleOchre","Branch_Bone","Crust_DustyRose","Algae_OliveBurgundy"};
            var mats=new Material[5];
            for(int i=0;i<4;i++)
            {
                var m=new Material(Shader.Find("Universal Render Pipeline/Lit")){name=tex[i]};
                m.SetTexture("_BaseMap",AssetDatabase.LoadAssetAtPath<Texture2D>(Folder+"/Textures/"+tex[i]+"_BaseColor.png"));
                m.SetFloat("_Smoothness",.22f);m.SetFloat("_Metallic",0);
                mats[i]=Save(m,Folder+"/Materials/"+tex[i]+".mat");
            }
            var rim=new Material(mats[2]){name="Crust growth edge"};rim.SetTexture("_BaseMap",null);rim.SetColor("_BaseColor",new Color(.665f,.517f,.575f));
            mats[4]=Save(rim,Folder+"/Materials/Crust growth edge.mat");
            var settings=AssetDatabase.LoadAssetAtPath<ShelfLifeSettings>(Folder+"/UpperShelfEcology.asset");
            if(!settings){settings=ScriptableObject.CreateInstance<ShelfLifeSettings>();AssetDatabase.CreateAsset(settings,Folder+"/UpperShelfEcology.asset");}
            string[] families={"CupSponge","BranchColony","CrustColony","ShortAlgae"};
            var groups=new List<GameObject[]>();var log=new StringBuilder();
            for(int f=0;f<4;f++)
            {
                var group=new GameObject[3];
                for(int v=0;v<3;v++)
                {
                    string name=$"USL_{families[f]}_{v+1:00}",path=Folder+"/Models/"+name+".fbx";
                    var importer=(ModelImporter)AssetImporter.GetAtPath(path);
                    importer.isReadable=true;importer.importAnimation=false;importer.addCollider=false;importer.materialImportMode=ModelImporterMaterialImportMode.None;importer.SaveAndReimport();
                    var instance=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path));
                    try
                    {
                        instance.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);
                        var filters=instance.GetComponentsInChildren<MeshFilter>();if(filters.Length!=1)throw new Exception(name+" expected one mesh.");
                        var filter=filters[0];var mesh=UnityEngine.Object.Instantiate(filter.sharedMesh);mesh.name=name;
                        // This pack's baked FBX coordinates retain Blender Z-up. Normalize once,
                        // so every prefab and procedural surface fit uses Unity Y-up in metres.
                        var matrix=Matrix4x4.Rotate(Quaternion.Euler(-90,0,0))*filter.transform.localToWorldMatrix;mesh.vertices=mesh.vertices.Select(p=>matrix.MultiplyPoint3x4(p)).ToArray();
                        mesh.normals=mesh.normals.Select(n=>matrix.inverse.transpose.MultiplyVector(n).normalized).ToArray();
                        mesh.RecalculateBounds();mesh.RecalculateTangents();
                        if(mesh.bounds.size.y>2||mesh.bounds.size.x>3||mesh.bounds.size.x<.1f)throw new Exception("Unexpected metre scale: "+name+mesh.bounds);
                        mesh=Save(mesh,Folder+"/Meshes/"+name+".asset");
                        var prefab=new GameObject(name);prefab.AddComponent<MeshFilter>().sharedMesh=mesh;
                        prefab.AddComponent<MeshRenderer>().sharedMaterials=Enumerable.Range(0,mesh.subMeshCount).Select(i=>i==0?mats[f]:mats[4]).ToArray();
                        group[v]=PrefabUtility.SaveAsPrefabAsset(prefab,Folder+"/Prefabs/"+name+".prefab");UnityEngine.Object.DestroyImmediate(prefab);
                        log.AppendLine(name+": "+mesh.bounds.size+", "+mesh.triangles.Length/3+" triangles");
                    }
                    finally{UnityEngine.Object.DestroyImmediate(instance);}
                }
                groups.Add(group);
            }
            settings.cups=groups[0];settings.branches=groups[1];settings.crusts=groups[2];settings.algae=groups[3];settings.materials=mats;
            EditorUtility.SetDirty(settings);AssetDatabase.SaveAssets();File.WriteAllText(Output+"/Import.txt","PASS\n"+log);
        }
        catch(Exception e){File.WriteAllText(Output+"/Import.txt",e.ToString());throw;}
    }

    sealed class Surface : IDisposable
    {
        readonly Scene scene;
        readonly Dictionary<Collider,bool> rock=new Dictionary<Collider,bool>();
        readonly Dictionary<Vector2Int,List<Collider>> spatial=new Dictionary<Vector2Int,List<Collider>>();
        public int Count=>rock.Count;
        public Surface()
        {
            var sources=UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None);
            scene=EditorSceneManager.NewPreviewScene();
            foreach(var r in sources)
            {
                bool shelf=r.name.StartsWith("West shelf ")||r.name.StartsWith("East shelf ");
                bool shell=r.GetComponent<CrustShell>();
                var lod=r.GetComponentInParent<LODGroup>();
                bool stone=lod&&lod.transform.IsChildOf(GameObject.Find("07 Procedural rock landscape").transform)
                    &&lod.GetLODs()[0].renderers.Contains(r)&&lod.transform.position.y>-110;
                stone=stone||shell;
                if(!shelf&&!stone)continue;
                var filter=r.GetComponent<MeshFilter>();if(!filter||!filter.sharedMesh)continue;
                var go=new GameObject(shell?"Mineral shell query":"Ecology query");SceneManager.MoveGameObjectToScene(go,scene);
                go.transform.SetPositionAndRotation(r.transform.position,r.transform.rotation);go.transform.localScale=r.transform.lossyScale;
                var collider=go.AddComponent<MeshCollider>();collider.sharedMesh=filter.sharedMesh;rock.Add(collider,stone);
                var bounds=r.bounds;
                for(int x=Mathf.FloorToInt(bounds.min.x/16);x<=Mathf.FloorToInt(bounds.max.x/16);x++)
                for(int z=Mathf.FloorToInt(bounds.min.z/16);z<=Mathf.FloorToInt(bounds.max.z/16);z++)
                {
                    var key=new Vector2Int(x,z);if(!spatial.TryGetValue(key,out var cell)){cell=new List<Collider>();spatial.Add(key,cell);}cell.Add(collider);
                }
            }
            Physics.SyncTransforms();
        }
        public bool Hit(float x,float z,out RaycastHit hit,out bool isRock)
        {
            hit=default;isRock=false;bool found=false;float distance=110;
            if(!spatial.TryGetValue(new Vector2Int(Mathf.FloorToInt(x/16),Mathf.FloorToInt(z/16)),out var cell))return false;
            var ray=new Ray(new Vector3(x,0,z),Vector3.down);
            foreach(var collider in cell)if(collider.Raycast(ray,out var candidate,distance)){found=true;hit=candidate;distance=candidate.distance;isRock=rock[collider];}
            return found;
        }
        public void Dispose(){EditorSceneManager.ClosePreviewScene(scene);}
    }

    sealed class Bucket
    {
        public List<Vector3> vertices=new List<Vector3>();
        public List<Vector3> normals=new List<Vector3>();
        public List<Vector2> uv=new List<Vector2>();
        public List<int> triangles=new List<int>();
        public void Add(Mesh mesh,Vector3[] v,Vector3[] n,int sub)
        {
            // Remap only vertices used by this material, avoiding duplicate unused rims.
            var mapping=new Dictionary<int,int>();var u=mesh.uv;
            foreach(int index in mesh.GetTriangles(sub))
            {
                if(!mapping.TryGetValue(index,out int dest))
                {dest=vertices.Count;mapping.Add(index,dest);vertices.Add(v[index]);normals.Add(n[index]);uv.Add(u.Length>index?u[index]:Vector2.zero);}
                triangles.Add(dest);
            }
        }
    }
    struct Placement
    {
        public int x,z,species,variant;public Vector3 position,normal;public bool rock;public Collider surface;
    }
    static List<Placement> Sample(Vector2Int chunk,ShelfLifeSettings s,Surface surface)
    {
        var list=new List<Placement>();
        float minX=chunk.x*s.chunkSize,minZ=chunk.y*s.chunkSize;
        for(int x=Mathf.FloorToInt(minX/s.cellSize)-1;x<=Mathf.CeilToInt((minX+s.chunkSize)/s.cellSize);x++)
        for(int z=Mathf.FloorToInt(minZ/s.cellSize)-1;z<=Mathf.CeilToInt((minZ+s.chunkSize)/s.cellSize);z++)
        {
            var p=ShelfHabitat.Position(x,z,s);
            if(Mathf.FloorToInt(p.x/s.chunkSize)!=chunk.x||Mathf.FloorToInt(p.y/s.chunkSize)!=chunk.y)continue;
            if(Mathf.Abs(p.x)>=s.worldHalfSize.x||Mathf.Abs(p.y)>=s.worldHalfSize.y)continue;
            if(ShelfHabitat.Region(p,s)<s.barrenThreshold)continue;
            if(!surface.Hit(p.x,p.y,out var hit,out bool rock)||hit.normal.y<.65f)continue;
            int species=ShelfHabitat.Species(x,z,p,rock,s.seaLevel-hit.point.y,s);if(species<0)continue;
            list.Add(new Placement{x=x,z=z,species=species,variant=(int)(ShelfHabitat.Random(x,z,s.seed,6)*3),position=hit.point,normal=hit.normal,rock=rock,surface=hit.collider});
        }
        // A hash priority budget avoids a visible 'first half of chunk' density cutoff.
        return list.OrderBy(p=>ShelfHabitat.Hash(p.x,p.z,s.seed,77)).Take(s.maximumPerChunk)
            .Where(p=>p.position.x>=s.demoMin.x&&p.position.z>=s.demoMin.y&&p.position.x<s.demoMax.x&&p.position.z<s.demoMax.y).ToList();
    }

    [MenuItem("Tools/Odysseyus/Upper Shelf Life/2 Generate Demo")]
    public static void Generate()
    {
        Guard();Directory.CreateDirectory(Output);var scene=SceneManager.GetActiveScene();
        EditorSceneManager.SaveScene(scene,"Assets/Scenes/Odysseyus_BeforeEcology_"+DateTime.Now.ToString("yyyyMMdd_HHmmss")+".unity",true);
        try
        {
            var s=AssetDatabase.LoadAssetAtPath<ShelfLifeSettings>(Folder+"/UpperShelfEcology.asset");if(!s||s.cups.Length!=3)throw new Exception("Import pack first.");
            if(s.chunkSize<8||s.cellSize<.5f||s.regionScale<=0||s.patchScale<=0||s.demoMax.x<=s.demoMin.x||s.demoMax.y<=s.demoMin.y)throw new Exception("Invalid generation settings.");
            if((Mathf.CeilToInt(s.demoMax.x/s.chunkSize)-Mathf.FloorToInt(s.demoMin.x/s.chunkSize))*(Mathf.CeilToInt(s.demoMax.y/s.chunkSize)-Mathf.FloorToInt(s.demoMin.y/s.chunkSize))>256)throw new Exception("Bake at most 256 chunks per region. World bounds are not the bake region; use successive regions for a larger world.");
            // Build into a new root. A failed build preserves the previous generation.
            var root=new GameObject(RootName+" - building");SceneManager.MoveGameObjectToScene(root,scene);
            string generation=Folder+"/Generated/"+DateTime.Now.ToString("yyyyMMdd_HHmmss");Directory.CreateDirectory(generation);AssetDatabase.Refresh();
            var report=new StringBuilder();int total=0,failedFit=0,empty=0,barren=0,cells=0;long triangles=0;var counts=new int[4];int rocks=0;var signatures=new List<string>();
            var closeups=new List<Vector3>();var positions=new List<Vector3>();var shellCounts=new int[4];var shellCups=new List<Vector3>();
            try
            {
                using(var surface=new Surface())
                {
                    report.AppendLine("Accurate upper-surface proxies: "+surface.Count);
                    int minX=Mathf.FloorToInt(s.demoMin.x/s.chunkSize),maxX=Mathf.CeilToInt(s.demoMax.x/s.chunkSize),minZ=Mathf.FloorToInt(s.demoMin.y/s.chunkSize),maxZ=Mathf.CeilToInt(s.demoMax.y/s.chunkSize);
                    for(int cx=minX;cx<maxX;cx++)for(int cz=minZ;cz<maxZ;cz++)
                    {
                        var coordinate=new Vector2Int(cx,cz);var samples=Sample(coordinate,s,surface);var repeat=Sample(coordinate,s,surface);
                        if(!samples.Select(p=>(p.x,p.z,p.species)).SequenceEqual(repeat.Select(p=>(p.x,p.z,p.species))))throw new Exception("Non-deterministic sampler.");
                        var buckets=Enumerable.Range(0,5).Select(i=>new Bucket()).ToArray();var localCounts=new int[4];int localRocks=0;
                        foreach(var p in samples)
                        {
                            // Encrusting growth is part of the rock material, across both LODs.
                            // Keep its habitat slots reserved so the other species do not move.
                            if(p.species==2){if(p.normal.y>.88f)closeups.Add(p.position);continue;}
                            var prefabs=new[]{s.cups,s.branches,s.crusts,s.algae};var mesh=prefabs[p.species][p.variant].GetComponent<MeshFilter>().sharedMesh;
                            float scale=Mathf.Lerp(.65f,2.4f,Mathf.Pow(ShelfHabitat.Random(p.x,p.z,s.seed,7),2));
                            // Jittered cells retain .75*cellSize separation, including across chunk edges.
                            scale=Mathf.Min(scale,s.cellSize*1.5f/new Vector2(mesh.bounds.size.x,mesh.bounds.size.z).magnitude);
                            var rotation=Quaternion.FromToRotation(Vector3.up,p.normal)*Quaternion.Euler(0,ShelfHabitat.Random(p.x,p.z,s.seed,8)*360,0);
                            var matrix=Matrix4x4.TRS(p.position+p.normal*.008f,rotation,Vector3.one*scale);
                            var sourceVertices=mesh.vertices;var v=sourceVertices.Select(point=>matrix.MultiplyPoint3x4(point)).ToArray();
                            var sourceNormals=mesh.normals;var n=sourceNormals.Select(normal=>(rotation*normal).normalized).ToArray();bool valid=true;
                            if(p.species==2)
                            {
                                // Fit each vertex to the render mesh; the gameplay collider is deliberately coarser.
                                for(int i=0;i<v.Length;i++)
                                {
                                    var flat=Quaternion.Euler(0,ShelfHabitat.Random(p.x,p.z,s.seed,8)*360,0)*(sourceVertices[i]*scale)+p.position;
                                    if(!surface.Hit(flat.x,flat.z,out var hit,out var stone)||!stone||hit.collider!=p.surface||hit.normal.y<.5f||Mathf.Abs(hit.point.y-p.position.y)>1.3f){valid=false;break;}
                                    v[i]=hit.point+Vector3.up*(.007f+(sourceVertices[i].y-mesh.bounds.min.y)*scale);
                                    n[i]=Quaternion.FromToRotation(Vector3.up,hit.normal)*sourceNormals[i];
                                }
                            }
                            else
                            {
                                // The attachment footprint must remain on one continuous surface.
                                for(int j=0;j<4;j++)
                                {
                                    float angle=j*Mathf.PI*.5f,radius=(p.species==1?.08f:.16f)*scale;
                                    if(!surface.Hit(p.position.x+Mathf.Cos(angle)*radius,p.position.z+Mathf.Sin(angle)*radius,out var h,out _)||h.collider!=p.surface||Mathf.Abs(h.point.y-p.position.y)>.28f){valid=false;break;}
                                }
                            }
                            if(!valid){failedFit++;continue;}
                            for(int sub=0;sub<mesh.subMeshCount;sub++)buckets[sub==0?p.species:4].Add(mesh,v,n,sub);
                            localCounts[p.species]++;counts[p.species]++;total++;if(p.rock){rocks++;localRocks++;}
                            if(p.surface.name=="Mineral shell query"){shellCounts[p.species]++;if(p.species==0)shellCups.Add(p.position);}
                            signatures.Add($"{p.x},{p.z}:{p.species}/{p.variant}");positions.Add(p.position);if(p.species==2)closeups.Add(p.position);
                        }
                        if(localCounts.Sum()==0){empty++;continue;}
                        var go=new GameObject($"Habitat {cx},{cz}");go.transform.SetParent(root.transform,false);
                        var chunk=go.AddComponent<ShelfLifeChunk>();chunk.coordinate=coordinate;chunk.colonies=localCounts.Sum();chunk.rockColonies=localRocks;chunk.speciesCounts=localCounts;chunk.visibleDistance=s.visibleDistance;
                        bool first=true;
                        for(int b=0;b<buckets.Length;b++)
                        {
                            var data=buckets[b];if(data.vertices.Count==0)continue;
                            var mesh=new Mesh{name=$"Habitat {cx},{cz} material {b}",indexFormat=IndexFormat.UInt32};mesh.SetVertices(data.vertices);mesh.SetNormals(data.normals);mesh.SetUVs(0,data.uv);mesh.SetTriangles(data.triangles,0);mesh.RecalculateBounds();mesh.RecalculateTangents();
                            AssetDatabase.CreateAsset(mesh,$"{generation}/{cx}_{cz}_{b}.asset");triangles+=data.triangles.Count/3;
                            var child=new GameObject("Combined "+s.materials[b].name);child.transform.SetParent(go.transform,false);child.AddComponent<MeshFilter>().sharedMesh=mesh;
                            var renderer=child.AddComponent<MeshRenderer>();renderer.sharedMaterial=s.materials[b];renderer.shadowCastingMode=ShadowCastingMode.Off;
                            if(first){chunk.worldBounds=mesh.bounds;first=false;}else chunk.worldBounds.Encapsulate(mesh.bounds);
                        }
                    }
                    // Independent habitat coverage sampling, including intentionally empty regions.
                    for(float x=s.demoMin.x;x<s.demoMax.x;x+=2)for(float z=s.demoMin.y;z<s.demoMax.y;z+=2){cells++;if(ShelfHabitat.Region(new Vector2(x,z),s)<s.barrenThreshold)barren++;}
                }
                if(total==0)throw new Exception("No colonies generated; inspect query surfaces.");
                var old=GameObject.Find(RootName);
                if(old)
                {
                    // Replace complete intersecting chunks only; other baked regions survive.
                    foreach(var chunk in old.GetComponentsInChildren<ShelfLifeChunk>())
                    {
                        var c=chunk.coordinate;
                        if(c.x>=Mathf.FloorToInt(s.demoMin.x/s.chunkSize)&&c.x<Mathf.CeilToInt(s.demoMax.x/s.chunkSize)&&c.y>=Mathf.FloorToInt(s.demoMin.y/s.chunkSize)&&c.y<Mathf.CeilToInt(s.demoMax.y/s.chunkSize))UnityEngine.Object.DestroyImmediate(chunk.gameObject);
                    }
                    while(root.transform.childCount>0)root.transform.GetChild(0).SetParent(old.transform,true);
                    UnityEngine.Object.DestroyImmediate(root);root=old;
                }
                root.name=RootName;
                int coatedRenderers=CorallineRockCoating.Apply(s);
                EditorUtility.SetDirty(s);
                AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
                signatures.Sort(StringComparer.Ordinal);File.WriteAllLines(Output+"/PlacementSignature.txt",signatures);
                report.AppendLine($"PASS: {total} colonies, {rocks} on rock ({100f*rocks/total:F1}%), {triangles} triangles.");
                report.AppendLine($"Cups {counts[0]}, branches {counts[1]}, algae {counts[3]}. Rock material configuration checked on {coatedRenderers} LOD renderers.");
                report.AppendLine($"Attached to solid shell tops: cups {shellCounts[0]}, branches {shellCounts[1]}, algae {shellCounts[3]}.");
                report.AppendLine($"{root.transform.childCount} populated chunks, {empty} empty chunks, {100f*barren/cells:F1}% macro barren area, {failedFit} unsafe attachments rejected.");
                report.AppendLine("Repeated chunk sampling identical. Generated content has no colliders. Previous scene saved before generation.");
                File.WriteAllText(Output+"/Generation.txt",report.ToString());
                if(shellCups.Count>0)closeups=shellCups;
                if(closeups.Count>0){var selected=closeups.OrderByDescending(p=>positions.Count(q=>(p-q).sqrMagnitude<100)).First();File.WriteAllText(Output+"/CloseupPosition.txt",FormattableString.Invariant($"{selected.x:R}|{selected.y:R}|{selected.z:R}"));}
            }
            catch{if(root&&root.name.EndsWith("building"))UnityEngine.Object.DestroyImmediate(root);throw;}
        }
        catch(Exception e){File.WriteAllText(Output+"/Generation.txt",e.ToString());throw;}
    }

    [MenuItem("Tools/Odysseyus/Upper Shelf Life/3 Verify and Preview")]
    public static void Verify()
    {
        Guard();Directory.CreateDirectory(Output);
        try
        {
            var root=GameObject.Find(RootName);if(!root||root.GetComponentsInChildren<Collider>().Length!=0)throw new Exception("Missing ecology or unexpected colliders.");
            CorallineRockCoating.Verify();
            var chunks=root.GetComponentsInChildren<ShelfLifeChunk>();if(chunks.Select(c=>c.coordinate).Distinct().Count()!=chunks.Length)throw new Exception("Duplicate chunks");
            var s=AssetDatabase.LoadAssetAtPath<ShelfLifeSettings>(Folder+"/UpperShelfEcology.asset");
            var expanded=UnityEngine.Object.Instantiate(s);expanded.worldHalfSize=new Vector2(7000,7000);
            try
            {
                using(var surface=new Surface())foreach(var chunk in chunks.Reverse())
                {
                    var a=Sample(chunk.coordinate,s,surface);var b=Sample(chunk.coordinate,expanded,surface);
                    if(!a.Select(p=>(p.x,p.z,p.species)).SequenceEqual(b.Select(p=>(p.x,p.z,p.species))))throw new Exception("World extent changes interior placements.");
                }
            }
            finally{UnityEngine.Object.DestroyImmediate(expanded);}
            foreach(var renderer in root.GetComponentsInChildren<MeshRenderer>())if(!renderer.sharedMaterial||ShaderUtil.ShaderHasError(renderer.sharedMaterial.shader))throw new Exception("Invalid material");
            foreach(var filter in root.GetComponentsInChildren<MeshFilter>())foreach(var v in filter.sharedMesh.vertices)if(!float.IsFinite(v.x)||!float.IsFinite(v.y)||!float.IsFinite(v.z)||v.y < -102)throw new Exception("Invalid or lower-level vertex");
            UnderwaterSedimentV02.VerifyAndRender();
            var parts=File.ReadAllText(Output+"/CloseupPosition.txt").Split('|').Select(value=>float.Parse(value,System.Globalization.CultureInfo.InvariantCulture)).ToArray();var p=new Vector3(parts[0],parts[1],parts[2]);
            var cameraObject=new GameObject("Ecology preview temporary");var lightObject=new GameObject("Ecology inspection light temporary");
            try
            {
                var camera=cameraObject.AddComponent<Camera>();camera.enabled=false;camera.fieldOfView=55;camera.nearClipPlane=.05f;camera.farClipPlane=150;
                camera.backgroundColor=new Color(.012f,.05f,.065f);camera.clearFlags=CameraClearFlags.SolidColor;
                camera.transform.position=p+new Vector3(2.8f,3.6f,-4.5f);camera.transform.LookAt(p+Vector3.up*.2f);
                var light=lightObject.AddComponent<Light>();light.type=LightType.Spot;light.range=20;light.spotAngle=85;light.intensity=6;light.transform.SetPositionAndRotation(camera.transform.position,camera.transform.rotation);
                Capture(camera,Output+"/RockLifeCloseup.png");
                camera.transform.position=p+new Vector3(10,15,-19);camera.transform.LookAt(p);light.transform.SetPositionAndRotation(camera.transform.position,camera.transform.rotation);light.range=60;light.intensity=12;
                Capture(camera,Output+"/HabitatPatch.png");
            }
            finally{UnityEngine.Object.DestroyImmediate(cameraObject);UnityEngine.Object.DestroyImmediate(lightObject);}
            File.WriteAllText(Output+"/Validation.txt","PASS: no duplicate chunks; reversed chunk order and expanded world bounds retain placements; finite upper-shelf meshes, valid shaders, no ecology colliders, existing descent and 29 route samples clear. Previews rendered with temporary inspection light; light not saved.");
        }
        catch(Exception e){File.WriteAllText(Output+"/Validation.txt",e.ToString());throw;}
    }
    static void Capture(Camera camera,string path)
    {
        var rt=new RenderTexture(1440,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);rt.Create();var active=RenderTexture.active;
        var tex=new Texture2D(1440,900,TextureFormat.RGB24,false);
        try{camera.targetTexture=rt;camera.Render();RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1440,900),0,0);tex.Apply();File.WriteAllBytes(path,tex.EncodeToPNG());}
        finally{camera.targetTexture=null;RenderTexture.active=active;rt.Release();UnityEngine.Object.DestroyImmediate(rt);UnityEngine.Object.DestroyImmediate(tex);}
    }
}


