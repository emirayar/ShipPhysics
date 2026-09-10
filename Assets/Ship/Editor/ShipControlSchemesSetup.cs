using UnityEngine;
using UnityEditor;
using UnityEngine.InputSystem;
using System.IO;
public static class ShipControlSchemesSetup
{
 [MenuItem("Tools/Odysseyus/Setup Control Schemes")]
 public static void Setup() {
  if(Application.isPlaying)throw new System.Exception("Exit Play first.");
  const string path="Assets/Ship/OdysseyusControls.inputactions";
  var a=InputActionAsset.FromJson(File.ReadAllText(path));
  try {
   if(!a.controlSchemes.ToArray().ExistsScheme("KeyboardMouse"))a.AddControlScheme("KeyboardMouse").WithRequiredDevice("<Keyboard>").WithRequiredDevice("<Mouse>");
   if(!a.controlSchemes.ToArray().ExistsScheme("Gamepad"))a.AddControlScheme("Gamepad").WithRequiredDevice("<Gamepad>");
   foreach(var map in a.actionMaps)for(int i=0;i<map.bindings.Count;i++){
    var b=map.bindings[i];
    if((b.isComposite && b.groups!="Gamepad") || b.path.StartsWith("<Keyboard>") || b.path.StartsWith("<Mouse>")) {
     b.groups="KeyboardMouse";map.ChangeBinding(i).To(b);
    }
   }
   Bind(a,"Common/Look","<Gamepad>/rightStick");
   Bind(a,"Common/Interact","<Gamepad>/buttonWest");
   Bind(a,"Common/ReleaseCursor","<Gamepad>/start");
   Bind(a,"Player/Move","<Gamepad>/leftStick");
   Bind(a,"Player/Jump","<Gamepad>/buttonSouth");
   Bind(a,"Player/Sprint","<Gamepad>/leftStickPress");
   Bind(a,"Player/SwimUp","<Gamepad>/buttonSouth");
   Bind(a,"Player/SwimDown","<Gamepad>/buttonEast");
   Bind(a,"Helm/Throttle","<Gamepad>/leftStick/y");
   Bind(a,"Helm/Rudder","<Gamepad>/leftStick/x");
   Bind(a,"Helm/CenterRudder","<Gamepad>/buttonSouth");
   Bind(a,"Helm/ToggleCamera","<Gamepad>/buttonNorth");
   var zoom=a.FindAction("Helm/Zoom",true);
   bool exists=false;foreach(var b in zoom.bindings)if(b.path=="<Gamepad>/rightShoulder")exists=true;
   if(!exists)zoom.AddCompositeBinding("1DAxis").With("Negative","<Gamepad>/leftShoulder",groups:"Gamepad").With("Positive","<Gamepad>/rightShoulder",groups:"Gamepad");
   for(int i=0;i<zoom.bindings.Count-1;i++)if(zoom.bindings[i].isComposite && zoom.bindings[i+1].path.StartsWith("<Gamepad>")){var b=zoom.bindings[i];b.groups="Gamepad";zoom.ChangeBinding(i).To(b);}
   File.WriteAllText(path,a.ToJson());AssetDatabase.ImportAsset(path);
   Debug.Log("SCHEMES SETUP PASS");
  } finally {Object.DestroyImmediate(a);}
 }
 static void Bind(InputActionAsset a,string action,string path){
  var target=a.FindAction(action,true);foreach(var b in target.bindings)if(b.path==path)return;
  target.AddBinding(path,groups:"Gamepad");
 }
 static bool ExistsScheme(this InputControlScheme[] schemes,string name){foreach(var s in schemes)if(s.name==name)return true;return false;}
}