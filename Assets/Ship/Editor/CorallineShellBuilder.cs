using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;
using Odysseyus.Ecology;

public static class CorallineShellBuilder
{
    [MenuItem("Tools/Odysseyus/Upper Shelf Life/7 Verify Closed Shells")]
    public static void VerifyShells()
    {
        try{VerifyClosed();}
        catch(Exception e){File.WriteAllText("MapPreviews/UpperShelfLife/ShellValidation.txt",e.ToString());throw;}
    }
    static void VerifyClosed()
    {
        int count=0;long walls=0;float minimum=float.MaxValue,maximum=0;
        foreach(var shell in GameObject.Find(Root).GetComponentsInChildren<CrustShell>())
        {
            var mesh=shell.GetComponent<MeshFilter>().sharedMesh;var v=mesh.vertices;var t=mesh.triangles;bool separatedPatches=shell.minimumThickness>.10f;int top=separatedPatches?v.Length/2:(v.Length-shell.boundaryEdges*4)/2;
            for(int i=0;i<top;i++){float thickness=Vector3.Distance(v[i],v[i+top]);if(!float.IsFinite(thickness)||thickness<(separatedPatches?.13f:.07f)||thickness>(separatedPatches?.20f:.105f))throw new Exception("Invalid solid shell thickness "+shell.name+" value "+thickness+" newLayout "+separatedPatches+" at "+i+" top "+top);minimum=Mathf.Min(minimum,thickness);maximum=Mathf.Max(maximum,thickness);}
            var weld=new Dictionary<Vector3,int>();var ids=new int[v.Length];
            for(int i=0;i<v.Length;i++){if(separatedPatches){ids[i]=i;continue;}var key=v[i];if(!weld.TryGetValue(key,out int id)){id=weld.Count;weld.Add(key,id);}ids[i]=id;}
            var edges=new Dictionary<ulong,int>();for(int i=0;i<t.Length;i+=3)for(int j=0;j<3;j++){int a=ids[t[i+j]],b=ids[t[i+(j+1)%3]];if(a==b)continue;ulong key=((ulong)(uint)Mathf.Min(a,b)<<32)|(uint)Mathf.Max(a,b);edges.TryGetValue(key,out int uses);edges[key]=uses+1;}
            foreach(var uses in edges.Values)if(uses!=2)throw new Exception("Open or nonmanifold shell edge in "+shell.name);
            count++;walls+=shell.boundaryEdges;
        }
        File.WriteAllText("MapPreviews/UpperShelfLife/ShellValidation.txt",$"PASS: {count} closed shells; {walls} explicit boundary side faces; total thickness {minimum:F4}-{maximum:F4} m including buried base. Every shell topology edge has two incident triangles; point-contact patches remain separate.");
    }
    struct V {public Vector3 p,n;public float c;}
    const string Root="10 Mineral crust shells";
    [MenuItem("Tools/Odysseyus/Upper Shelf Life/6 Build Raised Shells and Populate")]
    public static void Build()
    {
        var scene=SceneManager.GetActiveScene();if(EditorApplication.isPlaying||scene.path!="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity")throw new Exception("Open v02 in Edit Mode.");
        string output="MapPreviews/UpperShelfLife",stamp=DateTime.Now.ToString("yyyyMMdd_HHmmss"),dir="Assets/Ship/UpperShelfLife/Generated/Shells_"+stamp;
        Directory.CreateDirectory(output);Directory.CreateDirectory(dir);AssetDatabase.Refresh();
        EditorSceneManager.SaveScene(scene,"Assets/Scenes/BeforeSeparateShells_"+stamp+".unity",true);
        var settings=AssetDatabase.LoadAssetAtPath<ShelfLifeSettings>("Assets/Ship/UpperShelfLife/UpperShelfEcology.asset");
        var shader=Shader.Find("Odysseyus/Coralline Mineral Shell");if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("Invalid shell shader");
        var material=new Material(shader){name="Raised dusty mineral crust"};material.SetColor("_CrustColor",new Color(.62f,.43f,.47f,1));
        material.SetFloat("_CrustRelief",0);material.SetFloat("_CrustGrain",.002f);material.SetFloat("_BumpStrength",.012f);
        AssetDatabase.CreateAsset(material,dir+"/Shell.mat");
        var root=new GameObject(Root+" building");int shells=0,edges=0;long faces=0;
        foreach(var lod in GameObject.Find("07 Procedural rock landscape").GetComponentsInChildren<LODGroup>())
        {
            if(lod.transform.position.y<=-110)continue;
            var source=lod.GetComponent<CrustGeometrySource>();
            if(source)for(int i=0;i<source.filters.Length;i++)source.filters[i].sharedMesh=source.originals[i];
            var renderer=lod.GetLODs()[0].renderers[0];var filter=renderer.GetComponent<MeshFilter>();var original=filter.sharedMesh;var bounds=renderer.bounds;
            bool eligible=false;for(int x=0;x<5;x++)for(int z=0;z<5;z++)if(ShelfHabitat.Probability(new Vector2(Mathf.Lerp(bounds.min.x,bounds.max.x,x/4f),Mathf.Lerp(bounds.min.z,bounds.max.z,z/4f)),2,true,settings.seaLevel-bounds.max.y,settings)>.015f)eligible=true;
            if(!eligible)continue;
            var vertices=new List<V>();var input=original.vertices;var normals=original.normals;
            for(int i=0;i<input.Length;i++){var p=filter.transform.TransformPoint(input[i]);var n=filter.transform.localToWorldMatrix.inverse.transpose.MultiplyVector(normals[i]).normalized;vertices.Add(new V{p=p,n=n,c=CorallineGeometry.Coverage(p,n,settings)});}
            var tris=new List<int>(original.triangles);int levels=bounds.size.magnitude>18?3:bounds.size.magnitude>5?2:1;
            for(int level=0;level<levels;level++)
            {
                var cache=new Dictionary<ulong,int>();var next=new List<int>();
                int Mid(int a,int b){ulong key=((ulong)(uint)Mathf.Min(a,b)<<32)|(uint)Mathf.Max(a,b);if(cache.TryGetValue(key,out int v))return v;var p=(vertices[a].p+vertices[b].p)*.5f;var n=(vertices[a].n+vertices[b].n).normalized;v=vertices.Count;vertices.Add(new V{p=p,n=n,c=CorallineGeometry.Coverage(p,n,settings)});cache.Add(key,v);return v;}
                for(int i=0;i<tris.Count;i+=3){int a=tris[i],b=tris[i+1],c=tris[i+2];if(vertices[a].n.y<.1f&&vertices[b].n.y<.1f&&vertices[c].n.y<.1f)continue;int ab=Mid(a,b),bc=Mid(b,c),ca=Mid(c,a);next.AddRange(new[]{a,ab,ca,ab,b,bc,ca,bc,c,ab,bc,ca});}tris=next;
            }
            var top=new List<Vector3>();var bottom=new List<Vector3>();var indices=new List<int>();var lookup=new Dictionary<Vector3Int,int>();
            int Add(V v)
            {
                var key=new Vector3Int(Mathf.RoundToInt(v.p.x*10000),Mathf.RoundToInt(v.p.y*10000),Mathf.RoundToInt(v.p.z*10000));if(lookup.TryGetValue(key,out int id))return id;
                id=top.Count;lookup.Add(key,id);float thick=.065f+.03f*ShelfHabitat.Noise(v.p.x*6,v.p.z*6,settings.seed,91);
                top.Add(v.p+v.n*thick);bottom.Add(v.p-v.n*.008f);return id;
            }
            for(int i=0;i<tris.Count;i+=3)
            {
                var polygon=new List<V>();var triangle=new[]{vertices[tris[i]],vertices[tris[i+1]],vertices[tris[i+2]]};
                for(int j=0;j<3;j++)
                {
                    var a=triangle[j];var b=triangle[(j+1)%3];bool ai=a.c>=.42f,bi=b.c>=.42f;if(ai)polygon.Add(a);
                    if(ai!=bi){float t=(.42f-a.c)/(b.c-a.c);polygon.Add(new V{p=Vector3.Lerp(a.p,b.p,t),n=Vector3.Lerp(a.n,b.n,t).normalized,c=.42f});}
                }
                if(polygon.Count<3)continue;int start=Add(polygon[0]);for(int j=1;j<polygon.Count-1;j++){int b=Add(polygon[j]),c=Add(polygon[j+1]);if(start!=b&&b!=c&&c!=start&&Vector3.Cross(top[b]-top[start],top[c]-top[start]).sqrMagnitude>1e-12f)indices.AddRange(new[]{start,b,c});}
            }
            if(indices.Count==0)continue;
            var boundary=new Dictionary<ulong,(int a,int b,int count)>();
            for(int i=0;i<indices.Count;i+=3)for(int j=0;j<3;j++){int a=indices[i+j],b=indices[i+(j+1)%3];ulong key=((ulong)(uint)Mathf.Min(a,b)<<32)|(uint)Mathf.Max(a,b);if(boundary.TryGetValue(key,out var e))boundary[key]=(e.a,e.b,e.count+1);else boundary.Add(key,(a,b,1));}
            int count=top.Count;var all=new List<Vector3>(top);all.AddRange(bottom);int topIndices=indices.Count;
            for(int i=0;i<topIndices;i+=3)indices.AddRange(new[]{indices[i]+count,indices[i+2]+count,indices[i+1]+count});
            int walls=0;foreach(var e in boundary.Values)if(e.count==1){int start=all.Count;all.AddRange(new[]{top[e.b],top[e.a],bottom[e.a],bottom[e.b]});indices.AddRange(new[]{start,start+1,start+2,start,start+2,start+3});walls++;}
            var mesh=new Mesh{name="Solid mineral shell "+shells,indexFormat=IndexFormat.UInt32};mesh.SetVertices(all);mesh.SetTriangles(indices,0);mesh.RecalculateNormals();mesh.RecalculateBounds();AssetDatabase.CreateAsset(mesh,$"{dir}/Shell_{shells}.asset");
            var go=new GameObject("Mineral shell "+shells);go.transform.SetParent(root.transform,false);go.AddComponent<MeshFilter>().sharedMesh=mesh;go.AddComponent<MeshRenderer>().sharedMaterial=material;go.AddComponent<CrustShell>().boundaryEdges=walls;
            var chunk=go.AddComponent<ShelfLifeChunk>();chunk.worldBounds=mesh.bounds;chunk.visibleDistance=150;
            shells++;edges+=walls;faces+=indices.Count/3;
        }
        if(shells==0)throw new Exception("No shell geometry produced.");var old=GameObject.Find(Root);if(old)UnityEngine.Object.DestroyImmediate(old);root.name=Root;
        CorallineRockCoating.Apply(settings);AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
        File.WriteAllText(output+"/Shells.txt",$"PASS: {shells} solid shells; {edges} boundary side quads; {faces} triangles. Thickness 6.5-9.5 cm; buried lower surface. Original rock mesh restored.");
        UpperShelfLifeGenerator.Generate();UpperShelfLifeGenerator.Verify();
    }
}



