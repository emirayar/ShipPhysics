using UnityEngine;
public sealed class OceanMapBoundary : MonoBehaviour
{
    public Vector2 center;
    public float halfExtent=5000, forceDistance=150, returnMargin=200;
    public bool Outside { get; private set; }
    public UnityEngine.UI.Text warningText;
    public GameObject warningPanel;
    public float OutsideDistance(Vector3 p)
    {
        float x=Mathf.Abs(p.x-center.x)-halfExtent,z=Mathf.Abs(p.z-center.y)-halfExtent;
        return x>0||z>0?new Vector2(Mathf.Max(0,x),Mathf.Max(0,z)).magnitude:Mathf.Max(x,z);
    }
    public Vector3 ReturnPosition(Vector3 p)=>new Vector3(Mathf.Clamp(p.x,center.x-halfExtent+returnMargin,center.x+halfExtent-returnMargin),p.y,Mathf.Clamp(p.z,center.y-halfExtent+returnMargin,center.y+halfExtent-returnMargin));
    public bool TryReturn(Rigidbody body)
    {
        float distance=OutsideDistance(body.position);Outside=distance>0;
        if(distance<Mathf.Max(1,forceDistance))return false;
        Vector3 oldPosition=body.position,target=ReturnPosition(oldPosition);
        Quaternion rotation=Quaternion.FromToRotation(Vector3.left,(target-oldPosition).normalized);
        foreach(var proxy in Object.FindObjectsByType<ShipMotionProxy>(FindObjectsSortMode.None))
        {
            if(!proxy.physicsHull||proxy.physicsHull.gameObject!=gameObject)continue;
            foreach(var player in Object.FindObjectsByType<ShipWalkthroughController>(FindObjectsSortMode.None))
                if(player.shipPlatform==proxy)player.TeleportWithShip(proxy.transform.position,proxy.transform.rotation,target,rotation);
            var proxyBody=proxy.GetComponent<Rigidbody>();proxyBody.position=target;proxyBody.rotation=rotation;
            proxy.transform.SetPositionAndRotation(target,rotation);
        }
        body.position=target;body.rotation=rotation;transform.SetPositionAndRotation(target,rotation);
        body.linearVelocity=Vector3.zero;body.angularVelocity=Vector3.zero;
        var drive=GetComponent<ShipDrive>();if(drive)drive.ResetAfterBoundaryReturn();
        Physics.SyncTransforms();Outside=false;if(warningPanel)warningPanel.SetActive(false);return true;
    }
    void Update()
    {
        if(warningPanel)warningPanel.SetActive(Outside);
        if(warningText)warningText.text="ARAŞTIRMA ALANININ DIŞINDASINIZ\nGeri dönün. Sınırdan "+forceDistance.ToString("0")+" m uzaklaşınca gemi içeri taşınacak.";
    }
    void OnDisable(){Outside=false;if(warningPanel)warningPanel.SetActive(false);}
    void OnDrawGizmosSelected(){Gizmos.color=Color.yellow;Gizmos.DrawWireCube(new Vector3(center.x,transform.position.y,center.y),new Vector3(halfExtent*2,2,halfExtent*2));}
}
