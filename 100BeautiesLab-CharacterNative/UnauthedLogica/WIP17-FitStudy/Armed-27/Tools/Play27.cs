#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
using UnityEditor.Media;
using UniVRM10;
using Object=UnityEngine.Object;
using Seq=ArmedMotion.Sequence;

// Runs only inside the isolated project. 24 simulated updates per second.
[DefaultExecutionOrder(31000)]
public sealed class Play27 : MonoBehaviour {
    const string Flag="7274.Play27";
    static string Out=>Path.GetFullPath("Play27Results");
    public static void Begin(){
        if(!Application.isBatchMode || !Application.dataPath.Replace('\\','/').EndsWith("/.cache/wip17/Unity/Assets"))throw new Exception("Use isolated copy");
        PlayerSettings.colorSpace=ColorSpace.Linear;
        EditorApplication.delayCall+=()=>EditorApplication.delayCall+=Launch;
    }
    static void Launch(){
        if(EditorApplication.isUpdating||EditorApplication.isCompiling){EditorApplication.delayCall+=Launch;return;}
        SessionState.SetBool(Flag,true);Resume();EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod]static void Resume(){EditorApplication.update-=Go;if(SessionState.GetBool(Flag,false))EditorApplication.update+=Go;}
    static void Go(){
        if(!Application.isPlaying||EditorApplication.isCompiling)return;
        EditorApplication.update-=Go;SessionState.EraseBool(Flag);
        Time.captureFramerate=24;QualitySettings.vSyncCount=0;
        new GameObject("WIP17 inspection").AddComponent<Play27>();
    }
    [Serializable]public class Log {
        public string unity,device,pipeline,id,shader;
        public bool play,humanoid,ok;
        public float lampError;
        public int displayStates, litMismatch;
        public int tray,cycle,dock,gatling,twin,expressions,expectedLights;
        public float scale,hold,drift,returnError,trackError,travel,low,high,openHeight,cycleMovement,extraMovement;
    }
    class Unit {
        public GameObject root;
        public Log log;
        public Transform[] bones;
        public ArmedMotion driver;
        public Transform tray;
        public Bounds bounds;
        public int elapsed;
        Vector3[] start,hold,act,extra;
        Vector3 seat;
        Material[] lamps;
        readonly System.Collections.Generic.HashSet<int> patterns=new System.Collections.Generic.HashSet<int>();
        public Unit(string id,int slot){
            string name=(char.IsDigit(id[0])?"7274IS":"755IU-")+id+"-Armored";
            string url="Assets/Batch27/"+name+"-";
            TextAsset Data(string key)=>AssetDatabase.LoadAssetAtPath<TextAsset>(url+key+".json");
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(url+"WIP.vrm");
            if(!asset)throw new InvalidOperationException("Import "+url);
            root=Object.Instantiate(asset);
            var an=root.GetComponentInChildren<Animator>();
            var vrm=root.GetComponent<Vrm10Instance>();
            var rs=root.GetComponentsInChildren<SkinnedMeshRenderer>();
            bones=rs.SelectMany(r=>r.bones).Distinct().ToArray();
            tray=bones.Single(x=>x.name=="Tray");
            foreach(var o in root.GetComponentsInChildren<Transform>(true))o.gameObject.layer=8+slot;
            driver=root.AddComponent<ArmedMotion>();
            driver.tray=Data("tray");driver.cycle=Data("cycle");driver.lights=Data("lights");
            driver.dock=Data("dock");driver.gatling=Data("gatling");driver.twin=Data("twin");
            log=new Log{id=id,unity=Application.unityVersion,device=SystemInfo.graphicsDeviceName,
                pipeline=GraphicsSettings.currentRenderPipeline?GraphicsSettings.currentRenderPipeline.GetType().Name:"Built-in",
                humanoid=an&&an.avatar&&an.avatar.isHuman&&an.avatar.isValid,play=Application.isPlaying,
                shader=string.Join(",",rs.SelectMany(r=>r.sharedMaterials).Select(m=>m.shader.name).Distinct())};
        }
        Bounds Bake(){
            var mesh=new Mesh();
            var b=new Bounds();bool first=true;
            foreach(var r in root.GetComponentsInChildren<SkinnedMeshRenderer>()){
                r.BakeMesh(mesh);var w=r.localToWorldMatrix;
                foreach(var v in mesh.vertices){
                    var p=w.MultiplyPoint3x4(v);
                    if(first)b=new Bounds(p,Vector3.zero);else b.Encapsulate(p);
                    first=false;
                }
            }
            Object.Destroy(mesh);return b;
        }
        Vector3[] Pose(){
            var p=new Vector3[3*bones.Length];int k=0;
            foreach(var b in bones){p[k++]=b.position;p[k++]=b.right;p[k++]=b.up;}
            return p;
        }
        float Diff(Vector3[] pose){
            int k=0;float d=0;
            foreach(var b in bones){
                d=Math.Max(d,(b.position-pose[k++]).magnitude);
                d=Math.Max(d,(b.right-pose[k++]).magnitude);
                d=Math.Max(d,(b.up-pose[k++]).magnitude);
            }
            return d*1000;
        }
        public bool Inspect(){
            var seq=driver.sequence;int f=driver.frame;
            if(f!=++elapsed)throw new Exception(log.id+" "+seq+" frame "+f+" expected "+elapsed);
            foreach(var b in bones)log.scale=Math.Max(log.scale,(b.lossyScale-Vector3.one).magnitude);
            if(seq==Seq.CoreTray){
                if(f==1){
                    bounds=Bake();log.low=bounds.min.y*1000;log.high=bounds.max.y*1000;
                    seat=tray.position;start=Pose();
                    log.expressions=root.GetComponent<Vrm10Instance>().Runtime.Expression.ExpressionKeys.Count(x=>x.Preset==ExpressionPreset.custom);
                    log.expectedLights=driver.LampCount;
                }
                if(f==88){hold=Pose();log.travel=(tray.position-seat).magnitude*1000;log.openHeight=Bake().max.y*1000;}
                if(f>=88&&f<=118)log.hold=Math.Max(log.hold,Diff(hold));
                if(f==205)log.drift=Diff(start);
                log.tray++;
            }else if(seq==Seq.ArmsCycle){
                if(f==1)act=Pose();
                if(log.id=="LR3"){
                    if(f==1){
                        var mats=root.GetComponentsInChildren<SkinnedMeshRenderer>().SelectMany(r=>r.sharedMaterials).Distinct().ToList();
                        lamps=Enumerable.Range(0,driver.LampCount).Select(j=>mats.First(m=>m.name.Split('(')[0].Trim()=="IS "+driver.LightName(j))).ToArray();
                    }
                    int mask=0;
                    for(int j=0;j<lamps.Length;j++){
                        var m=lamps[j];
                        if(!m.HasProperty("_EmissionColor"))throw new Exception(m.name+" has no emission");
                        bool lit=m.GetColor("_EmissionColor").maxColorComponent>.1f;
                        if(lit)mask|=1<<j;
                        if(lit!=(driver.ExpectedLight(j)>.5f))log.litMismatch++;
                    }
                    patterns.Add(mask);log.displayStates=patterns.Count;
                }
                log.cycleMovement=Math.Max(log.cycleMovement,Diff(act));
                if(f==driver.Frames(seq))log.returnError=Diff(act);
                log.cycle++;
            }else{
                if(f==1)extra=Pose();
                log.extraMovement=Math.Max(log.extraMovement,Diff(extra));
                if(seq==Seq.GuestDock)log.dock++;else if(seq==Seq.ToGatling)log.gatling++;else log.twin++;
            }
            log.trackError=driver.maxError*1000;
            log.lampError=driver.lampError;
            return f==driver.Frames(seq);
        }
        public bool Advance(){
            elapsed=0;
            for(int j=(int)driver.sequence+1;j<=4;j++)if(driver.Frames((Seq)j)>0){driver.sequence=(Seq)j;return true;}
            log.ok=log.play&&log.humanoid&&log.tray==205&&log.cycle==(log.id=="ID1"?480:96)&&log.expressions==log.expectedLights&&
                log.scale<.00003f&&log.hold<.02f&&log.drift<.02f&&log.travel>100&&log.trackError<.05f&&
                (log.id=="225"||log.returnError<.05f)&&log.lampError<.0001f&&!log.shader.Contains("Error")&&
                (log.id=="LR3"?log.displayStates==10&&log.litMismatch==0:log.cycleMovement>.01f)&&
                (log.id!="LD1"||log.gatling==145&&log.twin==145&&log.extraMovement>100)&&
                (!driver.dock||log.dock==145&&log.extraMovement>1);
            driver.autoplay=false;driver.frame=1;driver.sequence=Seq.CoreTray;
            File.WriteAllText(Path.Combine(Out,log.id+".json"),JsonUtility.ToJson(log,true));
            Debug.Log("WIP17 "+log.id+" "+log.ok);
            return false;
        }
    }
    Camera cam;RenderTexture rt,tiles;Texture2D shot,grid;MediaEncoder video;
    const int W=512,H=432;
    readonly string[][] sets={"00 07 11 82 89 189 93 124 225".Split(' '),"05 06 14 20 27 30 112 273 280".Split(' '),"181 381 182 382 LE2 LR1 LR3 LD1 ID1".Split(' ')};
    int group=-1,frame;Unit[] batch;bool[] running;bool good=true;
    void Start(){
        Directory.CreateDirectory(Out);
        foreach(var c in Camera.allCameras)c.enabled=false;
        foreach(var light in Object.FindObjectsByType<Light>())light.enabled=false;
        RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.53f,.57f,.63f);RenderSettings.fog=false;
        foreach(var p in new[]{(39f,-145f,.89f),(24f,42f,.45f)}){
            var l=new GameObject("Studio").AddComponent<Light>();l.type=LightType.Directional;
            l.transform.rotation=Quaternion.Euler(p.Item1,p.Item2,0);l.intensity=p.Item3;
        }
        cam=new GameObject("Ortho").AddComponent<Camera>();cam.enabled=false;cam.orthographic=true;
        cam.nearClipPlane=.05f;cam.farClipPlane=25;cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=new Color(.17f,.225f,.29f);
        rt=new RenderTexture(W,H,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};rt.Create();
        cam.targetTexture=rt;shot=new Texture2D(W,H,TextureFormat.RGBA32,false);
        grid=new Texture2D(W*3,H*3,TextureFormat.RGBA32,false);
        tiles=new RenderTexture(W*3,H*3,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
        tiles.Create();
    }
    void BeginSet(){
        frame=0;group++;
        if(group>=sets.Length){enabled=false;EditorApplication.Exit(good?0:1);return;}
        batch=sets[group].Select((x,i)=>new Unit(x,i)).ToArray();running=Enumerable.Repeat(true,9).ToArray();
        video=new MediaEncoder(Path.Combine(Out,"Group"+(group+1)+".mp4"),new VideoTrackAttributes{width=W*3,height=H*3,frameRate=new MediaRational(24),includeAlpha=false});
    }
    void Draw(int slot,Unit u){
        int f=u.driver.frame;var seq=u.driver.sequence;
        bool service=seq==Seq.CoreTray;
        string id=u.log.id;
        bool front=service&&(id=="05"||id=="14"||id=="LD1");
        var box=u.bounds;var p=box.center;
        var dir=service?new Vector3(-.59f,.36f,front?1:-1):new Vector3(-.36f,.25f,1);
        if(service&&id=="06")dir=new Vector3(-.6f,.68f,1);
        if(id=="LD1"&&seq>=Seq.ToGatling)dir=new Vector3(-.85f,.42f,1);
        if(service&&(id=="27"||id=="06"||front))p.y+=id=="27"?.46f:.23f;
        if(service)p.z+=front?.12f:-.12f;
        cam.transform.position=p+dir.normalized*7;cam.transform.LookAt(p);
        cam.cullingMask=1<<(slot+8);
        float Fit(Vector3 axis)=>Mathf.Abs(axis.x)*box.extents.x+Mathf.Abs(axis.y)*box.extents.y+Mathf.Abs(axis.z)*box.extents.z;
        float size=Math.Max(Fit(cam.transform.right)*H/W,Fit(cam.transform.up))*1.06f;
        if(service)size=Math.Max(size,id=="27"?1.55f:(front||id=="06")?1.35f:1.13f);
        else if(id=="LD1")size=1.1f;
        cam.orthographicSize=size;
        cam.Render();
        // Let the GPU resolve MSAA and assemble the nine views. Read single views only for stills.
        var old=RenderTexture.active;
        var resolved=RenderTexture.GetTemporary(W,H,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
        Graphics.Blit(rt,resolved);
        // Unity starts with the bottom row. catalog.py lists the top row first.
        Graphics.CopyTexture(resolved,0,0,0,0,W,H,tiles,0,0,(slot%3)*W,(slot/3)*H);
        RenderTexture.ReleaseTemporary(resolved);
        RenderTexture.active=old;
        bool breakdown=id=="LD1"&&seq>=Seq.ToGatling&&new[]{1,36,47,62,73,82,91,111,121,145}.Contains(f);
        if(breakdown||(service&&f==88)||(seq==Seq.ArmsCycle&&f==31)||(seq>=Seq.GuestDock&&f==125)||(id=="ID1"&&seq==Seq.ArmsCycle&&f==144)){
            RenderTexture.active=rt;
            shot.ReadPixels(new Rect(0,0,W,H),0,0,false);RenderTexture.active=old;
            File.WriteAllBytes(Path.Combine(Out,id+"-"+seq+((breakdown||f==144)?"-"+f:"")+".png"),shot.EncodeToPNG());
        }
    }
    void LateUpdate(){try{
        if(batch==null){BeginSet();return;}
        for(int i=0;i<9;i++){
            if(!running[i])continue;
            Unit u=batch[i];
            bool end=u.Inspect();
            Draw(i,u);
            if(end&&!u.Advance()){running[i]=false;good&=u.log.ok;}
        }
        var old=RenderTexture.active;RenderTexture.active=tiles;
        grid.ReadPixels(new Rect(0,0,W*3,H*3),0,0,false);
        RenderTexture.active=old;
        grid.Apply(false);
        if(!video.AddFrame(grid))throw new Exception("Encoder");
        if(frame==87||frame==235)File.WriteAllBytes(Path.Combine(Out,"Group"+(group+1)+"-"+frame+".png"),grid.EncodeToPNG());
        frame++;
        if(!running.Any(x=>x)){
            video.Dispose();video=null;
            foreach(var u in batch)Object.Destroy(u.root);
            batch=null;
        }
    }catch(Exception e){Debug.LogException(e);video?.Dispose();enabled=false;EditorApplication.Exit(2);}}
}
#endif
