using UnityEngine;
namespace Odysseyus.Ecology
{
    [CreateAssetMenu(menuName="Odysseyus/Bush Life Settings")]
    public class BushLifeSettings:ScriptableObject
    {
        public int upperSeed=91410,lowerSeed=91420;
        [Min(1)] public float spacing=2.8f;
        public Vector2 normalScale=new Vector2(.65f,1.55f);
        public Vector2 largeScale=new Vector2(1.7f,2.6f);
        [Range(0,1)] public float largeChance=.22f;
        public int upperLimit=650,lowerLimit=1350;
    }
}
