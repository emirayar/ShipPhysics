using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;

public static class NeralitPlacement
{
    const string Root = "Assets/Ship/Neralit";
    const string Field = "Neralit - Upper Sparse";
    static float Range(System.Random r, float lo, float hi) => Mathf.Lerp(lo, hi, (float)r.NextDouble());

    [MenuItem("Tools/Odysseyus/Neralit/1 - Import Mineral Prefabs")]
    public static void Import()
    {
        Directory.CreateDirectory(Root + "/Materials");
        Directory.CreateDirectory(Root + "/Prefabs");
        AssetDatabase.Refresh();
        foreach (var path in Directory.GetFiles(Root + "/Models", "*.fbx").OrderBy(x => x))
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            importer.globalScale = 1;
            importer.bakeAxisConversion = true;
            importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            importer.SaveAndReimport();
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            var prefabPath = Root + "/Prefabs/" + model.name + ".prefab";
            if (AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath)) continue;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(model);
            try
            {
                foreach (var renderer in go.GetComponentsInChildren<MeshRenderer>())
                {
                    renderer.sharedMaterials = renderer.sharedMaterials.Select(source =>
                    {
                        string name = source ? source.name : "Neralit - rose crimson";
                        string mp = Root + "/Materials/" + name + ".mat";
                        var mat = AssetDatabase.LoadAssetAtPath<Material>(mp);
                        if (!mat)
                        {
                            mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                            var color = name.Contains("pink") ? new Color(.67f,.18f,.26f) : name.Contains("wine") ? new Color(.22f,.018f,.045f) : new Color(.43f,.048f,.10f);
                            mat.SetColor("_BaseColor", color); mat.SetFloat("_Metallic", .16f);
                            mat.SetFloat("_Smoothness", .73f); mat.enableInstancing = true;
                            AssetDatabase.CreateAsset(mat, mp);
                        }
                        return mat;
                    }).ToArray();
                    var mc = renderer.gameObject.AddComponent<MeshCollider>();
                    mc.sharedMesh = renderer.GetComponent<MeshFilter>().sharedMesh;
                }
                var bounds = BoundsOf(go);
                // Put the prefab origin at the actual bottom centre after FBX axis conversion.
                var wrapper = new GameObject(model.name);
                go.transform.SetParent(wrapper.transform, true);
                go.transform.position -= new Vector3(bounds.center.x, bounds.min.y, bounds.center.z);
                PrefabUtility.SaveAsPrefabAsset(wrapper, prefabPath);
                UnityEngine.Object.DestroyImmediate(wrapper);
            }
            finally { if (go) UnityEngine.Object.DestroyImmediate(go); }
        }
        if (!AssetDatabase.LoadAssetAtPath<NeralitDistributionSettings>(Root + "/Distribution.asset"))
            AssetDatabase.CreateAsset(ScriptableObject.CreateInstance<NeralitDistributionSettings>(), Root + "/Distribution.asset");
        AssetDatabase.SaveAssets();
        Debug.Log("NERALIT IMPORT PASS: " + Prefabs().Length + " prefabs");
    }

    static GameObject[] Prefabs() => AssetDatabase.FindAssets("t:Prefab", new[]{Root + "/Prefabs"}).Select(AssetDatabase.GUIDToAssetPath).OrderBy(x=>x).Select(AssetDatabase.LoadAssetAtPath<GameObject>).ToArray();
    public static Bounds BoundsOf(GameObject go)
    {
        var rs = go.GetComponentsInChildren<Renderer>(); var b = rs[0].bounds;
        foreach (var r in rs.Skip(1)) b.Encapsulate(r.bounds); return b;
    }
    static MeshCollider[] Surfaces() => GameObject.Find("Odysseyus World V02").GetComponentsInChildren<MeshCollider>().Where(c => c.enabled && c.name.StartsWith("Upper_")).OrderBy(c=>c.name).ToArray();
    static bool Hit(MeshCollider[] surfaces, Vector3 p, out RaycastHit hit)
    {
        hit = default; bool found = false; float nearest = float.MaxValue;
        var ray = new Ray(new Vector3(p.x, 100, p.z), Vector3.down);
        foreach (var c in surfaces)
            if (c.Raycast(ray, out var h, 1000) && h.distance < nearest) {hit=h; nearest=h.distance; found=true;}
        return found;
    }

    [MenuItem("Tools/Odysseyus/Neralit/2 - Place Sparse Upper Field")]
    public static void Generate()
    {
        if (EditorApplication.isPlaying) throw new InvalidOperationException("Stop Play mode.");
        if (GameObject.Find(Field)) throw new InvalidOperationException("Existing field preserved. Adjust individual deposits or explicitly remove the field before generating again.");
        var scene = EditorSceneManager.GetActiveScene();
        if (scene.path != "Assets/Scenes/ShipWalkthrough.unity") throw new InvalidOperationException("Open ShipWalkthrough.");
        var settings = AssetDatabase.LoadAssetAtPath<NeralitDistributionSettings>(Root + "/Distribution.asset");
        var prefabs = Prefabs(); var surfaces = Surfaces();
        if (!settings || prefabs.Length != 6 || surfaces.Length != 25) throw new InvalidOperationException("Expected settings, six prefabs, and 25 Upper surfaces.");
        Directory.CreateDirectory("Backups/Neralit");
        EditorSceneManager.SaveScene(scene, "Backups/Neralit/BeforePlacement_" + DateTime.Now.ToString("yyyyMMdd_HHmmss") + ".unity", true);
        Physics.SyncTransforms();
        var random = new System.Random(settings.seed);
        var root = new GameObject(Field); Undo.RegisterCreatedObjectUndo(root, "Place upper Neralit");
        var centres = new List<Vector3>(); var positions = new List<Vector3>();
        for (int site = 0; site < settings.upperSiteCount; site++)
        {
            RaycastHit centre = default; bool found = false;
            // Rotate through the terrain chunks, then randomize locally. No seam duplication.
            var chunk = surfaces[site % surfaces.Length].bounds;
            for (int attempt = 0; attempt < 400; attempt++)
            {
                var p = new Vector3(Range(random, chunk.min.x+30,chunk.max.x-30),0,Range(random,chunk.min.z+30,chunk.max.z-30));
                if (!Hit(surfaces,p,out centre) || Vector3.Angle(centre.normal,Vector3.up)>settings.maximumSlopeDegrees) continue;
                if (centres.Any(c => Vector3.Distance(c,centre.point)<settings.minimumSiteDistance)) continue;
                found=true; break;
            }
            if (!found) throw new InvalidOperationException("No suitable surface for site " + site);
            centres.Add(centre.point);
            var siteRoot = new GameObject("Upper Site " + site.ToString("D3")); siteRoot.transform.SetParent(root.transform); siteRoot.transform.position=centre.point;
            int count = random.Next(settings.upperPiecesPerSite.x,settings.upperPiecesPerSite.y+1);
            for(int piece=0;piece<count;piece++)
            {
                RaycastHit h=default; bool valid=false;
                for(int attempt=0;attempt<100;attempt++)
                {
                    float angle=Range(random,0,Mathf.PI*2), radius=settings.siteRadius*Mathf.Sqrt((float)random.NextDouble());
                    var p=centre.point+new Vector3(Mathf.Cos(angle)*radius,0,Mathf.Sin(angle)*radius);
                    if(!Hit(surfaces,p,out h) || Vector3.Angle(h.normal,Vector3.up)>settings.maximumSlopeDegrees)continue;
                    if(positions.Any(q=>Vector3.Distance(q,h.point)<1.5f))continue;
                    valid=true;break;
                }
                if(!valid)throw new InvalidOperationException("No valid piece position");
                var prefab=prefabs[random.Next(prefabs.Length)];
                var obj=(GameObject)PrefabUtility.InstantiatePrefab(prefab,siteRoot.transform);
                float size=Range(random,settings.upperSizeMetres.x,settings.upperSizeMetres.y);
                var b=BoundsOf(obj); float dimension=Mathf.Max(b.size.x,Mathf.Max(b.size.y,b.size.z));
                obj.transform.localScale=Vector3.one*(size/dimension);
                obj.transform.rotation=Quaternion.FromToRotation(Vector3.up,h.normal)*Quaternion.Euler(0,Range(random,0,360),0);
                obj.transform.position=h.point-h.normal*(size*.025f);
                var data=obj.AddComponent<NeralitDeposit>();
                data.stableId="upper-"+settings.seed+"-"+site.ToString("D3")+"-"+piece.ToString("D2");
                data.siteId=siteRoot.name;data.surfaceName=h.collider.name;data.formation=prefab.name;
                data.purity=Range(random,settings.upperPurity.x,settings.upperPurity.y);
                data.sizeMetres=size;data.surfacePoint=h.point;data.surfaceNormal=h.normal;
                obj.name=data.stableId+" "+prefab.name;positions.Add(h.point);
            }
        }
        Validate(); EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
        Selection.activeGameObject=root;
    }

    [MenuItem("Tools/Odysseyus/Neralit/3 - Validate Upper Field")]
    public static void Validate()
    {
        var deposits=GameObject.Find(Field).GetComponentsInChildren<NeralitDeposit>();var surfaces=Surfaces();
        var settings=AssetDatabase.LoadAssetAtPath<NeralitDistributionSettings>(Root+"/Distribution.asset");
        if(deposits.Select(d=>d.stableId).Distinct().Count()!=deposits.Length)throw new Exception("Duplicate IDs");
        foreach(var d in deposits)
        {
            if(d.layer!="Upper" || !Hit(surfaces,d.surfacePoint,out var h) || Vector3.Distance(h.point,d.surfacePoint)>.03f)throw new Exception("Invalid surface: "+d.name);
            if(d.purity<settings.upperPurity.x || d.purity>settings.upperPurity.y || d.sizeMetres<settings.upperSizeMetres.x || d.sizeMetres>settings.upperSizeMetres.y)throw new Exception("Invalid upper range");
            foreach(var r in d.GetComponentsInChildren<Renderer>()) if(r.sharedMaterials.Any(m=>!m || !m.shader || !m.shader.isSupported))throw new Exception("Invalid material");
        }
        var report="NERALIT VALIDATION PASS: "+deposits.Length+" pieces; "+deposits.Select(d=>d.siteId).Distinct().Count()+" sites; "+deposits.Select(d=>d.formation).Distinct().Count()+" forms; Upper surfaces only; unique IDs; valid materials; size "+deposits.Min(d=>d.sizeMetres).ToString("F2")+"-"+deposits.Max(d=>d.sizeMetres).ToString("F2")+" m; purity "+deposits.Min(d=>d.purity).ToString("P0")+"-"+deposits.Max(d=>d.purity).ToString("P0");
        Directory.CreateDirectory("Library/Neralit");File.WriteAllText("Library/Neralit/validation.txt",report);Debug.Log(report);
    }
}
