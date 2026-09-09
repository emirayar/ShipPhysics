Shader "Odysseyus/Interaction Outline"
{
    Properties { _OutlineWidth("Width in pixels",Float)=3 _OutlineDirection("Screen direction",Vector)=(1,0,0,0) }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+50" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            Cull Off
            ZWrite Off
            ZTest LEqual
            Stencil { Ref 1 ReadMask 1 WriteMask 0 Comp NotEqual Pass Keep }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float _OutlineWidth;
            float4 _OutlineDirection;
            CBUFFER_END
            struct Attributes { float4 positionOS:POSITION; float3 normalOS:NORMAL; };
            struct Varyings { float4 positionCS:SV_POSITION; };
            Varyings Vert(Attributes v)
            {
                Varyings o;
                o.positionCS=TransformObjectToHClip(v.positionOS.xyz);
                float2 direction=_OutlineDirection.xy;
                o.positionCS.xy+=direction*(_OutlineWidth*2/_ScaledScreenParams.xy)*o.positionCS.w;
                return o;
            }
            half4 Frag(Varyings i):SV_Target { return half4(1,1,1,1); }
            ENDHLSL
        }
    }
}
