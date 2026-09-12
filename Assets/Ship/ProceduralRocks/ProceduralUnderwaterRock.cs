using System;
using System.Collections.Generic;
using UnityEngine;
#if UNITY_EDITOR
using UnityEditor;
#endif

// Editor-generated and serialized: no mesh generation runs during gameplay.
[DisallowMultipleComponent]
public sealed class ProceduralUnderwaterRock : MonoBehaviour
{
    public int seed = 911;
    public Vector3 size = new Vector3(6,4,5);
    [Range(0,1)] public float irregularity = .7f;
    [Range(0,1)] public float fracture = .65f;
    public Material rockMaterial;
    [SerializeField,HideInInspector] string assetKey;

    static float Noise(Vector3 p) => (Mathf.PerlinNoise(p.x,p.y)+Mathf.PerlinNoise(p.y+31,p.z+17)+Mathf.PerlinNoise(p.z+63,p.x+9))/3;
    static List<Vector3> Directions(int subdivisions,out List<int> triangles)
    {
        float t=(1+Mathf.Sqrt(5))*.5f;
        var v=new List<Vector3>{new(-1,t,0),new(1,t,0),new(-1,-t,0),new(1,-t,0),new(0,-1,t),new(0,1,t),new(0,-1,-t),new(0,1,-t),new(t,0,-1),new(t,0,1),new(-t,0,-1),new(-t,0,1)};
        for(int i=0;i<v.Count;i++)v[i]=v[i].normalized;
        triangles=new List<int>{0,11,5,0,5,1,0,1,7,0,7,10,0,10,11,1,5,9,5,11,4,11,10,2,10,7,6,7,1,8,3,9,4,3,4,2,3,2,6,3,6,8,3,8,9,4,9,5,2,4,11,6,2,10,8,6,7,9,8,1};
        for(int s=0;s<subdivisions;s++)
        {
            var cache=new Dictionary<long,int>();var next=new List<int>();
            int Mid(int a,int b){long key=((long)Mathf.Min(a,b)<<32)|(uint)Mathf.Max(a,b);if(cache.TryGetValue(key,out int index))return index;index=v.Count;v.Add((v[a]+v[b]).normalized);cache[key]=index;return index;}
            for(int i=0;i<triangles.Count;i+=3){int a=triangles[i],b=triangles[i+1],c=triangles[i+2],ab=Mid(a,b),bc=Mid(b,c),ca=Mid(c,a);next.AddRange(new[]{a,ab,ca,b,bc,ab,c,ca,bc,ab,bc,ca});}
            triangles=next;
        }
        return v;
    }
    public Mesh CreateMesh(int detail)
    {
        var dirs=Directions(detail,out var tri);var v=new Vector3[dirs.Count];var rng=new System.Random(seed);
        float R(float a,float b)=>Mathf.Lerp(a,b,(float)rng.NextDouble());
        var offset=new Vector3(R(13,900),R(13,900),R(13,900));var planes=new Vector3[9];var limits=new float[9];
        for(int j=0;j<planes.Length;j++){planes[j]=new Vector3(R(-1,1),R(-.65f,1),R(-1,1)).normalized;limits[j]=R(.66f,.94f);}
        Vector3 min=Vector3.one*999,max=Vector3.one*-999;
        for(int i=0;i<v.Length;i++)
        {
            var d=dirs[i];float radius=1+(Noise(d*1.7f+offset)-.5f)*irregularity*1.8f+(Noise(d*4.7f+offset)-.5f)*irregularity*.18f;
            // Plane cuts create broad geological fracture faces on a single continuous mass.
            for(int j=0;j<planes.Length;j++){float dot=Vector3.Dot(d,planes[j]);if(dot>.01f)radius=Mathf.Min(radius,Mathf.Lerp(1.8f,limits[j],fracture)/dot);}
            if(d.y<-.001f)radius=Mathf.Min(radius,-.66f/d.y);
            var p=d*radius;p.x+=.12f*irregularity*p.y*p.y;p.z+=.13f*irregularity*p.y;
            v[i]=p;min=Vector3.Min(min,p);max=Vector3.Max(max,p);
        }
        var extent=max-min;var safe=new Vector3(Mathf.Max(.2f,size.x),Mathf.Max(.2f,size.y),Mathf.Max(.2f,size.z));
        for(int i=0;i<v.Length;i++){var p=v[i];v[i]=new Vector3(((p.x-min.x)/extent.x-.5f)*safe.x,(p.y-min.y)/extent.y*safe.y,((p.z-min.z)/extent.z-.5f)*safe.z);}
        var mesh=new Mesh{name=$"Rock_{seed}_D{detail}"};mesh.vertices=v;mesh.SetTriangles(tri,0);mesh.RecalculateNormals();mesh.RecalculateBounds();return mesh;
    }
#if UNITY_EDITOR
    [ContextMenu("Generate / Update Rock")]
    public void Generate()
    {
        if(Application.isPlaying)throw new InvalidOperationException("Generate in Edit Mode.");
        const string folder="Assets/Ship/ProceduralRocks/Generated";
        if(!AssetDatabase.IsValidFolder(folder))AssetDatabase.CreateFolder("Assets/Ship/ProceduralRocks","Generated");
        if(string.IsNullOrEmpty(assetKey))assetKey=Guid.NewGuid().ToString("N");
        foreach(var other in FindObjectsByType<ProceduralUnderwaterRock>(FindObjectsInactive.Include))
            if(other!=this&&other.assetKey==assetKey){assetKey=Guid.NewGuid().ToString("N");break;}
        Mesh Save(int detail,string suffix)
        {
            var m=CreateMesh(detail);string path=folder+"/"+assetKey+suffix+".asset";var existing=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if(existing){EditorUtility.CopySerialized(m,existing);DestroyImmediate(m);EditorUtility.SetDirty(existing);AssetDatabase.SaveAssetIfDirty(existing);return existing;}
            AssetDatabase.CreateAsset(m,path);return m;
        }
        var high=Save(4,"_LOD0");var low=Save(2,"_LOD1");var collision=Save(2,"_Collision");
        Renderer Make(string name,Mesh mesh)
        {
            var child=transform.Find(name);if(!child){var go=new GameObject(name);go.transform.SetParent(transform,false);child=go.transform;}
            var f=child.GetComponent<MeshFilter>();if(!f)f=child.gameObject.AddComponent<MeshFilter>();f.sharedMesh=mesh;
            var r=child.GetComponent<MeshRenderer>();if(!r)r=child.gameObject.AddComponent<MeshRenderer>();r.sharedMaterial=rockMaterial;return r;
        }
        var highR=Make("LOD0",high);var lowR=Make("LOD1",low);
        var collider=GetComponent<MeshCollider>();if(!collider)collider=gameObject.AddComponent<MeshCollider>();collider.sharedMesh=null;collider.sharedMesh=collision;
        var lod=GetComponent<LODGroup>();if(!lod)lod=gameObject.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.12f,new[]{highR}),new LOD(.006f,new[]{lowR})});lod.RecalculateBounds();EditorUtility.SetDirty(this);
        UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(gameObject.scene);
    }
    [ContextMenu("New Seed and Generate")]
    void NewSeed(){seed=unchecked(seed*1664525+1013904223);Generate();}
#endif
}
