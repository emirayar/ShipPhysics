using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering;

public static class WorldV02Importer
{
    const string Root = "Assets/Ship/WorldV02";
    const string Source = @"C:\Users\emira\Documents\ChatGPT\Odysseyus\work\unity-world-preview-v02\export\manifest.json";
    [Serializable] class MeshEntry { public string name, file, kind, sha256; public float[] origin, min, max; public int vertices, triangles; }
    [Serializable] class LandmarkEntry { public string name; public float[] position, forward; }
    [Serializable] class Manifest { public string source; public float metres_per_unit; public MeshEntry[] meshes; public LandmarkEntry[] landmarks; public int total_vertices, total_triangles; }
    static Manifest manifest;
    static GameObject world;
    static Material upperMaterial, caveMaterial;
    static int next;
    static bool importing;
    static string logPath;
    static readonly List<string> log = new List<string>();
    static Vector3 V(float[] a) => new Vector3(a[0],a[1],a[2]);

    [MenuItem("Tools/Odysseyus/World V02/Import Blender World")]
    public static void BeginImport()
    {
        if (EditorApplication.isPlaying || importing) throw new InvalidOperationException("Stop Play mode before importing.");
        if (!File.Exists(Source)) throw new FileNotFoundException("Run the Blender V02 exporter first.", Source);
        manifest = JsonUtility.FromJson<Manifest>(File.ReadAllText(Source));
        if (manifest.metres_per_unit != 1 || manifest.meshes.Length != 50) throw new InvalidDataException("Unexpected world manifest.");
        var scene = EditorSceneManager.GetActiveScene();
        if (scene.path != "Assets/Scenes/ShipWalkthrough.unity") throw new InvalidOperationException("Open ShipWalkthrough before importing.");
        Directory.CreateDirectory("Assets/Scenes/Backups");
        const string backup = "Assets/Scenes/Backups/ShipWalkthrough_BeforeWorldV02.unity";
        if (!File.Exists(backup)) EditorSceneManager.SaveScene(scene, backup, true);
        Directory.CreateDirectory(Root+"/Meshes"); Directory.CreateDirectory(Root+"/Materials"); Directory.CreateDirectory(Root+"/Prefabs");
        AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        Directory.CreateDirectory("Library/WorldV02"); logPath = "Library/WorldV02/import-log.txt"; log.Clear();
        upperMaterial = MakeMaterial("Upper Macro Rock",new Color(.23f,.29f,.28f)); caveMaterial = MakeMaterial("Middle Macro Rock",new Color(.27f,.29f,.31f));
        world = GameObject.Find("Odysseyus World V02");
        if (world) throw new InvalidOperationException("World V02 already exists; inspect it before replacing it.");
        world = new GameObject("Odysseyus World V02"); Undo.RegisterCreatedObjectUndo(world,"Import World V02");
        next = 0; importing = true; EditorApplication.update += ImportNext;
        Debug.Log("World V02 import started: 50 chunks, 1 unit = 1 metre.");
    }

    static Material MakeMaterial(string name, Color color)
    {
        string path = Root+"/Materials/"+name+".mat";
        var material = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (!material) { material = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(material,path); }
        material.SetColor("_BaseColor",color); material.SetFloat("_Smoothness",.12f); EditorUtility.SetDirty(material); return material;
    }

    static void ImportNext()
    {
        if (!importing) return;
        try
        {
            if (next < manifest.meshes.Length)
            {
                var entry = manifest.meshes[next];
                EditorUtility.DisplayProgressBar("Importing World V02",entry.name, next/(float)manifest.meshes.Length);
                var mesh = ReadMesh(entry); string path = Root+"/Meshes/"+entry.name+".asset";
                if (AssetDatabase.LoadAssetAtPath<Mesh>(path)) throw new InvalidOperationException("Mesh asset already exists: "+path);
                AssetDatabase.CreateAsset(mesh,path);
                var go = new GameObject(entry.name,typeof(MeshFilter),typeof(MeshRenderer),typeof(MeshCollider)); go.transform.SetParent(world.transform,false);
                go.transform.localPosition = V(entry.origin); go.isStatic = true;
                go.GetComponent<MeshFilter>().sharedMesh = mesh; go.GetComponent<MeshRenderer>().sharedMaterial = entry.kind=="Upper" ? upperMaterial : caveMaterial;
                go.GetComponent<MeshCollider>().sharedMesh = mesh;
                log.Add(entry.name+": "+mesh.vertexCount+" vertices, "+entry.triangles+" triangles, collider ready");
                next++; File.WriteAllLines(logPath,log); return;
            }
            Finish();
        }
        catch (Exception e)
        {
            Stop(); log.Add("FAILED: "+e); File.WriteAllLines(logPath,log); Debug.LogException(e);
        }
    }

