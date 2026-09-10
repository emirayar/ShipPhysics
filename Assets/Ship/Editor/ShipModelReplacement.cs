using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using System.Linq;
using System.Collections.Generic;
using System.Text.RegularExpressions;
public static class ShipModelReplacement
{
 static string Key(string name)=>Regex.Replace(name,@"\.\d{3,}$","");
 [MenuItem("Tools/Odysseyus/Replace Ship With Selected Model")]
 public static void ReplaceSelected() {
  var model=Selection.activeObject as GameObject;
  if(!model || !AssetDatabase.GetAssetPath(model).EndsWith(".fbx",System.StringComparison.OrdinalIgnoreCase))
   throw new System.Exception("Select the new ship FBX in Project first.");
  Replace(model);
 }
 [MenuItem("Tools/Odysseyus/Replace Ship With v08")]
 public static void ReplaceV08()=>Replace(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Odysseyus_Ship_v08.fbx"));
 public static void Replace(GameObject model) {
  if(Application.isPlaying || !model)throw new System.Exception("Model required; exit Play mode.");
  var proxies=Object.FindObjectsByType<ShipMotionProxy>(FindObjectsSortMode.None);
  if(proxies.Length!=1)throw new System.Exception("Expected one ship.");
  var root=proxies[0].transform;
  var old=root.GetComponentsInChildren<MeshFilter>(true);
  var fresh=model.GetComponentsInChildren<MeshFilter>(true);
  if(old.Any(f=>f.transform.parent!=root) || fresh.Any(f=>f.transform.parent!=model.transform))
   throw new System.Exception("This tool expects flat Blender ship exports. No changes made.");
  if(model.transform.localScale!=Vector3.one || model.transform.localRotation!=Quaternion.identity)
   throw new System.Exception("Apply the model root transform before replacement.");
  var groups=fresh.GroupBy(f=>Key(f.name)).ToDictionary(g=>g.Key,g=>g.OrderBy(f=>f.name).ToArray());
  var pairs=new List<KeyValuePair<MeshFilter,MeshFilter>>();
  foreach(var group in old.GroupBy(f=>Key(f.name))) {
   MeshFilter[] targets;
   if(!groups.TryGetValue(group.Key,out targets) || targets.Length!=group.Count())
    throw new System.Exception("Ambiguous or removed part group: "+group.Key+". No changes made; explicit mapping needed.");
   var originals=group.OrderBy(f=>f.name).ToArray();
   for(int i=0;i<originals.Length;i++)pairs.Add(new KeyValuePair<MeshFilter,MeshFilter>(originals[i],targets[i]));
  }
  var materials=new Dictionary<string,Material>();
  foreach(var m in root.GetComponentsInChildren<Renderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m).Distinct()){
   if(materials.ContainsKey(m.name) && materials[m.name]!=m)throw new System.Exception("Ambiguous material "+m.name);
   materials[m.name]=m;
  }
  foreach(var m in fresh.SelectMany(f=>f.GetComponent<Renderer>().sharedMaterials))
   if(!m || !materials.ContainsKey(m.name))throw new System.Exception("Map new material before replacement: "+(m?m.name:"null"));
  var helm=root.GetComponentInChildren<ShipHelm>(true);
  var wheelPair=pairs.Single(p=>p.Key.transform==helm.wheel);
  Vector3 wheelDelta=wheelPair.Value.transform.localPosition-wheelPair.Key.transform.localPosition;
  var rungPairs=pairs.Where(p=>p.Key.name.StartsWith("Ladder_Basamak_")).ToArray();
  var delta=rungPairs[0].Value.transform.localPosition-rungPairs[0].Key.transform.localPosition;
  if(rungPairs.Any(p=>Vector3.Distance(p.Value.transform.localPosition-p.Key.transform.localPosition,delta)>.01f))
   throw new System.Exception("Ladder spacing changed; review climb anchors before replacement.");
  string backup="Assets/Scenes/ShipBackups";
  if(!AssetDatabase.IsValidFolder(backup))AssetDatabase.CreateFolder("Assets/Scenes","ShipBackups");
  string snapshot=AssetDatabase.GenerateUniqueAssetPath(backup+"/"+root.name.Replace(" ","_")+"_BeforeReplace.unity");
  if(!EditorSceneManager.SaveScene(root.gameObject.scene,snapshot,true))throw new System.Exception("Backup failed.");
  Undo.IncrementCurrentGroup();int undo=Undo.GetCurrentGroup();Undo.SetCurrentGroupName("Replace ship model");
  try {
   Undo.RegisterFullObjectHierarchyUndo(root.gameObject,"Replace ship model");
   var matched=new HashSet<MeshFilter>(pairs.Select(p=>p.Value));
   foreach(var pair in pairs) {
    var dst=pair.Key;var src=pair.Value;
    dst.name=src.name;dst.transform.localPosition=src.transform.localPosition;
    dst.transform.localRotation=src.transform.localRotation;dst.transform.localScale=src.transform.localScale;
    dst.sharedMesh=src.sharedMesh;
    dst.GetComponent<Renderer>().sharedMaterials=src.GetComponent<Renderer>().sharedMaterials.Select(m=>materials[m.name]).ToArray();
    foreach(var collider in dst.GetComponents<MeshCollider>())collider.sharedMesh=src.sharedMesh;
   }
   foreach(var src in fresh.Where(f=>!matched.Contains(f))) {
    var obj=Object.Instantiate(src.gameObject,root,false);obj.name=src.name;
    Undo.RegisterCreatedObjectUndo(obj,"Add model part");
    obj.GetComponent<Renderer>().sharedMaterials=src.GetComponent<Renderer>().sharedMaterials.Select(m=>materials[m.name]).ToArray();
    var collider=obj.GetComponent<MeshCollider>();if(!collider)collider=Undo.AddComponent<MeshCollider>(obj);
    collider.sharedMesh=src.sharedMesh;collider.convex=false;
   }
   helm.standingPosition+=wheelDelta;
   var ladder=root.GetComponent<ShipLadder>();ladder.ladderCenter+=delta;ladder.exitX+=delta.x;
   for(int i=0;i<ladder.deckHeights.Length;i++)ladder.deckHeights[i]+=delta.y;
   root.name=model.name.Replace("Odysseyus_Ship_","Odysseyus ");
   Physics.SyncTransforms();EditorSceneManager.MarkSceneDirty(root.gameObject.scene);
   if(!EditorSceneManager.SaveScene(root.gameObject.scene))throw new System.Exception("Save failed");
   Undo.CollapseUndoOperations(undo);
   Debug.Log("SHIP REPLACEMENT PASS: "+pairs.Count+" preserved, "+(fresh.Length-pairs.Count)+" added; backup="+snapshot);
  } catch {Undo.RevertAllDownToGroup(undo);throw;}
 }
}