Shader "Odysseyus/Calm Ocean"
{
    Properties
    {
        _DeepColor ("Deep water", Color) = (0.025,0.11,0.14,1)
        _SkyColor ("Sky reflection", Color) = (0.38,0.53,0.62,1)
        _Amplitude ("Wave amplitude", Float) = 0.18
        _Wavelength ("Wavelength", Float) = 38
        _WaveSpeed ("Wave speed", Float) = 0.65
        _OceanTime ("Time", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-100" }
        Pass
        {
            Name "OceanForward"
            Tags { "LightMode"="UniversalForward" }
            Cull Off
            ZWrite Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareOpaqueTexture.hlsl"
            #include "OdysseyusWaterCommon.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float4 _DeepColor, _SkyColor;
                float _Amplitude, _Wavelength, _WaveSpeed, _OceanTime;
            CBUFFER_END
            struct Attributes { float4 positionOS : POSITION; };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; float fog : TEXCOORD1; };
            void Waves(float2 p, out float height, out float2 slope)
            {
                float k = 6.2831853 / max(1.0, _Wavelength);
                float a = dot(p,float2(.8,.6))*k + _OceanTime*_WaveSpeed;
                float b = dot(p,float2(-.6,.8))*k*1.7 + _OceanTime*_WaveSpeed*1.3;
                height = _Amplitude*(sin(a)+.45*sin(b));
                slope = _Amplitude*k*(cos(a)*float2(.8,.6)+.765*cos(b)*float2(-.6,.8));
            }
            Varyings Vert(Attributes input)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                float h; float2 slope; Waves(o.positionWS.xz,h,slope);
                o.positionWS.y += h;
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }
            half4 Frag(Varyings i) : SV_Target
            {
                if(WaterDry(i.positionWS)) discard;
                float h; float2 slope; Waves(i.positionWS.xz,h,slope);
                // Small ripples affect light only, not the buoyancy surface.
                float distanceToCamera = distance(_WorldSpaceCameraPos,i.positionWS);
                float rippleFade = 1-smoothstep(25,160,distanceToCamera);
                slope += .02*rippleFade*float2(sin(i.positionWS.x*1.7+_OceanTime),cos(i.positionWS.z*1.3-_OceanTime*.8));
                float3 n = normalize(float3(-slope.x,1,-slope.y));
                float3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                bool below = GetCameraPositionWS().y < WaterHeight(GetCameraPositionWS().xz);
                if(below) n=-n;
                Light sun = GetMainLight();
                float fresnel = .04 + .96*pow(1-saturate(dot(n,v)),5);
                float diffuse = .65+.35*saturate(dot(n,sun.direction));
                float2 uv=GetNormalizedScreenSpaceUV(i.positionCS);
                float2 refractUV=saturate(uv+n.xz*.009);
                float raw=SampleSceneDepth(refractUV);
                #if !UNITY_REVERSED_Z
                    raw=lerp(UNITY_NEAR_CLIP_VALUE,1,raw);
                #endif
                float3 behind=ComputeWorldSpacePosition(refractUV,raw,UNITY_MATRIX_I_VP);
                if(!below && behind.y>i.positionWS.y+.05) refractUV=uv;
                float3 background=SampleSceneColor(refractUV);
                float thickness=below?0:clamp(length(behind-i.positionWS),0,150);
                float3 transmitted=below?background:WaterTint(background,thickness,min(8,thickness*.25));
                float3 reflected=below?float3(.015,.10,.12):_SkyColor.rgb;
                float3 col = lerp(transmitted,reflected,fresnel);
                float3 halfDir = SafeNormalize(sun.direction+v);
                col += sun.color*pow(saturate(dot(n,halfDir)),180)*.55;
                col = lerp(col,_SkyColor.rgb,smoothstep(400,4000,distanceToCamera)*.75);
                return half4(MixFog(col,i.fog),1);
            }
            ENDHLSL
        }
    }
}
