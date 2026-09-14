Shader "Odysseyus/Rock With Coralline Crust"
{
 Properties { _UseRestPosition("Baked geometric crust",Float)=0  _CrustRelief("Crust apparent thickness (metres)",Range(0,.06))=.022 _CrustGrain("Crust mineral relief (metres)",Range(0,.02))=.006  _CrustStrength("Crust abundance",Float)=1 _CrustSeed("Habitat seed",Float)=73129 _RegionScale("Habitat region metres",Float)=105 _PatchScale("Habitat patch metres",Float)=17 _BarrenThreshold("Barren threshold",Float)=.4 _LifeDensity("Habitat density",Float)=.65 _CrustColor("Dusty living crust",Color)=(.31,.17,.19,1)  _BaseMap("Rock colour + height",2D)="white"{} _BaseColor("Tint",Color)=(1,1,1,1) _Tiling("Texture repeats per metre",Float)=.65 _BumpStrength("Relief",Range(0,.2))=.055 _Smoothness("Smoothness",Range(0,1))=.15 _MacroVariation("Large scale variation",Range(0,1))=0 }
 SubShader
 {
  Tags {"RenderPipeline"="UniversalPipeline" "RenderType"="Opaque"}
  Pass
  {
   Name "ForwardLit" Tags {"LightMode"="UniversalForward"}
   HLSLPROGRAM
   #pragma target 3.5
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
   float4 _BaseMap_ST;half4 _BaseColor;float _Tiling,_BumpStrength,_Smoothness,_MacroVariation; float _UseRestPosition; float _CrustRelief,_CrustGrain; float _CrustStrength,_CrustSeed,_RegionScale,_PatchScale,_BarrenThreshold,_LifeDensity; half4 _CrustColor;
   CBUFFER_END
   struct A{float4 positionOS:POSITION;float3 normalOS:NORMAL;float3 restWS:TEXCOORD2;UNITY_VERTEX_INPUT_INSTANCE_ID};
   struct V{float4 positionCS:SV_POSITION;float3 positionWS:TEXCOORD0;float3 normalWS:TEXCOORD1;float3 restWS:TEXCOORD2;UNITY_VERTEX_INPUT_INSTANCE_ID UNITY_VERTEX_OUTPUT_STEREO};
   V vert(A i){V o;UNITY_SETUP_INSTANCE_ID(i);UNITY_TRANSFER_INSTANCE_ID(i,o);UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);o.positionWS=TransformObjectToWorld(i.positionOS.xyz);o.positionCS=TransformWorldToHClip(o.positionWS);o.normalWS=TransformObjectToWorldNormal(i.normalOS);o.restWS=lerp(o.positionWS,i.restWS,_UseRestPosition);return o;}
   float H(float3 p){p=frac(p*.1031);p+=dot(p,p.yzx+33.33);return frac((p.x+p.y)*p.z);}
   float N(float3 p){float3 a=floor(p),f=frac(p);f=f*f*(3-2*f);return lerp(lerp(lerp(H(a),H(a+float3(1,0,0)),f.x),lerp(H(a+float3(0,1,0)),H(a+float3(1,1,0)),f.x),f.y),lerp(lerp(H(a+float3(0,0,1)),H(a+float3(1,0,1)),f.x),lerp(H(a+float3(0,1,1)),H(a+1),f.x),f.y),f.z);}
   float EH(int2 p,uint salt){uint h=(uint)p.x*374761393u+(uint)p.y*668265263u+(uint)_CrustSeed*2246822519u+salt*3266489917u;h=(h^(h>>13))*1274126177u;h=h^(h>>16);return (h&0xffffffu)/16777216.0;}
   float EN(float2 p,uint salt){int2 a=(int2)floor(p);float2 f=frac(p);f=f*f*(3-2*f);return lerp(lerp(EH(a,salt),EH(a+int2(1,0),salt),f.x),lerp(EH(a+int2(0,1),salt),EH(a+int2(1,1),salt),f.x),f.y);}
   float Coverage(float3 p,float3 normal)
   {
    float region=EN(p.xz/_RegionScale,11u),patch=EN(p.xz/_PatchScale,32u);
    float habitat=smoothstep(_BarrenThreshold,.77,region)*smoothstep(.30,.76,patch)*_LifeDensity*_CrustStrength;
    float3 q=p*.8+float3(N(p*.43),N(p*.43+31),N(p*.43+67))*2.2;
    float growth=N(q)*.54+N(q*2.7)*.29+N(q*8.1)*.17;
    float cover=smoothstep(.59-habitat*.26,.64-habitat*.26,growth);
    return cover*smoothstep(.008,.085,habitat)*smoothstep(.18,.48,normal.y)*smoothstep(-101.5,-96,p.y)*(1-smoothstep(-12,-9,p.y));
   }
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
    float coverage=Coverage(i.restWS,normalize(i.normalWS));
    float grain=N(i.positionWS*28),chalk=N(i.positionWS*4.7+19);
    half3 crust=_CrustColor.rgb*(.92+chalk*.16);
    crust*=.95+grain*.10;
    surface.albedo=lerp(surface.albedo,crust,coverage*.82);
    surface.smoothness=lerp(surface.smoothness,.10,coverage);
    // A raised, eroded mineral layer: edge shoulder plus uneven interior platelets.
    // Surface-gradient bump affects lighting, not the mesh silhouette or collision.
    float platelets=smoothstep(.28,.74,N(i.positionWS*11+7));
    float height=coverage*(_CrustRelief+_CrustGrain*(platelets*.65+grain*.35));
    height+=coverage*(1-coverage)*_CrustRelief*.45;
    float3 crustGradient=(r1*ddx(height)+r2*ddy(height))/max(abs(det),1e-5)*sign(det);
    float3 crustNormal=normalize(n-crustGradient);
    input.normalWS=crustNormal;input.bakedGI=SampleSH(crustNormal);
    surface.occlusion=lerp(1,.88+.12*platelets,coverage);
    surface.albedo*=lerp(1,.94+.08*platelets,coverage);
    return UniversalFragmentPBR(input,surface);
   }
   ENDHLSL
  }
  UsePass "Universal Render Pipeline/Lit/ShadowCaster"
  UsePass "Universal Render Pipeline/Lit/DepthOnly"
  UsePass "Universal Render Pipeline/Lit/DepthNormals"
 }
}




