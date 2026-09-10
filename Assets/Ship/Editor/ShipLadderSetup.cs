using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
public static class ShipLadderSetup
{
 [MenuItem("Tools/Odysseyus/Setup Automatic Ladder")]
 public static void Setup() {
  var player=Object.FindFirstObjectByType<ShipWalkthroughController>();
  var ship=Object.FindFirstObjectByType<ShipMotionProxy>().gameObject;
  var ladder=ship.GetComponent<ShipLadder>();
  if(!ladder) ladder=Undo.AddComponent<ShipLadder>(ship);
  Undo.RecordObject(ladder,"Setup ladder"); Undo.RecordObject(player,"Connect ladder");
  ladder.ship=ship.transform; player.ladder=ladder;
  EditorUtility.SetDirty(player);EditorUtility.SetDirty(ladder);
  EditorSceneManager.MarkSceneDirty(ship.scene);EditorSceneManager.SaveScene(ship.scene);
  Debug.Log("LADDER SETUP PASS");
 }
 [MenuItem("Tools/Odysseyus/Test Automatic Ladder")]
 public static void Test() {
  if(!Application.isPlaying)throw new System.Exception("Enter play first");
  var p=Object.FindFirstObjectByType<ShipWalkthroughController>();var l=p.ladder;
  var cc=p.GetComponent<CharacterController>();var s=l.ship;
  bool enabled=p.enabled;p.enabled=false;
  Vector3 original=p.transform.position;Quaternion rotation=p.transform.rotation;
  int checks=0;
  System.Action<bool,string> check=(ok,label)=>{if(!ok)throw new System.Exception("LADDER FAIL "+label+" pos="+s.InverseTransformPoint(p.transform.position));checks++;};
  System.Action<Vector3> place=pos=>{l.Release();cc.enabled=false;p.transform.position=s.TransformPoint(pos);cc.enabled=true;Physics.SyncTransforms();l.Step(p,Vector2.zero,s.right,false,1);};
  System.Action<Vector3> step=view=>{l.Step(p,Vector2.up,s.TransformDirection(view),false,.02f);};
  try {
   place(new Vector3(l.ladderCenter.x-1.15f,.025f,l.ladderCenter.z));step(Vector3.right);check(!l.IsClimbing,"distance");
   place(new Vector3(l.ladderCenter.x-.4f,.025f,l.ladderCenter.z));l.Step(p,Vector2.zero,s.right,false,.02f);check(!l.IsClimbing,"idle");
   for(int end=0;end<2;end++) {
    int d=end==0?0:3;
    place(new Vector3(l.ladderCenter.x-.4f,l.deckHeights[d]+(end==0?.1f:-.1f),l.ladderCenter.z));
    for(int i=0;i<50;i++)step(new Vector3(.6f,end==0?-.8f:.8f,0));
    Vector3 endpoint=s.InverseTransformPoint(p.transform.position);
    check(l.IsClimbing && !l.IsExiting && Mathf.Abs(endpoint.x-(l.ladderCenter.x-.4f))<.03f && Mathf.Abs(endpoint.y-l.deckHeights[d])<.04f,"endpoint stays manual "+d);
   }
   for(int deck=1;deck<=3;deck++) {
    place(new Vector3(l.ladderCenter.x-.4f,l.deckHeights[deck-1],l.ladderCenter.z));
    for(int i=0;i<400 && s.InverseTransformPoint(p.transform.position).y<l.deckHeights[deck]-.12f;i++)step(new Vector3(.6f,.8f,0));
    check(Mathf.Abs(s.InverseTransformPoint(p.transform.position).y-l.deckHeights[deck])<.2f,"up "+deck);
    step(Vector3.left);
    Vector3 stopped=s.InverseTransformPoint(p.transform.position);
    for(int i=0;i<30;i++)l.Step(p,Vector2.zero,-s.right,false,.02f);
    check(Vector3.Distance(s.InverseTransformPoint(p.transform.position),stopped)<.001f,"no automatic passage");
    for(int i=0;i<250 && l.IsClimbing;i++)step(Vector3.left);
    check(!l.IsClimbing && s.InverseTransformPoint(p.transform.position).x<l.exitX+.15f,"exit "+deck);
   }
   for(int deck=2;deck>=0;deck--) {
    place(new Vector3(l.ladderCenter.x-.4f,l.deckHeights[deck+1],l.ladderCenter.z));
    for(int i=0;i<400 && s.InverseTransformPoint(p.transform.position).y>l.deckHeights[deck]+.12f;i++)step(new Vector3(.6f,-.8f,0));
    check(Mathf.Abs(s.InverseTransformPoint(p.transform.position).y-l.deckHeights[deck])<.2f,"down "+deck);
    step(Vector3.left);
    for(int i=0;i<10;i++)step(Vector3.left);
    Vector3 stopped=s.InverseTransformPoint(p.transform.position);
    for(int i=0;i<30;i++)l.Step(p,Vector2.zero,-s.right,false,.02f);
    check(Vector3.Distance(s.InverseTransformPoint(p.transform.position),stopped)<.001f,"stop midway");
    for(int i=0;i<4;i++)l.Step(p,Vector2.down,-s.right,false,.02f);
    check(s.InverseTransformPoint(p.transform.position).x>stopped.x+.04f,"reverse passage");
    for(int i=0;i<250 && l.IsClimbing;i++)step(Vector3.left);
    check(!l.IsClimbing && s.InverseTransformPoint(p.transform.position).x<l.exitX+.15f,"down exit "+deck);
   }
   place(new Vector3(l.ladderCenter.x-.4f,4.5f,l.ladderCenter.z));step(Vector3.right);
   float y=s.InverseTransformPoint(p.transform.position).y;
   l.Step(p,Vector2.down,s.right,false,.1f);
   check(s.InverseTransformPoint(p.transform.position).y<y && !l.IsExiting,"S reverse");
   p.transform.rotation=Quaternion.LookRotation(s.right,Vector3.up);
   float initialZ=s.InverseTransformPoint(p.transform.position).z;
   for(int i=0;i<8;i++)l.Step(p,Vector2.right,s.right,false,.02f);
   check(s.InverseTransformPoint(p.transform.position).z<initialZ-.03f,"D sideways");
   float rightZ=s.InverseTransformPoint(p.transform.position).z;
   for(int i=0;i<8;i++)l.Step(p,Vector2.left,s.right,false,.02f);
   check(s.InverseTransformPoint(p.transform.position).z>rightZ+.03f,"A sideways");
   for(int i=0;i<100;i++)l.Step(p,Vector2.left,s.right,false,.02f);
   check(Mathf.Abs(s.InverseTransformPoint(p.transform.position).z-l.ladderCenter.z)<=l.sidewaysHalfWidth+.02f && l.IsClimbing,"sideways boundary");
   Vector3 anchor=s.InverseTransformPoint(p.transform.position);
   Vector3 sp=s.position;Quaternion sr=s.rotation;
   try {s.position+=new Vector3(.7f,.2f,.3f);s.rotation=Quaternion.Euler(2,5,3)*sr;Physics.SyncTransforms();l.Carry();check(Vector3.Distance(s.InverseTransformPoint(p.transform.position),anchor)<.001f,"moving ship carry");}
   finally {s.SetPositionAndRotation(sp,sr);Physics.SyncTransforms();}
   l.Step(p,Vector2.zero,s.right,true,.02f);check(!l.IsClimbing,"Space release");
   step(Vector3.right);check(!l.IsClimbing,"remount cooldown");
   Debug.Log("LADDER TEST PASS: "+checks+" checks; four decks, ascent/descent/exits, idle, reverse, moving ship, release.");
  } finally {l.Release();cc.enabled=false;p.transform.SetPositionAndRotation(original,rotation);cc.enabled=true;p.enabled=enabled;}
 }
}