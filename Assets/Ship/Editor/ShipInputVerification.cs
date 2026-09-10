using UnityEngine;
using UnityEditor;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
public static class ShipInputVerification
{
 [MenuItem("Tools/Odysseyus/Test Input Actions")]
 public static void Test()
 {
  if(!Application.isPlaying)throw new System.Exception("Play required");
  var p=Object.FindFirstObjectByType<ShipWalkthroughController>();
  var c=p.Controls;var a=c.RuntimeActions;
  var keyboard=InputSystem.AddDevice<Keyboard>("OdysseyusTestKeyboard");
  var mouse=InputSystem.AddDevice<Mouse>("OdysseyusTestMouse");
  int checks=0;
  System.Action<bool,string> check=(ok,label)=>{if(!ok)throw new System.Exception("INPUT FAIL: "+label);checks++;};
  System.Action<Key[]> keys=pressed=>{InputSystem.QueueStateEvent(keyboard,new KeyboardState(pressed));InputSystem.Update();};
  try {
   a.devices=new InputDevice[]{keyboard,mouse};c.SetHelming(false);
   keys(new[]{Key.W,Key.D});check(Vector2.Distance(c.Move.ReadValue<Vector2>(),new Vector2(1,1).normalized)<.01f,"W+D normalized");
   keys(new[]{Key.S,Key.A});check(c.Move.ReadValue<Vector2>().x<0 && c.Move.ReadValue<Vector2>().y<0,"S+A");
   keys(new Key[0]);check(c.Move.ReadValue<Vector2>()==Vector2.zero,"release stops");
   var buttons=new[]{c.Jump,c.Sprint,c.SwimUp,c.SwimDown,c.Interact,c.ReleaseCursor,c.ResetPlayer,c.DiveTest};
   var codes=new[]{Key.Space,Key.LeftShift,Key.Space,Key.LeftCtrl,Key.E,Key.Escape,Key.R,Key.F6};
   for(int i=0;i<buttons.Length;i++){
    keys(new[]{codes[i]});check(buttons[i].IsPressed(),"button "+buttons[i].name);
    keys(new Key[0]);check(!buttons[i].IsPressed(),"release "+buttons[i].name);
   }
   InputSystem.QueueStateEvent(mouse,new MouseState{delta=new Vector2(4,-3),buttons=1});InputSystem.Update();
   check(Vector2.Distance(c.Look.ReadValue<Vector2>(),new Vector2(4,-3))<.01f && c.Resume.IsPressed(),"mouse look/resume");
   c.SetHelming(true);keys(new[]{Key.W,Key.D,Key.Space,Key.Tab});
   check(c.Throttle.ReadValue<float>()==1 && c.Rudder.ReadValue<float>()==1,"helm W D");
   check(c.CenterRudder.IsPressed() && c.ToggleCamera.IsPressed(),"helm space tab");
   check(!c.Move.enabled && !c.Jump.enabled && c.Move.ReadValue<Vector2>()==Vector2.zero,"helm disables walking");
   keys(new[]{Key.S,Key.A});check(c.Throttle.ReadValue<float>()==-1 && c.Rudder.ReadValue<float>()==-1,"helm S A");
   InputSystem.QueueStateEvent(mouse,new MouseState{scroll=new Vector2(0,120)});InputSystem.Update();
   check(c.Zoom.ReadValue<float>()==120,"zoom");
   keys(new Key[0]);c.SetHelming(false);keys(new[]{Key.Space});
   check(c.Jump.IsPressed() && !c.CenterRudder.enabled && !c.ToggleCamera.enabled,"walking restores map");
   keys(new Key[0]);
   c.enabled=false;check(!c.Move.enabled && !c.Interact.enabled,"disable cleanup");
   c.enabled=true;check(c.Move.enabled && c.Interact.enabled && !c.Throttle.enabled,"reenable walking");
   // Verify the actual helm entry/exit switches maps too.
   var cc=p.GetComponent<CharacterController>();
   cc.enabled=false;p.transform.position=p.helm.ship.transform.TransformPoint(p.helm.standingPosition);cc.enabled=true;
   check(p.helm.Enter() && c.Throttle.enabled && !c.Move.enabled,"actual helm enter");
   p.helm.Exit();check(c.Move.enabled && !c.Throttle.enabled,"actual helm exit");
   Debug.Log("INPUT TEST PASS: "+checks+" checks.");
  }
  finally {
   InputSystem.ResetDevice(keyboard);InputSystem.ResetDevice(mouse);
   a.devices=null;InputSystem.RemoveDevice(keyboard);InputSystem.RemoveDevice(mouse);
   c.enabled=true;c.SetHelming(false);p.ResetPosition();
  }
 }
}