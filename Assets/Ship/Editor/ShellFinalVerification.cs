using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;

public static class ShellFinalVerification
{
    [InitializeOnLoadMethod]
    static void Queue()
    {
        if(SessionState.GetBool("OdysseyusShellFinalVerification_v1",false))return;
        EditorApplication.delayCall+=Run;
    }
    static void Run()
    {
        if(EditorApplication.isCompiling||EditorApplication.isUpdating){EditorApplication.delayCall+=Run;return;}
        SessionState.SetBool("OdysseyusShellFinalVerification_v1",true);
        try
        {
            if(SceneManager.GetActiveScene().path!="Assets/Scenes/Odysseyus_UnderwaterMap_v02.unity"||!GameObject.Find("10 Mineral crust shells"))throw new Exception("v02 shell scene is not active; no scene was changed.");
            CorallineShellBuilder.VerifyShells();
            UpperShelfLifeGenerator.Verify();
            File.WriteAllText("MapPreviews/UpperShelfLife/FinalVerification.txt","PASS: shell topology and live-scene validation completed. Active scene: "+SceneManager.GetActiveScene().path);
        }
        catch(Exception e){File.WriteAllText("MapPreviews/UpperShelfLife/FinalVerification.txt",e.ToString());}
    }
}
