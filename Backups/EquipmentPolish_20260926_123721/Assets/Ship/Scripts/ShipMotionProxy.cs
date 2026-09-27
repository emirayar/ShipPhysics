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
            // Worn interaction colliders move with the player and must not push the dynamic hull.
            // Keep them enabled for belt raycasts and keep the walkable interior collidable.
            foreach(var player in Object.FindObjectsByType<CharacterController>(FindObjectsSortMode.None))
                foreach(var worn in player.GetComponentsInChildren<Collider>(true))
                    Physics.IgnoreCollision(hull,worn);
        }
    }
    void LateUpdate()
    {
        if(!physicsHull) return;
        transform.SetPositionAndRotation(physicsHull.transform.position,physicsHull.transform.rotation);
        Physics.SyncTransforms();
    }
}
