using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Linq;

public static class ShipLeverSetup
{
    [MenuItem("Tools/Odysseyus/Verify Control Levers")]
    public static void Verify()
    {
        if(!EditorApplication.isPlaying) throw new System.InvalidOperationException("Use Play Mode.");
        var source=Object.FindFirstObjectByType<ShipDrive>();
        var scene=UnityEngine.SceneManagement.SceneManager.CreateScene("Lever physics verification",new UnityEngine.SceneManagement.CreateSceneParameters(UnityEngine.SceneManagement.LocalPhysicsMode.Physics3D));
        try
        {
            var obj=Object.Instantiate(source.gameObject);UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(obj,scene);
            var drive=obj.GetComponent<ShipDrive>();drive.enabled=false;
            var buoy=obj.GetComponent<ShipBuoyancy>();buoy.automaticSimulation=false;
            var body=obj.GetComponent<Rigidbody>();body.interpolation=RigidbodyInterpolation.None;
            body.position=Vector3.zero;body.rotation=Quaternion.identity;body.linearVelocity=body.angularVelocity=Vector3.zero;
            var physics=UnityEngine.PhysicsSceneExtensions.GetPhysicsScene(scene);float time=0;
            System.Action<int> step=count=>{for(int i=0;i<count;i++){time+=.02f;buoy.ApplyBuoyancy(time);drive.Simulate(.02f);physics.Simulate(.02f);}};
            drive.SetInput(1,1);step(50);
            float throttle=drive.Throttle,rudder=drive.Rudder;
            drive.ToggleThrottleHold();drive.SetInput(0,0);step(100);
            if(Mathf.Abs(drive.Throttle-throttle)>.001f || Mathf.Abs(drive.Rudder-rudder)>.001f) throw new System.Exception("Retained controls failed.");
            body.linearVelocity=Vector3.left*4;body.angularVelocity=Vector3.zero;
            drive.ToggleEmergencyBrake();step(150);
            if(drive.ThrottleHeld || drive.Throttle!=0 || Vector3.ProjectOnPlane(body.linearVelocity,Vector3.up).magnitude>.1f) throw new System.Exception("Emergency brake failed.");
            drive.ToggleThrottleHold();if(drive.ThrottleHeld)throw new System.Exception("Brake must prevent throttle hold.");
            drive.ToggleEmergencyBrake();step(10);if(drive.Throttle!=0)throw new System.Exception("Brake release restarted engine.");
            float beforeCenter=drive.Rudder;
            drive.CenterRudder();
            if(drive.Rudder!=beforeCenter)throw new System.Exception("Rudder snapped to center.");
            step(10);
            if(drive.Rudder<=0 || drive.Rudder>=beforeCenter)throw new System.Exception("Rudder must return gradually.");
            drive.SetInput(0,1);step(1);
            if(drive.IsRudderCentering)throw new System.Exception("Manual steering must cancel centering.");
            drive.SetInput(0,0);float manualAngle=drive.Rudder;step(10);
            if(drive.Rudder!=manualAngle)throw new System.Exception("Canceled centering did not retain angle.");
            drive.CenterRudder();step(150);
            if(drive.Rudder!=0 || drive.IsRudderCentering)throw new System.Exception("Rudder centering failed.");
            Debug.Log("LEVER PHYSICS PASS: throttle and rudder retained; brake stopped 4m/s within 3s; hold interlock and release safe; centering passed.");
        }
        finally {UnityEngine.SceneManagement.SceneManager.UnloadSceneAsync(scene);}
        var actor=Object.FindFirstObjectByType<PlayerInteractor>();var player=actor.player;var helm=player.helm;
        player.ResetPosition();player.enabled=false;actor.enabled=false;player.GetComponent<CharacterController>().enabled=false;
        try
        {
            player.transform.position=helm.ship.transform.TransformPoint(helm.standingPosition);
            foreach(var lever in Object.FindObjectsByType<ShipLeverInteractable>(FindObjectsSortMode.None).OrderByDescending(t=>t.action))
            {
                var grip=lever.movingParts.First(t=>t.name.StartsWith("Throttle_Grip"));
                player.playerCamera.transform.rotation=Quaternion.LookRotation(grip.position-player.playerCamera.transform.position);
                actor.RefreshTarget();
                if(actor.Target!=lever || !actor.TryInteract())throw new System.Exception("Lever ray interaction failed: "+lever.name);
                if(!lever.Active)throw new System.Exception("Lever did not activate: "+lever.name);
                if(!actor.TryInteract() || lever.Active)throw new System.Exception("Lever did not release: "+lever.name);
            }
            Debug.Log("LEVER INTERACTION PASS: both actual grips select and toggle with the shared interaction system.");
        }
        finally {player.enabled=true;actor.enabled=true;player.ResetPosition();}
    }
    [MenuItem("Tools/Odysseyus/Set Up Control Levers")]
    public static void Create()
    {
        if(EditorApplication.isPlaying) throw new System.InvalidOperationException("Use Edit Mode.");
        var helm=Object.FindFirstObjectByType<ShipHelm>();
        var parts=helm.ship.GetComponentsInChildren<Transform>();
        var levers=parts.Where(t=>t.name.StartsWith("Throttle_Lever")).OrderBy(t=>helm.ship.transform.InverseTransformPoint(t.position).z).ToArray();
        if(levers.Length!=2) throw new System.Exception("Expected two control levers.");
        for(int i=0;i<2;i++)
        {
            var lever=levers[i];
            var grip=parts.Where(t=>t.name.StartsWith("Throttle_Grip")).OrderBy(t=>Vector3.Distance(t.position,lever.position)).First();
            var target=lever.GetComponent<ShipLeverInteractable>();
            if(!target)target=lever.gameObject.AddComponent<ShipLeverInteractable>();
            target.action=i==0?ShipLeverInteractable.LeverAction.EmergencyBrake:ShipLeverInteractable.LeverAction.ThrottleHold;
            target.drive=helm.drive;target.ship=helm.ship.transform;target.movingParts=new[]{lever,grip};
            target.outlineRenderers=target.movingParts.Select(t=>t.GetComponent<Renderer>()).ToArray();
            target.outlineMaterial=AssetDatabase.LoadAssetAtPath<Material>("Assets/Ship/InteractionOutline.mat");
            target.outlineMaskMaterial=AssetDatabase.LoadAssetAtPath<Material>("Assets/Ship/InteractionOutlineMask.mat");
            foreach(var t in target.movingParts)
            {
                var surface=t.GetComponent<InteractionSurface>();if(!surface)surface=t.gameObject.AddComponent<InteractionSurface>();
                surface.target=target;EditorUtility.SetDirty(surface);
            }
            EditorUtility.SetDirty(target);
        }
        EditorSceneManager.SaveScene(helm.gameObject.scene);AssetDatabase.SaveAssets();
        Debug.Log("Levers configured: left brake, right throttle hold.");
    }
}

