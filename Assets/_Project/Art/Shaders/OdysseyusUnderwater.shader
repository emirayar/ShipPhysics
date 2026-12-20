Shader "Odysseyus/Underwater"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            ZTest Always ZWrite Off Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Fragment
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/Runtime/Utilities/Blit.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"
            #include "OdysseyusWaterCommon.hlsl"
            half4 Fragment(Varyings i):SV_Target
            {
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(i);
                float2 uv=i.texcoord;
                half4 source=SAMPLE_TEXTURE2D_X(_BlitTexture,sampler_LinearClamp,uv);
                float3 camera=GetCameraPositionWS();
                float depth=WaterHeight(camera.xz)-camera.y;
                if(_WaterParams.w<.5 || depth<-.08 || depth>_WaterParams.y || WaterDry(camera)) return source;
                float raw=SampleSceneDepth(uv);
                #if !UNITY_REVERSED_Z
                    raw=lerp(UNITY_NEAR_CLIP_VALUE,1,raw);
                #endif
                float3 end=ComputeWorldSpacePosition(uv,raw,UNITY_MATRIX_I_VP);
                float3 delta=end-camera;
                float len=min(length(delta),250);
                float3 dir=normalize(delta);
                // Only the underwater part of a ray looking through the surface is attenuated.
                if(dir.y>.001) len=min(len,max(0,depth)/dir.y);
                float amount=smoothstep(-.08,.12,depth);
                return half4(lerp(source.rgb,WaterTint(source.rgb,len,depth),amount),source.a);
            }
            ENDHLSL
        }
    }
}
