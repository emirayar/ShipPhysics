using UnityEngine;

public sealed class NeralitDeposit : MonoBehaviour
{
    public string stableId;
    public string siteId;
    public string surfaceName;
    public string formation;
    public string layer = "Upper";
    [Range(0, 1)] public float purity;
    public float sizeMetres;
    public Vector3 surfacePoint;
    public Vector3 surfaceNormal;
    [Tooltip("Reserved for manual placement; generation never overwrites an existing field.")]
    public bool placementLocked;
}
