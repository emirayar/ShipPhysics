using System;
using UnityEngine;

[ExecuteAlways, DisallowMultipleComponent]
public sealed class SonarScreen : MonoBehaviour
{
    public SonarSensor sensor;
    public Renderer screenRenderer;
    public SonarBathymetry bathymetry;
    Vector3 chartOrigin, chartForward, chartRight;
    [Range(.2f, 3)] public float brightness = 1.2f;
    [Range(1,4)] public float zoom = 1;
    public Vector2 pan;
    public bool Held { get; private set; }
    int sampleCount, sampleHeading;
    float samplePhase=-1, sampleTime;
    public void AdjustZoom(float steps) { zoom=Mathf.Clamp(zoom*Mathf.Pow(2,steps*.25f),1,4); lastReadout=null; }
    public void AdjustPan(Vector2 steps) { pan=Vector2.Min(Vector2.one*.75f,Vector2.Max(-Vector2.one*.75f,pan+steps*.05f)); lastReadout=null; }
    public void CenterView() { pan=Vector2.zero;zoom=1;lastReadout=null; }
    public void SetHold(bool value)
    {
        if(value&&!Held)RefreshDisplay(Application.isPlaying?Time.time:0);
        Held=value;lastReadout=null;
    }
    MaterialPropertyBlock properties;
    Texture2D overlay;
    readonly Vector4[] contacts = new Vector4[SonarSensor.MaximumEchoes];
    readonly Color32[] pixels = new Color32[512 * 384];
    string lastReadout;
    float nextReadout;

    void OnEnable() => RefreshDisplay(Application.isPlaying ? Time.time : 0);
    void Update() => RefreshDisplay(Application.isPlaying ? Time.time : 0);

    public void RefreshDisplay(float now)
    {
        if (!sensor || !screenRenderer) return;
        if (properties == null) properties = new MaterialPropertyBlock();
        if (!overlay)
        {
            overlay = new Texture2D(512, 384, TextureFormat.RGBA32, false, true) {
                name = "Sonar readout", filterMode = FilterMode.Bilinear,
                wrapMode = TextureWrapMode.Clamp, hideFlags = HideFlags.HideAndDontSave
            };
            lastReadout = null;
        }
        int count = 0;
        float safeRange = Mathf.Max(1, sensor.range);
        if(!Held) {
        chartOrigin=sensor.Origin;chartForward=sensor.Forward;chartRight=sensor.Right;
        foreach (var echo in sensor.Echoes)
        {
            Vector3 delta = echo.position - sensor.Origin;
            float distance = delta.magnitude;
            float angle = Mathf.Atan2(Vector3.Dot(delta, sensor.Right), Vector3.Dot(delta, sensor.Forward));
            if (distance > safeRange || Mathf.Abs(angle * Mathf.Rad2Deg) > sensor.HalfAngle) continue;
            float strength = echo.strength * sensor.gain * Mathf.Exp(-3 * Mathf.Max(0, now - echo.receivedAt) / Mathf.Max(.1f, sensor.persistence));
            contacts[count++] = new Vector4(Mathf.Sin(angle) * distance / safeRange,
                Mathf.Cos(angle) * distance / safeRange, strength, 0);
            if (count == contacts.Length) break;
        }
        sampleCount=count;
        samplePhase=sensor.IsOnline&&sensor.PingCount>0?(now-sensor.LastPingTime)/sensor.LastRoundTripSeconds:-1;
        sampleHeading=Mathf.RoundToInt(Mathf.Repeat(Mathf.Atan2(sensor.Forward.x,sensor.Forward.z)*Mathf.Rad2Deg,360))%360;
        sampleTime=now;
        }
        count=sampleCount;
        bool online = sensor.IsOnline;
        float phase = samplePhase;
        if (now >= nextReadout || !Application.isPlaying || lastReadout == null)
        {
            int heading = sampleHeading;
            string state = !online ? "OFFLINE" : Held ? "HOLD / SNAPSHOT" : sensor.PingCount == 0 ? "READY" : phase < 1 ? "RECEIVING" : "LISTENING";
            string readout = state + sensor.range + ":" + count + ":" + heading + ":" + sensor.fullCircle+":"+zoom+":"+pan;
            if (readout != lastReadout)
            {
                Array.Clear(pixels, 0, pixels.Length);
                Text(sensor.fullCircle?"SR-01 / 360 SONAR":"SR-01 / FWD SONAR", 18, 354, 2, 215);
                Text(online ? "ACTIVE" : "STANDBY", 408, 356, 1, 195);
                Text(state, 18, 331, 1, 150);
                Text(bathymetry ? "BATHY / ECHO" : count == 0 ? "NO RETURNS" : "RETURNS", 394, 331, 1, 150);
                Text("VIEW " + Mathf.RoundToInt(sensor.range/zoom) + "M", 18, 17, 2, 215);
                Text("ECHO " + count.ToString("00"), 212, 17, 2, 195);
                Text("HDG " + heading.ToString("000"), 382, 17, 2, 195);
                Text("RANGE "+Mathf.RoundToInt(sensor.range)+"M",18,49,1,140);
                if(bathymetry)Text("DEPTH "+Mathf.RoundToInt(bathymetry.maximumDepth)+"M",212,49,1,140);
                Text("ZOOM "+zoom.ToString("0.0",System.Globalization.CultureInfo.InvariantCulture)+"X",394,49,1,140);
                if(sensor.fullCircle) {Text("PORT",20,192,1,130);Text("STBD",468,192,1,130);}
                for (int i = 1; i <= 4; i++)
                {
                    float chartScale=sensor.fullCircle?.34f:.70f;
                    float ux=.5f-pan.x*chartScale*zoom/1.333333f;
                    float uy=(sensor.fullCircle?.50f:.17f)+(i/4f-pan.y)*chartScale*zoom;
                    if(ux>.05f&&ux<.90f&&uy>.2f&&uy<.84f)Text(Mathf.RoundToInt(sensor.range*i/4f).ToString(),Mathf.RoundToInt(ux*512)+6,Mathf.RoundToInt(uy*384),1,110);
                }
                overlay.SetPixels32(pixels); overlay.Apply(false, false); lastReadout = readout;
            }
            nextReadout = now + .2f;
        }
        screenRenderer.GetPropertyBlock(properties);
        bool chart=bathymetry && bathymetry.Map;
        properties.SetFloat("_HasTerrain",chart?1:0);
        if(chart)
        {
            properties.SetTexture("_TerrainTex",bathymetry.Map);
            properties.SetVector("_TerrainBounds",new Vector4(bathymetry.MapCenter.x,bathymetry.MapCenter.z,bathymetry.MapRange,bathymetry.maximumDepth));
            properties.SetVector("_ChartOrigin",new Vector4(chartOrigin.x,chartOrigin.z,sensor.range,0));
            properties.SetVector("_ChartAxes",new Vector4(chartRight.x,chartRight.z,chartForward.x,chartForward.z));
        }
        properties.SetTexture("_OverlayTex", overlay);
        properties.SetVectorArray("_Echoes", contacts);
        properties.SetFloat("_EchoCount", count);
        properties.SetFloat("_PingRadius", phase >= 0 && phase <= 1 ? phase : -1);
        properties.SetFloat("_SectorHalfAngle", sensor.HalfAngle * Mathf.Deg2Rad);
        properties.SetFloat("_FullCircle",sensor.fullCircle?1:0);
        properties.SetFloat("_Powered",sensor.powered?1:0);
        properties.SetFloat("_Zoom",Mathf.Clamp(zoom,1,4));
        properties.SetVector("_Pan",new Vector4(pan.x,pan.y,0,0));
        properties.SetFloat("_DisplayTime", sampleTime);
        properties.SetFloat("_Brightness", brightness);
        properties.SetFloat("_Online", online ? 1 : 0);
        screenRenderer.SetPropertyBlock(properties);
    }

