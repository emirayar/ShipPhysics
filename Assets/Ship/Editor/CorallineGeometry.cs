using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;
using Odysseyus.Ecology;

public static class CorallineGeometry
{
    [MenuItem("Tools/Odysseyus/Upper Shelf Life/5 Verify Geometry and Side Preview")]
    public static void Profile()
    {
        string output="MapPreviews/UpperShelfLife";
        var values=File.ReadAllText(output+"/CloseupPosition.txt").Split('|');
        var target=new Vector3(float.Parse(values[0],System.Globalization.CultureInfo.InvariantCulture),float.Parse(values[1],System.Globalization.CultureInfo.InvariantCulture),float.Parse(values[2],System.Globalization.CultureInfo.InvariantCulture));
        Vector3 point=default,normal=Vector3.up;float nearest=float.MaxValue,max=0;int moved=0;
        foreach(var source in UnityEngine.Object.FindObjectsByType<CrustGeometrySource>(FindObjectsSortMode.None))foreach(var filter in source.filters)
        {
            var mesh=filter.sharedMesh;var rest=new List<Vector3>();mesh.GetUVs(2,rest);if(rest.Count==0)continue;
            var v=mesh.vertices;var n=mesh.normals;
            for(int i=0;i<v.Length;i++)
            {
                var world=filter.transform.TransformPoint(v[i]);float rise=Vector3.Distance(world,rest[i]);
                if(!float.IsFinite(rise)||rise>.08f)throw new Exception("Invalid physical crust displacement.");
                max=Mathf.Max(max,rise);if(rise>.001f)moved++;
                float distance=(world-target).sqrMagnitude;
                if(rise>.025f&&rise<.055f&&distance<nearest){nearest=distance;point=world;normal=filter.transform.localToWorldMatrix.inverse.transpose.MultiplyVector(n[i]).normalized;}
            }
        }
        if(moved==0||max<.04f)throw new Exception("Actual geometry not raised.");
        var go=new GameObject("Temporary crust side camera");var lamp=new GameObject("Temporary grazing light");
        var rt=new RenderTexture(1440,900,24);var old=RenderTexture.active;Texture2D tex=null;
        try
        {
            var camera=go.AddComponent<Camera>();camera.enabled=false;camera.nearClipPlane=.005f;camera.farClipPlane=100;camera.fieldOfView=50;camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=new Color(.015f,.055f,.065f);
            var tangent=Vector3.Cross(normal,Vector3.forward).normalized;if(tangent.sqrMagnitude<.1f)tangent=Vector3.right;
            camera.transform.position=point+normal*.28f+tangent*.85f;camera.transform.LookAt(point,normal);
            var light=lamp.AddComponent<Light>();light.type=LightType.Point;light.range=5;light.intensity=1.2f;light.transform.position=point+normal*.4f-tangent*.5f;
            rt.Create();camera.targetTexture=rt;camera.Render();RenderTexture.active=rt;tex=new Texture2D(1440,900,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,1440,900),0,0);tex.Apply();File.WriteAllBytes(output+"/RealCrustSide.png",tex.EncodeToPNG());
            File.WriteAllText(output+"/GeometryValidation.txt",$"PASS: saved meshes contain {moved} vertices raised more than 1 mm; maximum measured displacement {max:F4} m. Side preview rendered from actual geometry.");
        }
        finally{RenderTexture.active=old;rt.Release();UnityEngine.Object.DestroyImmediate(rt);if(tex)UnityEngine.Object.DestroyImmediate(tex);UnityEngine.Object.DestroyImmediate(go);UnityEngine.Object.DestroyImmediate(lamp);}
    }
    static float F(float x)=>x-Mathf.Floor(x);
    static float H(Vector3 p)
    {
        p=new Vector3(F(p.x*.1031f),F(p.y*.1031f),F(p.z*.1031f));
        float d=Vector3.Dot(p,new Vector3(p.y,p.z,p.x)+Vector3.one*33.33f);p+=Vector3.one*d;
        return F((p.x+p.y)*p.z);
    }
    static float N(Vector3 p)
    {
        var a=new Vector3(Mathf.Floor(p.x),Mathf.Floor(p.y),Mathf.Floor(p.z));var f=p-a;
        f=new Vector3(f.x*f.x*(3-2*f.x),f.y*f.y*(3-2*f.y),f.z*f.z*(3-2*f.z));
        float A(Vector3 q)=>Mathf.Lerp(Mathf.Lerp(H(q),H(q+Vector3.right),f.x),Mathf.Lerp(H(q+Vector3.up),H(q+Vector3.right+Vector3.up),f.x),f.y);
        return Mathf.Lerp(A(a),A(a+Vector3.forward),f.z);
    }
    static float S(float a,float b,float x)=>Mathf.SmoothStep(0,1,Mathf.InverseLerp(a,b,x));
    public static float Coverage(Vector3 p,Vector3 normal,ShelfLifeSettings s)
    {
        float region=ShelfHabitat.Noise(p.x/s.regionScale,p.z/s.regionScale,s.seed,11),patch=ShelfHabitat.Noise(p.x/s.patchScale,p.z/s.patchScale,s.seed,32);
        float habitat=S(s.barrenThreshold,.77f,region)*S(.30f,.76f,patch)*s.density*s.speciesDensity.z;
        if(habitat<.008f)return 0;
        var q=p*.8f+new Vector3(N(p*.43f),N(p*.43f+Vector3.one*31),N(p*.43f+Vector3.one*67))*2.2f;
        float growth=N(q)*.54f+N(q*2.7f)*.29f+N(q*8.1f)*.17f;
        return S(.59f-habitat*.26f,.64f-habitat*.26f,growth)*S(.008f,.085f,habitat)*S(.18f,.48f,normal.y)*S(-101.5f,-96,p.y)*(1-S(-12,-9,p.y));
    }
    [MenuItem("Tools/Odysseyus/Upper Shelf Life/4 Bake Real Crust Geometry")]
    public static void Bake()
    {
        var scene=SceneManager.GetActiveScene();
        if(EditorApplication.isPlaying||scene.path!="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity")throw new Exception("Open v02 in Edit Mode.");
        string output="MapPreviews/UpperShelfLife";Directory.CreateDirectory(output);
        EditorSceneManager.SaveScene(scene,"Assets/Scenes/BeforeCrustGeometry_"+DateTime.Now.ToString("yyyyMMdd_HHmmss")+".unity",true);
        string dir="Assets/Ship/UpperShelfLife/Generated/Geometry_"+DateTime.Now.ToString("yyyyMMdd_HHmmss");Directory.CreateDirectory(dir);AssetDatabase.Refresh();
        try
        {
            var settings=AssetDatabase.LoadAssetAtPath<ShelfLifeSettings>("Assets/Ship/UpperShelfLife/UpperShelfEcology.asset");
            int changed=0,raised=0;long triangles=0;float maxRise=0;
            foreach(var lod in GameObject.Find("07 Procedural rock landscape").GetComponentsInChildren<LODGroup>())
            {
                if(lod.transform.position.y<=-110)continue;
                var source=lod.GetComponent<CrustGeometrySource>();var filters=lod.GetComponentsInChildren<MeshFilter>();
                bool eligible=false;
                var bounds=lod.GetLODs()[0].renderers[0].bounds;
                for(int x=0;x<5;x++)for(int z=0;z<5;z++)
                {
                    var p=new Vector2(Mathf.Lerp(bounds.min.x,bounds.max.x,x/4f),Mathf.Lerp(bounds.min.z,bounds.max.z,z/4f));
                    if(ShelfHabitat.Probability(p,2,true,settings.seaLevel-bounds.max.y,settings)>.015f)eligible=true;
                }
                if(!eligible)continue;
                if(!source){source=lod.gameObject.AddComponent<CrustGeometrySource>();source.filters=filters;source.originals=new Mesh[filters.Length];for(int i=0;i<filters.Length;i++)source.originals[i]=filters[i].sharedMesh;}
                for(int fi=0;fi<source.filters.Length;fi++)
                {
                    var filter=source.filters[fi];var mesh=source.originals[fi];
                    var vertices=new List<Vector3>(mesh.vertices);var normals=new List<Vector3>(mesh.normals);var tris=new List<int>(mesh.triangles);
                    int subdivisions=bounds.size.magnitude>18?2:bounds.size.magnitude>5?1:0;
                    if(fi>0)subdivisions=2;
                    for(int level=0;level<subdivisions;level++)
                    {
                        var edges=new Dictionary<ulong,int>();var next=new List<int>(tris.Count*4);
                        int Mid(int a,int b)
                        {
                            ulong key=((ulong)(uint)Mathf.Min(a,b)<<32)|(uint)Mathf.Max(a,b);
                            if(edges.TryGetValue(key,out int index))return index;
                            index=vertices.Count;edges.Add(key,index);vertices.Add((vertices[a]+vertices[b])*.5f);normals.Add((normals[a]+normals[b]).normalized);return index;
                        }
                        for(int t=0;t<tris.Count;t+=3){int a=tris[t],b=tris[t+1],c=tris[t+2],ab=Mid(a,b),bc=Mid(b,c),ca=Mid(c,a);next.AddRange(new[]{a,ab,ca,ab,b,bc,ca,bc,c,ab,bc,ca});}
                        tris=next;
                    }
                    var rest=new List<Vector3>(vertices.Count);int moved=0;
                    for(int i=0;i<vertices.Count;i++)
                    {
                        var p=filter.transform.TransformPoint(vertices[i]);var normal=filter.transform.localToWorldMatrix.inverse.transpose.MultiplyVector(normals[i]).normalized;
                        rest.Add(p);
                        float cover=Coverage(p,normal,settings),rise=cover*(source.thickness+.012f*N(p*11+Vector3.one*7));
                        if(rise>.0001f){vertices[i]=filter.transform.InverseTransformPoint(p+normal*rise);moved++;maxRise=Mathf.Max(maxRise,rise);}
                    }
                    if(moved==0)continue;
                    var result=new Mesh{name=mesh.name+" raised mineral crust",indexFormat=IndexFormat.UInt32};
                    result.SetVertices(vertices);result.SetTriangles(tris,0);result.SetUVs(2,rest);result.RecalculateNormals();result.RecalculateBounds();
                    // Rest-space coordinates keep the original coverage fixed as the surface rises.
                    AssetDatabase.CreateAsset(result,$"{dir}/Rock_{changed}.asset");filter.sharedMesh=result;changed++;raised+=moved;triangles+=tris.Count/3;
                    var renderer=filter.GetComponent<MeshRenderer>();var mat=renderer.sharedMaterial;
                    string materialPath=dir+"/Physical_"+AssetDatabase.AssetPathToGUID(AssetDatabase.GetAssetPath(mat))+".mat";
                    var physical=AssetDatabase.LoadAssetAtPath<Material>(materialPath);
                    if(!physical){physical=new Material(mat){name=mat.name+" physical crust"};physical.SetFloat("_UseRestPosition",1);physical.SetFloat("_CrustRelief",0);physical.SetFloat("_CrustGrain",.002f);AssetDatabase.CreateAsset(physical,materialPath);}
                    renderer.sharedMaterial=physical;
                }
            }
            if(raised==0)throw new Exception("No displaced vertices.");
            AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
            File.WriteAllText(output+"/Geometry.txt",$"PASS: {changed} actual mesh assets; {raised} displaced vertices; max physical rise {maxRise:F4} m; {triangles} triangles in affected LOD meshes. Original meshes and gameplay colliders preserved.");
        }
        catch(Exception e){File.WriteAllText(output+"/Geometry.txt",e.ToString());throw;}
    }
}
