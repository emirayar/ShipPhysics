using UnityEngine;

[DefaultExecutionOrder(200), RequireComponent(typeof(CharacterController))]
public sealed class ShipWalkthroughController : MonoBehaviour
{
    public Camera playerCamera;
    public ShipInput Controls { get; private set; }
    public ShipHelm helm;
    public float walkSpeed = 3.2f;
    public float sprintSpeed = 5.5f;
    public float sensitivity = 0.12f;
    public float gamepadLookSpeed=120f;
    public OdysseyusOcean ocean;
    public float swimSpeed = 2.8f;
    public ShipMotionProxy shipPlatform;
    public ShipLadder ladder;
    readonly RaycastHit[] supportHits = new RaycastHit[16];
    bool supported;
    Vector3 platformAnchor, inheritedVelocity, localSpawn;
    Quaternion lastPlatformRotation, localSpawnRotation;
    public bool IsOnShip => supported;
    CharacterController controller;
    Vector3 spawn;
    Quaternion spawnRotation;
    float pitch, verticalSpeed;
    bool overview => helm && helm.ThirdPerson;

    void Awake()
    {
        controller = GetComponent<CharacterController>();
        Controls=GetComponent<ShipInput>();
        spawn = transform.position;
        spawnRotation = transform.rotation;
        if(shipPlatform)
        {
            localSpawn=shipPlatform.transform.InverseTransformPoint(spawn);
            localSpawnRotation=Quaternion.Inverse(shipPlatform.transform.rotation)*spawnRotation;
        }
        LockCursor();
    }

    void LateUpdate()
    {
        if(ladder && ladder.IsClimbing) ladder.Carry();
        else if(helm && helm.IsHelming) helm.PlacePlayer(); else CarryWithShip();
        if(!Controls || !Controls.RuntimeActions)return;
        if (Controls.ReleaseCursor.WasPressedThisFrame()) { if(Controls.GamepadPause && Cursor.lockState!=CursorLockMode.Locked)LockCursor();else UnlockCursor(); }
        if (Controls.Resume.WasPressedThisFrame()) LockCursor();
        if (Controls.ResetPlayer.WasPressedThisFrame() || transform.position.y < (ocean ? ocean.SeaLevel-ocean.waterDepth-10f : -5f)) ResetPosition();
        if (Controls.DiveTest.WasPressedThisFrame() && ocean)
        {
            if(ladder)ladder.Release();
            if(helm && helm.IsHelming) helm.Exit();
            controller.enabled=false;
            transform.position=new Vector3(0,ocean.SeaLevel-3f,20);
            controller.enabled=true;
            verticalSpeed=0;
            supported=false;
            inheritedVelocity=Vector3.zero;
            LockCursor();
        }
        if (!overview && Cursor.lockState == CursorLockMode.Locked)
        {
            Vector2 look = Controls.ReadLook(sensitivity,gamepadLookSpeed,Time.deltaTime);
            transform.Rotate(0f, look.x, 0f);
            pitch = Mathf.Clamp(pitch - look.y, -85f, 85f);
            if(helm && helm.IsHelming)
            {
                float heading=Quaternion.LookRotation(Vector3.ProjectOnPlane(-helm.ship.transform.right,Vector3.up)).eulerAngles.y;
                transform.rotation=Quaternion.Euler(0,heading+Mathf.Clamp(Mathf.DeltaAngle(heading,transform.eulerAngles.y),-70,70),0);
                pitch=Mathf.Clamp(pitch,-40,45);
            }
            playerCamera.transform.localRotation = Quaternion.Euler(pitch, 0f, 0f);
        }
        if(helm && helm.IsHelming) { helm.HandleInput(Controls); return; }
        Vector2 input = Vector2.zero;
        if (!overview && Cursor.lockState == CursorLockMode.Locked)
        {
            input = Controls.Move.ReadValue<Vector2>();
        }
        input = Vector2.ClampMagnitude(input, 1f);
        bool wasClimbing=ladder && ladder.IsClimbing;
        if(ladder && ladder.Step(this,input,playerCamera.transform.forward,Controls.Jump.WasPressedThisFrame() && Cursor.lockState==CursorLockMode.Locked,Time.deltaTime))
        {supported=false;inheritedVelocity=Vector3.zero;verticalSpeed=0;return;}
        if(wasClimbing){supported=false;verticalSpeed=0;if(shipPlatform.physicsHull.Body)inheritedVelocity=Vector3.ProjectOnPlane(shipPlatform.physicsHull.Body.GetPointVelocity(transform.position),Vector3.up);}
        bool swimming = ocean && ocean.IsWater(transform.position+Vector3.up*.8f);
        if(swimming)
        {
            supported=false;
            inheritedVelocity=Vector3.zero;
            verticalSpeed=0;
            Vector3 swim=(playerCamera.transform.forward*input.y+transform.right*input.x);
            if(Cursor.lockState==CursorLockMode.Locked)
            {
                if(Controls.SwimUp.IsPressed()) swim+=Vector3.up;
                if(Controls.SwimDown.IsPressed()) swim+=Vector3.down;
            }
            controller.Move(Vector3.ClampMagnitude(swim,1)*swimSpeed*Time.deltaTime);
            return;
        }
        bool grounded=controller.isGrounded||supported;
        if (grounded && verticalSpeed < 0f) { verticalSpeed = -2f; inheritedVelocity=Vector3.zero; }
        if (grounded && Controls.Jump.WasPressedThisFrame() && !overview && Cursor.lockState == CursorLockMode.Locked)
        {
            if(supported && shipPlatform.physicsHull.Body) inheritedVelocity=shipPlatform.physicsHull.Body.GetPointVelocity(transform.position);
            verticalSpeed = Mathf.Sqrt(2f * 9.81f * 0.6f)+inheritedVelocity.y;
            inheritedVelocity.y=0;
            supported=false;
        }
        verticalSpeed -= 9.81f * Time.deltaTime;
        var velocity = (transform.right * input.x + transform.forward * input.y) * (Controls.Sprint.IsPressed() ? sprintSpeed : walkSpeed);
        velocity.y = verticalSpeed;
        var flags=controller.Move((velocity+inheritedVelocity) * Time.deltaTime);
        if((flags & CollisionFlags.Above)!=0 && verticalSpeed>0) verticalSpeed=0;
        RefreshSupport();
    }

