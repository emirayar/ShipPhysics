using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;

public static class ShipBuoyancySetup
{
    static T GetOrAdd<T>(GameObject obj) where T:Component { var component=obj.GetComponent<T>(); return component ? component : obj.AddComponent<T>(); }
    [MenuItem("Tools/Odysseyus/Set Up Buoyancy")]
    public static void Create()
    {
        var ship=GameObject.Find("Odysseyus v07");
        var ocean=Object.FindFirstObjectByType<OdysseyusOcean>();
        if(!ship||!ocean) throw new System.InvalidOperationException("Ship and ocean are required.");
        var bodyObject=GameObject.Find("Ship Physics Hull");
        if(!bodyObject)
        {
            bodyObject=new GameObject("Ship Physics Hull");
            bodyObject.transform.SetPositionAndRotation(ship.transform.position,ship.transform.rotation);
        }
        var body=GetOrAdd<Rigidbody>(bodyObject);
        body.mass=600000; body.useGravity=true; body.isKinematic=false;
        body.linearDamping=.08f; body.angularDamping=.4f;
        body.interpolation=RigidbodyInterpolation.Interpolate;
        body.collisionDetectionMode=CollisionDetectionMode.ContinuousDynamic;
        body.solverIterations=12;body.solverVelocityIterations=4;
        if(bodyObject.GetComponents<BoxCollider>().Length==0)
        {
            var a=bodyObject.AddComponent<BoxCollider>();a.center=new Vector3(0,-1,0);a.size=new Vector3(30,5,12);
            var b=bodyObject.AddComponent<BoxCollider>();b.center=new Vector3(-22,-1,0);b.size=new Vector3(14,5,7);
            var c=bodyObject.AddComponent<BoxCollider>();c.center=new Vector3(22,-1,0);c.size=new Vector3(14,5,10);
        }
        var buoy=GetOrAdd<ShipBuoyancy>(bodyObject);
        buoy.ocean=ocean;
        buoy.floatPoints=new Vector3[15];int index=0;
        foreach(float x in new[]{-24f,-12f,0f,12f,24f}) foreach(float z in new[]{-5.2f,0f,5.2f}) buoy.floatPoints[index++]=new Vector3(x,-3.2f,z);
        body.centerOfMass=buoy.centerOfMass;
        var proxyBody=GetOrAdd<Rigidbody>(ship);
        proxyBody.isKinematic=true;proxyBody.useGravity=false;proxyBody.interpolation=RigidbodyInterpolation.None;
        var proxy=GetOrAdd<ShipMotionProxy>(ship);proxy.physicsHull=buoy;
        foreach(var t in ship.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(t.gameObject,0);
        var player=Object.FindFirstObjectByType<ShipWalkthroughController>();player.shipPlatform=proxy;
        EditorUtility.SetDirty(player);EditorUtility.SetDirty(proxy);EditorUtility.SetDirty(buoy);
        EditorSceneManager.SaveScene(ship.scene);AssetDatabase.SaveAssets();
        Selection.activeGameObject=bodyObject;
        Debug.Log("Buoyancy configured: 15 float points, 600t prototype mass, 1.7m immersion.");
    }

    [MenuItem("Tools/Odysseyus/Verify Buoyancy Balance")]
    public static void Verify()
    {
        if(!EditorApplication.isPlaying) throw new System.InvalidOperationException("Run this check in Play Mode.");
        var source=Object.FindFirstObjectByType<ShipBuoyancy>();
        if(!source) throw new System.InvalidOperationException("Set up buoyancy first.");
        float amplitude=source.ocean.waveAmplitude;
        var scene=SceneManager.CreateScene("Buoyancy verification",new CreateSceneParameters(LocalPhysicsMode.Physics3D));
        try
        {
            var obj=Object.Instantiate(source.gameObject);
            SceneManager.MoveGameObjectToScene(obj,scene);
            var buoy=obj.GetComponent<ShipBuoyancy>();buoy.automaticSimulation=false;
            var body=obj.GetComponent<Rigidbody>();body.interpolation=RigidbodyInterpolation.None;body.centerOfMass=buoy.centerOfMass;
            body.position=new Vector3(0,.7f,0);body.rotation=Quaternion.Euler(3,0,1.5f);
            var physics=scene.GetPhysicsScene();
            source.ocean.waveAmplitude=0;
            for(int i=0;i<1500;i++){buoy.ApplyBuoyancy(i*.02f);physics.Simulate(.02f);}
            float calmY=body.position.y;
            float tilt=Vector3.Angle(body.rotation*Vector3.up,Vector3.up);
            bool calm=Mathf.Abs(calmY)<.06f && tilt<.25f && body.linearVelocity.magnitude<.02f;
            Debug.Log($"BUOYANCY CALM: pass={calm}, height={calmY:F4}m, tilt={tilt:F4}deg, speed={body.linearVelocity.magnitude:F5}m/s");
            if(!calm) throw new System.Exception("Calm-water recovery failed.");
            source.ocean.waveAmplitude=amplitude;
            float min=100,max=-100,maxTilt=0;
            for(int i=0;i<1500;i++)
            {
                buoy.ApplyBuoyancy(30+i*.02f);physics.Simulate(.02f);
                min=Mathf.Min(min,body.position.y);max=Mathf.Max(max,body.position.y);
                maxTilt=Mathf.Max(maxTilt,Vector3.Angle(body.rotation*Vector3.up,Vector3.up));
            }
            bool waves=max-min>.001f && max-min<1 && maxTilt<8;
            Debug.Log($"BUOYANCY WAVES: pass={waves}, heaveRange={max-min:F4}m, peakTilt={maxTilt:F3}deg");
            if(!waves) throw new System.Exception("Wave stability failed.");
        }
        finally
        {
            source.ocean.waveAmplitude=amplitude;
            SceneManager.UnloadSceneAsync(scene);
        }
    }
}



