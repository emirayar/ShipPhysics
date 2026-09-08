#ifndef ODYSSEYUS_WATER_COMMON
#define ODYSSEYUS_WATER_COMMON
float4 _WaterParams; // level, depth, extinction density, enabled
float4 _WaterWaves;
float4x4 _WaterDryMatrix;
float3 _WaterDryMin, _WaterDryMax;
float _WaterDryEnabled;
float WaterHeight(float2 p)
{
    float k=6.2831853/max(1,_WaterWaves.y);
    return _WaterParams.x+_WaterWaves.x*(sin(dot(p,float2(.8,.6))*k+_WaterWaves.w*_WaterWaves.z)
        +.45*sin(dot(p,float2(-.6,.8))*k*1.7+_WaterWaves.w*_WaterWaves.z*1.3));
}
bool WaterDry(float3 p)
{
    float3 q=mul(_WaterDryMatrix,float4(p,1)).xyz;
    return _WaterDryEnabled>.5 && all(q>_WaterDryMin) && all(q<_WaterDryMax);
}
float3 WaterTint(float3 source, float distanceInWater, float depth)
{
    float3 extinction=_WaterParams.z*float3(1.8,.85,.55);
    float3 transmission=exp(-extinction*distanceInWater);
    float light=exp(-max(0,depth)*.027);
    float3 scattering=float3(.018,.17,.20)*light;
    return source*transmission*lerp(1,light,.6)+scattering*(1-transmission);
}
#endif
