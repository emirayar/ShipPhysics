using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;

public static class UnderwaterSedimentV02
{
    const string ScenePath="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity";
    const string Folder="Assets/Ship/UnderwaterMap_v02";
    const string Root="08 Sand and sediment v02";
    static void Guard(){if(EditorApplication.isPlaying||SceneManager.GetActiveScene().path!=ScenePath)throw new Exception("Open underwater v02 in Edit Mode.");}

    [MenuItem("Tools/Odysseyus/Underwater Map v02/Apply Sand and Sediment")]
    public static void Apply()
    {
        Guard();if(GameObject.Find(Root))throw new Exception("Sediment already applied; preserve edits.");
        var shader=Shader.Find("Odysseyus/Glacial Sediment v02");if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("Sediment shader missing or invalid.");
        var surfaces=new List<MeshCollider>();var remap=new Dictionary<Material,Material>();int terrain=0;
        foreach(var r in UnityEngine.Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
        {
            if(!(r.name.StartsWith("West shelf ")||r.name.StartsWith("East shelf ")||r.name.StartsWith("Lower sediment basin ")))continue;
            var original=r.sharedMaterial;
            if(!remap.TryGetValue(original,out var m))
            {
                m=new Material(original){name="Sediment "+remap.Count,shader=shader};m.SetFloat("_DepthScale",3.1f);
                AssetDatabase.CreateAsset(m,Folder+"/"+m.name+".mat");remap.Add(original,m);
            }
            r.sharedMaterial=m;surfaces.Add(r.GetComponent<MeshCollider>());terrain++;
        }
        if(terrain!=12)throw new Exception("Expected twelve terrain sections, found "+terrain);
        Physics.SyncTransforms();
        var sand=new Material(shader){name="Deposited glacial sand"};sand.SetFloat("_DepthScale",3.1f);sand.SetFloat("_Sediment",1);sand.SetFloat("_Smoothness",.08f);AssetDatabase.CreateAsset(sand,Folder+"/Deposited sand.mat");
        var root=new GameObject(Root);var vertices=new List<Vector3>();var triangles=new List<int>();int deposits=0;
        var rocks=GameObject.Find("07 Procedural rock landscape").GetComponentsInChildren<LODGroup>();
        // Match existing triangle surfaces exactly, rather than the analytic terrain function.
        bool Ground(float x,float z,bool upper,out float y)
        {
            y=float.NegativeInfinity;var ray=new Ray(new Vector3(x,upper?-20:-160,z),Vector3.down);
            foreach(var col in surfaces)if(col.Raycast(ray,out var hit,upper?100:180)&&hit.normal.y>.55f)y=Mathf.Max(y,hit.point.y);
            return !float.IsNegativeInfinity(y);
        }
        foreach(var lod in rocks)
        {
            var b=lod.GetLODs()[0].renderers[0].bounds;float width=Mathf.Max(b.size.x,b.size.z);
            if(width<3)continue;
            // A deterministic subset leaves extensive clean sand between deposits.
            if(width<15&&deposits%3!=0){deposits++;continue;}
            var p=lod.transform.position;bool upper=p.y>-160;
            float rx=Mathf.Clamp(b.size.x*.68f+1.1f,2,23),rz=Mathf.Clamp(b.size.z*.68f+1.5f,2,23);
            if(upper&&Mathf.Abs(p.x-UnderwaterMapBuilder.Center(p.z))-Mathf.Max(rx,rz)<UnderwaterMapBuilder.Width(p.z)+3)continue;
            const int sectors=28,rings=6;int start=vertices.Count;bool valid=true;
            for(int ring=0;ring<=rings;ring++)for(int j=0;j<sectors;j++)
            {
                float a=j*Mathf.PI*2/sectors,t=ring/(float)rings;
                float edge=1+.10f*Mathf.Sin(a*3+p.x)+.07f*Mathf.Sin(a*5+p.z);
                float x=p.x+Mathf.Cos(a)*rx*t*edge,z=p.z+Mathf.Sin(a)*rz*t*edge;
                if(!Ground(x,z,upper,out float y)){valid=false;y=p.y;}
                float mound=Mathf.Pow(1-t*t,2)*Mathf.Clamp(width*.035f,.12f,.65f);
                vertices.Add(new Vector3(x,y+.012f+mound,z));
            }
            if(!valid){vertices.RemoveRange(start,vertices.Count-start);continue;}
            // Only one centre vertex participates; remaining coincident centre samples are unused.
            for(int j=0;j<sectors;j++)triangles.AddRange(new[]{start,start+sectors+(j+1)%sectors,start+sectors+j});
            for(int ring=1;ring<rings;ring++)for(int j=0;j<sectors;j++)
            {
                int a=start+ring*sectors+j,c=start+ring*sectors+(j+1)%sectors;
                triangles.AddRange(new[]{a,c,a+sectors,c,c+sectors,a+sectors});
            }
            deposits++;
        }
        var mesh=new Mesh{name="Rock foot sediment drifts",indexFormat=IndexFormat.UInt32};mesh.SetVertices(vertices);mesh.SetTriangles(triangles,0);mesh.RecalculateNormals();mesh.RecalculateBounds();
        AssetDatabase.CreateAsset(mesh,Folder+"/Sediment drifts.asset");root.AddComponent<MeshFilter>().sharedMesh=mesh;root.AddComponent<MeshRenderer>().sharedMaterial=sand;
        // These shallow art details intentionally add no collision obstacles.
        AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());EditorSceneManager.SaveScene(SceneManager.GetActiveScene());
        Debug.Log("SEDIMENT V02 APPLIED: "+terrain+" terrain sections; "+vertices.Count/(28*7)+" rock-foot deposits; "+triangles.Count/3+" triangles in one mesh. Source materials preserved.");
        VerifyAndRender();
    }

