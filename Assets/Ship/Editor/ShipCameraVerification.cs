using UnityEngine;
using UnityEditor;
using System.IO;
using System.Linq;

// Bounded, opt-in editor verification. No request file means no automatic work.

[InitializeOnLoad]
public static class ShipCameraVerification
{
    const string Key="Odysseyus.CameraVerification.Phase";
    static string Request=>Path.GetFullPath("Temp/OdysseyusCameraValidation.request");
    static string Report=>Path.GetFullPath("Temp/OdysseyusCameraValidation.txt");
    static double next;
    static Vector3 orbitStart;
    static ShipCameraVerification() {EditorApplication.update+=Tick;}
    [MenuItem("Tools/Odysseyus/Verify Cinemachine Cameras")]
static void RequestRun() { if(File.Exists(Request))File.Delete(Request); SessionState.SetBool(Key+"WasPlaying",EditorApplication.isPlaying); File.WriteAllText(Report,"Camera verification started\n"); SessionState.SetInt(Key,1); next=EditorApplication.timeSinceStartup+2; EditorApplication.isPlaying=true; }
    static void Tick()
    {
        if(EditorApplication.isCompiling || EditorApplication.isUpdating)return;
        int phase=SessionState.GetInt(Key,0);
        if(phase==0)return;
        if(!EditorApplication.isPlaying || EditorApplication.timeSinceStartup<next || Time.frameCount<5)return;
        try
        {
            Application.runInBackground=true;
            var helm=Object.FindAnyObjectByType<ShipHelm>();
            Require(helm && helm.CameraRig,"Cinemachine rig missing");
            var rig=helm.CameraRig;var player=helm.player;var actor=player.GetComponent<PlayerInteractor>();
            Require(Object.FindObjectsByType<Camera>().Count(c=>c.isActiveAndEnabled)==1,"Expected one rendering camera");
            if(phase==1)
            {
                Require(actor.ViewCamera==rig.Output,"Interaction camera mismatch");
                File.AppendAllText(Report,$"Centering rate preserved: {helm.drive.rudderCenteringRate}\nWheel visual limit: {helm.wheelVisualMaxAngle}\n");
                player.ResetPosition();var cc=player.GetComponent<CharacterController>();cc.enabled=false;
                player.transform.position=helm.ship.transform.TransformPoint(helm.standingPosition);cc.enabled=true;
                Require(helm.Enter(),"Cannot enter helm");
                Advance(2,.25);
            }
            else if(phase==2)
            {
                Require(rig.Brain.IsBlending,"Helm entry must blend");
                Require(!rig.CanInteract,"Interaction must wait for transition");
                Advance(3,1);
            }
            else if(phase==3)
            {
                Require(!rig.Brain.IsBlending && Mathf.Abs(rig.Output.fieldOfView-helm.helmFieldOfView)<.1f,"Helm lens not applied");
                ScreenCapture.CaptureScreenshot(Path.GetFullPath("Temp/camera-helm.png"));
                var grip=helm.ship.GetComponentsInChildren<Transform>().First(t=>t.name.StartsWith("Throttle_Grip"));
                player.enabled=false;
                player.playerCamera.transform.rotation=Quaternion.LookRotation(grip.position-rig.Output.transform.position)*Quaternion.Inverse(Quaternion.Euler(helm.helmViewPitch,0,0));
                Advance(4,.5);
            }
            else if(phase==4)
            {
                actor.RefreshTarget();Require(actor.Target is ShipLeverInteractable,"Rendered crosshair must select a lever");
                helm.SetThirdPerson(true);Advance(5,1);
            }
            else if(phase==5)
            {
                Require(!rig.CanInteract && rig.Brain.ActiveVirtualCamera==rig.OrbitCamera,"Orbit camera not selected");
                orbitStart=rig.Output.transform.position;helm.Orbit(new Vector2(500,0),0);Advance(6,1);
            }
            else if(phase==6)
            {
                Require(Vector3.Distance(orbitStart,rig.Output.transform.position)>10,"Orbit did not move");
                ScreenCapture.CaptureScreenshot(Path.GetFullPath("Temp/camera-orbit.png"));
                helm.Exit();player.enabled=true;Advance(7,1);
            }
            else
            {
                Require(rig.Brain.ActiveVirtualCamera==rig.WalkCamera && !rig.Brain.IsBlending,"Walking camera not restored");
                File.AppendAllText(Report,"PASS: single output, helm blend/lens, actual-view lever targeting, ship orbit and walking return.\n");
                Finish();
            }
        }
        catch(System.Exception error){File.AppendAllText(Report,"FAIL: "+error+"\n");Finish();}
    }
    static void Require(bool value,string message){if(!value)throw new System.Exception(message);}
    static void Advance(int phase,double delay){SessionState.SetInt(Key,phase);next=EditorApplication.timeSinceStartup+delay;}
    static void Finish()
    {
        SessionState.SetInt(Key,0);
        Debug.Log(File.ReadAllText(Report));
        var activePlayer=Object.FindAnyObjectByType<ShipWalkthroughController>();if(activePlayer)activePlayer.enabled=true;
        if(!SessionState.GetBool(Key+"WasPlaying",false))EditorApplication.isPlaying=false;
        else {var player=Object.FindAnyObjectByType<ShipWalkthroughController>();if(player)player.ResetPosition();}
    }
}