    void CarryWithShip()
    {
        if(!supported||!shipPlatform) return;
        var platform=shipPlatform.transform;
        Quaternion delta=platform.rotation*Quaternion.Inverse(lastPlatformRotation);
        Vector3 forward=Vector3.ProjectOnPlane(delta*transform.forward,Vector3.up);
        controller.enabled=false;
        transform.position=platform.TransformPoint(platformAnchor);
        if(forward.sqrMagnitude>.001f) transform.rotation=Quaternion.LookRotation(forward,Vector3.up);
        controller.enabled=true;
    }

    void RefreshSupport()
    {
        bool found=false;
        if(shipPlatform && verticalSpeed<=0)
        {
            int count=Physics.SphereCastNonAlloc(transform.position+Vector3.up*.35f,.2f,Vector3.down,supportHits,.25f,~0,QueryTriggerInteraction.Ignore);
            for(int i=0;i<count;i++)
                if(supportHits[i].collider.transform.IsChildOf(shipPlatform.transform) && supportHits[i].normal.y>.5f) {found=true;break;}
        }
        if(supported && !found && shipPlatform.physicsHull.Body)
        {
            var motion=shipPlatform.physicsHull.Body.GetPointVelocity(transform.position);
            inheritedVelocity=Vector3.ProjectOnPlane(motion,Vector3.up);
            verticalSpeed+=motion.y;
        }
        supported=found;
        if(found)
        {
            platformAnchor=shipPlatform.transform.InverseTransformPoint(transform.position);
            lastPlatformRotation=shipPlatform.transform.rotation;
        }
    }

    public void TeleportWithShip(Vector3 oldPosition,Quaternion oldRotation,Vector3 newPosition,Quaternion newRotation)
    {
        Vector3 local=Quaternion.Inverse(oldRotation)*(transform.position-oldPosition);
        bool attached=supported||(helm&&helm.IsHelming)||(ladder&&ladder.IsClimbing);
        bool nearDeck=new Bounds(new Vector3(0,6,0),new Vector3(80,28,24)).Contains(local)&&(!ocean||!ocean.IsWater(transform.position+Vector3.up*.8f));
        if(!attached&&!nearDeck)return;
        var cc=GetComponent<CharacterController>();bool wasEnabled=cc.enabled;cc.enabled=false;
        transform.SetPositionAndRotation(newPosition+newRotation*local,newRotation*Quaternion.Inverse(oldRotation)*transform.rotation);
        cc.enabled=wasEnabled;platformAnchor=local;lastPlatformRotation=newRotation;inheritedVelocity=Vector3.zero;verticalSpeed=0;
        if(helm)helm.NotifyBoundaryTeleport(newRotation);
        if(ladder)ladder.NotifyBoundaryTeleport(newRotation);
    }
    public void ResetPosition()
    {
        if(ladder)ladder.Release();
        if(helm && helm.IsHelming) helm.Exit();
        controller.enabled = false;
        transform.SetPositionAndRotation(shipPlatform?shipPlatform.transform.TransformPoint(localSpawn):spawn,
            shipPlatform?Quaternion.Euler(0,(shipPlatform.transform.rotation*localSpawnRotation).eulerAngles.y,0):spawnRotation);
        controller.enabled = true;
        verticalSpeed = pitch = 0f;
        inheritedVelocity=Vector3.zero;
        supported=false;
        playerCamera.transform.localRotation = Quaternion.identity;
    }

