using UnityEngine;
using UnityEditor;
using UnityEngine.InputSystem;
using UnityEditor.SceneManagement;
using System.IO;
public static class ShipInputSetup
{
 public const string Path="Assets/Ship/OdysseyusControls.inputactions";
 [MenuItem("Tools/Odysseyus/Setup Input Actions")]
 public static void Setup()
 {
  if(Application.isPlaying)throw new System.Exception("Exit Play first.");
  if(!File.Exists(Path)) {
   var a=ScriptableObject.CreateInstance<InputActionAsset>();a.name="OdysseyusControls";
   var common=a.AddActionMap("Common");
   common.AddAction("Look",InputActionType.Value,"<Mouse>/delta",expectedControlLayout:"Vector2");
   Button(common,"Interact","<Keyboard>/e");Button(common,"ReleaseCursor","<Keyboard>/escape");
   Button(common,"Resume","<Mouse>/leftButton");Button(common,"ResetPlayer","<Keyboard>/r");Button(common,"DiveTest","<Keyboard>/f6");
   var p=a.AddActionMap("Player");
   p.AddAction("Move",InputActionType.Value,expectedControlLayout:"Vector2").AddCompositeBinding("2DVector").With("Up","<Keyboard>/w").With("Down","<Keyboard>/s").With("Left","<Keyboard>/a").With("Right","<Keyboard>/d");
   Button(p,"Jump","<Keyboard>/space");Button(p,"Sprint","<Keyboard>/leftShift");
   Button(p,"SwimUp","<Keyboard>/space");Button(p,"SwimDown","<Keyboard>/leftCtrl");
   var h=a.AddActionMap("Helm");
   h.AddAction("Throttle",InputActionType.Value,expectedControlLayout:"Axis").AddCompositeBinding("1DAxis").With("Negative","<Keyboard>/s").With("Positive","<Keyboard>/w");
   h.AddAction("Rudder",InputActionType.Value,expectedControlLayout:"Axis").AddCompositeBinding("1DAxis").With("Negative","<Keyboard>/a").With("Positive","<Keyboard>/d");
   Button(h,"CenterRudder","<Keyboard>/space");Button(h,"ToggleCamera","<Keyboard>/tab");
   h.AddAction("Zoom",InputActionType.Value,"<Mouse>/scroll/y",expectedControlLayout:"Axis");
   File.WriteAllText(Path,a.ToJson());Object.DestroyImmediate(a);AssetDatabase.ImportAsset(Path);
  }
  var player=Object.FindFirstObjectByType<ShipWalkthroughController>();
  var input=player.GetComponent<ShipInput>();if(!input)input=Undo.AddComponent<ShipInput>(player.gameObject);
  Undo.RecordObject(input,"Assign Input Actions");input.actions=AssetDatabase.LoadAssetAtPath<InputActionAsset>(Path);
  EditorUtility.SetDirty(input);EditorSceneManager.MarkSceneDirty(player.gameObject.scene);EditorSceneManager.SaveScene(player.gameObject.scene);
  Debug.Log("INPUT SETUP PASS: "+input.actions.name);
 }
 static void Button(InputActionMap map,string name,string binding){map.AddAction(name,InputActionType.Button,binding);}
}