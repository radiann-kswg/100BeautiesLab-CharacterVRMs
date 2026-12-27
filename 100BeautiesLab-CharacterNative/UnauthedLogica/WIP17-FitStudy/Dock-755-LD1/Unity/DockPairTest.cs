// 合体 VRM 1 体を読み込み、外部 JSON（Unity 座標）で動かし、位置を書き出す。検査用の隔離プロジェクトで batch 実行する。
// Unity.exe -batchmode -projectPath <隔離先> -executeMethod DockPairTest.Run -logFile <log>
#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UniVRM10;

public static class DockPairTest {
    [Serializable] class Track { public string bone; public bool rotation; public float[] data; }
    [Serializable] class Clip { public string model; public int frames; public int fps; public Track[] tracks; }
    public static void Run() {
        int code=0; var log=new List<string>();
        try {
            foreach(var unit in new[]{"LE2","LR1","LR3"}) {
                string p="Assets/DockPair/755IU-"+unit+"-LD1-Docked";
                AssetDatabase.ImportAsset(p+"-WIP.vrm",ImportAssetOptions.ForceSynchronousImport);
                var src=AssetDatabase.LoadAssetAtPath<GameObject>(p+"-WIP.vrm");
                if(!src) throw new Exception("No VRM "+unit);
                var go=UnityEngine.Object.Instantiate(src);
                var an=go.GetComponent<Animator>();
                if(!an||!an.avatar||!an.avatar.isValid||!an.avatar.isHuman||!go.GetComponent<Vrm10Instance>()) throw new Exception("Avatar "+unit);
                var bones=go.GetComponentsInChildren<SkinnedMeshRenderer>().SelectMany(r=>r.bones).Distinct().ToDictionary(b=>b.name);
                var clip=JsonUtility.FromJson<Clip>(File.ReadAllText(p+"-dock.json"));
                var shaders=go.GetComponentsInChildren<Renderer>().SelectMany(r=>r.sharedMaterials).Select(m=>m?m.shader.name:"MISSING").Distinct();
                foreach(int f in new[]{1,36,71,189,318,366,clip.frames}) {
                    foreach(var t in clip.tracks) {
                        var x=t.data; int i=(f-1)*(t.rotation?4:3); var b=bones[t.bone];
                        if(t.rotation) b.localRotation=new Quaternion(x[i],x[i+1],x[i+2],x[i+3]); else b.localPosition=new Vector3(x[i],x[i+1],x[i+2]);
                    }
                    foreach(var b in bones.Values) { var m=b.localToWorldMatrix; log.Add(unit+"\t"+f+"\t"+b.name+"\t"+string.Join("\t",Enumerable.Range(0,12).Select(k=>m[k/4,k%4].ToString("R",System.Globalization.CultureInfo.InvariantCulture)))); }
                    if(f==1||f==366||f==clip.frames) Shot(unit+"-"+f,go);
                }
                Debug.Log("PAIR "+unit+" ok bones "+bones.Count+" shaders "+string.Join(",",shaders));
                UnityEngine.Object.DestroyImmediate(go);
            }
        } catch(Exception e) { Debug.LogException(e); code=1; }
        Directory.CreateDirectory("DockPairResults"); File.WriteAllLines("DockPairResults/bones.tsv",log); EditorApplication.Exit(code);
    }
    static void Shot(string name,GameObject go) {
        // 編集モードでは皮膚の更新が遅れるので、今の骨の姿を普通のメッシュに焼いて撮る
        var tmp=new GameObject("baked");
        foreach(var r in go.GetComponentsInChildren<SkinnedMeshRenderer>()) {
            var m=new Mesh(); r.BakeMesh(m,true); var o=new GameObject(); o.transform.SetParent(tmp.transform); o.transform.SetPositionAndRotation(r.transform.position,r.transform.rotation);
            o.AddComponent<MeshFilter>().sharedMesh=m; o.AddComponent<MeshRenderer>().sharedMaterials=r.sharedMaterials; r.enabled=false;
        }
        var c=new GameObject().AddComponent<Camera>(); var l=new GameObject().AddComponent<Light>(); l.type=LightType.Directional; l.transform.rotation=Quaternion.Euler(44,150,4);
        c.orthographic=true; c.orthographicSize=1.35f; c.clearFlags=CameraClearFlags.SolidColor; c.backgroundColor=new Color(.72f,.78f,.82f);
        c.transform.position=new Vector3(.2f,.8f,.35f)+new Vector3(-.82f,.45f,1).normalized*7; c.transform.LookAt(new Vector3(.2f,.8f,.35f));
        var rt=new RenderTexture(1200,800,24){antiAliasing=4}; c.targetTexture=rt; c.Render(); RenderTexture.active=rt;
        var t=new Texture2D(1200,800,TextureFormat.RGB24,false); t.ReadPixels(new Rect(0,0,1200,800),0,0); RenderTexture.active=null;
        Directory.CreateDirectory("DockPairResults"); File.WriteAllBytes("DockPairResults/"+name+".png",t.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(c.gameObject); UnityEngine.Object.DestroyImmediate(l.gameObject); UnityEngine.Object.DestroyImmediate(tmp);
        foreach(var r in go.GetComponentsInChildren<SkinnedMeshRenderer>()) r.enabled=true;
    }
}
#endif