    public void BeginHelm()
    {
        supported=false;
        inheritedVelocity=Vector3.zero;
        verticalSpeed=pitch=0;
        playerCamera.transform.localRotation=Quaternion.identity;
        controller.enabled=false;
    }
    public void EndHelm()
    {
        controller.enabled=true;
        verticalSpeed=-2;
        RefreshSupport();
    }
    static void LockCursor() { Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false; }
    static void UnlockCursor() { Cursor.lockState = CursorLockMode.None; Cursor.visible = true; }
    void OnDisable() { UnlockCursor(); }
    void OnApplicationFocus(bool focused) { if (!focused) UnlockCursor(); }

    void OnGUI()
    {
        if(Controls && Controls.UsingGamepad)
        {
            GUI.Box(new Rect(16,16,720,100),helm && helm.IsHelming?"ODYSSEYUS / DÜMEN — KONTROLCÜ":"ODYSSEYUS / KONTROLCÜ");
            GUI.Label(new Rect(28,42,695,22),helm && helm.IsHelming?"Sol çubuk: Gaz / Dümen · A/×: Merkezle · Y/△: Kamera · LB/RB: Zoom":"Sol çubuk: Hareket · Sağ çubuk: Bakış · L3: Koş · A/×: Zıpla / Yüksel · B/○: Dal");
            GUI.Label(new Rect(28,64,695,22),"X/□: Etkileşim / Dümenden ayrıl · Start/Options: İmleci aç / Oyuna dön");
            if(ladder && ladder.IsClimbing)GUI.Label(new Rect(28,86,695,22),"Merdiven: Sol çubuk + bakış · A/×: Bırak");
            return;
        }
        if(ladder && ladder.IsClimbing) GUI.Box(new Rect(Screen.width/2f-240,Screen.height-65,480,38),ladder.IsExiting?"GÜVERTE GEÇİŞİ · WASD: Hareket · Space: Bırak":"MERDİVEN · Bakış + W/S · A/D: Yan hareket · Kat çıkışına bakıp W · Space: Bırak");
        if(helm && helm.IsHelming)
        {
            GUI.Box(new Rect(Screen.width/2f-150,20,300,35),helm.ThirdPerson?"DÜMEN KONTROLÜ  /  DIŞ KAMERA":"DÜMEN KONTROLÜ  /  KÖPRÜÜSTÜ");
            GUI.Box(new Rect(16,16,640,100), "ODYSSEYUS / HELM");
            GUI.Label(new Rect(28,42,610,22), "W/S: Ahead / Astern   A/D: Rudder   Space: Center   Tab: Camera   E: Interact / Leave");
            GUI.Label(new Rect(28,64,610,22), $"Speed: {helm.drive.Speed*1.94384f:F1} kn   Engine: {helm.drive.Throttle*100:F0}%   Rudder: {helm.drive.Rudder*35:F0} deg   Hold: {(helm.drive.ThrottleHeld ? "ON" : "OFF")}   Brake: {(helm.drive.EmergencyBrake ? "ON" : "OFF")}");
            GUI.Label(new Rect(28,86,610,22), helm.ThirdPerson ? "Mouse: Orbit ship   Wheel: Zoom   Esc: Release cursor   Click: Resume" : "Esc: Release cursor   Click: Resume   R: Return to deck");
            return;
        }
        if(helm) GUI.Box(new Rect(16,124,620,28), $"Gaz: {helm.drive.Throttle*100:F0}% | Sabitleme: {(helm.drive.ThrottleHeld ? "AÇIK" : "KAPALI")} | Fren: {(helm.drive.EmergencyBrake ? "AÇIK" : "KAPALI")} | Dümen: {helm.drive.Rudder*35:F0}°");
        GUI.Box(new Rect(16, 16, 620, 100), "ODYSSEYUS / SHIP WALKTHROUGH");
        GUI.Label(new Rect(28, 42, 560, 22), "WASD: Move   Mouse: Look   Shift: Run   Space: Jump   R: Reset");
        GUI.Label(new Rect(28, 64, 560, 22), "Look at an object nearby + E: Interact   Esc: Release cursor   Click: Resume");
        GUI.Label(new Rect(28, 86, 600, 22), "Water: Space up / Ctrl down   F6: Dive test   R: Return to ship");
    }
}


