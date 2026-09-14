using UnityEngine;

namespace Odysseyus.Ecology
{
    [CreateAssetMenu(menuName="Odysseyus/Upper shelf ecology")]
    public class ShelfLifeSettings : ScriptableObject
    {
        public int seed=73129;
        [Min(8)] public int chunkSize=32;
        [Min(.5f)] public float cellSize=1.65f;
        public Vector2 worldHalfSize=new Vector2(6000,6000);
        public Vector2 demoMin=new Vector2(-115,-115), demoMax=new Vector2(115,115);
        public float seaLevel=-1.5f, maximumDepth=100;
        [Min(10)] public float regionScale=105, patchScale=17;
        [Range(0,1)] public float barrenThreshold=.40f;
        [Range(0,1)] public float density=.65f;
        [Tooltip("X cups, Y branches, Z crusts, W algae. Relative abundance per family.")]
        public Vector4 speciesDensity=Vector4.one;
        [Tooltip("Relative sediment suitability: cups, branches, crusts, algae. Crusts always require rock.")]
        public Vector4 sedimentSuitability=Vector4.zero;
        [Min(1)] public int maximumPerChunk=110;
        [Min(10)] public float visibleDistance=150;
        public GameObject[] cups, branches, crusts, algae;
        public Material[] materials;
    }

    // All randomness is addressed by absolute cell coordinates. Expanding the world
    // or visiting chunks in another order cannot reshuffle an existing habitat.
    public static class ShelfHabitat
    {
        public static uint Hash(int x,int z,int seed,int salt)
        {
            unchecked { uint h=(uint)x*374761393u+(uint)z*668265263u+(uint)seed*2246822519u+(uint)salt*3266489917u;
                h=(h^(h>>13))*1274126177u; return h^(h>>16); }
        }
        public static float Random(int x,int z,int seed,int salt)=>(Hash(x,z,seed,salt)&0xffffff)/16777216f;
        public static float Noise(float x,float z,int seed,int salt)
        {
            int ix=Mathf.FloorToInt(x),iz=Mathf.FloorToInt(z);float u=x-ix,v=z-iz;
            u=u*u*(3-2*u);v=v*v*(3-2*v);
            return Mathf.Lerp(Mathf.Lerp(Random(ix,iz,seed,salt),Random(ix+1,iz,seed,salt),u),
                Mathf.Lerp(Random(ix,iz+1,seed,salt),Random(ix+1,iz+1,seed,salt),u),v);
        }
        public static Vector2 Position(int x,int z,ShelfLifeSettings s)=>new Vector2(
            (x+.5f+(Random(x,z,s.seed,1)-.5f)*.25f)*s.cellSize,
            (z+.5f+(Random(x,z,s.seed,2)-.5f)*.25f)*s.cellSize);
        public static float Region(Vector2 p,ShelfLifeSettings s)=>Noise(p.x/s.regionScale,p.y/s.regionScale,s.seed,11);
        public static float Probability(Vector2 p,int species,bool rock,float depth,ShelfLifeSettings s)
        {
            float region=Region(p,s);
            if(region<s.barrenThreshold||depth<8||depth>s.maximumDepth)return 0;
            if((species==2||species==3)&&!rock)return 0; // Crusts and this attached macroalgae pack require hard substrate.
            if(species==3&&depth>85)return 0;
            float patch=Noise(p.x/s.patchScale,p.y/s.patchScale,s.seed,30+species);
            float habitat=Mathf.SmoothStep(0,1,Mathf.InverseLerp(.30f,.76f,patch));
            float abundance=Mathf.SmoothStep(0,1,Mathf.InverseLerp(s.barrenThreshold,.77f,region));
            float substrate=rock?1f:Mathf.Clamp01(s.sedimentSuitability[species]);
            return s.density*abundance*habitat*substrate*Mathf.Max(0,s.speciesDensity[species]);
        }
        public static int Species(int x,int z,Vector2 p,bool rock,float depth,ShelfLifeSettings s)
        {
            // Species have independent patch fields; one colony at most per jittered cell.
            float total=0;var weights=new float[4];
            for(int i=0;i<4;i++){weights[i]=Probability(p,i,rock,depth,s);total+=weights[i];}
            if(Random(x,z,s.seed,4)>=Mathf.Min(.92f,total))return -1;
            float pick=Random(x,z,s.seed,5)*total;
            for(int i=0;i<4;i++){pick-=weights[i];if(pick<0)return i;}return -1;
        }
    }
}
