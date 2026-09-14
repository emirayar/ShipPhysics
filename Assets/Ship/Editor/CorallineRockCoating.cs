using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Odysseyus.Ecology;

public static class CorallineRockCoating
{
    public static void Verify()
    {
        int coated=0;
        foreach(var lod in GameObject.Find("07 Procedural rock landscape").GetComponentsInChildren<LODGroup>())
        {
            Material expected=null;
            foreach(var renderer in lod.GetComponentsInChildren<MeshRenderer>())
            {
                var m=renderer.sharedMaterial;bool crust=m.shader.name=="Odysseyus/Rock With Coralline Crust";
                if(lod.transform.position.y<=-110&&crust)throw new Exception("Lower rock unexpectedly coated.");
                if(lod.transform.position.y>-110)
                {
                    if(!crust||ShaderUtil.ShaderHasError(m.shader))throw new Exception("Missing or invalid upper-rock crust shader.");
                    if(expected&&m.GetFloat("_CrustSeed")!=expected.GetFloat("_CrustSeed"))throw new Exception("Rock LODs use different habitat seeds.");expected=m;coated++;
                }
            }
        }
        if(coated==0)throw new Exception("No coated upper rocks.");
        var ecology=GameObject.Find("09 Upper shelf ecology");
        foreach(var r in ecology.GetComponentsInChildren<MeshRenderer>())if(r.name.Contains("Crust")||r.name.Contains("DustyRose"))throw new Exception("Detached crust mesh remains.");
    }
    public static int Apply(ShelfLifeSettings settings)
    {
        var shader=Shader.Find("Odysseyus/Rock With Coralline Crust");
        if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("Coralline rock shader is invalid.");
        var root=GameObject.Find("07 Procedural rock landscape");
        var remap=new Dictionary<Material,Material>();int count=0;
        foreach(var lod in root.GetComponentsInChildren<LODGroup>())
        {
            if(lod.transform.position.y<=-110)continue;
            foreach(var renderer in lod.GetComponentsInChildren<MeshRenderer>())
            {
                var original=renderer.sharedMaterial;
                if(!remap.TryGetValue(original,out var material))
                {
                    if(original.shader==shader)material=original;
                    else
                    {
                        string path="Assets/Ship/UpperShelfLife/Materials/Coralline_"+AssetDatabase.AssetPathToGUID(AssetDatabase.GetAssetPath(original))+".mat";
                        material=AssetDatabase.LoadAssetAtPath<Material>(path);
                        if(!material){material=new Material(original){name="Coralline on "+original.name,shader=shader};AssetDatabase.CreateAsset(material,path);}
                    }
                    bool solidShells=GameObject.Find("10 Mineral crust shells");
                    material.SetFloat("_CrustStrength",solidShells?0:Mathf.Max(0,settings.speciesDensity.z));
                    if(solidShells){material.SetFloat("_UseRestPosition",0);material.SetFloat("_CrustRelief",0);material.SetFloat("_CrustGrain",0);}
                    material.SetFloat("_CrustSeed",settings.seed);material.SetFloat("_RegionScale",settings.regionScale);
                    material.SetFloat("_PatchScale",settings.patchScale);material.SetFloat("_BarrenThreshold",settings.barrenThreshold);material.SetFloat("_LifeDensity",settings.density);
                    material.SetColor("_CrustColor",new Color(.62f,.43f,.47f,1));
                    EditorUtility.SetDirty(material);remap.Add(original,material);
                }
                renderer.sharedMaterial=material;count++;
            }
        }
        return count;
    }
}

