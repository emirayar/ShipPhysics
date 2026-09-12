Shader "Odysseyus/Glacial Sediment v02"
{
 Properties { _BaseColor("Rock colour",Color)=(.22,.29,.31,1) _Smoothness("Crystal sheen",Range(0,1))=.1 _Sediment("Sediment",Range(0,1))=0 _DepthScale("Geological depth scale",Float)=1 }
 SubShader
 {
  Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
  Pass
  {
   Name "ForwardLit" Tags { "LightMode"="UniversalForward" }
   HLSLPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
   #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
   #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
   #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
   #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
   #pragma multi_compile_instancing
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
   CBUFFER_START(UnityPerMaterial)
   half4 _BaseColor; float _Smoothness; float _Sediment; float _DepthScale;
   CBUFFER_END
   struct Attributes { float4 positionOS:POSITION; float3 normalOS:NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };
   struct Varyings { float4 positionCS:SV_POSITION;float3 positionWS:TEXCOORD0;float3 normalWS:TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID UNITY_VERTEX_OUTPUT_STEREO };
   Varyings vert(Attributes i) { Varyings o;UNITY_SETUP_INSTANCE_ID(i);UNITY_TRANSFER_INSTANCE_ID(i,o);UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);o.positionWS=TransformObjectToWorld(i.positionOS.xyz);o.positionCS=TransformWorldToHClip(o.positionWS);o.normalWS=TransformObjectToWorldNormal(i.normalOS);return o; }
   float hash(float3 p){p=frac(p*.1031);p+=dot(p,p.yzx+33.33);return frac((p.x+p.y)*p.z);}
   float noise(float3 p){float3 i=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(lerp(hash(i),hash(i+float3(1,0,0)),f.x),lerp(hash(i+float3(0,1,0)),hash(i+float3(1,1,0)),f.x),f.y),lerp(lerp(hash(i+float3(0,0,1)),hash(i+float3(1,0,1)),f.x),lerp(hash(i+float3(0,1,1)),hash(i+float3(1,1,1)),f.x),f.y),f.z);}
   half3 Shade(Light l,half3 albedo,float3 n,float3 v)
   {
    float ndl=saturate(dot(n,l.direction));float spec=pow(saturate(dot(n,normalize(l.direction+v))),lerp(12,110,_Smoothness))*_Smoothness;
    return (albedo*ndl+spec*.65)*l.color*l.distanceAttenuation*l.shadowAttenuation;
   }
   half4 frag(Varyings i):SV_Target
   {
    UNITY_SETUP_INSTANCE_ID(i);float3 p=i.positionWS,n=normalize(i.normalWS),v=GetWorldSpaceNormalizeViewDir(p);
    float broad=noise(p*.55),fine=noise(p*7);
    float bands=smoothstep(.08,.19,abs(sin(p.y*3.9+broad*.85+p.x*.08)));
    half3 base=_BaseColor.rgb*(.73+.30*broad+.12*fine)*lerp(.65+.35*bands,1,_Sediment);
    float dust=saturate((n.y-.48)*2)*(.25+.2*broad)*(1-_Sediment);
    base=lerp(base,half3(.43,.49,.48),dust);
    float cover=smoothstep(.62,.9,n.y);
    float patch=noise(float3(p.x*.075,3,p.z*.075));
    float warp=noise(float3(p.x*.16,8,p.z*.16));
    float phase=(p.x*.82+p.z*.38)*6.28318+warp*5;
    float ripple=sin(phase);
    float fade=1-smoothstep(22,70,distance(_WorldSpaceCameraPos,p));
    float height=ripple*.011*fade*(.4+.6*patch);
    float3 dx=ddx(p),dy=ddy(p),r1=cross(dy,n),r2=cross(n,dx);
    float det=dot(dx,r1);
    float3 grad=(r1*ddx(height)+r2*ddy(height))/max(abs(det),1e-5)*sign(det);
    n=normalize(n-grad*cover);
    half3 sand=lerp(half3(.29,.34,.33),half3(.48,.49,.43),patch);
    sand*=.91+.09*noise(p*18)+ripple*.018*fade;
    base=lerp(base,sand,cover);
    float geologicalY=-1.5+(p.y+1.5)/max(1,_DepthScale);
    float ambient=lerp(.13,.85,smoothstep(-49,-23,geologicalY));
    half3 color=base*SampleSH(n)*ambient;
    Light sun=GetMainLight(TransformWorldToShadowCoord(p));color+=Shade(sun,base,n,v)*lerp(.07,1,smoothstep(-52,-25,geologicalY));
    InputData inputData=(InputData)0;inputData.positionWS=p;inputData.normalizedScreenSpaceUV=GetNormalizedScreenSpaceUV(i.positionCS);
    #if defined(_ADDITIONAL_LIGHTS)
    uint count=GetAdditionalLightsCount();
    LIGHT_LOOP_BEGIN(count)
      Light l=GetAdditionalLight(lightIndex,p,half4(1,1,1,1));color+=Shade(l,base,n,v);
    LIGHT_LOOP_END
    #endif
    return half4(color,1);
   }
   ENDHLSL
  }
  UsePass "Universal Render Pipeline/Lit/ShadowCaster"
  UsePass "Universal Render Pipeline/Lit/DepthOnly"
  UsePass "Universal Render Pipeline/Lit/DepthNormals"
 }
}


