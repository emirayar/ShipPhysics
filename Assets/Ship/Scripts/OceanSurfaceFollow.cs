using UnityEngine;

// World-space wave sampling stays fixed while the dense surface grid follows the observer.
[DefaultExecutionOrder(350)]
public sealed class OceanSurfaceFollow : MonoBehaviour
{
    public Transform observer;
    void LateUpdate()
    {
        if(!observer)return;
        var p=observer.position;
        transform.position=new Vector3(Mathf.Round(p.x/4)*4,transform.position.y,Mathf.Round(p.z/4)*4);
    }
}
