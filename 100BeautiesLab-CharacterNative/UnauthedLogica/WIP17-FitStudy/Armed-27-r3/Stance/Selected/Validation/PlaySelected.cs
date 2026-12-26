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
using Seq=StanceMotion.Sequence;

// Runs only inside the isolated project. 24 simulated updates per second.
[DefaultExecutionOrder(31000)]
public sealed class PlaySelected : MonoBehaviour {
    const string Flag="7274.PlaySelected";
    static string Out=>Path.GetFullPath("PlaySelectedResults");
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
        new GameObject("WIP17 inspection").AddComponent<PlaySelected>();
    }
    [Serializable]public class Log {
        public string unity,device,pipeline,id,shader;
        public bool play,humanoid,ok;
        public float lampError;
        public int displayStates, litMismatch;
        public int drive,shoes,pallets;
        public float driveReturn,driveMovement,driveStep,pitchError;
        public int tray,cycle,dock,gatling,twin,expressions,expectedLights;
        public float scale,hold,drift,returnError,trackError,travel,low,high,openHeight,cycleMovement,extraMovement;
    }
    class Unit {
        public GameObject root;
        public Log log;
        public Transform[] bones;
        public StanceMotion driver;
        public Transform tray;
        public Bounds bounds;
        public int elapsed;
        Vector3[] start,hold,act,extra;
        Transform[] pallets,shoes;
        Vector3[] stations,previous;
        Vector3 seat;
        Material[] lamps;
        readonly System.Collections.Generic.HashSet<int> patterns=new System.Collections.Generic.HashSet<int>();
        public Unit(string id,int slot){
            string name=(char.IsDigit(id[0])?"7274IS":"755IU-")+id+"-Armored";
            string url="Assets/Selected7/"+name+"-";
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
            driver=root.AddComponent<StanceMotion>();
            driver.loop=false;driver.drive=Data("drive");driver.tray=Data("tray");driver.cycle=Data("cycle");driver.lights=Data("lights");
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
                if(log.id=="225"){
                    if(f==1){
                        pallets=bones.Where(x=>x.name.StartsWith("Pallet")).OrderBy(x=>x.name).ToArray();
                        log.pallets=pallets.Length;
                        stations=pallets.Select(x=>x.position).ToArray();
                    }
                    if(f==96)for(int k=0;k<pallets.Length;k++)
                        log.pitchError=Mathf.Max(log.pitchError,Vector3.Distance(pallets[k].position,stations[(k+1)%pallets.Length])*1000);
                }
                if(log.id=="ID1"){
                    if(f==1){
                        var mats=root.GetComponentsInChildren<SkinnedMeshRenderer>().SelectMany(r=>r.sharedMaterials).Distinct().ToList();
                        lamps=new[]{8,4,2,1}.Select(j=>mats.First(m=>m.name.Split('(')[0].Trim()=="ID1 Slot"+j)).ToArray();
                        if(lamps.Any(m=>!m.HasProperty("_EmissionColor")||!m.GetTexture("_EmissionMap")))throw new Exception("Missing slot map");
                    }
                    // At full intensity the four socket gaps encode the illuminated digit.
                    int digit=Array.FindIndex(Enumerable.Range(0,10).Select(driver.ExpectedLight).ToArray(),v=>v>.999f);
                    if(digit>=0){
                        int mask=0;
                        for(int j=0;j<4;j++)if(lamps[j].GetColor("_EmissionColor").maxColorComponent>.01f)mask|=8>>j;
                        if(mask!=digit)log.litMismatch++;
                        patterns.Add(mask);
                        log.displayStates=patterns.Count;
                    }
                }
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
                if(f==driver.Frames(seq))log.returnError=log.id=="225"?log.pitchError:Diff(act);
                log.cycle++;
            }else if(seq==Seq.TrackDrive){
                if(f==1){
                    extra=Pose();
                    shoes=bones.Where(x=>x.name.StartsWith("PortShoe")||x.name.StartsWith("StarboardShoe")).ToArray();
                    log.shoes=shoes.Length;
                    previous=shoes.Select(x=>x.position).ToArray();
                }
                for(int j=0;j<shoes.Length;j++){
                    var p=shoes[j].position;
                    float step=Vector3.Distance(previous[j],p)*1000;
                    if(f>1&&(step<19||step>20))throw new Exception("Shoe step "+f+" "+shoes[j].name+" "+step);
                    log.driveStep=Mathf.Max(step,log.driveStep);
                    previous[j]=p;
                }
                log.driveMovement=Mathf.Max(log.driveMovement,Diff(extra));
                if(f==289)log.driveReturn=Diff(extra);
                log.drive++;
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
            for(int j=(int)driver.sequence+1;j<=5;j++)if(driver.Frames((Seq)j)>0){driver.sequence=(Seq)j;return true;}
            log.ok=log.play&&log.humanoid&&log.tray==205&&log.cycle==(log.id=="ID1"?480:96)&&log.expressions==log.expectedLights&&
                log.scale<.00003f&&log.hold<.02f&&log.drift<.02f&&log.travel>100&&log.trackError<.05f&&
                log.returnError<.05f&&(log.id!="225"||log.pallets==31)&&log.lampError<.0001f&&!log.shader.Contains("Error")&&
                (log.id!="ID1"||log.displayStates==10&&log.litMismatch==0&&log.shoes==144&&log.drive==289&&log.driveReturn<.02f&&log.driveMovement>2000)&&
                (log.id=="LR3"?log.displayStates==10&&log.litMismatch==0:log.cycleMovement>.01f)&&
                (log.id!="LD1"||log.gatling==145&&log.twin==145&&log.extraMovement>100)&&
                ((log.id=="LE2"||log.id=="LR1")?log.dock==145&&log.extraMovement>1:log.dock==0);
            driver.autoplay=false;driver.frame=1;driver.sequence=Seq.CoreTray;
            File.WriteAllText(Path.Combine(Out,log.id+".json"),JsonUtility.ToJson(log,true));
            Debug.Log("WIP17 "+log.id+" "+log.ok);
            return false;
        }
    }
    Camera cam;RenderTexture rt;Texture2D shot;MediaEncoder video;
    const int W=832,H=704;
    readonly string[][] sets={"82 225 06 89 189 LE2 LR1 ID1".Split(' ')};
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
    }
    void BeginSet(){
        frame=0;group++;
        if(group>=sets.Length){enabled=false;EditorApplication.Exit(good?0:1);return;}
        batch=sets[group].Select((x,i)=>new Unit(x,i)).ToArray();running=Enumerable.Repeat(true,batch.Length).ToArray();
    }
    void Draw(int slot,Unit u){
        int f=u.driver.frame;var seq=u.driver.sequence;
        bool service=seq==Seq.CoreTray;
        string id=u.log.id;
        bool front=service&&(id=="05"||id=="14"||id=="LD1");
        var box=u.bounds;var p=box.center;
        var dir=service?new Vector3(-.59f,.36f,front?1:-1):new Vector3(-.36f,.25f,1);
        bool drive=seq==Seq.TrackDrive;
        if(id=="82"&&seq==Seq.ArmsCycle&&f==69)dir=new Vector3(-1,.32f,.34f);
        if(drive)dir=new Vector3(-1,.105f,.25f);
        if(id=="ID1"&&seq==Seq.ArmsCycle&&f==144)dir=new Vector3(0,.70021f,1);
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
        var old=RenderTexture.active;
        bool breakdown=id=="LD1"&&seq>=Seq.ToGatling&&new[]{1,36,47,62,73,82,91,111,121,145}.Contains(f);
        if(drive||(id=="82"&&seq==Seq.ArmsCycle&&f==69)||breakdown||(service&&f==88)||(seq==Seq.ArmsCycle&&f==31)||(seq>=Seq.GuestDock&&f==125)||(id=="ID1"&&seq==Seq.ArmsCycle&&f==144)){
            RenderTexture.active=rt;
            shot.ReadPixels(new Rect(0,0,W,H),0,0,false);RenderTexture.active=old;
            if(drive){
                if(f==1)video=new MediaEncoder(Path.Combine(Out,"ID1-drive.mp4"),new VideoTrackAttributes{width=W,height=H,frameRate=new MediaRational(24),includeAlpha=false});
                if(f<289)video.AddFrame(shot);
                if(f==289){video.Dispose();video=null;}
            }
            if(!drive||f==1)File.WriteAllBytes(Path.Combine(Out,id+"-"+seq+((breakdown||f==144||f==69)?"-"+f:"")+".png"),shot.EncodeToPNG());
        }
    }
    void LateUpdate(){try{
        if(batch==null){BeginSet();return;}
        for(int i=0;i<batch.Length;i++){
            if(!running[i])continue;
            Unit u=batch[i];
            bool end=u.Inspect();
            if(frame==87||frame==235||u.driver.frame==125||(u.log.id=="82"&&u.driver.frame==69)||u.driver.sequence==Seq.TrackDrive||(u.log.id=="ID1"&&u.driver.frame==144))Draw(i,u);
            if(end&&!u.Advance()){running[i]=false;good&=u.log.ok;}
        }
        frame++;
        if(!running.Any(x=>x)){
            foreach(var u in batch)Object.Destroy(u.root);
            batch=null;
        }
    }catch(Exception e){Debug.LogException(e);enabled=false;EditorApplication.Exit(2);}}
}
#endif
