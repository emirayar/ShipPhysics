using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;

// Editor-only, deterministic blockout. Generated assets belong only to the working scene.
public static class SeafloorPrototypeBuilder
{
    public const string ScenePath = "Assets/Scenes/ShipWalkthrough_Seafloor_1km_v01.unity";
    public const string Folder = "Assets/Ship/SeafloorPrototype_v01";
    const string RootName = "Seafloor Prototype 1km";
    const int Resolution = 513;
    const float Bottom = -321.5f;
    static float Sea;
    static float Smooth(float a, float b, float x) => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(a,b,x));
    static float G(float x,float z,float cx,float cz,float sx,float sz) => Mathf.Exp(-((x-cx)*(x-cx)/(sx*sx)+(z-cz)*(z-cz)/(sz*sz)));
    public static float Depth(float x, float z)
    {
        // Authored shelf, winding valley and basin; noise adds only surface variation.
        float progress = Smooth(40,420,z);
        float center = -0.55f*z + 30*Mathf.Sin(z*.012f);
        float valley = Mathf.Exp(-Mathf.Pow((x-center)/65,2));
        float d = 36 + 92*progress + 54*progress*valley;
        d += 66*G(x,z,-240,340,115,95);
        d -= 35*G(x,z,-220,150,40,120) + 28*G(x,z,90,280,55,145);
        d += 5*(Mathf.PerlinNoise((x+731)*.008f,(z+931)*.008f)-.5f);
        d += 1.3f*(Mathf.PerlinNoise((x+47)*.04f,(z+173)*.04f)-.5f);
        float shelf = 1-Smooth(65,170,Mathf.Sqrt(x*x+z*z));
        d = Mathf.Lerp(d,23+1.5f*Mathf.Sin(x*.022f)*Mathf.Sin(z*.018f),shelf);
        // Flat floor for the traversable tunnel: no terrain penetrates its interior.
        float pad = 1-Smooth(1,1.5f,Mathf.Max(Mathf.Abs(x-100)/20,Mathf.Abs(z-80)/34));
        d = Mathf.Lerp(d,38,pad);
        return Mathf.Clamp(d,18,270);
    }

    [MenuItem("Tools/Odysseyus/Seafloor/Build 1km Prototype (Working Copy Only)")]
    public static void Build()
    {
        var scene=SceneManager.GetActiveScene();
        if(EditorApplication.isPlaying || scene.path!=ScenePath) throw new InvalidOperationException("Open the seafloor working copy in Edit Mode first.");
        if(GameObject.Find(RootName) || AssetDatabase.IsValidFolder(Folder)) throw new InvalidOperationException("Prototype already exists; edit it directly to preserve manual changes.");
        var ocean=UnityEngine.Object.FindAnyObjectByType<OdysseyusOcean>();
        if(!ocean) throw new InvalidOperationException("Ocean missing.");
        Sea=ocean.SeaLevel;
        var terrainShader=Shader.Find("Universal Render Pipeline/Terrain/Lit");
        var rockShader=Shader.Find("Universal Render Pipeline/Lit");
        if(!terrainShader || !rockShader) throw new InvalidOperationException("URP shaders missing.");
        AssetDatabase.CreateFolder("Assets/Ship","SeafloorPrototype_v01");
        var root=new GameObject(RootName); Undo.RegisterCreatedObjectUndo(root,"Build seafloor prototype");
        var old=new GameObject("Previous seabed (disabled)"); old.transform.SetParent(root.transform);
        foreach(var name in new[]{"Seabed","Seabed rocks"})
        {
            var g=GameObject.Find(name); if(!g) continue;
            Undo.SetTransformParent(g.transform,old.transform,"Preserve old seabed");
            Undo.RecordObject(g,"Disable previous seabed"); g.SetActive(false);
        }
        old.SetActive(false);
        Undo.RecordObject(ocean,"Extend working-scene water depth"); ocean.waterDepth=350; EditorUtility.SetDirty(ocean);
        var terrainMat=new Material(terrainShader){name="Seafloor Terrain"}; AssetDatabase.CreateAsset(terrainMat,Folder+"/Terrain.mat");
        var rockMat=new Material(rockShader){name="Basalt Blockout"}; rockMat.SetColor("_BaseColor",new Color(.23f,.28f,.29f)); rockMat.SetFloat("_Smoothness",.12f); AssetDatabase.CreateAsset(rockMat,Folder+"/Rock.mat");
        TerrainLayer[] layers={Layer("Silt",new Color(.43f,.47f,.43f),16,11),Layer("Rock",new Color(.23f,.28f,.29f),11,37),Layer("DeepSediment",new Color(.30f,.35f,.36f),22,83)};
        var ts=new Terrain[2,2];
        for(int iz=0;iz<2;iz++) for(int ix=0;ix<2;ix++)
        {
            float ox=-500+ix*500,oz=-500+iz*500;
            var data=new TerrainData {name=$"Seafloor_{ix}_{iz}",heightmapResolution=Resolution,size=new Vector3(500,320,500),alphamapResolution=256,baseMapResolution=512};
            var heights=new float[Resolution,Resolution];
            for(int z=0;z<Resolution;z++) for(int x=0;x<Resolution;x++) heights[z,x]=(Sea-Depth(ox+x*500f/(Resolution-1),oz+z*500f/(Resolution-1))-Bottom)/320;
            data.SetHeights(0,0,heights); data.terrainLayers=layers;
            var alpha=new float[256,256,3];
            for(int z=0;z<256;z++) for(int x=0;x<256;x++)
            {
                float u=x/255f,v=z/255f,d=Depth(ox+u*500,oz+v*500);
                float rock=Smooth(12,40,data.GetSteepness(u,v))*.85f;
                float deep=Smooth(75,190,d)*(1-rock);
                alpha[z,x,0]=1-rock-deep;alpha[z,x,1]=rock;alpha[z,x,2]=deep;
            }
            data.SetAlphamaps(0,0,alpha); AssetDatabase.CreateAsset(data,Folder+$"/Seafloor_{ix}_{iz}.asset");
            var go=Terrain.CreateTerrainGameObject(data); go.name=$"Terrain {ix},{iz} - 500m";go.transform.SetParent(root.transform);go.transform.position=new Vector3(ox,Bottom,oz);
            var t=go.GetComponent<Terrain>();t.materialTemplate=terrainMat;t.heightmapPixelError=3;t.basemapDistance=750;t.drawInstanced=true;ts[ix,iz]=t;
        }
        for(int z=0;z<2;z++) for(int x=0;x<2;x++) ts[x,z].SetNeighbors(x>0?ts[x-1,z]:null,z<1?ts[x,z+1]:null,x<1?ts[x+1,z]:null,z>0?ts[x,z-1]:null);
        var forms=new GameObject("Authored formations");forms.transform.SetParent(root.transform);
        Mesh high=RockMesh(16,10), low=RockMesh(8,5); AssetDatabase.CreateAsset(high,Folder+"/Rock_LOD0.asset");AssetDatabase.CreateAsset(low,Folder+"/Rock_LOD1.asset");
        // A visible ridge with stepped shoulders and a separate overhang.
        for(int i=0;i<7;i++) Rock(forms.transform,high,low,rockMat,$"Ridge buttress {i+1}",-190+i*12,150+i*16,new Vector3(18,17+i*2,24),i*17);
        Rock(forms.transform,high,low,rockMat,"Landmark spire",-65,95,new Vector3(10,25,12),20);
        var tunnel=new GameObject("Swim-through tunnel - 20m span x 10m height"); tunnel.transform.SetParent(forms.transform);tunnel.transform.position=new Vector3(100,Sea-38,80);
        var tunnelMesh=TunnelMesh();AssetDatabase.CreateAsset(tunnelMesh,Folder+"/Tunnel.asset");tunnel.AddComponent<MeshFilter>().sharedMesh=tunnelMesh;tunnel.AddComponent<MeshRenderer>().sharedMaterial=rockMat;tunnel.AddComponent<MeshCollider>().sharedMesh=tunnelMesh;
        var scatter=new GameObject("Seed 911 - editable rock scatter");scatter.transform.SetParent(root.transform);
        var rng=new System.Random(911);int placed=0;
        for(int attempt=0;attempt<3000 && placed<420;attempt++)
        {
            float x=(float)rng.NextDouble()*960-480,z=(float)rng.NextDouble()*960-480;
            float center=-.55f*z+30*Mathf.Sin(z*.012f);
            if((Mathf.Abs(x-center)<24 && z>45) || (Mathf.Abs(x-100)<34 && Mathf.Abs(z-80)<40) || x*x+z*z<40*40) continue;
            float size=1.2f+(float)rng.NextDouble()*3.4f;
            Rock(scatter.transform,high,low,rockMat,$"Rock {++placed:000}",x,z,new Vector3(size,size*(.45f+(float)rng.NextDouble()*.7f),size*(.7f+(float)rng.NextDouble()*.6f)),(float)rng.NextDouble()*360);
        }
        var sites=new GameObject("Research candidates - placement only");sites.transform.SetParent(root.transform);
        foreach(var p in new[]{new Vector2(35,45),new Vector2(-50,65),new Vector2(100,80),new Vector2(-145,215),new Vector2(-240,340)})
        {
            var g=new GameObject($"Candidate {p.x},{p.y} - depth {Depth(p.x,p.y):F0}m");g.transform.SetParent(sites.transform);g.transform.position=new Vector3(p.x,Sea-Depth(p.x,p.y)+2,p.y);
        }
        Physics.SyncTransforms();AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
        Selection.activeGameObject=root;
        if(SceneView.lastActiveSceneView) SceneView.lastActiveSceneView.LookAt(new Vector3(0,-90,30),Quaternion.Euler(60,0,0),750);
        Debug.Log("SEAFLOOR BUILD COMPLETE: 1000x1000m; 4 terrain tiles; 420 seeded rocks; authored ridge, spire and traversable tunnel. Original scene retained.");
    }

    static TerrainLayer Layer(string name,Color color,float tile,int seed)
    {
        var tex=new Texture2D(128,128,TextureFormat.RGBA32,true){name=name+" Surface",wrapMode=TextureWrapMode.Repeat};
        var pixels=new Color[128*128];
        for(int z=0;z<128;z++) for(int x=0;x<128;x++)
        {
            // Periodic variation avoids texture seams; this is a temporary blockout material.
            float a=x*Mathf.PI*2/128,b=z*Mathf.PI*2/128;
            float n=.93f+.045f*Mathf.Sin(3*a+Mathf.Sin(2*b)+seed)+.025f*Mathf.Cos(7*b-4*a)+.02f*Mathf.Sin(19*a+13*b);
            pixels[z*128+x]=new Color(color.r*n,color.g*n,color.b*n,1);
        }
        tex.SetPixels(pixels);tex.Apply();AssetDatabase.CreateAsset(tex,Folder+"/"+name+"Texture.asset");
        var l=new TerrainLayer{diffuseTexture=tex,tileSize=Vector2.one*tile,smoothness=.08f};AssetDatabase.CreateAsset(l,Folder+"/"+name+".terrainlayer");return l;
    }

    public static void UpdateTerrainShape()
    {
        if(EditorApplication.isPlaying || SceneManager.GetActiveScene().path!=ScenePath)throw new InvalidOperationException("Wrong scene/state");
        Sea=UnityEngine.Object.FindAnyObjectByType<OdysseyusOcean>().SeaLevel;
        foreach(var t in GameObject.Find(RootName).GetComponentsInChildren<Terrain>())
        {
            var h=new float[Resolution,Resolution];
            for(int z=0;z<Resolution;z++)for(int x=0;x<Resolution;x++)h[z,x]=(Sea-Depth(t.transform.position.x+x*500f/512,t.transform.position.z+z*500f/512)-Bottom)/320;
            Undo.RegisterCompleteObjectUndo(t.terrainData,"Update prototype floor");
            t.terrainData.SetHeights(0,0,h);EditorUtility.SetDirty(t.terrainData);t.Flush();
        }
        var scatter=GameObject.Find(RootName).transform.Find("Seed 911 - editable rock scatter");
        foreach(Transform rock in scatter)
        {
            Undo.RecordObject(rock,"Seat scatter on updated floor");
            var p=rock.position;p.y=Sea-Depth(p.x,p.z)+rock.localScale.y*.25f;rock.position=p;
        }
        Physics.SyncTransforms();AssetDatabase.SaveAssets();
    }
    static Mesh RockMesh(int longitude,int latitude)
    {
        var verts=new List<Vector3>();var uv=new List<Vector2>();var triangles=new List<int>();
        for(int j=0;j<=latitude;j++) for(int i=0;i<=longitude;i++)
        {
            float a=i*Mathf.PI*2/longitude,b=j*Mathf.PI/latitude;
            var p=new Vector3(Mathf.Sin(b)*Mathf.Cos(a),Mathf.Cos(b),Mathf.Sin(b)*Mathf.Sin(a));
            float r=1+.10f*Mathf.Sin(p.x*8+p.z*5)*Mathf.Sin(p.y*6+1);
            verts.Add(p*r);uv.Add(new Vector2(i/(float)longitude,j/(float)latitude));
        }
        for(int j=0;j<latitude;j++) for(int i=0;i<longitude;i++)
        { int a=j*(longitude+1)+i,b=a+longitude+1; if(j>0)triangles.AddRange(new[]{a,a+1,b});if(j<latitude-1)triangles.AddRange(new[]{a+1,b+1,b}); }
        var m=new Mesh{name="Irregular basalt"};m.SetVertices(verts);m.SetUVs(0,uv);m.SetTriangles(triangles,0);m.RecalculateNormals();m.RecalculateBounds();return m;
    }
    static void Rock(Transform parent,Mesh high,Mesh low,Material mat,string name,float x,float z,Vector3 scale,float angle)
    {
        var g=new GameObject(name);g.transform.SetParent(parent);g.transform.position=new Vector3(x,Sea-Depth(x,z)+scale.y*.25f,z);g.transform.localScale=scale;g.transform.rotation=Quaternion.Euler(0,angle,0);
        var renderers=new Renderer[2];
        for(int i=0;i<2;i++){var child=new GameObject("LOD"+i);child.transform.SetParent(g.transform,false);child.AddComponent<MeshFilter>().sharedMesh=i==0?high:low;renderers[i]=child.AddComponent<MeshRenderer>();renderers[i].sharedMaterial=mat;}
        g.AddComponent<MeshCollider>().sharedMesh=low;
        var lod=g.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.12f,new[]{renderers[0]}),new LOD(.008f,new[]{renderers[1]})});lod.RecalculateBounds();
    }
    static Mesh TunnelMesh()
    {
        var v=new List<Vector3>();var tri=new List<int>();var uv=new List<Vector2>();
        Action<Vector3,Vector3,Vector3,Vector3> quad=(a,b,c,d)=>{int i=v.Count;v.AddRange(new[]{a,b,c,d});uv.AddRange(new[]{Vector2.zero,Vector2.right,Vector2.one,Vector2.up});tri.AddRange(new[]{i,i+1,i+2,i,i+2,i+3});};
        Func<float,float,float,Vector3> p=(r,a,z)=>new Vector3(r*Mathf.Cos(a),r*Mathf.Sin(a)-.5f,z);
        for(int i=0;i<20;i++)
        {
            float a=i*Mathf.PI/20,b=(i+1)*Mathf.PI/20;
            quad(p(14,a,-14),p(14,b,-14),p(14,b,14),p(14,a,14));
            quad(p(10,a,14),p(10,b,14),p(10,b,-14),p(10,a,-14));
            quad(p(10,a,-14),p(10,b,-14),p(14,b,-14),p(14,a,-14));
            quad(p(14,a,14),p(14,b,14),p(10,b,14),p(10,a,14));
        }
        quad(p(10,0,-14),p(14,0,-14),p(14,0,14),p(10,0,14));
        quad(p(14,Mathf.PI,-14),p(10,Mathf.PI,-14),p(10,Mathf.PI,14),p(14,Mathf.PI,14));
        var m=new Mesh{name="Open ended rock tunnel"};m.SetVertices(v);m.SetUVs(0,uv);m.SetTriangles(tri,0);m.RecalculateNormals();m.RecalculateBounds();return m;
    }

    [MenuItem("Tools/Odysseyus/Seafloor/Verify Working Prototype")]
    public static void Verify()
    {
        if(SceneManager.GetActiveScene().path!=ScenePath)throw new InvalidOperationException("Wrong scene");
        var root=GameObject.Find(RootName);if(!root)throw new Exception("Prototype missing");
        var ocean=UnityEngine.Object.FindAnyObjectByType<OdysseyusOcean>();Sea=ocean.SeaLevel;
        var ts=root.GetComponentsInChildren<Terrain>();if(ts.Length!=4)throw new Exception("Expected four tiles");
        float min=999,max=0;int rays=0;Physics.SyncTransforms();
        foreach(var t in ts)
        {
            if(t.terrainData.size!=new Vector3(500,320,500)||!t.GetComponent<TerrainCollider>())throw new Exception("Tile geometry mismatch");
            for(int z=0;z<=16;z++)for(int x=0;x<=16;x++)
            {
                // A tile's exact maximum edge belongs to its neighbour in PhysX.
                // Check tile interiors here; shared edge heights are checked separately below.
                float wx=t.transform.position.x+Mathf.Clamp(x*500f/16,.05f,499.95f),wz=t.transform.position.z+Mathf.Clamp(z*500f/16,.05f,499.95f);
                float d=Sea-(t.SampleHeight(new Vector3(wx,0,wz))+t.transform.position.y);min=Mathf.Min(min,d);max=Mathf.Max(max,d);
                if(d<15 || d>=ocean.waterDepth)throw new Exception("Depth outside safe bounds");
                var origin=new Vector3(wx,Sea+1,wz);RaycastHit hit;
                if(!t.GetComponent<TerrainCollider>().Raycast(new Ray(origin,Vector3.down),out hit,400))throw new Exception("Missing seabed collision at "+origin);
                rays++;
            }
            foreach(var other in ts)
            {
                if(other==t)continue;
                var delta=other.transform.position-t.transform.position;
                if(delta==new Vector3(500,0,0))for(int i=0;i<Resolution;i++)if(Mathf.Abs(t.terrainData.GetHeight(512,i)-other.terrainData.GetHeight(0,i))>.001f)throw new Exception("X seam");
                if(delta==new Vector3(0,0,500))for(int i=0;i<Resolution;i++)if(Mathf.Abs(t.terrainData.GetHeight(i,512)-other.terrainData.GetHeight(i,0))>.001f)throw new Exception("Z seam");
            }
        }
        // Sweep a 4m-wide, 4m-high, 10m-long vehicle envelope through the tunnel.
        for(int z=58;z<=102;z+=2)
        {
            var center=new Vector3(100,Sea-38+4,z);
            foreach(var c in Physics.OverlapBox(center,new Vector3(2,2,5),Quaternion.identity,~0,QueryTriggerInteraction.Ignore))
                if(c.transform.IsChildOf(root.transform))throw new Exception("Tunnel clearance obstructed by "+c.name);
        }
        var tunnel=root.transform.Find("Authored formations/Swim-through tunnel - 20m span x 10m height").GetComponent<MeshCollider>();
        RaycastHit roof;
        if(!tunnel.Raycast(new Ray(new Vector3(100,Sea-38+4,80),Vector3.up),out roof,12))throw new Exception("Tunnel interior roof collision missing");
        if(!ocean.IsWater(new Vector3(-240,Sea-Depth(-240,340)+3,340)))throw new Exception("Deep basin not classified as water");
        if(!root.transform.Find("Previous seabed (disabled)") || root.transform.Find("Previous seabed (disabled)").gameObject.activeSelf)throw new Exception("Legacy seabed active");
        foreach(var s in UnityEngine.Object.FindObjectsByType<SonarSensor>())if(s.maximumDetectionDepth!=30)throw new Exception("Sonar progression changed");
        Debug.Log($"SEAFLOOR VERIFY PASS: 1000x1000m, {rays} terrain raycasts, all 2052 seam samples, depths {min:F1}-{max:F1}m, vehicle tunnel envelope, interior roof collider, deep-water classification, sonar 30m preserved.");
    }
}
