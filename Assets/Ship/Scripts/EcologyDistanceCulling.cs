using System;
using System.Collections.Generic;
using UnityEngine;

namespace Odysseyus.Ecology
{
    // Render visibility only: physics, mineral data and GameObjects stay active.
    // One manager for the demo; a future streamer can register loaded chunks here.
    public class EcologyDistanceCulling:MonoBehaviour
    {
        public LODGroup[] rocks=Array.Empty<LODGroup>();
        public LODGroup[] life=Array.Empty<LODGroup>();
        public float detailedRockDistance=35,rockDistance=110,lifeDistance=50;
        CullingGroup rockCull,lifeCull;
        Renderer[][] rockRenderers,lifeRenderers;
        Camera target;float nextCameraCheck;
        void OnEnable(){Rebuild();}
        void Rebuild(){
            Release();target=Camera.main;if(!target)return;
            rockCull=Create(rocks,new[]{detailedRockDistance,rockDistance},out rockRenderers);
            lifeCull=Create(life,new[]{lifeDistance},out lifeRenderers);
            rockCull.onStateChanged=e=>ApplyRock(e.index,e.currentDistance);
            lifeCull.onStateChanged=e=>SetHidden(lifeRenderers[e.index],e.currentDistance>0);
            // Apply immediately, including objects outside the camera frustum.
            for(int i=0;i<rocks.Length;i++)ApplyRock(i,rockCull.GetDistance(i));
        }
        CullingGroup Create(LODGroup[] groups,float[] distances,out Renderer[][] renderers){
            var spheres=new BoundingSphere[groups.Length];renderers=new Renderer[groups.Length][];
            for(int i=0;i<groups.Length;i++){
                var all=new List<Renderer>();var bounds=new Bounds(groups[i].transform.position,Vector3.zero);bool first=true;
                foreach(var lod in groups[i].GetLODs())foreach(var r in lod.renderers)if(r&&!all.Contains(r)){all.Add(r);if(first){bounds=r.bounds;first=false;}else bounds.Encapsulate(r.bounds);}
                renderers[i]=all.ToArray();spheres[i]=new BoundingSphere(bounds.center,bounds.extents.magnitude);
            }
            var c=new CullingGroup{targetCamera=target};c.SetBoundingSpheres(spheres);c.SetBoundingSphereCount(spheres.Length);c.SetBoundingDistances(distances);c.SetDistanceReferencePoint(target.transform);return c;
        }
        void ApplyRock(int index,int distance){if(!rocks[index])return;SetHidden(rockRenderers[index],distance>=2);rocks[index].ForceLOD(distance==1?1:-1);}
        static void SetHidden(Renderer[] renderers,bool hidden){foreach(var r in renderers)if(r)r.forceRenderingOff=hidden;}
        void Update(){if(Time.unscaledTime<nextCameraCheck)return;nextCameraCheck=Time.unscaledTime+1;if(target!=Camera.main)Rebuild();}
        void OnDisable(){Release();}
        void Release(){
            rockCull?.Dispose();lifeCull?.Dispose();rockCull=lifeCull=null;
            if(rockRenderers!=null)foreach(var rs in rockRenderers)SetHidden(rs,false);
            if(lifeRenderers!=null)foreach(var rs in lifeRenderers)SetHidden(rs,false);
            foreach(var g in rocks)if(g)g.ForceLOD(-1);
        }
    }
}
