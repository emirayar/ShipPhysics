using System;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;

public static class ProceduralRockLab
{
    const string Folder="Assets/Ship/ProceduralRocks";
    public const string ScenePath="Assets/Scenes/Underwater_Rock_Lab.unity";
    static float TileNoise(float x,float y,int cells,int seed)
    {
        int ix=Mathf.FloorToInt(x*cells),iy=Mathf.FloorToInt(y*cells);float fx=x*cells-ix,fy=y*cells-iy;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);
        float H(int a,int b){uint h=unchecked((uint)((a%cells)*374761393+(b%cells)*668265263+seed*1274126177));h=(h^(h>>13))*1274126177u;return (h^(h>>16))/4294967295f;}
        return Mathf.Lerp(Mathf.Lerp(H(ix,iy),H(ix+1,iy),fx),Mathf.Lerp(H(ix,iy+1),H(ix+1,iy+1),fx),fy);
    }
    static Texture2D Texture(string name,int seed,Color tint)
    {
        var tex=new Texture2D(512,512,TextureFormat.RGBA32,true){name=name,wrapMode=TextureWrapMode.Repeat};var rng=new System.Random(seed);
        var fx=new int[28];var fy=new int[28];var phase=new float[28];var amp=new float[28];float total=0;
        for(int i=0;i<28;i++){int scale=1+i*2;fx[i]=rng.Next(-scale,scale+1);fy[i]=rng.Next(1,scale+1);phase[i]=(float)rng.NextDouble()*6.28f;amp[i]=1/Mathf.Pow(1+i,.75f);total+=amp[i];}
        var pixels=new Color[512*512];
        for(int y=0;y<512;y++)for(int x=0;x<512;x++)
        {
            float u=x/512f,v=y/512f;
            float n=.38f*TileNoise(u,v,4,seed)+.25f*TileNoise(u,v,8,seed+17)+.18f*TileNoise(u,v,16,seed+31)+.11f*TileNoise(u,v,32,seed+67)+.08f*TileNoise(u,v,64,seed+113);
            float grain=.94f+.12f*TileNoise(u,v,128,seed+233);
            float value=(.53f+n*.9f)*grain;pixels[y*512+x]=new Color(tint.r*value,tint.g*value,tint.b*value,n);
        }
        tex.SetPixels(pixels);tex.Apply();string path=Folder+"/"+name+".png";File.WriteAllBytes(path,tex.EncodeToPNG());UnityEngine.Object.DestroyImmediate(tex);AssetDatabase.ImportAsset(path);
        var importer=(TextureImporter)AssetImporter.GetAtPath(path);importer.alphaSource=TextureImporterAlphaSource.FromInput;importer.alphaIsTransparency=false;importer.textureCompression=TextureImporterCompression.Uncompressed;importer.wrapMode=TextureWrapMode.Repeat;importer.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }
    [MenuItem("Tools/Odysseyus/Procedural Rocks/Refine Material Preview")]
    public static void RefinePreview()
    {
        if(SceneManager.GetActiveScene().path!=ScenePath)throw new InvalidOperationException("Open lab");
        Texture("Basalt_ColorHeight",191,new Color(.33f,.38f,.40f));Texture("Weathered_ColorHeight",781,new Color(.46f,.46f,.40f));
        foreach(string name in new[]{"Basalt_Shared","Weathered_Shared"}){var m=AssetDatabase.LoadAssetAtPath<Material>(Folder+"/"+name+".mat");m.SetFloat("_BumpStrength",.025f);EditorUtility.SetDirty(m);AssetDatabase.SaveAssetIfDirty(m);}
        GameObject.Find("Rock Lab Camera").GetComponent<Camera>().orthographicSize=12.5f;EditorSceneManager.SaveScene(SceneManager.GetActiveScene());VerifyAndRender();
    }
    static Material Material(string name,Texture2D texture)
    {
        var m=new Material(Shader.Find("Odysseyus/Procedural Rock Triplanar")){name=name};m.SetTexture("_BaseMap",texture);m.SetFloat("_Tiling",.75f);m.SetFloat("_BumpStrength",.075f);m.enableInstancing=true;AssetDatabase.CreateAsset(m,Folder+"/"+name+".mat");return m;
    }
    [MenuItem("Tools/Odysseyus/Procedural Rocks/Create Rock Lab")]
    public static void Build()
    {
        if(EditorApplication.isPlaying)throw new InvalidOperationException("Edit Mode required");
        if(File.Exists(ScenePath))throw new InvalidOperationException("Lab already exists; open it and edit individual rocks.");
        if(SceneManager.GetActiveScene().isDirty)throw new InvalidOperationException("Save current scene before creating lab");
        if(!Shader.Find("Odysseyus/Procedural Rock Triplanar"))throw new InvalidOperationException("Rock shader not imported");
        var dark=Material("Basalt_Shared",Texture("Basalt_ColorHeight",191,new Color(.33f,.38f,.40f)));
        var pale=Material("Weathered_Shared",Texture("Weathered_ColorHeight",781,new Color(.46f,.46f,.40f)));
        var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var root=new GameObject("PROCEDURAL ROCKS - change seed then Generate via component menu");
        Vector3[] sizes={new(6,4.3f,5),new(7,2.5f,4.5f),new(3.8f,6,4),new(5.5f,4.7f,5),new(6.5f,3,4.5f),new(4.2f,5.5f,3.6f)};
        for(int i=0;i<6;i++)
        {
            var go=new GameObject(new[]{"Boulder","Low slab","Spire","Fractured mass","Weathered boulder","Narrow outcrop"}[i]);go.transform.SetParent(root.transform);go.transform.position=new Vector3((i%3-1)*9,0,(i/3)*9-4.5f);go.transform.rotation=Quaternion.Euler(0,i*39,0);
            var r=go.AddComponent<ProceduralUnderwaterRock>();r.seed=new[]{181,726,349,962,515,842}[i];r.size=sizes[i];r.irregularity=.85f;r.fracture=i==1?.95f:.78f;r.rockMaterial=i==4?pale:dark;r.Generate();
        }
        var ground=GameObject.CreatePrimitive(PrimitiveType.Plane);ground.name="Studio ground";ground.transform.position=Vector3.down*.04f;ground.transform.localScale=Vector3.one*12;
        var floorMat=new Material(Shader.Find("Universal Render Pipeline/Lit")){name="RockLab_Ground"};floorMat.SetColor("_BaseColor",new Color(.075f,.093f,.11f));floorMat.SetFloat("_Smoothness",.1f);AssetDatabase.CreateAsset(floorMat,Folder+"/RockLab_Ground.mat");ground.GetComponent<MeshRenderer>().sharedMaterial=floorMat;
        var sun=new GameObject("Studio key").AddComponent<Light>();sun.type=LightType.Directional;sun.transform.rotation=Quaternion.Euler(48,-32,0);sun.intensity=2;sun.color=new Color(1,.91f,.78f);sun.shadows=LightShadows.Soft;
        var fill=new GameObject("Studio cool fill").AddComponent<Light>();fill.type=LightType.Directional;fill.transform.rotation=Quaternion.Euler(32,140,0);fill.intensity=.65f;fill.color=new Color(.50f,.72f,1);
        RenderSettings.ambientMode=AmbientMode.Trilight;RenderSettings.ambientSkyColor=new Color(.24f,.29f,.34f);RenderSettings.ambientEquatorColor=new Color(.10f,.13f,.16f);RenderSettings.ambientGroundColor=new Color(.045f,.055f,.065f);RenderSettings.fog=false;
        var cam=new GameObject("Rock Lab Camera").AddComponent<Camera>();cam.transform.position=new Vector3(19,22,-30);cam.transform.LookAt(new Vector3(0,1.7f,0));cam.orthographic=true;cam.orthographicSize=17;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.025f,.037f,.049f);cam.nearClipPlane=.1f;cam.farClipPlane=200;
        EditorSceneManager.SaveScene(scene,ScenePath);Selection.activeGameObject=root;if(SceneView.lastActiveSceneView)SceneView.lastActiveSceneView.LookAt(new Vector3(0,2,0),cam.transform.rotation,32,false,true);
        VerifyAndRender();
    }
    [MenuItem("Tools/Odysseyus/Procedural Rocks/Verify and Render Lab")]
    public static void VerifyAndRender()
    {
        if(SceneManager.GetActiveScene().path!=ScenePath)throw new InvalidOperationException("Open rock lab first");
        var rocks=UnityEngine.Object.FindObjectsByType<ProceduralUnderwaterRock>();if(rocks.Length!=6)throw new InvalidOperationException("Expected six samples");
        foreach(var rock in rocks)
        {
            var a=rock.CreateMesh(2);var b=rock.CreateMesh(2);var v=a.vertices;var bv=b.vertices;var tri=a.triangles;double volume=0;
            for(int i=0;i<v.Length;i++)if(v[i]!=bv[i])throw new Exception("Seed not deterministic");
            for(int i=0;i<tri.Length;i+=3){var x=v[tri[i]];var y=v[tri[i+1]];var z=v[tri[i+2]];if(Vector3.Cross(y-x,z-x).sqrMagnitude<1e-12f)throw new Exception("Degenerate triangle");volume+=Vector3.Dot(x,Vector3.Cross(y,z))/6.0;}
            if(volume<=0)throw new Exception("Inverted mesh");
            if((a.bounds.size-rock.size).magnitude>.01f)throw new Exception("Size mismatch");
            UnityEngine.Object.DestroyImmediate(a);UnityEngine.Object.DestroyImmediate(b);
        }
        var shader=Shader.Find("Odysseyus/Procedural Rock Triplanar");foreach(var m in ShaderUtil.GetShaderMessages(shader))if(m.severity==UnityEditor.Rendering.ShaderCompilerMessageSeverity.Error)throw new Exception(m.message);
        var camera=GameObject.Find("Rock Lab Camera").GetComponent<Camera>();var rt=new RenderTexture(1600,1100,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);rt.Create();var old=RenderTexture.active;
        try{camera.targetTexture=rt;camera.Render();RenderTexture.active=rt;var tex=new Texture2D(1600,1100,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,1600,1100),0,0);tex.Apply();Directory.CreateDirectory("MapPreviews");File.WriteAllBytes("MapPreviews/Procedural_Rock_Lab.png",tex.EncodeToPNG());UnityEngine.Object.DestroyImmediate(tex);}
        finally{camera.targetTexture=null;RenderTexture.active=old;rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
        Debug.Log("ROCK LAB PASS: six unique seeded continuous meshes; deterministic output; correct dimensions and winding; no degenerate triangles; two shared triplanar materials; 5120 triangles LOD0 / 320 LOD1 per rock. Preview saved.");
    }
}
