using UnityEngine;

// Opt in only actual world objects. Unmarked scenery never generates a fake contact.
[DisallowMultipleComponent]
public sealed class SonarTarget : MonoBehaviour
{
    public Transform reflectionPoint;
    [Range(0, 1)] public float reflectivity = .8f;
    public Vector3 Position => reflectionPoint ? reflectionPoint.position : transform.position;
}
