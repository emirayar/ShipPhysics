using UnityEngine;
using UnityEditor;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
public static class ShipGamepadVerification
{
 [MenuItem("Tools/Odysseyus/Test Gamepad")]
 public static void Test() {
  if(!Application.isPlaying)throw new System.Exception("Play required");
  var p=Object.FindFirstObjectByType<ShipWalkthroughController>();var c=p.Controls;
  var pad=InputSystem.AddDevice<Gamepad>("OdysseyusTestPad");
  var keyboard=InputSystem.AddDevice<Keyboard>("OdysseyusSwitchKeyboard");
  int count=0;
  System.Action<bool,string> check=(ok,label)=>{if(!ok)throw new System.Exception("GAMEPAD FAIL "+label);count++;};
  System.Action<GamepadState> state=s=>{InputSystem.QueueStateEvent(pad,s);InputSystem.Update();};
  try {
   c.RuntimeActions.devices=new InputDevice[]{pad,keyboard};c.SetHelming(false);
   state(new GamepadState{leftStick=new Vector2(.5f,0),rightStick=new Vector2(1,0)});
   check(c.Move.ReadValue<Vector2>().x>0 && c.Move.ReadValue<Vector2>().x<1,"analog move");
   check(c.UsingGamepad,"gamepad prompts");
   check(Mathf.Abs(c.ReadLook(.12f,120,.5f).x-60)<.01f,"stick time scaling");
   check(Vector2.Distance(c.ReadLook(.12f,120,.25f)*2,c.ReadLook(.12f,120,.5f))<.01f,"frame independent look");
   state(new GamepadState{leftStick=new Vector2(.01f,.01f),rightStick=new Vector2(.01f,.01f)});
   check(c.Move.ReadValue<Vector2>()==Vector2.zero && c.Look.ReadValue<Vector2>()==Vector2.zero,"stick deadzone");
   var buttons=new[]{GamepadButton.South,GamepadButton.East,GamepadButton.West,GamepadButton.LeftStick,GamepadButton.Start};
   var actions=new[]{c.Jump,c.SwimDown,c.Interact,c.Sprint,c.ReleaseCursor};
   for(int i=0;i<buttons.Length;i++){state(new GamepadState().WithButton(buttons[i]));check(actions[i].IsPressed(),"binding "+actions[i].name);state(new GamepadState());}
   state(new GamepadState().WithButton(GamepadButton.South));check(c.SwimUp.IsPressed(),"swim up");
   c.SetHelming(true);
   state(new GamepadState{leftStick=new Vector2(-1,1)});
   check(c.Rudder.ReadValue<float>()<-.9f && c.Throttle.ReadValue<float>()>.9f && !c.Move.enabled,"helm analog and isolation");
   state(new GamepadState().WithButton(GamepadButton.South).WithButton(GamepadButton.North).WithButton(GamepadButton.RightShoulder));
   check(c.CenterRudder.IsPressed() && c.ToggleCamera.IsPressed() && !c.Jump.enabled,"helm buttons");
   check(Mathf.Abs(c.ReadZoom(.5f)-60)<.01f,"continuous zoom");
   state(new GamepadState());check(c.Rudder.ReadValue<float>()==0 && c.Throttle.ReadValue<float>()==0,"neutral helm");
   c.SetHelming(false);
   InputSystem.QueueStateEvent(keyboard,new KeyboardState(Key.W));InputSystem.Update();
   check(!c.UsingGamepad && c.Move.ReadValue<Vector2>().y>.9f,"keyboard handover");
   InputSystem.QueueStateEvent(keyboard,new KeyboardState());InputSystem.Update();
   state(new GamepadState{leftStick=Vector2.up});check(c.UsingGamepad,"return to pad");
   InputSystem.RemoveDevice(pad);
   check(c.Move.ReadValue<Vector2>()==Vector2.zero,"disconnect clears movement");
   Debug.Log("GAMEPAD TEST PASS: "+count+" checks (virtual devices).");
  } finally {
   if(pad.added)InputSystem.RemoveDevice(pad);
   InputSystem.RemoveDevice(keyboard);c.RuntimeActions.devices=null;c.SetHelming(false);p.ResetPosition();
  }
 }
}