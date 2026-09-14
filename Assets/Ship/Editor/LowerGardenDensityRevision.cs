using System;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using Object=UnityEngine.Object;

public static class LowerGardenDensityRevision
{
    const string RootName="Lower basin - dense rock patches";
    const string Library="Assets/Ship/ProceduralRocks/MapLibrary";
    static float R(System.Random r,float min,float max)=>Mathf.Lerp(min,max,(float)r.NextDouble());
    [MenuItem("Tools/Odysseyus/Lower Garden/5 Increase Lower Density")]
    public static void Apply()
    {
        var scene=SceneManager.GetActiveScene();
        if(EditorApplication.isPlaying||scene.path!="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity")throw new Exception("Open underwater v02 in Edit Mode");
        var output=Path.GetFullPath("MapPreviews/LowerGardenLife");Directory.CreateDirectory(output);
        if(!EditorSceneManager.SaveScene(scene,AssetDatabase.GenerateUniqueAssetPath("Assets/Scenes/Odysseyus_BeforeLowerDensity.unity"),true))throw new Exception("Backup failed");
        var landscape=GameObject.Find("07 Procedural rock landscape");var old=landscape.transform.Find(RootName);
        var root=new GameObject(RootName+" - building");root.transform.SetParent(landscape.transform,false);
        var rng=new System.Random(914260);var log=new StringBuilder();int count=0,large=0;
        try
        {
            var high=Enumerable.Range(0,16).Select(i=>AssetDatabase.LoadAssetAtPath<Mesh>($"{Library}/MapRock_{i}_LOD0.asset")).ToArray();
            var low=Enumerable.Range(0,16).Select(i=>AssetDatabase.LoadAssetAtPath<Mesh>($"{Library}/MapRock_{i}_LOD1.asset")).ToArray();
            if(high.Any(m=>!m)||low.Any(m=>!m))throw new Exception("Rock library missing");
            var mat=landscape.GetComponentsInChildren<MeshRenderer>().First(r=>r.name=="LOD0").sharedMaterial;
            var basin=Object.FindObjectsByType<MeshCollider>(FindObjectsSortMode.None).Where(c=>c.name.StartsWith("Lower sediment basin")).ToArray();
            if(basin.Length!=4)throw new Exception("Expected four sediment floor surfaces");
            var deposits=Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).Where(r=>r.name=="Neralit host rock").Select(r=>r.bounds.center).ToArray();
            // Correlated rock belts leave pockets of sediment between clusters.
            for(int x=-14;x<=14;x++)for(int z=-14;z<=14;z++)
            {
                float px=x*7.8f+R(rng,-3,3),pz=z*7.8f+R(rng,-3,3);
                float field=Mathf.PerlinNoise(px/37+18,pz/37+61);
                if(field<.30f||R(rng,0,1)>.91f)continue;
                bool landmark=R(rng,0,1)<.10f;
                float width=landmark?R(rng,13,21):R(rng,4,10),height=landmark?R(rng,6,12):R(rng,1.6f,4.5f);
                var size=new Vector3(width,height,width*R(rng,.7f,1.2f));
                float footprint=Mathf.Max(size.x,size.z)*.78f;
                if(deposits.Any(p=>Vector2.Distance(new Vector2(p.x,p.z),new Vector2(px,pz))<footprint+6))continue;
                if(Enumerable.Range(-1,3).Any(i=>Mathf.Abs(px-UnderwaterMapBuilder.Center(pz+i*footprint))<15+footprint))continue;
                bool found=false;float y=0;
                foreach(var c in basin)if(c.Raycast(new Ray(new Vector3(px,-150,pz),Vector3.down),out var hit,160)){y=hit.point.y;found=true;break;}
                if(!found)continue;
                int variant=rng.Next(16);var go=new GameObject("Dense basin rock "+count);go.transform.SetParent(root.transform,false);go.transform.position=new Vector3(px,y-height*.09f,pz);go.transform.localScale=size;go.transform.rotation=Quaternion.Euler(0,R(rng,0,360),0);
                var renderers=new Renderer[2];
                for(int l=0;l<2;l++){var child=new GameObject("LOD"+l);child.transform.SetParent(go.transform,false);child.AddComponent<MeshFilter>().sharedMesh=l==0?high[variant]:low[variant];var mr=child.AddComponent<MeshRenderer>();mr.sharedMaterial=mat;renderers[l]=mr;}
                var lod=go.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.085f,new[]{renderers[0]}),new LOD(.004f,new[]{renderers[1]})});lod.RecalculateBounds();
                go.AddComponent<MeshCollider>().sharedMesh=low[variant];
                var bounds=renderers[0].bounds;
                if(bounds.max.y>-160)throw new Exception("New rock intrudes upper layer");
                for(float bz=bounds.min.z;bz<=bounds.max.z;bz+=1){float center=UnderwaterMapBuilder.Center(bz);if(bounds.min.x<center+12&&bounds.max.x>center-12)throw new Exception("New rock intrudes corridor");}
                count++;if(landmark)large++;
            }
            if(count<300)throw new Exception("Insufficient density increase: "+count);
            if(old)Object.DestroyImmediate(old.gameObject);root.name=RootName;
            var s=AssetDatabase.LoadAssetAtPath<Odysseyus.Ecology.LowerGardenSettings>("Assets/Ship/LowerGardenLife/Settings.asset");
            s.cellSize=1.05f;s.barrenThreshold=.25f;s.density=1;s.minimumNormalY=.73f;s.maximumColonies=1800;EditorUtility.SetDirty(s);AssetDatabase.SaveAssets();
            Physics.SyncTransforms();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
            log.AppendLine($"PASS: added {count} rocks including {large} large rocks. Shared 16 meshes, 2 LOD levels. 24m-wide central corridor clear by world bounds; mineral hosts reserved.");
            log.AppendLine("Total lower rock objects: "+landscape.GetComponentsInChildren<LODGroup>().Count(l=>l.transform.position.y<-160));
            File.WriteAllText(output+"/Density.txt",log.ToString());
        }
        catch(Exception e){if(root&&root.name.EndsWith("building"))Object.DestroyImmediate(root);File.WriteAllText(output+"/Density.txt",e.ToString());throw;}
    }
}
