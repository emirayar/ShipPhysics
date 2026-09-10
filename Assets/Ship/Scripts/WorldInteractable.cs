using UnityEngine;
using UnityEngine.Events;

public class WorldInteractable : MonoBehaviour
{
    public string interactionLabel="Etkileşime geç";
    [Min(.1f)] public float interactionDistance=2.5f;
    public Renderer[] outlineRenderers;
    public Material outlineMaterial;
    public Material outlineMaskMaterial;
    public UnityEvent onInteract=new UnityEvent();
    Renderer[] outlines;
    public virtual string Label => interactionLabel;
    public virtual bool CanInteract(PlayerInteractor actor) => isActiveAndEnabled;
    public virtual void Interact(PlayerInteractor actor) => onInteract.Invoke();
    public virtual bool SupportsAdjustment => false;
    public virtual void Adjust(float steps) { }

    void Awake()
    {
        if(outlineRenderers==null) outlineRenderers=new Renderer[0];
        outlines=new Renderer[outlineRenderers.Length*9];
        for(int i=0;i<outlineRenderers.Length;i++)
        {
            var source=outlineRenderers[i];
            if(!source || !outlineMaterial || !outlineMaskMaterial) continue;
            var mesh=source.GetComponent<MeshFilter>();
            if(!mesh || !mesh.sharedMesh) continue;
            var obj=new GameObject("Interaction outline");
            obj.transform.SetParent(source.transform,false);
            obj.AddComponent<MeshFilter>().sharedMesh=mesh.sharedMesh;
            var renderer=obj.AddComponent<MeshRenderer>();
            var materials=new Material[mesh.sharedMesh.subMeshCount];
            for(int j=0;j<materials.Length;j++) materials[j]=outlineMaterial;
            renderer.sharedMaterials=materials;
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            renderer.receiveShadows=false;
            renderer.lightProbeUsage=UnityEngine.Rendering.LightProbeUsage.Off;
            renderer.enabled=false;
            outlines[i*9]=renderer;
            for(int direction=0;direction<8;direction++)
            {
                var shell=renderer;
                if(direction>0)
                {
                    var shellObject=new GameObject("Interaction outline edge");
                    shellObject.transform.SetParent(source.transform,false);
                    shellObject.AddComponent<MeshFilter>().sharedMesh=mesh.sharedMesh;
                    shell=shellObject.AddComponent<MeshRenderer>();
                    shell.sharedMaterials=materials;
                    shell.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
                    shell.receiveShadows=false;
                    shell.lightProbeUsage=UnityEngine.Rendering.LightProbeUsage.Off;
                    shell.enabled=false;
                }
                float angle=direction*Mathf.PI/4;
                var properties=new MaterialPropertyBlock();
                properties.SetVector("_OutlineDirection",new Vector4(Mathf.Cos(angle),Mathf.Sin(angle),0,0));
                shell.SetPropertyBlock(properties);
                outlines[i*9+direction]=shell;
            }
            var maskObject=new GameObject("Interaction outline mask");
            maskObject.transform.SetParent(source.transform,false);
            maskObject.AddComponent<MeshFilter>().sharedMesh=mesh.sharedMesh;
            var mask=maskObject.AddComponent<MeshRenderer>();
            var maskMaterials=new Material[materials.Length];
            for(int j=0;j<maskMaterials.Length;j++) maskMaterials[j]=outlineMaskMaterial;
            mask.sharedMaterials=maskMaterials;
            mask.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.Off;
            mask.receiveShadows=false;
            mask.lightProbeUsage=UnityEngine.Rendering.LightProbeUsage.Off;
            mask.enabled=false;outlines[i*9+8]=mask;
        }
    }
    public void SetHighlighted(bool value)
    {
        if(outlines==null) return;
        for(int i=0;i<outlines.Length;i++) if(outlines[i])
            outlines[i].enabled=value && outlineRenderers[i/9] && outlineRenderers[i/9].enabled;
    }
    void OnDisable() => SetHighlighted(false);
    void OnDestroy()
    {
        if(outlines==null) return;
        foreach(var outline in outlines) if(outline) Destroy(outline.gameObject);
    }
}
