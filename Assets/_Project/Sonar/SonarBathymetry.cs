using UnityEngine;

// A top-surface chart, deliberately independent from point-target acoustic returns.
// Only explicitly assigned upper-surface colliders participate; caves never do.
[ExecuteAlways, DisallowMultipleComponent]
public sealed class SonarBathymetry : MonoBehaviour
{
    public SonarSensor sensor;
    public SonarScreen display;
    public Collider[] surfaces;
    [Min(1)] public float maximumDepth = 350;
    [Range(32,256)] public int resolution = 128;
    [Tooltip("Extra sampled area outside the display prevents moving ships outrunning the chart.")]
    [Range(1.25f,2)] public float coverageScale = 1.5f;
    [Range(2,16)] public int rowsPerFrame = 8;
    [Min(.1f)] public float refreshInterval = 1;
    public Texture2D Map { get; private set; }
    Texture2D stagingMap;
    public Vector3 MapCenter { get; private set; }
    public float MapRange { get; private set; }
    public int VisibleSamples { get; private set; }
    public int RejectedDeepSamples { get; private set; }
    float nextScan;
    float scannedDepth;
    float scannedSensorRange;
    Color[] pixels;
    int row=-1, visible, rejected;
    Vector3 pendingCenter;
    float pendingRange, pendingDepth;
    float pendingSensorRange;

    void Update()
    {
        if (!sensor || !display || display.Held || !sensor.IsOnline) return;
        float now = Application.isPlaying ? Time.time : 0;
        bool changed=scannedDepth!=maximumDepth || !Mathf.Approximately(scannedSensorRange,sensor.range);
        float movement=new Vector2(sensor.Origin.x-MapCenter.x,sensor.Origin.z-MapCenter.z).magnitude;
        if(!Application.isPlaying) {if(!Map || changed)Rebuild();return;}
        if(row<0 && (!Map || now>=nextScan || changed || movement>sensor.range*.15f))BeginScan();
        if(row>=0)
        {
            ScanRows(Mathf.Clamp(rowsPerFrame,2,16));
            if(row<0)nextScan=now+Mathf.Max(.1f,refreshInterval);
        }
    }

    public bool Sample(Vector3 point, out float depth, out Vector3 normal)
    {
        depth=0; normal=Vector3.up;
        if (!sensor || !sensor.ocean || surfaces == null) return false;
        float sea=sensor.ocean.SeaLevel;
        var ray=new Ray(new Vector3(point.x,sea+.1f,point.z),Vector3.down);
        float nearest=float.PositiveInfinity;
        foreach(var collider in surfaces)
        {
            if(!collider || !collider.enabled || !collider.gameObject.activeInHierarchy)continue;
            var bounds=collider.bounds;
            if(point.x<bounds.min.x || point.x>bounds.max.x || point.z<bounds.min.z || point.z>bounds.max.z)continue;
            if(collider.Raycast(ray,out var hit,Mathf.Max(1,sensor.ocean.waterDepth)+1) && hit.distance<nearest)
            {nearest=hit.distance;depth=sea-hit.point.y;normal=hit.normal;}
        }
        return !float.IsPositiveInfinity(nearest) && depth>=0;
    }

    public void Rebuild()
    {
        BeginScan();
        if(row>=0)ScanRows(Map.height);
    }
    void BeginScan()
    {
        if(!sensor || !sensor.ocean)return;
        int size=Mathf.Clamp(resolution,32,256);
        if(!Map || Map.width!=size)
        {
            Release();
            Map=new Texture2D(size,size,TextureFormat.RGBAFloat,false,true){name="Sonar upper surface depths",filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.HideAndDontSave};
            stagingMap=new Texture2D(size,size,TextureFormat.RGBAFloat,false,true){name="Sonar next surface depths",filterMode=FilterMode.Point,wrapMode=TextureWrapMode.Clamp,hideFlags=HideFlags.HideAndDontSave};
            pixels=new Color[size*size];
        }
        pendingCenter=sensor.Origin;pendingSensorRange=Mathf.Max(1,sensor.range);
        pendingRange=pendingSensorRange*Mathf.Clamp(coverageScale,1.25f,2);pendingDepth=maximumDepth;
        // Keep overlapping world samples identical across refreshes, even while the ship drifts.
        float spacing=2*pendingRange/size;
        pendingCenter.x=Mathf.Round(pendingCenter.x/spacing)*spacing;
        pendingCenter.z=Mathf.Round(pendingCenter.z/spacing)*spacing;
        visible=0;rejected=0;row=0;
    }
    void ScanRows(int count)
    {
        int size=Map.width;int end=Mathf.Min(size,row+count);
        for(int y=row;y<end;y++)for(int x=0;x<size;x++)
        {
            var p=pendingCenter+new Vector3(((x+.5f)/size*2-1)*pendingRange,0,((y+.5f)/size*2-1)*pendingRange);
            bool hit=Sample(p,out float depth,out Vector3 normal);
            bool accepted=hit && depth<=pendingDepth;
            if(accepted)visible++;else if(hit&&depth>pendingDepth)rejected++;
            float shade=.55f+.45f*Mathf.Clamp01(Vector3.Dot(normal,new Vector3(-.4f,.8f,.3f).normalized));
            pixels[y*size+x]=new Color(depth,shade,accepted?1:0,1);
        }
        row=end;if(row<size)return;
        // Never mutate the texture currently bound to the screen. Texture and bounds
        // become visible together on the next display refresh, regardless of Update order.
        stagingMap.SetPixels(pixels);stagingMap.Apply(false,false);
        var previous=Map;Map=stagingMap;stagingMap=previous;
        MapCenter=pendingCenter;MapRange=pendingRange;scannedDepth=pendingDepth;
        scannedSensorRange=pendingSensorRange;
        VisibleSamples=visible;RejectedDeepSamples=rejected;row=-1;
    }
    void Release()
    {
        if(Map){if(Application.isPlaying)Destroy(Map);else DestroyImmediate(Map);}
        if(stagingMap){if(Application.isPlaying)Destroy(stagingMap);else DestroyImmediate(stagingMap);}
        Map=null;stagingMap=null;
    }
    void OnDisable()=>Release();
}
