using System;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;

public static class OceanMapExtentSetup
{
    const string ScenePath="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity";
    const string Folder="Assets/Ship/UnderwaterMap_v02";
    [MenuItem("Tools/Odysseyus/Ocean Boundary/Apply 10km Area")]
    public static void Apply()
    {
        var scene=SceneManager.GetActiveScene();if(EditorApplication.isPlaying||scene.path!=ScenePath)throw new Exception("Open v02 in Edit Mode");
        var ship=UnityEngine.Object.FindAnyObjectByType<ShipDrive>();var ocean=UnityEngine.Object.FindAnyObjectByType<OdysseyusOcean>();
        if(!ship||!ocean||ship.GetComponent<OceanMapBoundary>())throw new Exception("Missing ship/ocean or boundary already installed");
        EditorSceneManager.SaveScene(scene,"Assets/Scenes/Odysseyus_UnderwaterMap_BeforeBoundary_"+DateTime.Now.ToString("yyyyMMdd_HHmmss")+".unity",true);
        // Retain the fine grid close to the observer; extend only the outer skirt.
        var mesh=UnityEngine.Object.Instantiate(ocean.GetComponent<MeshFilter>().sharedMesh);mesh.name="20km observer ocean";var vertices=mesh.vertices;
        for(int i=0;i<vertices.Length;i++)
        {
            var p=vertices[i];float Expand(float x)=>Mathf.Abs(x)<=192.5f?x:Mathf.Sign(x)*(192.5f+(Mathf.Abs(x)-192.5f)*(10000-192.5f)/(6000-192.5f));
            p.x=Expand(p.x);p.z=Expand(p.z);vertices[i]=p;
        }
        mesh.vertices=vertices;mesh.RecalculateBounds();var bounds=mesh.bounds;bounds.Expand(new Vector3(0,20,0));mesh.bounds=bounds;
        AssetDatabase.CreateAsset(mesh,Folder+"/Ocean20km.asset");ocean.GetComponent<MeshFilter>().sharedMesh=mesh;
        ocean.transform.localScale=Vector3.one;
        var follow=ocean.gameObject.AddComponent<OceanSurfaceFollow>();follow.observer=UnityEngine.Object.FindAnyObjectByType<ShipWalkthroughController>().transform;
        var boundary=ship.gameObject.AddComponent<OceanMapBoundary>();
        var canvasObject=new GameObject("Navigation boundary HUD",typeof(Canvas),typeof(UnityEngine.UI.CanvasScaler));
        var canvas=canvasObject.GetComponent<Canvas>();canvas.renderMode=RenderMode.ScreenSpaceOverlay;canvas.sortingOrder=100;
        var scaler=canvasObject.GetComponent<UnityEngine.UI.CanvasScaler>();scaler.uiScaleMode=UnityEngine.UI.CanvasScaler.ScaleMode.ScaleWithScreenSize;scaler.referenceResolution=new Vector2(1920,1080);scaler.matchWidthOrHeight=.5f;
        var panel=new GameObject("Boundary warning",typeof(RectTransform),typeof(UnityEngine.UI.Image));panel.transform.SetParent(canvas.transform,false);
        var rect=panel.GetComponent<RectTransform>();rect.anchorMin=rect.anchorMax=new Vector2(.5f,.78f);rect.sizeDelta=new Vector2(820,110);
        panel.GetComponent<UnityEngine.UI.Image>().color=new Color(.035f,.065f,.075f,.94f);panel.GetComponent<UnityEngine.UI.Image>().raycastTarget=false;
        var label=new GameObject("Warning text",typeof(RectTransform),typeof(UnityEngine.UI.Text));label.transform.SetParent(panel.transform,false);
        var tr=label.GetComponent<RectTransform>();tr.anchorMin=Vector2.zero;tr.anchorMax=Vector2.one;tr.offsetMin=new Vector2(20,12);tr.offsetMax=new Vector2(-20,-12);
        var text=label.GetComponent<UnityEngine.UI.Text>();text.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");text.fontSize=24;text.alignment=TextAnchor.MiddleCenter;text.color=new Color(1,.83f,.48f);text.raycastTarget=false;
        boundary.warningPanel=panel;boundary.warningText=text;panel.SetActive(false);
        AssetDatabase.SaveAssets();EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);Verify();
    }

    [MenuItem("Tools/Odysseyus/Ocean Boundary/Apply Distance Teleport")]
    public static void ApplyTeleport()
    {
        var scene=SceneManager.GetActiveScene();if(EditorApplication.isPlaying||scene.path!=ScenePath)throw new Exception("Open v02 edit mode");
        EditorSceneManager.SaveScene(scene,"Assets/Scenes/Odysseyus_UnderwaterMap_BeforeTeleport_"+DateTime.Now.ToString("yyyyMMdd_HHmmss")+".unity",true);
        var boundary=UnityEngine.Object.FindAnyObjectByType<OceanMapBoundary>();boundary.forceDistance=150;boundary.returnMargin=200;
        boundary.warningText.text="ARAŞTIRMA ALANININ DIŞINDASINIZ\nGeri dönün. Sınırdan 150 m uzaklaşınca gemi içeri taşınacak.";
        boundary.warningPanel.SetActive(false);EditorUtility.SetDirty(boundary);
        EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);Verify();
    }
    [MenuItem("Tools/Odysseyus/Ocean Boundary/Verify")]
    public static void Verify()
    {
        var boundary=UnityEngine.Object.FindAnyObjectByType<OceanMapBoundary>();
        if(!boundary||boundary.halfExtent!=5000||!boundary.warningText)throw new Exception("Scene boundary missing");
        string report=Path.GetFullPath("MapPreviews/BoundaryTeleportValidation.txt");File.WriteAllText(report,"START");
        var scene=EditorSceneManager.NewPreviewScene();int count=0;
        void Check(bool v,string name){if(!v)throw new Exception(name);count++;}
        try
        {
            var go=new GameObject("Boundary test");SceneManager.MoveGameObjectToScene(go,scene);
            var body=go.AddComponent<Rigidbody>();body.useGravity=false;var t=go.AddComponent<OceanMapBoundary>();
            foreach(var d in new[]{Vector3.right,Vector3.left,Vector3.forward,Vector3.back,new Vector3(1,0,1),new Vector3(-1,0,1),new Vector3(1,0,-1),new Vector3(-1,0,-1)})
            {
                var edge=d*5000;var normal=d.normalized;
                body.position=edge;Check(!t.TryReturn(body)&&!t.Outside,"Exact edge");
                body.position=edge+normal*149;
                for(int i=0;i<1000;i++)Check(!t.TryReturn(body),"No time-based return");
                Check(t.Outside,"Warning outside");
                var old=edge+normal*151;body.position=old;body.rotation=Quaternion.FromToRotation(Vector3.left,normal);body.linearVelocity=normal*4;body.angularVelocity=Vector3.up;
                Check(t.TryReturn(body),"Distance triggers");
                Check(t.OutsideDistance(body.position)<=-199.9f,"Safe position");
                Check(Vector3.Dot(-(body.rotation*Vector3.right),(body.position-old).normalized)>.999f,"Facing inward");
                Check(body.linearVelocity.sqrMagnitude<.001f&&body.angularVelocity.sqrMagnitude<.001f,"Velocity cleared");
                Check(!t.TryReturn(body),"No retrigger");
            }
            // Passenger transform and controller state; external swimmers are left where they are.
            var actor=new GameObject("Passenger test",typeof(CharacterController));SceneManager.MoveGameObjectToScene(actor,scene);
            var player=actor.AddComponent<ShipWalkthroughController>();var cc=actor.GetComponent<CharacterController>();
            var oldPosition=new Vector3(5151,0,0);var newPosition=new Vector3(4800,0,0);var rotation=Quaternion.Euler(0,180,0);
            actor.transform.position=oldPosition+new Vector3(3,10,2);
            player.TeleportWithShip(oldPosition,Quaternion.identity,newPosition,rotation);
            Check(Vector3.Distance(actor.transform.position,newPosition+rotation*new Vector3(3,10,2))<.01f,"Passenger relative position");
            Check(cc.enabled,"Walking controller restored");
            cc.enabled=false;actor.transform.position=oldPosition+new Vector3(3,10,2);player.TeleportWithShip(oldPosition,Quaternion.identity,newPosition,rotation);Check(!cc.enabled,"Helm controller remains disabled");
            actor.transform.position=oldPosition+new Vector3(100,-10,0);var swimmerPosition=actor.transform.position;player.TeleportWithShip(oldPosition,Quaternion.identity,newPosition,rotation);Check(actor.transform.position==swimmerPosition,"External actor unchanged");
            File.WriteAllText(report,"PASS: "+count+" checks. Eight edges/corners; no time trigger; inward teleport; stopped body; passenger position and controller state.");
        }
        catch(Exception e){File.WriteAllText(report,"FAIL: "+e);throw;}
        finally{EditorSceneManager.ClosePreviewScene(scene);}
    }
    [MenuItem("Tools/Odysseyus/Ocean Boundary/Render Warning Preview")]
    public static void RenderWarning()
    {
        var boundary=UnityEngine.Object.FindAnyObjectByType<OceanMapBoundary>();var canvas=boundary.warningPanel.GetComponentInParent<Canvas>();
        var player=UnityEngine.Object.FindAnyObjectByType<ShipWalkthroughController>();var camera=player.GetComponentInChildren<Camera>(true);
        var mode=canvas.renderMode;var previousCamera=canvas.worldCamera;float distance=canvas.planeDistance;var target=camera.targetTexture;var active=RenderTexture.active;
        var rt=new RenderTexture(1440,900,24);rt.Create();Texture2D image=null;string previousText=boundary.warningText.text;bool shown=boundary.warningPanel.activeSelf;
        try
        {
            canvas.renderMode=RenderMode.ScreenSpaceCamera;canvas.worldCamera=camera;canvas.planeDistance=camera.nearClipPlane+1;
            boundary.warningPanel.SetActive(true);boundary.warningText.text="ARAŞTIRMA ALANININ DIŞINDASINIZ\nGeri dönün. Sınırdan 150 m uzaklaşınca gemi içeri taşınacak.";
            camera.targetTexture=rt;Canvas.ForceUpdateCanvases();camera.Render();RenderTexture.active=rt;
            image=new Texture2D(1440,900,TextureFormat.RGB24,false);image.ReadPixels(new Rect(0,0,1440,900),0,0);image.Apply();
            File.WriteAllBytes(Path.GetFullPath("MapPreviews/BoundaryWarning.png"),image.EncodeToPNG());
        }
        finally
        {
            camera.targetTexture=target;RenderTexture.active=active;canvas.renderMode=mode;canvas.worldCamera=previousCamera;canvas.planeDistance=distance;
            boundary.warningPanel.SetActive(shown);boundary.warningText.text=previousText;rt.Release();UnityEngine.Object.DestroyImmediate(rt);if(image)UnityEngine.Object.DestroyImmediate(image);
        }
    }
}


