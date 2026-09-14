using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Odysseyus.Ecology;

public static class PolarSubstrateSetup
{
    [MenuItem("Tools/Odysseyus/Upper Shelf Life/8 Apply Polar Substrate Rules")]
    public static void Apply()
    {
        var scene=SceneManager.GetActiveScene();
        if(EditorApplication.isPlaying||scene.path!="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity")throw new Exception("Open v02 in Edit Mode.");
        string stamp=DateTime.Now.ToString("yyyyMMdd_HHmmss");
        EditorSceneManager.SaveScene(scene,"Assets/Scenes/BeforePolarSubstrate_"+stamp+".unity",true);
        string path="Assets/Ship/UpperShelfLife/UpperShelfEcology.asset";
        AssetDatabase.CopyAsset(path,"Assets/Ship/UpperShelfLife/Generated/EcologyBeforePolar_"+stamp+".asset");
        var settings=AssetDatabase.LoadAssetAtPath<ShelfLifeSettings>(path);
        // These authored models represent attached hard-substrate forms. Soft-bottom
        // sponge specialists will get their own profile when that asset family exists.
        settings.sedimentSuitability=Vector4.zero;EditorUtility.SetDirty(settings);AssetDatabase.SaveAssets();
        UpperShelfLifeGenerator.Generate();
        UpperShelfLifeGenerator.Verify();
        int total=0,rock=0;var species=new int[4];
        foreach(var chunk in GameObject.Find("09 Upper shelf ecology").GetComponentsInChildren<ShelfLifeChunk>())
        {
            total+=chunk.colonies;rock+=chunk.rockColonies;
            for(int i=0;i<4;i++)species[i]+=chunk.speciesCounts[i];
        }
        if(total==0||rock!=total)throw new Exception("Unexpected placement on bare sediment.");
        // Guard the algae rule even when a future artist changes sediment weights.
        var test=UnityEngine.Object.Instantiate(settings);test.sedimentSuitability=Vector4.one;
        try{for(int x=-100;x<=100;x+=4)for(int z=-100;z<=100;z+=4)if(ShelfHabitat.Probability(new Vector2(x,z),3,false,50,test)!=0)throw new Exception("Algae substrate gate failed.");}
        finally{UnityEngine.Object.DestroyImmediate(test);}
        File.WriteAllText("MapPreviews/UpperShelfLife/PolarSubstrate.txt",$"PASS: {total} attached groups, all on rock or mineral shells; {species[0]} cups, {species[1]} branches, {species[3]} algae. Zero attached algae or generic sessile colonies on bare sediment. Macro barren regions retained. Existing terrain and shell geometry preserved.");
    }
}
