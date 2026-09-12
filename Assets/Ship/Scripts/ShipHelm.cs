using UnityEngine;

[DefaultExecutionOrder(300)]
public sealed class ShipHelm : MonoBehaviour
{
    public ShipWalkthroughController player;
    public ShipMotionProxy ship;
    public ShipDrive drive;
    public Transform wheel;
    public Transform[] wheelParts;
    public Camera chaseCamera;
    [Header("Visual wheel (does not change ship steering)")]
    [Min(1)] public float wheelVisualMaxAngle=270f;
    [Header("Cinemachine helm view")]
    [Range(35,90)] public float helmFieldOfView=58f;
    public Vector3 helmViewOffset=new Vector3(0,-.12f,.18f);
    public float helmViewPitch=12f;
    [Min(0)] public float cameraBlendDuration=.65f;
    public ShipCameraRig CameraRig { get; private set; }
    public Vector3 standingPosition=new Vector3(-13.25f,10.825f,0);
    public Vector3 cameraOffset=new Vector3(55,28,22);
    public Vector3 cameraTarget=new Vector3(-8,4,0);
    public float orbitSensitivity=.18f;
    public float gamepadOrbitSpeed=90f;
    public float zoomSensitivity=.025f;
    public float minimumCameraDistance=45f;
    public float maximumCameraDistance=140f;
    float orbitYaw, orbitPitch, orbitDistance;
    float displayedYaw, displayedPitch, displayedDistance;
    public bool IsHelming { get; private set; }
    public bool ThirdPerson { get; private set; }
    public bool CanEnter => player && ship &&
        Vector3.Distance(ship.transform.InverseTransformPoint(player.transform.position),standingPosition)<2.2f;
    Vector3[] wheelPositions;
    Quaternion[] wheelRotations;
    Vector3 wheelCenter;
    Quaternion lastShipRotation;

