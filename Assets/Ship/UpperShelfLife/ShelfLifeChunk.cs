using UnityEngine;

namespace Odysseyus.Ecology
{
    // Baked chunk content, not individual plant behaviours or colliders.
    public class ShelfLifeChunk : MonoBehaviour
    {
        public Vector2Int coordinate;
        public int colonies, rockColonies;
        public int[] speciesCounts=new int[4];
        public float visibleDistance=150;
        public Bounds worldBounds;
        Renderer[] cached;
        float nextCheck;
        void OnEnable(){cached=GetComponentsInChildren<Renderer>();nextCheck=0;}
        void Update()
        {
            if(Time.unscaledTime<nextCheck)return;
            nextCheck=Time.unscaledTime+.35f;
            var camera=Camera.main;if(!camera)return;
            bool show=worldBounds.SqrDistance(camera.transform.position)<visibleDistance*visibleDistance;
            foreach(var r in cached)if(r)r.enabled=show;
        }
    }
}
