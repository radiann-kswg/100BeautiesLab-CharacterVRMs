#if UNITY_EDITOR
using System;
using System.Linq;
using System.IO;
using UnityEngine;
using UnityEditor;
using System.Security.Cryptography;

[DefaultExecutionOrder(26000)]
public sealed class Dock90Check : MonoBehaviour {
    const string PathBase="Assets/DockTrial/7274IS181-182-Docked-";
    const string Flag="Dock90.test.run";
    static string Result => Path.Combine(Directory.GetParent(Application.dataPath).Parent.FullName,"DockResult");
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
        new GameObject("Dock90 test").AddComponent<Dock90Check>();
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
        cam.orthographic=true;cam.orthographicSize=1.16f;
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
    void LateUpdate(){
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
            if(i<301 && new[]{1,55,101,132,169,205,254}.Contains(f))Capture(f);
            if(i<505)return;
            r.returnMm=bones.Select((b,k)=>1000*Vector3.Distance(b.position,first[k])).Max();
            var h=gpu.Read();gpu.Dispose();r.floorMin=h.Min();r.floorMax=h.Max();
            r.ok=r.playMode && r.avatar && r.axisMm<.01f && r.returnMm<.01f && r.cycleDriftMm<.01f &&
              r.floorMin>-.01f && r.floorMax<.01f && Mathf.Abs(r.angle-90)<.01f;
            File.WriteAllText(Path.Combine(Result,"unity.json"),JsonUtility.ToJson(r,true));
            Debug.Log("Dock90 "+JsonUtility.ToJson(r));EditorApplication.Exit(r.ok?0:2);
        }catch(Exception e){Debug.LogException(e);EditorApplication.Exit(3);}
    }
}
#endif
