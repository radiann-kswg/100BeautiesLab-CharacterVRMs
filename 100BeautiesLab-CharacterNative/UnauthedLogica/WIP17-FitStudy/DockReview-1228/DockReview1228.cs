#if UNITY_EDITOR
using System;
using System.Linq;
using System.IO;
using UnityEngine;
using UnityEditor;
using System.Security.Cryptography;

[DefaultExecutionOrder(26000)]
public sealed class DockReview1228 : MonoBehaviour {
    const string PathBase="Assets/Review1228/7274IS181-182-Docked-";
    const string Flag="DockReview1228.run";
    static string Result => Path.Combine(Directory.GetParent(Application.dataPath).Parent.FullName,"Replay1228");
    public static void Begin(){
        if(!Application.isBatchMode || !Application.dataPath.Replace('\\','/').EndsWith("/.cache/contact5/Project/Assets"))
            throw new Exception("Isolated project only");
        EditorApplication.delayCall+=Load;
    }
    static void Load(){
        if(EditorApplication.isUpdating || EditorApplication.isCompiling){EditorApplication.delayCall+=Load;return;}
        if(!AssetDatabase.LoadAssetAtPath<GameObject>(PathBase+"WIP.vrm"))
            AssetDatabase.ImportAsset(PathBase+"WIP.vrm",ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
        SessionState.SetBool(Flag,true);Resume();EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod] static void Resume(){
        EditorApplication.update-=Run;
        if(SessionState.GetBool(Flag,false))EditorApplication.update+=Run;
    }
    static void Run(){
        if(!Application.isPlaying || EditorApplication.isCompiling)return;
        EditorApplication.update-=Run;SessionState.EraseBool(Flag);
        Time.captureFramerate=24; QualitySettings.vSyncCount=0;
        new GameObject("Dock90 test").AddComponent<DockReview1228>();
    }
    [Serializable] class Report{
        public string device,unity,sha;
        public bool playMode,avatar,ok;
        public int meshes,bones,poses;
        public float floorMin,floorMax,axisMm,returnMm,angle,cycleDriftMm;
    }
    Report r=new Report();
    ContactFloor gpu;
    Dock90Player player;
    Transform[] bones;
    Transform pivot,wrist;
    Vector3[] first,end;
    Quaternion startAxis;
    Camera cam;
    void Setup(){
        Directory.CreateDirectory(Result);
        var root=Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(PathBase+"WIP.vrm"));
        using(var sha=SHA256.Create())r.sha=BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(PathBase+"WIP.vrm"))).Replace("-","").ToLowerInvariant();
        r.unity=Application.unityVersion;r.device=SystemInfo.graphicsDeviceName;r.playMode=Application.isPlaying;
        var avatar=root.GetComponentInChildren<Animator>().avatar;r.avatar=avatar && avatar.isHuman && avatar.isValid;
        var meshes=root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
        bones=meshes.SelectMany(x=>x.bones).Distinct().ToArray();
        foreach(var mesh in meshes)mesh.updateWhenOffscreen=true;
        r.meshes=meshes.Length;r.bones=bones.Length;
        var all=root.GetComponentsInChildren<Transform>(true);
        pivot=all.Single(x=>x.name=="L182_hips");wrist=all.Single(x=>x.name=="Wrist");
        gpu=new ContactFloor(meshes,bones,506);
        player=root.AddComponent<Dock90Player>();
        player.dock=AssetDatabase.LoadAssetAtPath<TextAsset>(PathBase+"dock.json");
        player.blades=AssetDatabase.LoadAssetAtPath<TextAsset>(PathBase+"blades.json");
        player.cycle=AssetDatabase.LoadAssetAtPath<TextAsset>(PathBase+"cycle.json");
        player.play=false;player.Bind();player.Sample(1);
        foreach(var l in FindObjectsByType<Light>())l.enabled=false;
        foreach(var v in new[]{(42f,-25f,1.1f),(10f,132f,.65f)}){
            var l=new GameObject("light").AddComponent<Light>();l.type=LightType.Directional;
            l.intensity=v.Item3;l.transform.rotation=Quaternion.Euler(v.Item1,v.Item2,0);
        }
        cam=new GameObject("Dock capture").AddComponent<Camera>();cam.enabled=false;
        cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.78f,.84f,.9f);
        cam.orthographic=true;cam.orthographicSize=1.36f;
        cam.targetTexture=new RenderTexture(1280,800,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};
    }
    void Capture(int frame){
        var target=new Vector3(0,.8f,frame>180?-.35f:-.68f);
        cam.transform.position=target+new Vector3(-4,1.3f,2.3f);cam.transform.LookAt(target);
        var old=RenderTexture.active; cam.Render();RenderTexture.active=cam.targetTexture;
        var tex=new Texture2D(1280,800,TextureFormat.RGB24,false);
        tex.ReadPixels(new Rect(0,0,1280,800),0,0);tex.Apply();
        File.WriteAllBytes(Path.Combine(Result,"F"+frame+".png"),tex.EncodeToPNG());
        RenderTexture.active=old;Destroy(tex);
    }
    void Walk(){
        try{
            if(!player){Setup();return;}
            int i=r.poses;int f=i<301?1+i:506-i;
            if(i<301 && Mathf.Abs(f-player.frame)>.002f)throw new Exception("Timestamp "+f+" vs "+player.frame);
            if(i>=301)player.Sample(f);
            gpu.Sample(i);r.poses++;
            if(i==0){first=bones.Select(b=>b.position).ToArray();startAxis=pivot.rotation;player.play=true;}
            if(i==204){end=bones.Select(b=>b.position).ToArray();r.angle=Quaternion.Angle(startAxis,pivot.rotation);}
            if(i==300){player.play=false;r.cycleDriftMm=bones.Select((b,k)=>1000*Vector3.Distance(b.position,end[k])).Max();}
            if(f>=56)r.axisMm=Mathf.Max(r.axisMm,1000*Vector3.Distance(wrist.position,pivot.position));
            if(i<301 && new[]{1,11,22,33,44,56,132,205,254}.Contains(f))Capture(f);
            if(i<505)return;
            r.returnMm=bones.Select((b,k)=>1000*Vector3.Distance(b.position,first[k])).Max();
            var h=gpu.Read();gpu.Dispose();File.WriteAllLines(Path.Combine(Result,"walkFloor.txt"),h.Select(x=>x.ToString("R",System.Globalization.CultureInfo.InvariantCulture)));r.floorMin=h.Min();r.floorMax=h.Max();
            r.ok=r.playMode && r.avatar && r.axisMm<.01f && r.returnMm<.01f && r.cycleDriftMm<.01f &&
              r.floorMin>-.01f && r.floorMax<.01f && Mathf.Abs(r.angle-90)<.01f;
            File.WriteAllText(Path.Combine(Result,"Walk.json"),JsonUtility.ToJson(r,true));
            Debug.Log("Dock90 "+JsonUtility.ToJson(r));valid=r.ok; Destroy(player.gameObject); model=0;
        }catch(Exception e){Debug.LogException(e);EditorApplication.Exit(3);}
    }
    [Serializable] class Key {public string bone;public float[] data;public bool rotation;[NonSerialized] public Transform target;}
    [Serializable] class Clip {public string model; public int frames,fps;public Key[] tracks;}
    [Serializable] class Trial {
        public string name,sha,clipSha;
        public bool avatar,ok;
        public int frames,tracks,poses,boneCount;
        public float floorLow,floorHigh,returnMm,returnAngle,gripRight,gripLeft;
    }
    static string Hash(string path){
        using(var s=SHA256.Create())return BitConverter.ToString(s.ComputeHash(File.ReadAllBytes(path))).Replace("-","").ToLowerInvariant();
    }
    int model=-1;
    bool valid;
    Clip clip;
    Trial trial;
    GameObject machine;
    Quaternion[] origins;
    Transform[] hands,grips;
    Vector3[] gripBase=new Vector3[2];
    void LoadHost(){
        string host=new[]{"LE2","LR1","LR3"}[model];
        var id="755IU-"+host+"-LD1-Docked";
        var path="Assets/Review1228/"+id;
        clip=JsonUtility.FromJson<Clip>(File.ReadAllText(path+"-dock.json"));
        if(clip.model!=id || clip.fps!=24 || clip.frames!=(model==2?396:393))throw new Exception(id);
        machine=Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path+"-WIP.vrm"));
        var av=machine.GetComponentInChildren<Animator>().avatar;
        var meshes=machine.GetComponentsInChildren<SkinnedMeshRenderer>(true);
        foreach(var m in meshes)m.updateWhenOffscreen=true;
        bones=meshes.SelectMany(m=>m.bones).Distinct().ToArray();
        var map=bones.ToDictionary(b=>b.name);
        foreach(var k in clip.tracks){
            k.target=map[k.bone];
            if(k.data.Length!=clip.frames*(k.rotation?4:3) || k.data.Any(x=>!float.IsFinite(x)))throw new Exception(k.bone);
        }
        hands=new[]{map["rightHand"],map["leftHand"]};
        grips=new[]{map["LD1_GunGripR"],map["LD1_GunGripL"]};
        trial=new Trial{name=host,avatar=av&&av.isHuman&&av.isValid,sha=Hash(path+"-WIP.vrm"),clipSha=Hash(path+"-dock.json"),frames=clip.frames,tracks=clip.tracks.Length,boneCount=bones.Length};
        gpu=new ContactFloor(meshes,bones,clip.frames*2-1);
    }
    void LateUpdate(){
        if(model<0){Walk();return;}
        try{
            if(clip==null){LoadHost();return;}
            int n=clip.frames,i=trial.poses,f=i<n?i:2*n-2-i;
            foreach(var k in clip.tracks){
                float[] v=k.data;int j=f*(k.rotation?4:3);
                if(k.rotation)k.target.localRotation=new Quaternion(v[j],v[j+1],v[j+2],v[j+3]).normalized;
                else k.target.localPosition=new Vector3(v[j],v[j+1],v[j+2]);
            }
            gpu.Sample(i);trial.poses++;
            if(i==0){first=bones.Select(b=>b.position).ToArray();origins=bones.Select(b=>b.rotation).ToArray();}
            if(i>=365 && i<n){
                for(int k=0;k<(model==2?2:1);k++){
                    var p=hands[k].InverseTransformPoint(grips[k].position);
                    if(i==365)gripBase[k]=p;
                    var d=Vector3.Distance(p,gripBase[k])*1000;
                    if(k==0)trial.gripRight=Mathf.Max(trial.gripRight,d);
                    else trial.gripLeft=Mathf.Max(trial.gripLeft,d);
                }
            }
            if(i==n-1 || i==317 || i==365 || i==188 || i==85 || i==0){
                cam.orthographicSize=i==n-1?1.45f:2.55f;
                Capture(1000*(model+1)+i+1);
            }
            if(i<2*n-2)return;
            var vals=gpu.Read();gpu.Dispose();
            File.WriteAllLines(Path.Combine(Result,trial.name+"Floor.txt"),vals.Select(x=>x.ToString("R",System.Globalization.CultureInfo.InvariantCulture)));trial.floorLow=vals.Min();trial.floorHigh=vals.Max();
            trial.returnMm=bones.Select((b,k)=>Vector3.Distance(first[k],b.position)*1000).Max();
            trial.returnAngle=bones.Select((b,k)=>Quaternion.Angle(origins[k],b.rotation)).Max();
            trial.ok=trial.gripLeft<.01f && trial.gripRight<.01f && trial.avatar && trial.returnMm<.01f && trial.returnAngle<.1f && trial.floorLow>-.01f && trial.floorHigh<.01f;
            File.WriteAllText(Path.Combine(Result,trial.name+".json"),JsonUtility.ToJson(trial,true));
            valid&=trial.ok;Destroy(machine);clip=null;
            if(++model==3)EditorApplication.Exit(valid?0:2);
        }catch(Exception e){Debug.LogException(e);EditorApplication.Exit(3);}
    }
}
#endif