    static Mesh ReadMesh(MeshEntry entry)
    {
        using (var reader = new BinaryReader(File.OpenRead(entry.file)))
        {
            if (System.Text.Encoding.ASCII.GetString(reader.ReadBytes(8))!="ODWMESH2") throw new InvalidDataException("Bad mesh signature");
            int count=reader.ReadInt32(), indexCount=reader.ReadInt32();
            if (count!=entry.vertices || indexCount!=entry.triangles*3) throw new InvalidDataException("Mesh counts mismatch");
            var positions=new Vector3[count];var normals=new Vector3[count];var uv=new Vector2[count];var triangles=new int[indexCount];
            for(int i=0;i<count;i++){positions[i]=new Vector3(reader.ReadSingle(),reader.ReadSingle(),reader.ReadSingle());uv[i]=new Vector2(positions[i].x,positions[i].z)/100;}
            for(int i=0;i<count;i++)normals[i]=new Vector3(reader.ReadSingle(),reader.ReadSingle(),reader.ReadSingle());
            for(int i=0;i<indexCount;i++)triangles[i]=reader.ReadInt32();
            var mesh=new Mesh{name=entry.name,indexFormat=IndexFormat.UInt32};mesh.vertices=positions;mesh.normals=normals;mesh.uv=uv;mesh.triangles=triangles;mesh.RecalculateBounds();return mesh;
        }
    }

    static void Finish()
    {
        foreach(string name in new[]{"Seabed","Seabed rocks"})
        { var old=GameObject.Find(name);if(old){Undo.RecordObject(old,"Use V02 seabed");old.SetActive(false);} }
        var ocean=UnityEngine.Object.FindFirstObjectByType<OdysseyusOcean>(); Undo.RecordObject(ocean,"Extend water depth to Middle layer");ocean.waterDepth=2000;EditorUtility.SetDirty(ocean);
        world.transform.position=Vector3.up*ocean.SeaLevel;
        var player=UnityEngine.Object.FindFirstObjectByType<ShipWalkthroughController>();
        var inspection=world.AddComponent<WorldScaleInspection>();inspection.player=player;inspection.ocean=ocean;
        inspection.landmarks=new WorldScaleInspection.Landmark[manifest.landmarks.Length];
        for(int i=0;i<manifest.landmarks.Length;i++){var p=manifest.landmarks[i];inspection.landmarks[i]=new WorldScaleInspection.Landmark{name=p.name,position=V(p.position)+world.transform.position,forward=V(p.forward)};}
        // Geometry prefab has no scene references. Inspection controls remain on the scene root.
        var geometry=new GameObject("World V02 Geometry");geometry.transform.SetParent(world.transform,false);
        var meshes=new List<Transform>();foreach(Transform child in world.transform)if(child.GetComponent<MeshFilter>())meshes.Add(child);
        foreach(var child in meshes)child.SetParent(geometry.transform,true);
        PrefabUtility.SaveAsPrefabAsset(geometry,Root+"/Prefabs/WorldV02Geometry.prefab");
        AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(world.scene);EditorSceneManager.SaveScene(world.scene);
        Selection.activeGameObject=world;
        log.Add("COMPLETE: "+manifest.total_vertices+" vertices, "+manifest.total_triangles+" triangles; 10 km x 10 km; Upper + Middle + 50 colliders.");
        File.WriteAllLines(logPath,log); File.WriteAllText("Library/WorldV02/import-complete.txt",DateTime.UtcNow.ToString("O"));
        Stop();Debug.Log(log[log.Count-1]);
    }
    static void Stop(){importing=false;EditorApplication.update-=ImportNext;EditorUtility.ClearProgressBar();}
}
