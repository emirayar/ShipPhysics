using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Linq;

public static class InteractionSetup
{
    [MenuItem("Tools/Odysseyus/Set Up Interactions")]
    public static void Create()
    {
        if(EditorApplication.isPlaying) throw new System.InvalidOperationException("Run in Edit Mode.");
        var player=Object.FindFirstObjectByType<ShipWalkthroughController>();
        var actor=player.GetComponent<PlayerInteractor>();
        if(!actor) actor=player.gameObject.AddComponent<PlayerInteractor>();
        actor.player=player;
        var helm=player.helm;
        var target=helm.GetComponent<HelmInteractable>();
        if(!target) target=helm.gameObject.AddComponent<HelmInteractable>();
        target.helm=helm;target.interactionDistance=2.5f;
        target.outlineRenderers=helm.wheelParts.Select(t=>t.GetComponent<Renderer>()).Where(r=>r).ToArray();
        var material=AssetDatabase.LoadAssetAtPath<Material>("Assets/Ship/InteractionOutline.mat");
        if(!material)
        {
            material=new Material(Shader.Find("Odysseyus/Interaction Outline"));
            AssetDatabase.CreateAsset(material,"Assets/Ship/InteractionOutline.mat");
        }
        target.outlineMaterial=material;
        var mask=AssetDatabase.LoadAssetAtPath<Material>("Assets/Ship/InteractionOutlineMask.mat");
        if(!mask)
        {
            mask=new Material(Shader.Find("Odysseyus/Interaction Outline Mask"));
            AssetDatabase.CreateAsset(mask,"Assets/Ship/InteractionOutlineMask.mat");
        }
        target.outlineMaskMaterial=mask;
        foreach(var part in helm.wheelParts)
        {
            var surface=part.GetComponent<InteractionSurface>();
            if(!surface) surface=part.gameObject.AddComponent<InteractionSurface>();
            surface.target=target;EditorUtility.SetDirty(surface);
        }
        EditorUtility.SetDirty(actor);EditorUtility.SetDirty(target);
        EditorSceneManager.SaveScene(player.gameObject.scene);AssetDatabase.SaveAssets();
        Debug.Log("Interaction ready: proximity + center ray + occlusion, grouped white wheel outline.");
    }

    [MenuItem("Tools/Odysseyus/Verify Interactions")]
    public static void Verify()
    {
        if(!EditorApplication.isPlaying) throw new System.InvalidOperationException("Run in Play Mode.");
        var actor=Object.FindFirstObjectByType<PlayerInteractor>();
        var player=actor.player;var helm=player.helm;
        player.ResetPosition();player.enabled=false;actor.enabled=false;
        var cc=player.GetComponent<CharacterController>();cc.enabled=false;
        player.transform.position=helm.ship.transform.TransformPoint(helm.standingPosition);
        var camera=player.playerCamera.transform;
        var eye=camera.position;
        GameObject blocker=null;
        try
        {
            bool found=false;
            for(int i=0;i<24;i++)
            {
                float a=i*Mathf.PI/12;
                Vector3 point=helm.wheel.position+helm.ship.transform.TransformDirection(new Vector3(0,Mathf.Sin(a)*.245f,Mathf.Cos(a)*.245f));
                camera.rotation=Quaternion.LookRotation(point-eye);
                Physics.SyncTransforms();actor.RefreshTarget();
                if(actor.Target){found=true;break;}
            }
            if(!found) throw new System.Exception("Wheel not selectable from helm standing point.");
            Quaternion aim=camera.rotation;
            camera.rotation=Quaternion.LookRotation(Vector3.up);actor.RefreshTarget();
            if(actor.Target || actor.TryInteract()) throw new System.Exception("Looking away must reject.");
            camera.rotation=aim;
            player.transform.position-=camera.forward*5;
            Physics.SyncTransforms();actor.RefreshTarget();
            if(actor.Target || actor.TryInteract()) throw new System.Exception("Distant interaction must reject.");
            player.transform.position=helm.ship.transform.TransformPoint(helm.standingPosition);
            blocker=GameObject.CreatePrimitive(PrimitiveType.Cube);
            blocker.transform.position=camera.position+camera.forward*.5f;blocker.transform.localScale=Vector3.one*.25f;
            Physics.SyncTransforms();actor.RefreshTarget();
            if(actor.Target || actor.TryInteract()) throw new System.Exception("Obstructed interaction must reject.");
            Object.DestroyImmediate(blocker);blocker=null;
            Physics.SyncTransforms();actor.RefreshTarget();
            if(!actor.TryInteract() || !helm.IsHelming) throw new System.Exception("Valid E action must enter helm.");
            helm.Exit();
            Debug.Log("INTERACTION PASS: near+aim accepted; looking away, distance and obstruction rejected; valid action entered helm.");
        }
        finally
        {
            if(blocker) Object.DestroyImmediate(blocker);
            player.enabled=true;actor.enabled=true;player.ResetPosition();
        }
    }
}