    // Tiny fixed-width instrument lettering. No font assets, canvas, or extra cameras.
    const string Alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-./:+ ";
    static readonly string[] Glyphs = {
        "7E1111117E","7F49494936","3E41414122","7F4141221C","7F49494941","7F09090901",
        "3E41495132","7F0808087F","00417F4100","2040413F01","7F08142241","7F40404040",
        "7F020C027F","7F0408107F","3E4141413E","7F09090906","3E4151215E","7F09192946",
        "4649494931","01017F0101","3F4040403F","1F2040201F","3F4038403F","6314081463",
        "0708700807","6151494543","3E5149453E","00427F4000","4261514946","2141454B31",
        "1814127F10","2745454539","3C4A494930","0171090503","3649494936","064949291E",
        "0808080808","0060600000","2010080402","0036360000","08083E0808","0000000000"
    };
    void Text(string text, int x, int y, int scale, byte intensity)
    {
        foreach (char ch in text)
        {
            int index = Alphabet.IndexOf(ch);
            if (index >= 0)
                for (int col = 0; col < 5; col++)
                {
                    int bits = Convert.ToInt32(Glyphs[index].Substring(col * 2, 2), 16);
                    for (int row = 0; row < 7; row++)
                        if ((bits & (1 << row)) != 0)
                            for (int sx = 0; sx < scale; sx++)
                                for (int sy = 0; sy < scale; sy++)
                                {
                                    int px = x + col * scale + sx, py = y + (6 - row) * scale + sy;
                                    if (px >= 0 && px < 512 && py >= 0 && py < 384)
                                        pixels[py * 512 + px] = new Color32(intensity, intensity, intensity, 255);
                                }
                }
            x += 6 * scale;
        }
    }

    void OnDisable()
    {
        if (screenRenderer) screenRenderer.SetPropertyBlock(null);
        if (overlay) { if (Application.isPlaying) Destroy(overlay); else DestroyImmediate(overlay); }
        overlay = null; lastReadout = null;
    }
}
