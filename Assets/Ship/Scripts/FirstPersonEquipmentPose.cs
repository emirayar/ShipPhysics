using UnityEngine;
using UnityEngine.Rendering;
[DefaultExecutionOrder(400)]
public sealed class FirstPersonEquipmentPose : MonoBehaviour
{
    public PlayerToolBelt belt;
    public GameObject arms;
    public Transform rightUpper,rightForearm,rightHand,leftUpper,leftForearm,leftHand;
    public SkinnedMeshRenderer bodyJacket;
    public Mesh fullJacket,torsoJacket;
    public Renderer[] bodyArmRenderers;
    public Vector3 rigOffset=new Vector3(0,-1.65f,.02f);
    public Vector3 idleRight=new Vector3(.24f,-.19f,.44f),idleLeft=new Vector3(-.24f,-.19f,.44f);
    public Vector3 equippedRight=new Vector3(.22f,-.15f,.45f),equippedLeft=new Vector3(-.21f,-.18f,.47f);
    public Vector3 leftGripEuler=new Vector3(-90,71.5f,0);
    public Vector3 flashlightGripEuler=Vector3.zero;
    [Range(2,30)] public float poseSpeed=14f;
    [Range(20,100)] public float wristSwingLimit=65;
    [Range(1,20)] public float bodyTurnSpeed=7f;
    [Range(0,.035f)] public float walkBob=.008f;
    Transform[] bones;
    Quaternion[][] rotations;
    Vector3[][] positions;
    Quaternion[] bodyRest;
    Transform[] bodyBones;
    Transform thighR,thighL,shinR,shinL,spine,chest;
    float heading,phase,movement,sprintBlend;
    float lastYaw,swayYaw,swayPitch,lastPitch;
    float freeLeftTwist=60f,freeRightTwist=-60f;
    Vector3 smoothedRight,smoothedLeft,rightVelocity,leftVelocity;
    Quaternion[] blendedRotations;
    Vector3 rightPalmAxis,leftPalmAxis;
    Quaternion rightRestBasis,leftRestBasis;
    Quaternion smoothedRightRotation,smoothedLeftRotation;
    bool inspectingBelt;
    bool ready;
    FirstPersonArmRig armRig;
    Transform Find(Transform root,string name){foreach(var t in root.GetComponentsInChildren<Transform>(true))if(t.name==name)return t;return null;}
    void Start()
    {
        if(!belt||!arms||!belt.poseClip)return;
        var armBones=new System.Collections.Generic.List<Transform>();
        armBones.AddRange(rightUpper.GetComponentsInChildren<Transform>(true));
        armBones.AddRange(leftUpper.GetComponentsInChildren<Transform>(true));
        bones=armBones.ToArray();
        rotations=new Quaternion[4][];positions=new Vector3[4][];
        int[] frames={1,25,75,115};
        for(int p=0;p<4;p++)
        {
            belt.poseClip.SampleAnimation(arms,(frames[p]-1)/30f);
            rotations[p]=new Quaternion[bones.Length];positions[p]=new Vector3[bones.Length];
            for(int i=0;i<bones.Length;i++){rotations[p][i]=bones[i].localRotation;if(bones[i]==belt.chiselHand||bones[i]==belt.sampleHand)rotations[p][i]*=Quaternion.Euler(180,0,0);if(bones[i]==belt.flashlightHand)rotations[p][i]*=Quaternion.Euler(180,0,0);positions[p][i]=bones[i].localPosition;}
        }
        belt.poseClip.SampleAnimation(arms,0);
        blendedRotations=(Quaternion[])rotations[0].Clone();
        var middleR=Find(arms.transform,"Middle1.R");var middleL=Find(arms.transform,"Middle1.L");
        rightPalmAxis=middleR?rightHand.InverseTransformDirection(middleR.position-rightHand.position).normalized:Vector3.up;
        leftPalmAxis=middleL?leftHand.InverseTransformDirection(middleL.position-leftHand.position).normalized:Vector3.up;
        rightRestBasis=PalmBasis(rightHand,Find(arms.transform,"Index1.R"),Find(arms.transform,"Little1.R"),rightPalmAxis,1);
        leftRestBasis=PalmBasis(leftHand,Find(arms.transform,"Index1.L"),Find(arms.transform,"Little1.L"),leftPalmAxis,-1);
        var slotPositions=new Vector3[belt.slots.Length];var slotRotations=new Quaternion[belt.slots.Length];
        for(int i=0;i<belt.slots.Length;i++){slotPositions[i]=belt.slots[i].transform.localPosition;slotRotations[i]=belt.slots[i].transform.localRotation;}
        belt.poseClip.SampleAnimation(belt.character,0);
        for(int i=0;i<belt.slots.Length;i++)belt.slots[i].transform.SetLocalPositionAndRotation(slotPositions[i],slotRotations[i]);
        bodyBones=belt.character.GetComponentsInChildren<Transform>(true);bodyRest=new Quaternion[bodyBones.Length];
        for(int i=0;i<bodyBones.Length;i++)bodyRest[i]=bodyBones[i].localRotation;
        thighR=Find(belt.character.transform,"Thigh.R");thighL=Find(belt.character.transform,"Thigh.L");
        shinR=Find(belt.character.transform,"Shin.R");shinL=Find(belt.character.transform,"Shin.L");
        spine=Find(belt.character.transform,"Spine");chest=Find(belt.character.transform,"Chest");
        heading=transform.eulerAngles.y;lastYaw=heading;
        var frame=belt.character.transform;
        smoothedRight=frame.InverseTransformPoint(rightHand.position);
        smoothedLeft=frame.InverseTransformPoint(leftHand.position);
        smoothedRightRotation=Quaternion.Inverse(frame.rotation)*rightHand.rotation;
        smoothedLeftRotation=Quaternion.Inverse(frame.rotation)*leftHand.rotation;
        armRig=arms.AddComponent<FirstPersonArmRig>();
        armRig.Initialize(rightUpper,rightForearm,rightHand,leftUpper,leftForearm,leftHand);
        ready=true;
    }
    void LateUpdate(){TickPose(Time.deltaTime);}
    public void TickPose(float dt)
    {
        var player=belt?belt.interactor.player:null;
        Vector2 move=player&&player.Controls!=null&&Cursor.lockState==CursorLockMode.Locked?player.Controls.Move.ReadValue<Vector2>():Vector2.zero;
        if(player)move=move.normalized*Mathf.Clamp01(player.LocomotionSpeed/Mathf.Max(.1f,player.walkSpeed));
        TickPose(dt,move,player&&player.IsSprinting);
    }
    public void TickPose(float dt,Vector2 move,bool sprint)
    {
        if(!ready||!belt.interactor.ViewCamera)return;
        var eye=belt.interactor.ViewCamera.transform;
        var player=belt.interactor.player;
        if(bodyJacket && bodyJacket.sharedMesh!=(fullJacket))bodyJacket.sharedMesh=fullJacket;
        if(bodyJacket)bodyJacket.shadowCastingMode=ShadowCastingMode.On;
        foreach(var r in bodyArmRenderers)if(r)r.shadowCastingMode=ShadowCastingMode.On;
        float t=1-Mathf.Exp(-poseSpeed*Mathf.Max(0,dt));
        float yaw=transform.eulerAngles.y;
        float lookDownAngle=Mathf.Atan2(-eye.forward.y,Vector3.Dot(eye.forward,transform.forward))*Mathf.Rad2Deg;
        // A narrow look-down mode preserves access to side pockets; the small dead band avoids toggling at the edge.
        if(inspectingBelt){if(lookDownAngle<70f)inspectingBelt=false;}
        else if(lookDownAngle>=75f)inspectingBelt=true;
        if(!inspectingBelt)heading=yaw;
        else
        {
            float turn=Mathf.DeltaAngle(heading,yaw);
            if(Mathf.Abs(turn)>85f)heading=yaw-Mathf.Sign(turn)*85f;
        }
        belt.character.transform.rotation=Quaternion.Euler(0,heading,0);
        movement=Mathf.Lerp(movement,move.magnitude,1-Mathf.Exp(-10*dt));
        sprintBlend=Mathf.Lerp(sprintBlend,sprint?1:0,1-Mathf.Exp(-7*dt));
        phase+=dt*Mathf.Lerp(8,12,sprintBlend)*movement;
        for(int i=0;i<bodyBones.Length;i++)if(bodyBones[i]&&bodyBones[i]!=belt.character.transform)bodyBones[i].localRotation=bodyRest[i];
        if(thighR)thighR.localRotation*=Quaternion.Euler(Mathf.Sin(phase)*19*movement,0,0);
        if(thighL)thighL.localRotation*=Quaternion.Euler(-Mathf.Sin(phase)*19*movement,0,0);
        if(shinR)shinR.localRotation*=Quaternion.Euler(Mathf.Max(0,-Mathf.Sin(phase))*23*movement,0,0);
        if(shinL)shinL.localRotation*=Quaternion.Euler(Mathf.Max(0,Mathf.Sin(phase))*23*movement,0,0);
        if(spine)spine.localRotation*=Quaternion.Euler(move.y*3,0,-move.x*3);
        if(chest)chest.rotation=Quaternion.AngleAxis(Mathf.Clamp(Mathf.DeltaAngle(heading,yaw),-35,35)*.35f,Vector3.up)*chest.rotation;
        int pose=belt.Equipped?(int)belt.HeldTool.kind+1:0;
        for(int i=0;i<bones.Length;i++)
        {
            if(!bones[i]||bones[i]==arms.transform)continue;
            Quaternion targetRotation=rotations[pose][i];
            bool finger=bones[i].name.StartsWith("Index")||bones[i].name.StartsWith("Middle")||bones[i].name.StartsWith("Ring")||bones[i].name.StartsWith("Little")||bones[i].name.StartsWith("Thumb");
            bool unusedHand=!belt.Equipped || (bones[i].name.EndsWith(".L")&&belt.HeldTool.kind==StarterToolKind.Flashlight) || (bones[i].name.EndsWith(".R")&&belt.HeldTool.kind==StarterToolKind.SampleContainer);
            if(finger&&unusedHand)
            {
                float restCurl=bones[i].name.StartsWith("Thumb")?.06f:bones[i].name.StartsWith("Index")?.08f:bones[i].name.StartsWith("Little")?.13f:.11f;
                if(!belt.IsPickingUp && movement<.2f)
                    restCurl+=.018f*Mathf.Sin(Time.time*1.25f+i*.67f);
                targetRotation=Quaternion.Slerp(rotations[0][i],rotations[bones[i].name.EndsWith(".R")?1:3][i],restCurl);
            }
            if(finger&&!unusedHand&&bones[i].name.EndsWith(".R")&&!bones[i].name.StartsWith("Thumb"))
            {
                // Slightly relax the authored grip; keep the approved wrist and thumb placement.
                float clearance=belt.HeldTool.kind==StarterToolKind.Flashlight?.025f:.018f;
                targetRotation=Quaternion.Slerp(targetRotation,rotations[0][i],clearance);
            }
            if(belt.IsPickingUp && bones[i].name.EndsWith(".R") &&
                (bones[i].name.StartsWith("Index")||bones[i].name.StartsWith("Middle")||bones[i].name.StartsWith("Ring")||bones[i].name.StartsWith("Little")||bones[i].name.StartsWith("Thumb")))
            {
                float p=belt.PickupProgress;
                float close=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.18f,.42f,p))*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.60f,.92f,p)));
                targetRotation=Quaternion.Slerp(rotations[0][i],rotations[1][i],close);
            }
            blendedRotations[i]=Quaternion.Slerp(blendedRotations[i],targetRotation,t);
            bones[i].localRotation=blendedRotations[i];
            bones[i].localPosition=Vector3.Lerp(bones[i].localPosition,positions[pose][i],t);
        }
        float pitch=Mathf.Atan2(-eye.forward.y,Vector3.Dot(eye.forward,transform.forward))*Mathf.Rad2Deg;
        swayYaw=Mathf.Lerp(swayYaw,Mathf.Clamp(Mathf.DeltaAngle(lastYaw,yaw)/Mathf.Max(dt,.001f)/60f,-3,3),t);
        swayPitch=Mathf.Lerp(swayPitch,Mathf.Clamp((pitch-lastPitch)/Mathf.Max(dt,.001f)/60f,-3,3),t);
        lastYaw=yaw;lastPitch=pitch;
        Vector3 bob=Vector3.zero;
        bob+=new Vector3(-swayYaw*.002f,swayPitch*.002f+Mathf.Sin(Time.time*1.8f)*.0015f,0);

        Vector3 right=idleRight,left=idleLeft;
        Quaternion rightRotation=Quaternion.LookRotation(new Vector3(-.22f,.40f,1),new Vector3(0,1,-.4f))*Quaternion.Inverse(rightRestBasis);
        Quaternion leftRotation=Quaternion.LookRotation(new Vector3(.22f,.40f,1),new Vector3(0,1,-.4f))*Quaternion.Inverse(leftRestBasis);
        Transform rightSocket=rightHand,leftSocket=leftHand;
        if(!belt.Equipped && !belt.IsPickingUp)
        {
            float breathe=Mathf.Sin(Time.time*1.45f);
            right+=new Vector3(0,breathe*.004f,-breathe*.003f);
            left+=new Vector3(0,-breathe*.003f,breathe*.002f);
            rightRotation=Quaternion.Euler(breathe*1.8f,0,breathe*.9f)*rightRotation;
            leftRotation=Quaternion.Euler(-breathe*1.5f,0,-breathe*.8f)*leftRotation;
        }
        if(belt.Equipped)
        {
            if(belt.HeldTool.kind==StarterToolKind.Flashlight){right=equippedRight;rightRotation=Quaternion.Euler(flashlightGripEuler);rightSocket=belt.flashlightHand;}
            else if(belt.HeldTool.kind==StarterToolKind.SampleContainer){left=equippedLeft;leftSocket=belt.sampleHand;leftRotation=Quaternion.Euler(leftGripEuler);}
            else {right=equippedRight;left=equippedLeft;rightSocket=belt.hammerHand;leftSocket=belt.chiselHand;rightRotation=Quaternion.Euler(-90,161.5f,0);leftRotation=Quaternion.Euler(leftGripEuler);}
        }
        if(belt.IsPickingUp)
        {
            float p=belt.PickupProgress;
            float reach=Mathf.SmoothStep(0,1,Mathf.InverseLerp(0,.36f,p))*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.52f,1,p)));
            Vector3 target=eye.InverseTransformPoint(belt.PickupWorldPoint);
            target=new Vector3(Mathf.Clamp(target.x,-.10f,.15f),Mathf.Clamp(target.y,-.14f,.015f),.57f);
            right=Vector3.Lerp(idleRight,target,reach);
            rightRotation=Quaternion.Slerp(rightRotation,Quaternion.LookRotation(new Vector3(0,-.3f,1),Vector3.up)*Quaternion.Inverse(rightRestBasis),reach);
        }
        // Opposed arm cycles keep the torso/camera steady. Suppress gestures while docking.
        float precision=Mathf.SmoothStep(0,1,Mathf.InverseLerp(42,65,pitch));
        float amplitude=movement*(1-precision)*(belt.IsPickingUp?0:1);
        float rightScale=belt.Equipped&&belt.HeldTool.kind!=StarterToolKind.SampleContainer?.32f:1;
        float leftScale=belt.Equipped&&belt.HeldTool.kind!=StarterToolKind.Flashlight?.32f:1;
        float swing=Mathf.Sin(phase),lift=Mathf.Cos(phase*2);
        float travel=Mathf.Lerp(.032f,.070f,sprintBlend);
        right+=new Vector3(swing*.012f,lift*.012f-sprintBlend*.025f,swing*travel)*amplitude*rightScale;
        left+=new Vector3(swing*.012f,lift*.012f-sprintBlend*.025f,-swing*travel)*amplitude*leftScale;
        rightRotation=Quaternion.Euler(swing*9*amplitude*rightScale,0,-swing*5*amplitude*rightScale)*rightRotation;
        leftRotation=Quaternion.Euler(-swing*9*amplitude*leftScale,0,-swing*5*amplitude*leftScale)*leftRotation;
        float inspection=Mathf.SmoothStep(0,1,Mathf.InverseLerp(55,75,pitch));
        // Keep shoulders fixed to the body; relax hands outside the belt while looking down.
        var body=belt.character.transform;
        right=Vector3.Lerp(right,eye.InverseTransformPoint(body.position+body.right*.34f+Vector3.up*1.08f+body.forward*.22f),inspection);
        left=Vector3.Lerp(left,eye.InverseTransformPoint(body.position-body.right*.34f+Vector3.up*1.08f+body.forward*.22f),inspection);
        // During belt inspection, lower position and rotation together rather than twisting the wrist with the camera.
        float inspectPitch=Mathf.Max(0,pitch-55)*inspection;
        rightRotation=Quaternion.Euler(-inspectPitch,0,0)*rightRotation;
        leftRotation=Quaternion.Euler(-inspectPitch,0,0)*leftRotation;
        ToWrist(rightHand,rightSocket,ref right,ref rightRotation);
        ToWrist(leftHand,leftSocket,ref left,ref leftRotation);
        if(!belt.Equipped)
        {
            // Rest on the body, not in camera space; carrying is not equipping.
            float stride=Mathf.Sin(phase)*movement*Mathf.Lerp(.045f,.09f,sprintBlend);
            Vector3 restR=eye.InverseTransformPoint(body.position+body.right*.30f+body.up*.94f+body.forward*(.025f+stride));
            Vector3 restL=eye.InverseTransformPoint(body.position-body.right*.30f+body.up*.94f+body.forward*(.025f-stride));
            Quaternion restRotR=Quaternion.Inverse(eye.rotation)*Quaternion.LookRotation(-body.up,-body.right)*Quaternion.Inverse(rightRestBasis);
            Quaternion restRotL=Quaternion.Inverse(eye.rotation)*Quaternion.LookRotation(-body.up,body.right)*Quaternion.Inverse(leftRestBasis);
            float reach=0;
            if(belt.IsPickingUp){float progress=belt.PickupProgress;reach=Mathf.SmoothStep(0,1,Mathf.InverseLerp(0,.36f,progress))*(1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.52f,1,progress)));}
            right=Vector3.Lerp(restR,right,reach);left=restL;
            rightRotation=Quaternion.Slerp(restRotR,rightRotation,reach);leftRotation=restRotL;
        }
        // Cache and smooth in the body frame. Rotating the camera must not rotate last frame's resting hands.
        if(!belt.Equipped&&!belt.IsPickingUp)bob=Vector3.zero;
        Vector3 worldR=ClampReach(rightUpper,rightForearm,rightHand,eye.TransformPoint(right+bob));
        Vector3 worldL=ClampReach(leftUpper,leftForearm,leftHand,eye.TransformPoint(left+bob));
        Vector3 targetR=body.InverseTransformPoint(worldR),targetL=body.InverseTransformPoint(worldL);
        Quaternion rotationR=Quaternion.Inverse(body.rotation)*eye.rotation*rightRotation;
        Quaternion rotationL=Quaternion.Inverse(body.rotation)*eye.rotation*leftRotation;
        smoothedRight=Vector3.SmoothDamp(smoothedRight,targetR,ref rightVelocity,.075f,10,dt);
        smoothedLeft=Vector3.SmoothDamp(smoothedLeft,targetL,ref leftVelocity,.075f,10,dt);
        smoothedRightRotation=Quaternion.Slerp(smoothedRightRotation,rotationR,t);
        smoothedLeftRotation=Quaternion.Slerp(smoothedLeftRotation,rotationL,t);
        if(armRig&&armRig.IsReady)
            armRig.Solve(ClampReach(rightUpper,rightForearm,rightHand,body.TransformPoint(smoothedRight)),body.rotation*smoothedRightRotation,
                ClampReach(leftUpper,leftForearm,leftHand,body.TransformPoint(smoothedLeft)),body.rotation*smoothedLeftRotation,
                body.position+body.right*.40f+Vector3.up*1.20f,body.position-body.right*.40f+Vector3.up*1.20f,dt);
        if(!belt.Equipped || belt.HeldTool.kind==StarterToolKind.SampleContainer)
            LimitWrist(rightForearm,rightHand,rightPalmAxis);
        if(!belt.Equipped || belt.HeldTool.kind==StarterToolKind.Flashlight)
            LimitWrist(leftForearm,leftHand,leftPalmAxis);
        else LimitWrist(leftForearm,leftHand,leftPalmAxis,32f);
        if(belt.Equipped && belt.HeldTool.kind==StarterToolKind.Flashlight)
            DistributeFreeArmTwist(leftUpper,leftForearm,leftHand,ref freeLeftTwist);
        else if(belt.Equipped && belt.HeldTool.kind==StarterToolKind.SampleContainer)
            DistributeFreeArmTwist(rightUpper,rightForearm,rightHand,ref freeRightTwist);
        belt.UpdateVisuals();

    }
    static void DistributeFreeArmTwist(Transform upper,Transform forearm,Transform hand,ref float continuousTwist)
    {
        // Preserve the intended palm direction. Spread pronation across the arm, not the wrist.
        Quaternion relative=Quaternion.Inverse(forearm.rotation)*hand.rotation;
        Vector3 worldAxis=(hand.position-forearm.position).normalized;
        Vector3 axis=Quaternion.Inverse(forearm.rotation)*worldAxis;
        float projection=Vector3.Dot(new Vector3(relative.x,relative.y,relative.z),axis);
        if(projection*projection+relative.w*relative.w<.0000001f)return;
        float angle=Mathf.DeltaAngle(0,2*Mathf.Atan2(projection,relative.w)*Mathf.Rad2Deg);
        continuousTwist+=Mathf.DeltaAngle(continuousTwist,angle);
        float excess=continuousTwist-Mathf.Clamp(continuousTwist,-45f,45f);
        Vector3 handPosition=hand.position,forearmPosition=forearm.position;
        Quaternion handRotation=hand.rotation;
        Quaternion forearmRotation=Quaternion.AngleAxis(excess,worldAxis)*forearm.rotation;
        // Both rotations are axial: shoulder, elbow and wrist positions stay fixed.
        upper.rotation=Quaternion.AngleAxis(excess*.5f,(forearmPosition-upper.position).normalized)*upper.rotation;
        forearm.SetPositionAndRotation(forearmPosition,forearmRotation);
        hand.SetPositionAndRotation(handPosition,handRotation);
    }
    static Vector3 ClampReach(Transform upper,Transform forearm,Transform hand,Vector3 target)
    {
        float length=Vector3.Distance(upper.position,forearm.position)+Vector3.Distance(forearm.position,hand.position);
        // Keep a small elbow bend even at extreme camera pitches.
        return upper.position+Vector3.ClampMagnitude(target-upper.position,length*.97f);
    }
    void LimitWrist(Transform forearm,Transform hand,Vector3 axis,float maximum=-1f)
    {
        var direction=(hand.position-forearm.position).normalized;
        var palm=hand.rotation*axis;
        var limit=Vector3.RotateTowards(direction,palm,(maximum<0?wristSwingLimit:maximum)*Mathf.Deg2Rad,0);
        hand.rotation=Quaternion.FromToRotation(palm,limit)*hand.rotation;
    }
    static Quaternion PalmBasis(Transform hand,Transform index,Transform little,Vector3 forward,float side)
    {
        if(!index||!little)return Quaternion.identity;
        Vector3 normal=Vector3.Cross(index.position-hand.position,little.position-hand.position)*side;
        return Quaternion.LookRotation(forward,hand.InverseTransformDirection(normal));
    }
    static void ToWrist(Transform hand,Transform socket,ref Vector3 position,ref Quaternion rotation)
    {
        var relative=Quaternion.Inverse(hand.rotation)*socket.rotation;
        var offset=Quaternion.Inverse(hand.rotation)*(socket.position-hand.position);
        rotation*=Quaternion.Inverse(relative);
        position-=rotation*offset;
    }
}