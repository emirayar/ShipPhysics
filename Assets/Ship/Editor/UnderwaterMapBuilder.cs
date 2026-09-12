using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// Scene-only art blockout. Never writes source-scene assets or applies prefab overrides.
public static class UnderwaterMapBuilder
{
    public const string ScenePath = "Assets/Scenes/Odysseyus_UnderwaterMap_v01.unity";
    public const string Folder = "Assets/Ship/UnderwaterMap_v01";
    static System.Random random;
    static Material basalt, silt, pale, teal, amber, violet, crystal;
    static Mesh[] rocks;
    static Transform root, forms, details;
    static float R(float a,float b) => Mathf.Lerp(a,b,(float)random.NextDouble());
    public static float Center(float z) => 7*Mathf.Sin(z*.029f)+4*Mathf.Sin(z*.073f);
    public static float Width(float z) => 9+9*Mathf.Exp(-Mathf.Pow((z-12)/29,2))+3*Mathf.Sin(z*.05f)*Mathf.Sin(z*.05f);
    public static float Top(float x,float z)
    {
        float edge=Mathf.Abs(x-Center(z))-Width(z);
        return -27+Mathf.Clamp(edge-20,0,70)*.10f+2.5f*Mathf.PerlinNoise(x*.034f+33,z*.034f+71)+.65f*Mathf.Sin(z*.13f+x*.12f);
    }
    public static float Floor(float x,float z) => -80+7*Mathf.Pow(Mathf.Abs(x)/125,2)+3.8f*Mathf.PerlinNoise(x*.022f+17,z*.022f+28)+.6f*Mathf.Sin(x*.06f+z*.03f);
    static GameObject Group(string n,Transform p) { var g=new GameObject(n);g.transform.SetParent(p,false);return g; }
    static Material Mat(string n,Color c,float smooth=.12f)
    {
        var m=new Material(Shader.Find("Odysseyus/Map Rock")){name=n};m.SetColor("_BaseColor",c);m.SetFloat("_Smoothness",smooth);m.enableInstancing=true;
        AssetDatabase.CreateAsset(m,Folder+"/"+n+".mat");return m;
    }
    static Mesh SaveMesh(string name,List<Vector3> v,List<int> t,bool flat=false)
    {
        var m=new Mesh{name=name,indexFormat=IndexFormat.UInt32};
        if(flat){var fv=new List<Vector3>();var ft=new List<int>();foreach(int i in t){ft.Add(fv.Count);fv.Add(v[i]);}v=fv;t=ft;}
        m.SetVertices(v);m.SetTriangles(t,0);m.RecalculateNormals();m.RecalculateBounds();AssetDatabase.CreateAsset(m,Folder+"/"+name+".asset");return m;
    }
    static GameObject MeshObject(string n,Mesh m,Material mat,Transform parent,bool collide=true)
    {
        var g=Group(n,parent);g.AddComponent<MeshFilter>().sharedMesh=m;g.AddComponent<MeshRenderer>().sharedMaterial=mat;
        if(collide)g.AddComponent<MeshCollider>().sharedMesh=m;return g;
    }
    static Mesh RockMesh(int seed)
    {
        var v=new List<Vector3>();var t=new List<int>();const int sides=9,rings=7;
        for(int y=0;y<=rings;y++)for(int i=0;i<sides;i++)
        {
            float h=y/(float)rings,a=i*2*Mathf.PI/sides+.08f*Mathf.Sin(y+seed);
            float radius=Mathf.Sin(.14f+h*(Mathf.PI-.28f));radius=Mathf.Pow(radius,.43f);
            float n=.83f+.23f*Mathf.PerlinNoise(i*.61f+seed,y*.72f+seed);
            v.Add(new Vector3(Mathf.Cos(a)*radius*n,(h-.5f)*2,Mathf.Sin(a)*radius*n));
        }
        for(int y=0;y<rings;y++)for(int i=0;i<sides;i++){int a=y*sides+i,b=y*sides+(i+1)%sides;t.AddRange(new[]{a,b,a+sides,b,b+sides,a+sides});}
        int bot=v.Count;v.Add(new Vector3(0,-1,0));int top=v.Count;v.Add(new Vector3(0,1,0));
        for(int i=0;i<sides;i++){int j=(i+1)%sides;t.AddRange(new[]{bot,j,i,top,rings*sides+i,rings*sides+j});}
        for(int i=0;i<t.Count;i+=3){int swap=t[i+1];t[i+1]=t[i+2];t[i+2]=swap;}
        return SaveMesh("Basalt_"+seed,v,t,true);
    }
    static GameObject Rock(string n,Vector3 p,Vector3 size,Transform par,Material mat=null,bool collide=true)
    {
        var g=MeshObject(n,rocks[random.Next(rocks.Length)],mat?mat:basalt,par,collide);g.transform.position=p;g.transform.localScale=size;g.transform.rotation=Quaternion.Euler(R(-9,9),R(0,360),R(-9,9));return g;
    }
    static Mesh Shelf(int side,int part)
    {
        const int nx=28,nz=22;var v=new List<Vector3>();var t=new List<int>();float z0=-120+part*60;
        for(int layer=0;layer<2;layer++)for(int j=0;j<=nz;j++)for(int i=0;i<=nx;i++)
        {
            float z=z0+60*j/nz,u=i/(float)nx;
            float x=Center(z)+side*(Width(z)+(120-Width(z))*u);
            float y=layer==0?Top(x,z):-43-2.5f*Mathf.PerlinNoise(x*.08f+40,z*.08f+40)-1.7f*Mathf.Sin(x*.09f+z*.12f);
            v.Add(new Vector3(x,y,z));
        }
        int stride=nx+1,count=stride*(nz+1);
        Action<int,int,int,int,bool> quad=(a,b,c,d,reverse)=>{if(reverse)t.AddRange(new[]{a,c,b,a,d,c});else t.AddRange(new[]{a,b,c,a,c,d});};
        for(int j=0;j<nz;j++)for(int i=0;i<nx;i++){int a=j*stride+i;quad(a,a+stride,a+stride+1,a+1,side<0);quad(a+count,a+1+count,a+stride+1+count,a+stride+count,side<0);}
        for(int j=0;j<nz;j++){int a=j*stride;quad(a,a+count,a+stride+count,a+stride,side<0);a+=nx;quad(a,a+stride,a+stride+count,a+count,side<0);}
        for(int i=0;i<nx;i++){int a=i;quad(a,a+1,a+1+count,a+count,side<0);a=nz*stride+i;quad(a,a+count,a+1+count,a+1,side<0);}
        return SaveMesh("Shelf_"+side+"_"+part,v,t);
    }
    static Mesh Basin(int ix,int iz)
    {
        const int n=32;var v=new List<Vector3>();var t=new List<int>();
        for(int z=0;z<=n;z++)for(int x=0;x<=n;x++){float px=-155+ix*155+x*155f/n,pz=-155+iz*155+z*155f/n;v.Add(new Vector3(px,Floor(px,pz),pz));}
        for(int z=0;z<n;z++)for(int x=0;x<n;x++){int a=z*(n+1)+x;t.AddRange(new[]{a,a+n+1,a+1,a+1,a+n+1,a+n+2});}
        return SaveMesh("Basin_"+ix+"_"+iz,v,t);
    }
    static void Coral(Vector3 p,int index)
    {
        var group=Group("Garden "+index.ToString("00"),details);var mat=index%3==0?amber:index%3==1?teal:violet;
        for(int j=0;j<12;j++)
        {
            float a=R(0,Mathf.PI*2),rad=R(.2f,2.4f),h=R(.4f,1.5f);var q=p+new Vector3(Mathf.Cos(a)*rad,0,Mathf.Sin(a)*rad);
            q.y=Floor(q.x,q.z)+h*.65f;
            var g=Rock("Sponge finger",q,new Vector3(.14f,h,.14f),group.transform,mat,false);g.transform.rotation=Quaternion.Euler(R(-20,20),R(0,360),R(-20,20));
        }
        for(int j=0;j<4;j++){var q=p+new Vector3(R(-2,2),.2f,R(-2,2));q.y=Floor(q.x,q.z)+.25f;Rock("Encrusting colony",q,new Vector3(R(.5f,1),.16f,R(.5f,1)),group.transform,pale,false);}
    }
    [MenuItem("Tools/Odysseyus/Underwater Map/Build Working Copy")]
    public static void Build()
    {
        var scene=SceneManager.GetActiveScene();
        if(EditorApplication.isPlaying||scene.path!=ScenePath)throw new InvalidOperationException("Open the underwater map copy in Edit Mode.");
        if(GameObject.Find("UNDERWATER MAP v01")||AssetDatabase.IsValidFolder(Folder))throw new InvalidOperationException("Map already exists; preserve manual edits.");
        if(!Shader.Find("Odysseyus/Map Rock"))throw new InvalidOperationException("Map shader missing");
        AssetDatabase.CreateFolder("Assets/Ship","UnderwaterMap_v01");random=new System.Random(91126);
        root=Group("UNDERWATER MAP v01",null).transform;Undo.RegisterCreatedObjectUndo(root.gameObject,"Create underwater map");
        var old=Group("Original seabed - preserved disabled",root);
        foreach(var name in new[]{"Seabed","Seabed rocks"}){var g=GameObject.Find(name);if(g){Undo.SetTransformParent(g.transform,old.transform,"Preserve seabed");Undo.RecordObject(g,"Disable seabed in copy");g.SetActive(false);}}old.SetActive(false);
        basalt=Mat("01 Layered basalt",new Color(.22f,.29f,.31f));silt=Mat("02 Pale glacial silt",new Color(.49f,.56f,.55f));silt.SetFloat("_Sediment",1);EditorUtility.SetDirty(silt);AssetDatabase.SaveAssetIfDirty(silt);
        pale=Mat("03 Ivory colonies",new Color(.58f,.65f,.59f));teal=Mat("04 Cold turquoise",new Color(.10f,.44f,.40f));amber=Mat("05 Amber colonies",new Color(.70f,.36f,.12f));violet=Mat("06 Violet colonies",new Color(.35f,.22f,.43f));crystal=Mat("07 Neralit blue grey",new Color(.28f,.64f,.68f),.8f);
        rocks=new[]{RockMesh(12),RockMesh(29),RockMesh(43),RockMesh(68)};
        forms=Group("01 Primary geology",root).transform;details=Group("03 Seafloor gardens",root).transform;
        for(int side=-1;side<=1;side+=2)for(int k=0;k<4;k++)MeshObject((side<0?"West":"East")+" shelf "+k,Shelf(side,k),basalt,forms);
        for(int z=0;z<2;z++)for(int x=0;x<2;x++)MeshObject("Lower sediment basin "+x+","+z,Basin(x,z),silt,forms);
        // Stepped rim faces, articulated undersides, and buttresses leave the central route open.
        for(int side=-1;side<=1;side+=2)for(int j=0;j<39;j++)
        {
            float z=-117+j*6.1f,x=Center(z)+side*(Width(z)+R(2.3f,4.8f));
            Rock("Rift basalt face",new Vector3(x,-34,z),new Vector3(R(2,3.7f),R(5.5f,9),R(2.8f,4.5f)),forms);
            if(j%3==0)Rock("Hanging fractured rock",new Vector3(x+side*R(4,11),-44,z),new Vector3(R(2,4),R(3,6),R(2,4)),forms);
            if(j%2==0){float px=x+side*R(12,30);Rock("Upper terrace",new Vector3(px,Top(px,z)+1.8f,z),new Vector3(R(5,9),R(2,5),R(5,9)),forms);}
        }
        // Connected foundations rather than a floating sheet. Outer columns enclose the lower chamber.
        for(int side=-1;side<=1;side+=2)for(int j=0;j<12;j++)
        {
            float z=-119+j*22,x=side*R(99,118);Rock("Foundation buttress",new Vector3(x,-59,z),new Vector3(R(12,20),22,R(12,18)),forms);
            if(j%3==0)Rock("Inner pillar",new Vector3(side*R(57,72),-58,z+8),new Vector3(R(6,9),20,R(7,11)),forms);
        }
        // Landmark bridge across the rift; the swim-through remains open below.
        for(int i=-2;i<=2;i++)Rock("Broken Crown bridge",new Vector3(Center(72)+i*6,-28+3*(1-Mathf.Abs(i)/2f),72),new Vector3(5.8f,3,7),forms);
        Rock("Upper landmark spire",new Vector3(-39,-18,40),new Vector3(5,10,6),forms);
        var scatter=Group("02 Boulder fields",root).transform;
        for(int i=0;i<370;i++)
        {
            float x=R(-113,113),z=R(-118,118);bool upper=i<190;
            if(upper&&Mathf.Abs(x-Center(z))<Width(z)+4)continue;
            if(!upper&&Mathf.Abs(x-Center(z))<8)continue;
            float r=R(.4f,2.6f),h=r*R(.4f,.9f);float y=upper?Top(x,z):Floor(x,z);
            Rock(upper?"Shelf rubble":"Basin rubble",new Vector3(x,y+h*.55f,z),new Vector3(r,h,r*R(.7f,1.4f)),scatter,null,r>1.2f);
        }
        for(int i=0;i<30;i++){float z=R(-95,100),x=Center(z)+(i%2==0?-1:1)*R(18,49);Coral(new Vector3(x,Floor(x,z),z),i);}
        var veins=Group("04 Neralit formations - visual only",root).transform;
        foreach(var p in new[]{new Vector3(-19,0,-17),new Vector3(27,0,8),new Vector3(-38,0,52),new Vector3(35,0,-67)})
        {
            var q=p;q.y=Floor(q.x,q.z);Rock("Neralit host rock",q+Vector3.up*.8f,new Vector3(3,1.5f,2.4f),veins);
            for(int j=0;j<9;j++){var k=q+new Vector3(R(-1.8f,1.8f),R(1.3f,2),R(-1.2f,1.2f));Rock("Neralit crystal",k,new Vector3(.18f,R(.4f,1),.23f),veins,crystal,false);}
        }
        var ocean=UnityEngine.Object.FindAnyObjectByType<OdysseyusOcean>();Undo.RecordObject(ocean,"Map water extent");ocean.waterDepth=125;ocean.visibilityDensity=.028f;EditorUtility.SetDirty(ocean);
        var previews=Group("05 Preview cameras and temporary light",root).transform;
        CameraView("Map Preview - Upper Rift",new Vector3(-5,-12,-61),new Vector3(4,-29,12),previews);
        CameraView("Map Preview - Lower Garden",new Vector3(1,-64,-48),new Vector3(-3,-68,9),previews);
        var lamp=Group("Temporary inspection spotlight - toggle freely",previews);lamp.transform.position=new Vector3(1,-61,-45);lamp.transform.LookAt(new Vector3(-3,-73,10));var light=lamp.AddComponent<Light>();light.type=LightType.Spot;light.range=100;light.spotAngle=100;light.innerSpotAngle=65;light.intensity=110;light.color=new Color(.78f,.91f,1);light.shadows=LightShadows.Soft;
        Physics.SyncTransforms();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
        Selection.activeGameObject=root.gameObject;if(SceneView.lastActiveSceneView){SceneView.lastActiveSceneView.LookAt(new Vector3(0,-35,10),Quaternion.Euler(30,12,0),125);SceneView.lastActiveSceneView.sceneLighting=true;}
        Debug.Log("MAP BUILD COMPLETE: 240 x 240m shelf, 310 x 310m basin, 8 closed shelf sections, winding rift, bridge, supporting pillars and 30 gardens. Source scene untouched.");
    }
    static void CameraView(string name,Vector3 p,Vector3 target,Transform parent)
    {
        var g=Group(name,parent);g.transform.position=p;g.transform.LookAt(target);var c=g.AddComponent<Camera>();c.enabled=false;c.fieldOfView=68;c.nearClipPlane=.15f;c.farClipPlane=450;c.allowHDR=true;
        c.GetUniversalAdditionalCameraData().renderPostProcessing=true;
    }
    [MenuItem("Tools/Odysseyus/Underwater Map/Refine Rock Composition")]
    public static void Refine()
    {
        if(SceneManager.GetActiveScene().path!=ScenePath||GameObject.Find("06 Composed rock gardens"))throw new InvalidOperationException("Wrong scene or refinement already applied");
        random=new System.Random(9186);root=GameObject.Find("UNDERWATER MAP v01").transform;
        basalt=AssetDatabase.LoadAssetAtPath<Material>(Folder+"/01 Layered basalt.mat");
        pale=AssetDatabase.LoadAssetAtPath<Material>(Folder+"/03 Ivory colonies.mat");
        teal=AssetDatabase.LoadAssetAtPath<Material>(Folder+"/04 Cold turquoise.mat");amber=AssetDatabase.LoadAssetAtPath<Material>(Folder+"/05 Amber colonies.mat");violet=AssetDatabase.LoadAssetAtPath<Material>(Folder+"/06 Violet colonies.mat");
        rocks=new UnityEngine.Mesh[4];int k=0;foreach(int seed in new[]{12,29,43,68})rocks[k++]=AssetDatabase.LoadAssetAtPath<UnityEngine.Mesh>(Folder+"/Basalt_"+seed+".asset");
        details=Group("06 Composed rock gardens",root).transform;
        for(int side=-1;side<=1;side+=2)for(int j=0;j<74;j++)
        {
            float z=-116+j*3.2f,x=Center(z)+side*(Width(z)+R(-.8f,1.4f));
            float top=Top(x,z),half=R(6,11);
            Rock("Exposed basalt column",new Vector3(x,top-half+.25f,z),new Vector3(R(1.3f,2.7f),half,R(1.5f,2.8f)),details);
            if(j%4==0){float px=x+side*R(14,28);Rock("Terraced ridge crest",new Vector3(px,Top(px,z)+R(2,4),z),new Vector3(R(5,8),R(4,7),R(5,8)),details);}
        }
        for(int cluster=0;cluster<20;cluster++)
        {
            float z=-93+cluster*10,x=Center(z)+(cluster%2==0?-1:1)*R(20,36);
            for(int j=0;j<13;j++)
            {
                float px=x+R(-8,8),pz=z+R(-7,7),size=j<3?R(3,5.6f):R(.6f,2.2f),h=size*R(.55f,1.1f);
                Rock("Garden outcrop",new Vector3(px,Floor(px,pz)+h*.6f,pz),new Vector3(size,h,size*R(.8f,1.3f)),details,null,size>2);
            }
            Coral(new Vector3(x+(cluster%2==0?7:-7),0,z-5),40+cluster);
        }
        var cam=GameObject.Find("Map Preview - Upper Rift").transform;cam.position=new Vector3(18,-15,-63);cam.LookAt(new Vector3(6,-29,20));
        cam=GameObject.Find("Map Preview - Lower Garden").transform;cam.position=new Vector3(2,-66,-43);cam.LookAt(new Vector3(-8,-68,9));
        var light=GameObject.Find("Temporary inspection spotlight - toggle freely").GetComponent<Light>();light.transform.position=new Vector3(2,-64,-40);light.transform.LookAt(new Vector3(-7,-72,5));light.intensity=9000;
        var ocean=UnityEngine.Object.FindAnyObjectByType<OdysseyusOcean>();ocean.visibilityDensity=.019f;
        EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());EditorSceneManager.SaveScene(SceneManager.GetActiveScene());Physics.SyncTransforms();
    }
    [MenuItem("Tools/Odysseyus/Underwater Map/Render Previews")]
    public static void RenderPreviews()
    {
        if(SceneManager.GetActiveScene().path!=ScenePath)throw new InvalidOperationException("Wrong scene");
        string output=Path.Combine(Application.dataPath,"../MapPreviews");Directory.CreateDirectory(output);
        foreach(var name in new[]{"Map Preview - Upper Rift","Map Preview - Lower Garden"})
        {
            var c=GameObject.Find(name).GetComponent<Camera>();var rt=new RenderTexture(1440,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);rt.Create();var prev=RenderTexture.active;
            try{c.targetTexture=rt;c.Render();RenderTexture.active=rt;var tex=new Texture2D(1440,900,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,1440,900),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(output,name+".png"),tex.EncodeToPNG());UnityEngine.Object.DestroyImmediate(tex);}
            finally{c.targetTexture=null;RenderTexture.active=prev;rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
        }
        Debug.Log("Map previews rendered to "+output);
    }
}
