using UnityEngine;

[DefaultExecutionOrder(400), ExecuteAlways, RequireComponent(typeof(MeshRenderer), typeof(MeshFilter))]
public sealed class OdysseyusOcean : MonoBehaviour
{
    [Min(0)] public float waveAmplitude = 0.18f;
    [Min(1)] public float wavelength = 38f;
    [Min(0)] public float waveSpeed = 0.65f;
    public float SeaLevel => transform.position.y;
    [Min(1)] public float waterDepth = 80f;
    [Min(0.001f)] public float visibilityDensity = 0.055f;
    public Transform dryInterior;
    public Vector3 dryCenter = new Vector3(0, -0.4f, 0);
    public Vector3 drySize = new Vector3(48, 6.35f, 11.2f);
    public bool IsDry(Vector3 p) => dryInterior && new Bounds(dryCenter, drySize).Contains(dryInterior.InverseTransformPoint(p));
    public bool IsWater(Vector3 p) => isActiveAndEnabled && !IsDry(p) && p.y < SampleHeight(p, Time.time) && p.y > SeaLevel - waterDepth;
    MaterialPropertyBlock properties;

    // Shared with the shader: future buoyancy uses this exact surface height.
    public float SampleHeight(Vector3 worldPosition, float time)
    {
        float k = 2f * Mathf.PI / Mathf.Max(1f, wavelength);
        float a = (worldPosition.x * 0.8f + worldPosition.z * 0.6f) * k + time * waveSpeed;
        float b = (worldPosition.x * -0.6f + worldPosition.z * 0.8f) * k * 1.7f + time * waveSpeed * 1.3f;
        return SeaLevel + waveAmplitude * (Mathf.Sin(a) + 0.45f * Mathf.Sin(b));
    }

    void OnEnable() => ApplySettings();
    void OnValidate() => ApplySettings();
    void LateUpdate() => ApplySettings();

    void ApplySettings()
    {
        if (properties == null) properties = new MaterialPropertyBlock();
        properties.SetFloat("_Amplitude", waveAmplitude);
        properties.SetFloat("_Wavelength", Mathf.Max(1f, wavelength));
        properties.SetFloat("_WaveSpeed", waveSpeed);
        properties.SetFloat("_OceanTime", Application.isPlaying ? Time.time : 0f);
        GetComponent<MeshRenderer>().SetPropertyBlock(properties);
        Shader.SetGlobalVector("_WaterParams", new Vector4(SeaLevel, waterDepth, visibilityDensity, 1));
        Shader.SetGlobalVector("_WaterWaves", new Vector4(waveAmplitude, Mathf.Max(1f, wavelength), waveSpeed, Application.isPlaying ? Time.time : 0f));
        Shader.SetGlobalMatrix("_WaterDryMatrix", dryInterior ? dryInterior.worldToLocalMatrix : Matrix4x4.identity);
        Shader.SetGlobalVector("_WaterDryMin", dryCenter - drySize * 0.5f);
        Shader.SetGlobalVector("_WaterDryMax", dryCenter + drySize * 0.5f);
        Shader.SetGlobalFloat("_WaterDryEnabled", dryInterior ? 1 : 0);
    }
    void OnDisable() => Shader.SetGlobalVector("_WaterParams", Vector4.zero);
}
