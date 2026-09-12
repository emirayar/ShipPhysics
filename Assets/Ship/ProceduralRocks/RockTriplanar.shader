Shader "Odysseyus/Procedural Rock Triplanar"
{
 Properties { _BaseMap("Rock colour + height",2D)="white"{} _BaseColor("Tint",Color)=(1,1,1,1) _Tiling("Texture repeats per metre",Float)=.65 _BumpStrength("Relief",Range(0,.2))=.055 _Smoothness("Smoothness",Range(0,1))=.15 _MacroVariation("Large scale variation",Range(0,1))=0 }
 SubShader
 {
  Tags {"RenderPipeline"="UniversalPipeline" "RenderType"="Opaque"}
  Pass
  {
   Name "ForwardLit" Tags {"LightMode"="UniversalForward"}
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
   TEXTURE2D(_BaseMap);SAMPLER(sampler_BaseMap);
   CBUFFER_START(UnityPerMaterial)
   float4 _BaseMap_ST;half4 _BaseColor;float _Tiling,_BumpStrength,_Smoothness,_MacroVariation;
   CBUFFER_END
   struct A{float4 positionOS:POSITION;float3 normalOS:NORMAL;UNITY_VERTEX_INPUT_INSTANCE_ID};
   struct V{float4 positionCS:SV_POSITION;float3 positionWS:TEXCOORD0;float3 normalWS:TEXCOORD1;UNITY_VERTEX_INPUT_INSTANCE_ID UNITY_VERTEX_OUTPUT_STEREO};
   V vert(A i){V o;UNITY_SETUP_INSTANCE_ID(i);UNITY_TRANSFER_INSTANCE_ID(i,o);UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);o.positionWS=TransformObjectToWorld(i.positionOS.xyz);o.positionCS=TransformWorldToHClip(o.positionWS);o.normalWS=TransformObjectToWorldNormal(i.normalOS);return o;}
   float H(float3 p){p=frac(p*.1031);p+=dot(p,p.yzx+33.33);return frac((p.x+p.y)*p.z);}
   float N(float3 p){float3 a=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(lerp(H(a),H(a+float3(1,0,0)),f.x),lerp(H(a+float3(0,1,0)),H(a+float3(1,1,0)),f.x),f.y),lerp(lerp(H(a+float3(0,0,1)),H(a+float3(1,0,1)),f.x),lerp(H(a+float3(0,1,1)),H(a+1),f.x),f.y),f.z);}
   half4 frag(V i):SV_Target
   {
    UNITY_SETUP_INSTANCE_ID(i);float3 n=normalize(i.normalWS),w=pow(abs(n),4);w/=max(dot(w,1),.001);float3 p=i.positionWS*_Tiling;
    float macro=N(i.positionWS*.13);p+=_MacroVariation*macro*float3(1.3,2.1,.7);
    half4 rock=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,p.zy)*w.x+SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,p.xz)*w.y+SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,p.xy)*w.z;
    float3 dx=ddx(i.positionWS),dy=ddy(i.positionWS),r1=cross(dy,n),r2=cross(n,dx);float det=dot(dx,r1);
    float3 grad=(r1*ddx(rock.a)+r2*ddy(rock.a))/max(abs(det),1e-5)*sign(det);
    n=normalize(n-_BumpStrength*grad);
    InputData input=(InputData)0;input.positionWS=i.positionWS;input.normalWS=n;input.viewDirectionWS=GetWorldSpaceNormalizeViewDir(i.positionWS);input.shadowCoord=TransformWorldToShadowCoord(i.positionWS);input.bakedGI=SampleSH(n);input.normalizedScreenSpaceUV=GetNormalizedScreenSpaceUV(i.positionCS);input.shadowMask=half4(1,1,1,1);
    SurfaceData surface=(SurfaceData)0;surface.albedo=rock.rgb*_BaseColor.rgb*lerp(1,.74+macro*.52,_MacroVariation);surface.alpha=1;surface.smoothness=_Smoothness;surface.normalTS=half3(0,0,1);surface.occlusion=1;
    return UniversalFragmentPBR(input,surface);
   }
   ENDHLSL
  }
  UsePass "Universal Render Pipeline/Lit/ShadowCaster"
  UsePass "Universal Render Pipeline/Lit/DepthOnly"
  UsePass "Universal Render Pipeline/Lit/DepthNormals"
 }
}