    [MenuItem("Tools/Odysseyus/Underwater Map v02/Verify and Render")]
    public static void VerifyAndRender()
    {
        Guard();var root=GameObject.Find(Root);if(!root)throw new Exception("Sediment missing");
        var mesh=root.GetComponent<MeshFilter>().sharedMesh;if(!mesh||mesh.triangles.Length==0)throw new Exception("Missing sediment geometry");
        if(ShaderUtil.ShaderHasError(root.GetComponent<Renderer>().sharedMaterial.shader))throw new Exception("Shader error");
        foreach(var n in mesh.normals)if(n.y<0)throw new Exception("Downward sediment normal");
        Physics.SyncTransforms();
        if(Physics.SphereCast(new Vector3(UnderwaterMapBuilder.Center(-35),-35,-35),1.2f,Vector3.down,out var hit,155))throw new Exception("Descent blocked by "+hit.collider.name);
        var rocks=GameObject.Find("07 Procedural rock landscape").transform;
        for(int z=-90;z<=50;z+=5)foreach(var c in Physics.OverlapSphere(new Vector3(UnderwaterMapBuilder.Center(z),-190,z),2))if(c.transform.IsChildOf(rocks))throw new Exception("Route blocked");
        string output=Path.GetFullPath(Path.Combine(Application.dataPath,"../MapPreviews/v02"));Directory.CreateDirectory(output);
        foreach(var name in new[]{"Map Preview - Upper Rift","Map Preview - Lower Garden"})
        {
            var camera=GameObject.Find(name).GetComponent<Camera>();var previousTarget=camera.targetTexture;var previousActive=RenderTexture.active;
            var rt=new RenderTexture(1440,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);rt.Create();Texture2D tex=null;
            try{camera.targetTexture=rt;camera.Render();RenderTexture.active=rt;tex=new Texture2D(1440,900,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,1440,900),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(output,name+".png"),tex.EncodeToPNG());}
            finally{camera.targetTexture=previousTarget;RenderTexture.active=previousActive;if(tex)UnityEngine.Object.DestroyImmediate(tex);rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
        }
        Debug.Log("SEDIMENT V02 PASS: saved geometry/materials valid, upward normals, descent and 29 rock-route samples clear. Previews: "+output);
    }

    [MenuItem("Tools/Odysseyus/Underwater Map v02/Soften Deposit Edges")]
    public static void SoftenEdges()
    {
        Guard();var root=GameObject.Find(Root);root.GetComponent<MeshRenderer>().shadowCastingMode=ShadowCastingMode.Off;
        var mesh=root.GetComponent<MeshFilter>().sharedMesh;var vertices=mesh.vertices;var normals=mesh.normals;
        var terrain=new List<MeshCollider>();
        foreach(var c in UnityEngine.Object.FindObjectsByType<MeshCollider>(FindObjectsSortMode.None))if(c.name.StartsWith("West shelf ")||c.name.StartsWith("East shelf ")||c.name.StartsWith("Lower sediment basin "))terrain.Add(c);
        for(int i=0;i<vertices.Length;i++)
        {
            int ring=(i%196)/28;if(ring<5)continue;var p=vertices[i];var ray=new Ray(new Vector3(p.x,p.y+2,p.z),Vector3.down);
            foreach(var c in terrain)if(c.Raycast(ray,out var hit,5))
            {
                var source=c.sharedMesh;var tris=source.triangles;var ns=source.normals;int t=hit.triangleIndex*3;var w=hit.barycentricCoordinate;
                var normal=c.transform.TransformDirection(ns[tris[t]]*w.x+ns[tris[t+1]]*w.y+ns[tris[t+2]]*w.z).normalized;
                normals[i]=Vector3.Lerp(normals[i],normal,ring==6?1:.45f).normalized;break;
            }
        }
        mesh.normals=normals;EditorUtility.SetDirty(mesh);AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());EditorSceneManager.SaveScene(SceneManager.GetActiveScene());VerifyAndRender();
    }
}
