using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Linq;

public static class ShipHelmSetup
{
    [MenuItem("Tools/Odysseyus/Set Up Helm")]
    public static void Create()
    {
        if(EditorApplication.isPlaying) throw new System.InvalidOperationException("Exit Play Mode first.");
        var ship=Object.FindFirstObjectByType<ShipMotionProxy>();
        var player=Object.FindFirstObjectByType<ShipWalkthroughController>();
        var drive=ship.physicsHull.GetComponent<ShipDrive>();
        if(!drive) drive=ship.physicsHull.gameObject.AddComponent<ShipDrive>();
        var wheel=ship.GetComponentsInChildren<Transform>().First(t=>t.name.StartsWith("Helm_Steering_Wheel"));
        var helm=wheel.GetComponent<ShipHelm>();
        if(!helm) helm=wheel.gameObject.AddComponent<ShipHelm>();
        helm.player=player;helm.ship=ship;helm.drive=drive;helm.wheel=wheel;
        helm.wheelParts=ship.GetComponentsInChildren<Transform>().Where(t=>t.name.StartsWith("Helm_Wheel_Spoke") || t==wheel).ToArray();
        var camera=Object.FindObjectsByType<Camera>(FindObjectsInactive.Include,FindObjectsSortMode.None).FirstOrDefault(c=>c.name=="Ship Chase Camera");
        if(!camera)
        {
            var obj=new GameObject("Ship Chase Camera");camera=obj.AddComponent<Camera>();
            camera.CopyFrom(player.playerCamera);
            camera.fieldOfView=55;camera.nearClipPlane=.3f;camera.farClipPlane=8000;
            obj.AddComponent<AudioListener>();
        }
        camera.gameObject.SetActive(false);helm.chaseCamera=camera;player.helm=helm;
        foreach(var old in Object.FindObjectsByType<Camera>(FindObjectsInactive.Include,FindObjectsSortMode.None))
            if(old.name=="Ship Overview Camera") Undo.DestroyObjectImmediate(old.gameObject);
        EditorUtility.SetDirty(player);EditorUtility.SetDirty(helm);EditorUtility.SetDirty(drive);
        EditorSceneManager.SaveScene(player.gameObject.scene);AssetDatabase.SaveAssets();
        Debug.Log("Helm ready: existing wheel, engine/rudder, helm-only third-person camera.");
    }
}
