using UnityEngine;

[DisallowMultipleComponent, RequireComponent(typeof(AudioSource))]
public sealed class SonarContactAudio : MonoBehaviour
{
    public SonarSensor sensor;
    [Range(0,1)] public float volume = .18f;
    public int ReceivedContactCount { get; private set; }
    public int PlayedBeepCount { get; private set; }
    public int PendingBeeps => queued;
    AudioSource output;
    AudioClip tone;
    SonarSensor subscribed;
    int queued;
    float nextBeep;

    void OnEnable()
    {
        output = GetComponent<AudioSource>();
        output.playOnAwake = false; output.loop = false;
        output.spatialBlend = 1; output.minDistance = 1; output.maxDistance = 14;
        output.rolloffMode = AudioRolloffMode.Linear;
        output.dopplerLevel = 0;
        const int rate = 24000;
        var samples = new float[1920]; // 80 ms, soft attack/release, no clicking.
        for (int i=0;i<samples.Length;i++)
        {
            float t=i/(float)rate;
            float envelope=Mathf.Sin(Mathf.PI*i/(samples.Length-1));
            samples[i]=Mathf.Sin(2*Mathf.PI*1050*t)*envelope*envelope*.65f;
        }
        tone=AudioClip.Create("Sonar region detection - 1050Hz",samples.Length,1,rate,false);
        tone.SetData(samples,0);
        Subscribe();
    }
    void Subscribe()
    {
        if(subscribed==sensor)return;
        if(subscribed)subscribed.EchoReceived-=OnEcho;
        subscribed=sensor;
        if(subscribed)subscribed.EchoReceived+=OnEcho;
    }
    void OnEcho(SonarSensor.Echo echo)
    {
        if(!echo.neralit)return;
        ReceivedContactCount++;
        queued=Mathf.Min(queued+1,SonarSensor.MaximumEchoes);
    }
    void Update()
    {
        Subscribe();
        if(!sensor || !sensor.IsOnline){queued=0;output.Stop();return;}
        if(queued==0 || Time.time<nextBeep)return;
        output.PlayOneShot(tone,volume);queued--;PlayedBeepCount++;
        nextBeep=Time.time+.12f;
    }
    void OnDisable()
    {
        if(subscribed)subscribed.EchoReceived-=OnEcho;
        subscribed=null;queued=0;
        if(output)output.Stop();
        if(tone){if(Application.isPlaying)Destroy(tone);else DestroyImmediate(tone);}
    }
}
