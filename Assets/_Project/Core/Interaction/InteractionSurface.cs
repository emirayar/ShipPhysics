using UnityEngine;

// Put this on each collider that belongs to a multi-part interactable.
public sealed class InteractionSurface : MonoBehaviour
{
    public WorldInteractable target;
}
