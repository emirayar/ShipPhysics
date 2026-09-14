using UnityEngine;

namespace Odysseyus.Ecology
{
    [CreateAssetMenu(menuName="Odysseyus/Lower Garden Settings")]
    public class LowerGardenSettings : ScriptableObject
    {
        public int seed=91371;
        [Min(.7f)] public float cellSize=1.7f;
        [Min(1)] public float regionSize=54;
        [Range(0,1)] public float barrenThreshold=.39f;
        [Range(0,1)] public float density=.70f;
        [Range(.5f,1)] public float minimumNormalY=.78f;
        public Vector2 demoMin=new Vector2(-115,-115),demoMax=new Vector2(115,115);
        [Min(1)] public int maximumColonies=420;
        public Vector2 scaleRange=new Vector2(.8f,1.3f);
    }
}

