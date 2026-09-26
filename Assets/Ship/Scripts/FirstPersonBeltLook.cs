using UnityEngine;
// A fixed eye pivot makes vertical aiming and belt placement predictable.
[DefaultExecutionOrder(310)]
public sealed class FirstPersonBeltLook : MonoBehaviour
{
    public ShipWalkthroughController player;
    public float fixedForward=0f;
    void LateUpdate(){UpdateEye();}
    public void UpdateEye()
    {
        if(!player||!player.playerCamera)return;
        var position=player.playerCamera.transform.localPosition;
        position.z=fixedForward;
        player.playerCamera.transform.localPosition=position;
    }
}
