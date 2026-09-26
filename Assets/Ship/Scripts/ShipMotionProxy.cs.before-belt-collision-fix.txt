using UnityEngine;

// Concave walkable interiors remain kinematic; only the simplified hull is dynamic.
[DefaultExecutionOrder(100), RequireComponent(typeof(Rigidbody))]
public sealed class ShipMotionProxy : MonoBehaviour
{
    public ShipBuoyancy physicsHull;
    void Awake()
    {
        var proxy=GetComponent<Rigidbody>();
        proxy.isKinematic=true;
        proxy.interpolation=RigidbodyInterpolation.None;
        if(!physicsHull) return;
        foreach(var hull in physicsHull.GetComponentsInChildren<Collider>())
        {
            foreach(var detail in GetComponentsInChildren<Collider>()) Physics.IgnoreCollision(hull,detail);
            foreach(var player in Object.FindObjectsByType<CharacterController>(FindObjectsSortMode.None)) Physics.IgnoreCollision(hull,player);
        }
    }
    void LateUpdate()
    {
        if(!physicsHull) return;
        transform.SetPositionAndRotation(physicsHull.transform.position,physicsHull.transform.rotation);
        Physics.SyncTransforms();
    }
}
