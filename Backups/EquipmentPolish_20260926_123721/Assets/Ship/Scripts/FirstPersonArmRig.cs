using UnityEngine;
using UnityEngine.Animations.Rigging;
using UnityEngine.Playables;
[DisallowMultipleComponent]
public sealed class FirstPersonArmRig : MonoBehaviour
{
    RigBuilder builder;
    Transform rightTarget,leftTarget,rightHint,leftHint;
    public bool IsReady=>builder&&builder.graph.IsValid();
    Transform Control(string name){var t=new GameObject(name).transform;t.SetParent(transform,false);return t;}
    public void Initialize(Transform rightUpper,Transform rightMid,Transform rightTip,Transform leftUpper,Transform leftMid,Transform leftTip)
    {
        if(IsReady)return;
        var animator=GetComponent<Animator>();if(!animator)animator=gameObject.AddComponent<Animator>();
        animator.enabled=true;animator.cullingMode=AnimatorCullingMode.AlwaysAnimate;animator.applyRootMotion=false;
        var rig=GetComponent<Rig>();if(!rig)rig=gameObject.AddComponent<Rig>();
        foreach(var t in GetComponentsInChildren<Transform>(true))
            if(t!=transform && !t.GetComponent<RigTransform>())t.gameObject.AddComponent<RigTransform>();
        rightTarget=Control("IK Target Right");leftTarget=Control("IK Target Left");
        rightHint=Control("IK Elbow Right");leftHint=Control("IK Elbow Left");
        AddArm("Right Arm IK",rightUpper,rightMid,rightTip,rightTarget,rightHint);
        AddArm("Left Arm IK",leftUpper,leftMid,leftTip,leftTarget,leftHint);
        builder=gameObject.AddComponent<RigBuilder>();
        builder.layers.Add(new RigLayer(rig));
        if(builder.Build())builder.graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
    }
    void AddArm(string name,Transform root,Transform mid,Transform tip,Transform target,Transform hint)
    {
        target.SetPositionAndRotation(tip.position,tip.rotation);hint.position=mid.position;
        var constraint=Control(name).gameObject.AddComponent<TwoBoneIKConstraint>();
        var d=constraint.data;d.root=root;d.mid=mid;d.tip=tip;d.target=target;d.hint=hint;
        d.targetPositionWeight=1;d.targetRotationWeight=1;d.hintWeight=1;
        d.maintainTargetPositionOffset=false;d.maintainTargetRotationOffset=false;
        constraint.data=d;constraint.weight=1;
    }
    public void Solve(Vector3 right,Quaternion rightRotation,Vector3 left,Quaternion leftRotation,Vector3 hintR,Vector3 hintL,float dt)
    {
        if(!IsReady)return;
        rightTarget.SetPositionAndRotation(right,rightRotation);leftTarget.SetPositionAndRotation(left,leftRotation);
        rightHint.position=hintR;leftHint.position=hintL;
        builder.Evaluate(Mathf.Max(0,dt));
    }
    void OnDestroy(){if(builder)builder.Clear();}
}
