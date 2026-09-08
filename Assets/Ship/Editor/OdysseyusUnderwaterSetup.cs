using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering.Universal;

public static class OdysseyusUnderwaterSetup
{
    [MenuItem("Tools/Odysseyus/Set Up Underwater")]
    public static void Create()
    {
        var ocean=Object.FindFirstObjectByType<OdysseyusOcean>();
        if(!ocean) throw new System.InvalidOperationException("Ocean is missing.");
        var ship=GameObject.Find("Odysseyus v06");
        ocean.dryInterior=ship.transform;
        var controller=Object.FindFirstObjectByType<ShipWalkthroughController>();
        controller.ocean=ocean;
        EditorUtility.SetDirty(ocean); EditorUtility.SetDirty(controller);
        const string folder="Assets/Ship/Ocean/";
        var material=AssetDatabase.LoadAssetAtPath<Material>(folder+"Underwater.mat");
        if(!material) { material=new Material(Shader.Find("Odysseyus/Underwater")); AssetDatabase.CreateAsset(material,folder+"Underwater.mat"); }
        foreach(var guid in AssetDatabase.FindAssets("t:UniversalRendererData",new[]{"Assets/Settings"}))
        {
            var renderer=AssetDatabase.LoadAssetAtPath<UniversalRendererData>(AssetDatabase.GUIDToAssetPath(guid));
            FullScreenPassRendererFeature feature=null;
            foreach(var f in renderer.rendererFeatures) if(f.name=="Odysseyus Underwater") feature=f as FullScreenPassRendererFeature;
            if(!feature)
            {
                feature=ScriptableObject.CreateInstance<FullScreenPassRendererFeature>();
                feature.name="Odysseyus Underwater";
                AssetDatabase.AddObjectToAsset(feature,renderer);
                renderer.rendererFeatures.Add(feature);
            }
            feature.passMaterial=material;
            feature.injectionPoint=FullScreenPassRendererFeature.InjectionPoint.BeforeRenderingPostProcessing;
            feature.fetchColorBuffer=true;
            feature.requirements=ScriptableRenderPassInput.Depth;
            feature.Create(); feature.SetActive(true);
            renderer.SetDirty(); EditorUtility.SetDirty(feature); EditorUtility.SetDirty(renderer);
        }
        foreach(var guid in AssetDatabase.FindAssets("t:UniversalRenderPipelineAsset",new[]{"Assets/Settings"}))
        {
            var rp=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(AssetDatabase.GUIDToAssetPath(guid));
            rp.supportsCameraDepthTexture=true; rp.supportsCameraOpaqueTexture=true;
            EditorUtility.SetDirty(rp);
        }
        foreach(var c in Object.FindObjectsByType<Camera>(FindObjectsInactive.Include,FindObjectsSortMode.None))
        {
            var data=c.GetUniversalAdditionalCameraData();
            data.requiresColorOption=CameraOverrideOption.On;
            data.requiresDepthOption=CameraOverrideOption.On;
        }
        if(!GameObject.Find("Seabed"))
        {
            const int n=96;
            var v=new Vector3[(n+1)*(n+1)];var triangles=new int[n*n*6];
            for(int z=0;z<=n;z++)for(int x=0;x<=n;x++)
            {
                float px=(x-n/2f)*8,pz=(z-n/2f)*8;
                float y=-62+Mathf.PerlinNoise(px*.012f+100,pz*.012f+100)*12+Mathf.Sin(px*.025f)*3;
                v[z*(n+1)+x]=new Vector3(px,y,pz);
            }
            int at=0;
            for(int z=0;z<n;z++)for(int x=0;x<n;x++)
            {int a=z*(n+1)+x;triangles[at++]=a;triangles[at++]=a+n+1;triangles[at++]=a+1;triangles[at++]=a+1;triangles[at++]=a+n+1;triangles[at++]=a+n+2;}
            var mesh=new Mesh{name="Seabed"};mesh.vertices=v;mesh.triangles=triangles;mesh.RecalculateNormals();mesh.RecalculateBounds();
            AssetDatabase.CreateAsset(mesh,folder+"Seabed.asset");
            var mat=new Material(Shader.Find("Universal Render Pipeline/Lit"));mat.color=new Color(.19f,.23f,.19f);mat.SetFloat("_Smoothness",.05f);
            AssetDatabase.CreateAsset(mat,folder+"Seabed.mat");
            var floor=new GameObject("Seabed",typeof(MeshFilter),typeof(MeshRenderer),typeof(MeshCollider));
            floor.GetComponent<MeshFilter>().sharedMesh=mesh;floor.GetComponent<MeshRenderer>().sharedMaterial=mat;floor.GetComponent<MeshCollider>().sharedMesh=mesh;
        }
        EditorSceneManager.SaveScene(ocean.gameObject.scene);AssetDatabase.SaveAssets();
        Debug.Log("Underwater ready. F6 dives; Space rises; Ctrl descends; R returns to ship.");
    }
}
