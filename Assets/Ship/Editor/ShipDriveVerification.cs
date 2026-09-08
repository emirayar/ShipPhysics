using UnityEngine;
using UnityEditor;
using UnityEngine.SceneManagement;

public static class ShipDriveVerification
{
    [MenuItem("Tools/Odysseyus/Verify Ship Drive")]
    public static void Run()
    {
        if(!EditorApplication.isPlaying) throw new System.InvalidOperationException("Run in Play Mode.");
        var source=Object.FindFirstObjectByType<ShipDrive>();
        var scene=SceneManager.CreateScene("Drive verification",new CreateSceneParameters(LocalPhysicsMode.Physics3D));
        try
        {
            var obj=Object.Instantiate(source.gameObject);SceneManager.MoveGameObjectToScene(obj,scene);
            var body=obj.GetComponent<Rigidbody>();body.interpolation=RigidbodyInterpolation.None;
            var buoy=obj.GetComponent<ShipBuoyancy>();buoy.automaticSimulation=false;
            var drive=obj.GetComponent<ShipDrive>();drive.enabled=false;
            body.position=Vector3.zero;body.rotation=Quaternion.identity;body.linearVelocity=body.angularVelocity=Vector3.zero;
            float time=0;var physics=scene.GetPhysicsScene();
            System.Action<float,float,int> step=(throttle,steer,count)=>
            {
                drive.SetInput(throttle,steer);
                for(int i=0;i<count;i++){time+=.02f;buoy.ApplyBuoyancy(time);drive.Simulate(.02f);physics.Simulate(.02f);}
            };
            step(1,0,1500);float ahead=drive.Speed;
            if(ahead<2 || body.position.x>-20) throw new System.Exception("Ahead propulsion failed.");
            step(1,1,1000);float right=body.angularVelocity.y;
            if(right<.01f) throw new System.Exception("Starboard steering failed.");
            step(1,-1,1000);float left=body.angularVelocity.y;
            if(left>-.01f) throw new System.Exception("Port steering failed.");
            step(0,0,1500);float coast=Mathf.Abs(drive.Speed);
            if(coast>.5f || drive.Throttle!=0) throw new System.Exception("Neutral coast failed.");
            step(-1,0,1500);float reverse=drive.Speed;
            if(reverse>-.5f) throw new System.Exception("Astern propulsion failed.");
            float tilt=Vector3.Angle(body.rotation*Vector3.up,Vector3.up);
            if(tilt>5 || Mathf.Abs(body.position.y)>1) throw new System.Exception("Buoyancy unstable under propulsion.");
            Debug.Log($"DRIVE PASS ahead={ahead:F2}m/s rightYaw={right:F3} leftYaw={left:F3} coast={coast:F3} reverse={reverse:F2} tilt={tilt:F2}");
        }
        finally { SceneManager.UnloadSceneAsync(scene); }
    }
}
