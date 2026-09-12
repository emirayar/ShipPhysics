using UnityEngine;
using Unity.Cinemachine;
using UnityEngine.Rendering.Universal;

[DefaultExecutionOrder(325)]
public sealed class ShipCameraRig : MonoBehaviour
{
    public Camera Output { get; private set; }
    public CinemachineBrain Brain { get; private set; }
    public CinemachineCamera WalkCamera { get; private set; }
    public CinemachineCamera HelmCamera { get; private set; }
    public CinemachineCamera OrbitCamera { get; private set; }
    public bool CanInteract => helm && !helm.ThirdPerson && !Brain.IsBlending;
    ShipHelm helm;
    GameObject root;

    public void Initialize(ShipHelm owner)
    {
        helm=owner;
        root=new GameObject("Odysseyus Cinemachine Cameras");
        var outputObject=new GameObject("Main Camera");outputObject.transform.SetParent(root.transform);
        Output=outputObject.AddComponent<Camera>();Output.CopyFrom(helm.player.playerCamera);
        outputObject.tag="MainCamera";
        Output.GetUniversalAdditionalCameraData();
        outputObject.AddComponent<AudioListener>();
        helm.player.playerCamera.enabled=false;helm.player.playerCamera.tag="Untagged";
        helm.chaseCamera.enabled=false;
        foreach(var camera in new[]{helm.player.playerCamera,helm.chaseCamera})
        {
            var listener=camera.GetComponent<AudioListener>();if(listener)listener.enabled=false;
            camera.gameObject.SetActive(true);
        }
        WalkCamera=CreateCamera("CM Walking",helm.player.playerCamera.fieldOfView);
        HelmCamera=CreateCamera("CM Helm",helm.helmFieldOfView);
        OrbitCamera=CreateCamera("CM Ship Orbit",helm.chaseCamera.fieldOfView);
        Brain=outputObject.AddComponent<CinemachineBrain>();
        Brain.UpdateMethod=CinemachineBrain.UpdateMethods.ManualUpdate;
        Brain.DefaultBlend=new CinemachineBlendDefinition(CinemachineBlendDefinition.Styles.EaseInOut,helm.cameraBlendDuration);
        UpdatePoses();
    }
    CinemachineCamera CreateCamera(string cameraName,float fov)
    {
        var obj=new GameObject(cameraName);obj.transform.SetParent(root.transform);
        var camera=obj.AddComponent<CinemachineCamera>();
        camera.Lens.FieldOfView=fov;camera.Lens.NearClipPlane=.05f;camera.Lens.FarClipPlane=helm.player.playerCamera.farClipPlane;
        camera.StandbyUpdate=CinemachineVirtualCameraBase.StandbyUpdateMode.Always;
        return camera;
    }
    void UpdatePoses()
    {
        var eye=helm.player.playerCamera.transform;
        WalkCamera.transform.SetPositionAndRotation(eye.position,eye.rotation);
        // A dedicated seated/leaning viewpoint: closer to the wheel and looking down at the console.
        Quaternion heading=Quaternion.LookRotation(Vector3.ProjectOnPlane(-helm.ship.transform.right,Vector3.up));
        HelmCamera.transform.SetPositionAndRotation(eye.position+heading*helm.helmViewOffset,
            eye.rotation*Quaternion.Euler(helm.helmViewPitch,0,0));
        HelmCamera.Lens.FieldOfView=helm.helmFieldOfView;
        OrbitCamera.transform.SetPositionAndRotation(helm.chaseCamera.transform.position,helm.chaseCamera.transform.rotation);
        WalkCamera.Priority=helm.IsHelming?0:20;
        HelmCamera.Priority=helm.IsHelming&&!helm.ThirdPerson?20:0;
        OrbitCamera.Priority=helm.ThirdPerson?20:0;
    }
    public void NotifyBoundaryTeleport()
    {
        if(WalkCamera)WalkCamera.PreviousStateIsValid=false;
        if(HelmCamera)HelmCamera.PreviousStateIsValid=false;
        if(OrbitCamera)OrbitCamera.PreviousStateIsValid=false;
    }
    void LateUpdate()
    {
        if(!helm || !Brain)return;
        UpdatePoses();
        Brain.DefaultBlend.Time=helm.cameraBlendDuration;
        Brain.ManualUpdate();
    }
    void OnDestroy() {if(root)Destroy(root);}
}
