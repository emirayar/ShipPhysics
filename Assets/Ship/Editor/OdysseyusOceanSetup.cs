using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;

public static class OdysseyusOceanSetup
{
    [MenuItem("Tools/Odysseyus/Set Up Calm Ocean")]
    public static void Create()
    {
        const string folder = "Assets/Ship/Ocean";
        if (!AssetDatabase.IsValidFolder(folder)) AssetDatabase.CreateFolder("Assets/Ship", "Ocean");
        var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(folder + "/OceanGrid.asset");
        if (!mesh)
        {
            const int n = 128;
            var vertices = new Vector3[(n+1)*(n+1)];
            var indices = new int[n*n*6];
            float Coord(int i)
            {
                float t = (i - n/2f)/(n/2f);
                float abs = Mathf.Abs(t);
                return Mathf.Sign(t)*(abs <= .875f ? abs*220f : 192.5f+Mathf.Pow((abs-.875f)/.125f,2)*5807.5f);
            }
            for (int z=0;z<=n;z++) for (int x=0;x<=n;x++) vertices[z*(n+1)+x] = new Vector3(Coord(x),0,Coord(z));
            int at=0;
            for (int z=0;z<n;z++) for (int x=0;x<n;x++)
            {
                int a=z*(n+1)+x;
                indices[at++]=a; indices[at++]=a+n+1; indices[at++]=a+1;
                indices[at++]=a+1; indices[at++]=a+n+1; indices[at++]=a+n+2;
            }
            mesh = new Mesh { name="Ocean grid" };
            mesh.vertices=vertices; mesh.triangles=indices;
            mesh.bounds=new Bounds(Vector3.zero,new Vector3(12000,20,12000));
            AssetDatabase.CreateAsset(mesh,folder+"/OceanGrid.asset");
        }
        var mat=AssetDatabase.LoadAssetAtPath<Material>(folder+"/CalmOcean.mat");
        if (!mat) { mat=new Material(Shader.Find("Odysseyus/Calm Ocean")); AssetDatabase.CreateAsset(mat,folder+"/CalmOcean.mat"); }
        var sea=GameObject.Find("Ocean") ?? GameObject.Find("Preview sea");
        if (!sea) sea=new GameObject("Ocean",typeof(MeshFilter),typeof(MeshRenderer));
        Undo.RecordObject(sea,"Set up ocean");
        sea.name="Ocean";
        sea.transform.position=new Vector3(0,-1.5f,0);
        sea.transform.rotation=Quaternion.identity;
        sea.transform.localScale=Vector3.one;
        sea.GetComponent<MeshFilter>().sharedMesh=mesh;
        var renderer=sea.GetComponent<MeshRenderer>();
        renderer.sharedMaterial=mat;
        renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
        var collider=sea.GetComponent<Collider>();
        if (collider) Undo.DestroyObjectImmediate(collider);
        if (!sea.GetComponent<OdysseyusOcean>()) Undo.AddComponent<OdysseyusOcean>(sea);
        foreach(var c in Object.FindObjectsByType<Camera>(FindObjectsInactive.Include,FindObjectsSortMode.None)) c.farClipPlane=10000;
        EditorSceneManager.SaveScene(sea.scene);
        AssetDatabase.SaveAssets();
        Selection.activeGameObject=sea;
        Debug.Log("Calm ocean ready: level -1.5m, amplitude .18m, shared height sampling.");
    }
}
