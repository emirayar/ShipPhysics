using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;

public static class UnderwaterMapDepthRevision
{
    const float Scale=3.1f,Sea=-1.5f;
    const string Folder=UnderwaterMapBuilder.Folder+"/DepthRevision02";
    static float Deep(float y)=>Sea+(y-Sea)*Scale;
    [MenuItem("Tools/Odysseyus/Underwater Map/Deepen Working Map")]
    public static void Apply()
    {
        var scene=SceneManager.GetActiveScene();
        if(EditorApplication.isPlaying||scene.path!=UnderwaterMapBuilder.ScenePath)throw new InvalidOperationException("Wrong scene/state");
        if(AssetDatabase.IsValidFolder(Folder))throw new InvalidOperationException("Depth revision already applied");
        var root=GameObject.Find("UNDERWATER MAP v01");if(!root)throw new InvalidOperationException("Map missing");
        var ocean=UnityEngine.Object.FindAnyObjectByType<OdysseyusOcean>();
        if(Mathf.Abs(ocean.SeaLevel-Sea)>.01f)throw new InvalidOperationException("Sea level changed; reassess depths");
        string backup=AssetDatabase.GenerateUniqueAssetPath("Assets/Scenes/Odysseyus_UnderwaterMap_BeforeDeepening.unity");
        if(!EditorSceneManager.SaveScene(scene,backup,true))throw new InvalidOperationException("Backup failed");
        AssetDatabase.CreateFolder(UnderwaterMapBuilder.Folder,"DepthRevision02");
        var replacements=new Dictionary<Material,Material>();
        foreach(var mf in root.GetComponentsInChildren<MeshFilter>())
        {
            var g=mf.gameObject;var p=g.transform.position;
            var source=mf.sharedMesh;
            if(source.name.StartsWith("Shelf_")||source.name.StartsWith("Basin_"))
            {
                var mesh=UnityEngine.Object.Instantiate(source);mesh.name=source.name+"_Deep";var v=mesh.vertices;
                for(int i=0;i<v.Length;i++)v[i].y=Deep(v[i].y);mesh.vertices=v;mesh.RecalculateNormals();mesh.RecalculateBounds();
                AssetDatabase.CreateAsset(mesh,Folder+"/"+mesh.name+".asset");mf.sharedMesh=mesh;g.GetComponent<MeshCollider>().sharedMesh=mesh;
            }
            else
            {
                // Extend only structural supports/faces; small rocks, organisms and crystals retain their size.
                bool structure=g.name=="Foundation buttress"||g.name=="Inner pillar"||g.name=="Rift basalt face"||g.name=="Exposed basalt column";
                if(structure){p.y=Deep(p.y);var size=g.transform.localScale;size.y*=Scale;g.transform.localScale=size;}
                else if(g.name=="Hanging fractured rock")p.y=Deep(-44)+(p.y+44);
                else if(p.y>-40){float anchor=UnderwaterMapBuilder.Top(p.x,p.z);p.y=Deep(anchor)+(p.y-anchor);}
                else {float anchor=UnderwaterMapBuilder.Floor(p.x,p.z);p.y=Deep(anchor)+(p.y-anchor);}
                g.transform.position=p;
            }
            var renderer=g.GetComponent<MeshRenderer>();var mat=renderer.sharedMaterial;
            if(!replacements.TryGetValue(mat,out var deepMat))
            {
                deepMat=UnityEngine.Object.Instantiate(mat);deepMat.name=mat.name+" Deep";deepMat.SetFloat("_DepthScale",Scale);AssetDatabase.CreateAsset(deepMat,Folder+"/"+deepMat.name+".mat");replacements.Add(mat,deepMat);
            }
            renderer.sharedMaterial=deepMat;
        }
        ocean.waterDepth=330;
        var upper=GameObject.Find("Map Preview - Upper Rift").transform;upper.position=new Vector3(18,Deep(-15),-63);upper.LookAt(new Vector3(6,Deep(-29),20));
        var lower=GameObject.Find("Map Preview - Lower Garden").transform;lower.position=new Vector3(2,Deep(UnderwaterMapBuilder.Floor(2,-43))+13,-43);lower.LookAt(new Vector3(-8,Deep(UnderwaterMapBuilder.Floor(-8,9))+9,9));
        var light=GameObject.Find("Temporary inspection spotlight - toggle freely").GetComponent<Light>();light.transform.position=lower.position+new Vector3(0,2,3);light.transform.LookAt(new Vector3(-7,Deep(UnderwaterMapBuilder.Floor(-7,5))+3,5));
        Physics.SyncTransforms();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
        Debug.Log("DEPTH REVISION: geological depths multiplied by 3.1; small props retain proportions; original geometry preserved in shallow backup: "+backup);
    }
}