    void Awake()
    {
        Vector3 offset=cameraOffset-cameraTarget;
        orbitDistance=Mathf.Clamp(offset.magnitude,minimumCameraDistance,maximumCameraDistance);
        orbitYaw=Mathf.Atan2(offset.x,offset.z)*Mathf.Rad2Deg;
        orbitPitch=Mathf.Clamp(Mathf.Asin(offset.normalized.y)*Mathf.Rad2Deg,12,75);
        wheelCenter=ship.transform.InverseTransformPoint(wheel.position);
        wheelPositions=new Vector3[wheelParts.Length];wheelRotations=new Quaternion[wheelParts.Length];
        for(int i=0;i<wheelParts.Length;i++)
        {
            wheelPositions[i]=ship.transform.InverseTransformPoint(wheelParts[i].position);
            wheelRotations[i]=Quaternion.Inverse(ship.transform.rotation)*wheelParts[i].rotation;
        }
        CameraRig=gameObject.AddComponent<ShipCameraRig>();
        CameraRig.Initialize(this);
        SetThirdPerson(false);
    }
    public bool Enter()
    {
        if(IsHelming || !CanEnter) return false;
        IsHelming=true;
        player.Controls.SetHelming(true);
        lastShipRotation=ship.transform.rotation;
        player.BeginHelm();
        PlacePlayer();
        player.transform.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane(-ship.transform.right,Vector3.up));
        SetThirdPerson(false);
        return true;
    }
    public void Exit()
    {
        if(!IsHelming) return;
        IsHelming=false;player.Controls.SetHelming(false);drive.SetInput(0,0);SetThirdPerson(false);
        player.EndHelm();
    }
    public void NotifyBoundaryTeleport(Quaternion rotation)
    {
        lastShipRotation=rotation;
        if(CameraRig)CameraRig.NotifyBoundaryTeleport();
    }
    public void PlacePlayer()
    {
        var cc=player.GetComponent<CharacterController>();
        cc.enabled=false;
        player.transform.position=ship.transform.TransformPoint(standingPosition);
        var facing=Vector3.ProjectOnPlane(ship.transform.rotation*Quaternion.Inverse(lastShipRotation)*player.transform.forward,Vector3.up);
        if(facing.sqrMagnitude>.001f) player.transform.rotation=Quaternion.LookRotation(facing,Vector3.up);
        lastShipRotation=ship.transform.rotation;
    }
    public void HandleInput(ShipInput controls)
    {
        if(!IsHelming)return;
        bool active=Cursor.lockState==CursorLockMode.Locked && Application.isFocused;
        if(active && controls.ToggleCamera.WasPressedThisFrame())SetThirdPerson(!ThirdPerson);
        if(active && controls.CenterRudder.WasPressedThisFrame())drive.CenterRudder();
        drive.SetInput(active?controls.Throttle.ReadValue<float>():0,active?controls.Rudder.ReadValue<float>():0);
        if(active && ThirdPerson)Orbit(controls.ReadLook(orbitSensitivity,gamepadOrbitSpeed,Time.deltaTime),controls.ReadZoom(Time.deltaTime),true);
    }
    public void Orbit(Vector2 mouseDelta,float scroll,bool degrees=false)
    {
        if(!ThirdPerson) return;
        orbitYaw=Mathf.Repeat(orbitYaw+mouseDelta.x*(degrees?1:orbitSensitivity),360);
        orbitPitch=Mathf.Clamp(orbitPitch-mouseDelta.y*(degrees?1:orbitSensitivity),12,75);
        orbitDistance=Mathf.Clamp(orbitDistance-scroll*zoomSensitivity,minimumCameraDistance,maximumCameraDistance);
    }
    public void SetThirdPerson(bool value)
    {
        ThirdPerson=IsHelming && value;
        if(ThirdPerson) UpdateCamera(true);
        if(!CameraRig)
        {
            if(chaseCamera) chaseCamera.gameObject.SetActive(ThirdPerson);
            if(player && player.playerCamera) player.playerCamera.gameObject.SetActive(!ThirdPerson);
        }
    }
    void LateUpdate()
    {
        if(ThirdPerson) UpdateCamera(false);
        Quaternion turn=Quaternion.AngleAxis(drive.Rudder*wheelVisualMaxAngle,Vector3.right);
        for(int i=0;i<wheelParts.Length;i++)
            wheelParts[i].SetPositionAndRotation(ship.transform.TransformPoint(wheelCenter+turn*(wheelPositions[i]-wheelCenter)),
                ship.transform.rotation*turn*wheelRotations[i]);
    }
    void UpdateCamera(bool snap)
    {
        // Follow heading without copying the ocean's roll into the horizon.
        Quaternion heading=Quaternion.LookRotation(Vector3.ProjectOnPlane(ship.transform.forward,Vector3.up),Vector3.up);
        Vector3 target=ship.transform.position+heading*cameraTarget;
        float blend=snap?1:1-Mathf.Exp(-12*Time.deltaTime);
        displayedYaw=Mathf.LerpAngle(displayedYaw,orbitYaw,blend);
        displayedPitch=Mathf.Lerp(displayedPitch,orbitPitch,blend);
        displayedDistance=Mathf.Lerp(displayedDistance,orbitDistance,blend);
        float yaw=displayedYaw*Mathf.Deg2Rad, pitch=displayedPitch*Mathf.Deg2Rad;
        Vector3 offset=new Vector3(Mathf.Sin(yaw)*Mathf.Cos(pitch),Mathf.Sin(pitch),Mathf.Cos(yaw)*Mathf.Cos(pitch))*displayedDistance;
        chaseCamera.transform.position=target+heading*offset;
        chaseCamera.transform.rotation=Quaternion.LookRotation(target-chaseCamera.transform.position,Vector3.up);
    }
    void OnApplicationFocus(bool focused) { if(!focused && drive) drive.SetInput(0,0); }
    void OnDisable() { if(drive) drive.SetInput(0,0); }
}
