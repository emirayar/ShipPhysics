Shader "Odysseyus/Sonar Display"
{
    Properties
    {
        _OverlayTex("Readout", 2D) = "black" {}
        _TerrainTex("Surface chart",2D)="black" {}
        _Brightness("Brightness", Range(.2,3)) = 1.2
        _SectorHalfAngle("Sector half angle", Float) = 1.0471976
        _PingRadius("Ping", Float) = -1
        _DisplayTime("Time", Float) = 0
        _Online("Online", Float) = 1
        _FullCircle("360 mode",Float)=1
        _Powered("Power",Float)=1
        _Zoom("Zoom",Float)=1
        _Pan("View center",Vector)=(0,0,0,0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Name "SonarScreen"
            Tags { "LightMode"="SRPDefaultUnlit" }
            Cull Back ZWrite On
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma target 3.5
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_OverlayTex); SAMPLER(sampler_OverlayTex);
            TEXTURE2D(_TerrainTex); SAMPLER(sampler_TerrainTex);
            CBUFFER_START(UnityPerMaterial)
                float _Brightness, _SectorHalfAngle, _PingRadius, _DisplayTime, _Online;
                float _EchoCount;
                float _HasTerrain;
                float4 _TerrainBounds, _ChartOrigin, _ChartAxes;
                float _FullCircle, _Powered, _Zoom;
                float4 _Pan;
                float4 _Echoes[32];
            CBUFFER_END
            struct Attributes { float4 positionOS : POSITION; float2 uv : TEXCOORD0; };
            struct Varyings { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; };
            Varyings Vert(Attributes input)
            {
                Varyings o; o.positionCS=TransformObjectToHClip(input.positionOS.xyz); o.uv=input.uv; return o;
            }
            float Line(float distance, float width)
            { return 1-smoothstep(width,width+max(fwidth(distance),.0006),abs(distance)); }
            half4 Frag(Varyings input) : SV_Target
            {
                float2 uv=input.uv;
                if(_Powered<.5)return half4(.001,.003,.002,1);
                float chartScale=lerp(.70,.34,_FullCircle);
                float2 origin=float2(.5,lerp(.17,.50,_FullCircle));
                float2 p=((uv-origin)*float2(1.333333,1)/chartScale/max(1,_Zoom)+_Pan.xy)*.70;
                float radius=length(p), normalizedRadius=radius/.70;
                float angle=atan2(p.x,p.y);
                float viewport=step(.145,uv.y)*step(uv.y,.875)*step(.018,uv.x)*step(uv.x,.982);
                float sector=_FullCircle>.5?1:(1-smoothstep(_SectorHalfAngle,_SectorHalfAngle+.006,abs(angle)))*step(0,p.y);
                float mask=(1-smoothstep(.70,.703,radius))*sector*viewport;
                float rings=Line(frac(normalizedRadius*4+.5)-.5,.007);
                float spokes=Line(sin(angle*6)*radius,.0008);
                float edge=Line(radius-.70,.0016)+(_FullCircle>.5?0:Line((abs(angle)-_SectorHalfAngle)*radius,.001));
                float grid=(rings*.16+spokes*.08+edge*.25)*mask;
                float2 world=_ChartOrigin.xy+(_ChartAxes.xy*p.x+_ChartAxes.zw*p.y)/.70*_ChartOrigin.z;
                float2 terrainUV=(world-_TerrainBounds.xy)/(2*max(1,_TerrainBounds.z))+.5;
                float4 terrain=SAMPLE_TEXTURE2D(_TerrainTex,sampler_TerrainTex,terrainUV);
                float valid=_HasTerrain*terrain.b*step(0,terrainUV.x)*step(terrainUV.x,1)*step(0,terrainUV.y)*step(terrainUV.y,1)*step(terrain.r,_TerrainBounds.w);
                float contour=Line(frac(terrain.r/25+.5)-.5,.035);
                float terrainLight=valid*mask*((.12+.20*(1-saturate(terrain.r/max(1,_TerrainBounds.w))))*terrain.g+contour*.16);
                float beam=0;
                if(_PingRadius>=0 && _Online>.5)
                {
                    float behind=_PingRadius-normalizedRadius;
                    beam=Line(normalizedRadius-_PingRadius,.003)*.85;
                    beam+=exp(-max(0,behind)*28)*step(0,behind)*.14;
                    beam*=mask;
                }
                float echoes=0;
                float mineralEchoes=0;
                [loop] for(int i=0;i<(int)_EchoCount && i<32;i++)
                {
                    float2 delta=p-_Echoes[i].xy*.70;
                    // Soft acoustic return rather than a crisp radar target icon.
                    float core=exp(-dot(delta*float2(90,130),delta*float2(90,130)));
                    float halo=exp(-dot(delta*40,delta*40))*.22;
                    if(_Echoes[i].w>.5) mineralEchoes+=(core+halo)*_Echoes[i].z;
                    else echoes+=(core+halo)*_Echoes[i].z;
                }
                float rim=Line(uv.y-.901,.001)+Line(uv.y-.112,.001);
                float boat=(Line(p.x,.002)*step(0,p.y)*step(p.y,.025)+Line(p.y,.0015)*step(abs(p.x),.008))*viewport;
                float ticks=Line(radius-.69,.006)*step(.91,cos(angle*72))*mask*.25;
                float grain=frac(sin(dot(floor(uv*float2(512,384)),float2(12.9898,78.233))+floor(_DisplayTime*12))*43758.5453);
                float scan=.94+.06*sin(uv.y*384*3.14159265);
                float vignette=saturate(1-dot((uv-.5)*.85,(uv-.5)*.85));
                float readout=SAMPLE_TEXTURE2D(_OverlayTex,sampler_OverlayTex,uv).r;
                float luminance=(terrainLight+grid+beam+echoes*mask+ticks+boat*.8+rim*.18+readout*.82)*scan;
                float3 color=float3(.003,.013,.011)+float3(.13,.9,.58)*luminance;
                color+=float3(.012,.029,.021)*(grain-.35)*mask;
                // Red mineral phosphor replaces the green underneath at the contact core.
                float mineral=saturate(mineralEchoes*mask*scan*1.5);
                color=lerp(color,float3(1.15,.008,.005),mineral);
                return half4(max(0,color)*vignette*_Brightness,1);
            }
            ENDHLSL
        }
    }
}
