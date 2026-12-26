#if UNITY_EDITOR
using System;
using System.Linq;
using System.IO;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UniVRM10;

[DefaultExecutionOrder(31200)]
public sealed class LD1Test : MonoBehaviour {
    const string Active="LD1.Bench";
    static string Folder=>Path.GetFullPath("DockResults");
    const string Prefix="Assets/DockTrial/755IU-";
    public static void Begin(){
        if(!Application.isBatchMode || !Application.dataPath.Replace('\\','/').EndsWith("/.cache/wip17/Unity/Assets"))throw new Exception("Use isolated copy");
        EditorApplication.delayCall+=()=>EditorApplication.delayCall+=Launch;
    }
    static void Launch(){
        if(EditorApplication.isUpdating||EditorApplication.isCompiling){EditorApplication.delayCall+=Launch;return;}
        SessionState.SetBool(Active,true);Resume();EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod]static void Resume(){EditorApplication.update-=Go;if(SessionState.GetBool(Active,false))EditorApplication.update+=Go;}
    static void Go(){
        if(!Application.isPlaying||EditorApplication.isCompiling)return;
        EditorApplication.update-=Go;SessionState.EraseBool(Active);
        Time.captureFramerate=24;QualitySettings.vSyncCount=0;
        new GameObject("LD1 inspection").AddComponent<LD1Test>();
    }
    [Serializable] public class Log {
        public string host,unity,gpu;
        public int guardVertices;
        public bool play,ok,waitCore,waitHands,split,attached;
        public int steps,firstRelease;
        public float coreContact,coreDropoff,rightContact,leftContact,wristError,scale;
    }
    readonly string[] hosts={"LR3","LR1","LE2"};
    int index=-1;
    Log log;
    LD1Docking dock;
    Camera cam;
    RenderTexture rt;
    Texture2D tex;
    Transform[] bones;
    BinaryWriter dump;
    bool good=true;
    int waitC,waitH;
    HashSet<int> took;
    void Start(){
        Directory.CreateDirectory(Folder);
        RenderSettings.ambientMode=UnityEngine.Rendering.AmbientMode.Flat;
        RenderSettings.ambientLight=new Color(.58f,.6f,.64f);
        var l=new GameObject().AddComponent<Light>();l.type=LightType.Directional;l.transform.rotation=Quaternion.Euler(44,150,4);l.intensity=1.05f;
        cam=new GameObject().AddComponent<Camera>();
        cam.enabled=false;cam.orthographic=true;cam.nearClipPlane=.04f;cam.farClipPlane=20;
        cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.72f,.78f,.82f);
        rt=new RenderTexture(1200,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};
        rt.Create();cam.targetTexture=rt;tex=new Texture2D(rt.width,rt.height,TextureFormat.RGBA32,false);
    }
    void NewPair(){
        if(++index>=hosts.Length){enabled=false;EditorApplication.Exit(good?0:1);return;}
        var id=hosts[index];
        var root=new GameObject("Pair");
        Transform Spawn(string unit){
            var src=AssetDatabase.LoadAssetAtPath<GameObject>(Prefix+unit+"-Armored-WIP.vrm");
            if(!src)throw new Exception("Missing "+unit);
            var obj=Instantiate(src,root.transform);
            if(!obj.GetComponent<Animator>().avatar.isValid)throw new Exception("Avatar");
            return obj.transform;
        }
        TextAsset Json(string unit,string key)=>AssetDatabase.LoadAssetAtPath<TextAsset>(Prefix+unit+"-Armored-"+key+".json");
        var host=Spawn(id);var guest=Spawn("LD1");
        dock=root.AddComponent<LD1Docking>();dock.autoplay=false;
        dock.Bind(host,guest,Json(id,"dock"),Json("LD1",id=="LR3"?"twin":"gatling"));
        log=new Log{guardVertices=dock.GuardVertices,host=id,play=Application.isPlaying,unity=Application.unityVersion,gpu=SystemInfo.graphicsDeviceName,firstRelease=-1};
        took=new HashSet<int>();waitC=waitH=0;
        bones=root.GetComponentsInChildren<SkinnedMeshRenderer>().SelectMany(r=>r.bones).Distinct().Concat(host.GetComponentsInChildren<MeshRenderer>().Select(r=>r.transform).Where(t=>t.parent && t.parent.name=="LD1 receiver hardware")).ToArray();
        dump=new BinaryWriter(File.Open(Path.Combine(Folder,id+".bin"),FileMode.Create));
        File.WriteAllLines(Path.Combine(Folder,id+".txt"),bones.Select(b=>(b.IsChildOf(guest)?"LD1":"host")+"/"+b.name).ToArray());
    }
    void Record(){
        dump.Write(dock.Frame);dump.Write(dock.HostFrame);
        foreach(var b in bones){
            var m=b.localToWorldMatrix;
            for(int i=0;i<3;i++)for(int j=0;j<4;j++)dump.Write(m[i,j]);
            if(!b.parent||b.parent.name!="LD1 receiver hardware") log.scale=Math.Max(log.scale,(b.lossyScale-Vector3.one).magnitude);
        }
        int f=dock.Frame;
        if(!new[]{1,36,51,83,111,120,134,145}.Contains(f)||!took.Add(f))return;
        var c=Vector3.Lerp(dock.hostRoot.position,dock.guestRoot.position,.48f)+Vector3.up*.72f;
        var dir=f<100?new Vector3(1.3f,.56f,.4f):new Vector3(-.82f,.59f,1.0f);
        cam.transform.position=c+dir.normalized*7;
        cam.transform.LookAt(c);cam.orthographicSize=f<100?1.54f:1.23f;
        cam.Render();var prev=RenderTexture.active;RenderTexture.active=rt;
        tex.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);
        RenderTexture.active=prev;File.WriteAllBytes(Path.Combine(Folder,hosts[index]+"-"+f+".png"),tex.EncodeToPNG());
    }
    void LateUpdate(){try{
        if(!dock){NewPair();if(dock)Record();return;}
        int before=dock.Frame;
        dock.allowCore=before!=36||waitC++>=4;
        if(before==120){
            dock.allowRight=waitH>=4;
            dock.allowLeft=waitH>=8;waitH++;
        }else dock.allowLeft=dock.allowRight=true;
        dock.Tick();Record();
        if(!dock.allowCore){if(dock.Frame!=36)throw new Exception("premature transfer");log.waitCore=true;}
        if(!dock.allowRight||(!dock.allowLeft&&dock.Twin)){
            if(dock.Frame!=120||dock.Split)throw new Exception("premature lift");log.waitHands=true;
        }
        if(before==36&&dock.Frame>36)log.coreContact=dock.CoreGapMm;
        if(dock.Frame==120){log.rightContact=dock.RightGapMm;log.leftContact=dock.LeftGapMm;}
        if(dock.Frame>=121){
            log.wristError=Math.Max(log.wristError,Math.Max(dock.RightGapMm,dock.Twin?dock.LeftGapMm:0));
            if(dock.Split&&log.firstRelease<0)log.firstRelease=dock.Frame;
        }
        if(!dock.Complete&&dock.Step<590)return;
        log.steps=dock.Step;log.split=dock.Split;log.coreDropoff=dock.CoreGapMm;
        log.attached=dock.RightLocked&&(!dock.Twin||dock.LeftLocked);
        log.ok=dock.Complete&&log.waitCore&&log.waitHands&&log.attached&&log.scale<1e-4f&&log.wristError<.25f&&log.split==dock.Twin;
        Debug.Log("PAIR "+JsonUtility.ToJson(log)+" phase "+dock.Phase+" F"+dock.Frame);
        dump.Close();good&=log.ok;
        File.WriteAllText(Path.Combine(Folder,log.host+".json"),JsonUtility.ToJson(log,true)+"\n");
        Destroy(dock.gameObject);dock=null;
    }catch(Exception e){Debug.LogException(e);dump?.Close();enabled=false;EditorApplication.Exit(2);}}
}
#endif
