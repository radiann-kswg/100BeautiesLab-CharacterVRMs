#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.Media;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// Editor-only harness. Copy to the top level of Assets in the disposable project.
[DefaultExecutionOrder(30000)]
public sealed class Wip17Group : MonoBehaviour
{
    const string Flag="Wip17.Group";
    static readonly string[] ids={"82","89","93","124","189","225","280","381","382"};
    static readonly int[] normal={620,600,610,780,600,620,604,580,520};
    static readonly int[] armed={1540,1540,1460,1460,1540,1550,1470,1500,1380};
    static readonly string dir=Path.GetFullPath("WIP17Group");
    public static void Begin(){
        if(!Application.isBatchMode || !Application.dataPath.Replace('\\','/').EndsWith("/.cache/wip17/Unity/Assets"))
            throw new Exception("Use the isolated .cache/wip17/Unity batch project only.");
        // UniGLTF expects Linear. Set it in the disposable copy before any VRM starts.
        if(PlayerSettings.colorSpace!=ColorSpace.Linear)PlayerSettings.colorSpace=ColorSpace.Linear;
        EditorApplication.delayCall+=()=>EditorApplication.delayCall+=Launch;
    }
    static void Launch(){
        if(EditorApplication.isUpdating || EditorApplication.isCompiling){EditorApplication.delayCall+=Launch;return;}
        SessionState.SetBool(Flag,true);
        Resume();
        EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod] static void Resume(){
        EditorApplication.update-=StartCheck;
        if(SessionState.GetBool(Flag,false))EditorApplication.update+=StartCheck;
    }
    static void StartCheck(){
        if(!Application.isPlaying || EditorApplication.isCompiling)return;
        EditorApplication.update-=StartCheck;
        SessionState.EraseBool(Flag);
        Time.captureFramerate=24;
        Time.timeScale=1;
        QualitySettings.vSyncCount=0;
        new GameObject("WIP17 Play Mode inspection").AddComponent<Wip17Group>();
    }

    [Serializable] class Track{
        public string bone; public bool rotation; public float[] data;
        [NonSerialized] public Transform joint;
    }
    [Serializable] class Motion{public Track[] tracks;}
    [Serializable] class Row{
        public string model;
        public int checks,meshes,bones,channels,vertices;
        public float floorMm,heightMm,closedHeightMm,radiusMm,liveReturnMm,lastKeyMm,
            maxScaleError,maxPositionErrorMm,maxQuaternionError,maxSocketErrorMm,
            bayStartMm,bayEndMm,extractionMm,holdDriftMm,cycleDistanceMm;
        public bool validAvatar,ok;
    }
    [Serializable] class Report{
        public string unity,device,graphics;
        public bool playMode;
        public int fps,updateIntervals,screens,videoFrames;
        public float maxStepError;
        public List<Row> results=new();
    }
    sealed class Instance{
        public GameObject root;
        public AutomatonDeployment driver;
        public SkinnedMeshRenderer[] renderers;
        public Transform[] bones;
        public Transform bay, tray;
        public Track[] tracks;
        public Row row;
        public int layer;
        public bool armored;
        public float expected,ground,initialZ;
        public Vector3[][] baseline;
        public Vector3[] hold,initial;
        public Instance(int i,bool armor,int n){
            layer=6+n;armored=armor;expected=(armor?armed:normal)[i];
            ground=ids[i]=="280"?(armor?60:16):0;
            string tag="7274IS"+ids[i]+(armor?"-Armored":"");
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Units/"+tag+"-WIP.vrm");
            var motion=AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Units/"+tag+"-motion.json");
            if(!asset || !motion)throw new Exception("Missing pair "+tag);
            root=Object.Instantiate(asset); root.name=tag;
            var animator=root.GetComponentInChildren<Animator>(true);
            var map=new Dictionary<string,Transform>();
            foreach(var t in root.GetComponentsInChildren<Transform>(true)){
                t.gameObject.layer=layer; map[t.name]=t;
            }
            renderers=root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            foreach(var r in renderers)r.updateWhenOffscreen=true;
            bones=renderers.SelectMany(r=>r.bones).Distinct().ToArray();
            tracks=JsonUtility.FromJson<Motion>(motion.text).tracks;
            foreach(var tr in tracks)tr.joint=map[tr.bone];
            driver=root.AddComponent<AutomatonDeployment>();
            driver.Bind(motion);driver.autoCycle=true;
            driver.Sample(0);
            row=new Row{model=tag,channels=tracks.Length,bones=bones.Length,meshes=renderers.Length,
                validAvatar=animator&&animator.avatar&&animator.avatar.isHuman&&animator.avatar.isValid};
            if(armor){bay=map["Bay_L"];tray=map["CoreTray"];initialZ=tray.position.z;row.bayStartMm=1000*Mathf.Abs(bay.position.x);}
            initial=bones.Select(t=>t.position).ToArray();
        }
        public void Observe(int f){
            if(!driver.enabled || !driver.autoCycle || !root.activeInHierarchy)throw new Exception("Inactive "+row.model);
            row.checks++;
            foreach(var tr in tracks){
                if(tr.rotation){
                    int k=f*4;var d=tr.data;var a=tr.joint.localRotation;var b=new Quaternion(d[k],d[k+1],d[k+2],d[k+3]).normalized;
                    var err=new Vector4(a.x-b.x,a.y-b.y,a.z-b.z,a.w-b.w);
                    if(Quaternion.Dot(a,b)<0)err=new Vector4(a.x+b.x,a.y+b.y,a.z+b.z,a.w+b.w);
                    row.maxQuaternionError=Math.Max(row.maxQuaternionError,err.magnitude);
                }else{
                    int k=f*3;var d=tr.data;
                    row.maxPositionErrorMm=Math.Max(row.maxPositionErrorMm,1000*Vector3.Distance(tr.joint.localPosition,new Vector3(d[k],d[k+1],d[k+2])));
                }
            }
            if(f==87)hold=bones.Select(t=>t.position).ToArray();
            for(int j=0;j<bones.Length;j++){
                var t=bones[j];
                row.maxScaleError=Math.Max(row.maxScaleError,(t.lossyScale-Vector3.one).magnitude);
                row.cycleDistanceMm=Math.Max(row.cycleDistanceMm,1000*Vector3.Distance(initial[j],t.position));
                if(f>=87&&f<=117)row.holdDriftMm=Math.Max(row.holdDriftMm,1000*Vector3.Distance(hold[j],t.position));
            }
            row.maxSocketErrorMm=Math.Max(row.maxSocketErrorMm,driver.MaxSocketErrorMm());
            if(armored && f==87){
                row.bayEndMm=Mathf.Abs(bay.position.x)*1000;
                row.extractionMm=Mathf.Abs(tray.position.z-initialZ)*1000;
            }
            if(f==0 || f==87 || f==204)Bake(f);
        }
        public void Bake(int f){
            var mesh=new Mesh();float low=1e6f,high=-1e6f,err=0;
            if(f==0)baseline=new Vector3[renderers.Length][];
            for(int j=0;j<renderers.Length;j++){
                var r=renderers[j]; r.BakeMesh(mesh);
                var verts=mesh.vertices;var m=r.localToWorldMatrix;
                for(int k=0;k<verts.Length;k++){
                    var v=verts[k]=m.MultiplyPoint3x4(verts[k])*1000;
                    if(!float.IsFinite(v.sqrMagnitude))throw new Exception("Non-finite geometry "+row.model);
                    low=Math.Min(low,v.y);high=Math.Max(high,v.y);
                    if(!armored && f!=87)row.radiusMm=Math.Max(row.radiusMm,(v-new Vector3(0,174.7f,0)).magnitude);
                    if(f>=204)err=Math.Max(err,Vector3.Distance(baseline[j][k],v));
                }
                if(f==0){baseline[j]=verts;row.vertices+=verts.Length;}
            }
            Object.Destroy(mesh);
            if(f==0)row.closedHeightMm=high-low;
            if(f==87){row.heightMm=high-low;row.floorMm=low;}
            if(f==204)row.liveReturnMm=err;
            if(f==205)row.lastKeyMm=err;
        }
        public void Finish(){
            // Verify the final authored key separately AFTER observing the automatic wrap.
            driver.Sample(204);Bake(205);
            var a=row;
            a.ok=a.validAvatar&&a.checks==205&&a.channels>0&&a.vertices>0&&a.cycleDistanceMm>100
                &&a.maxScaleError<.00002f&&a.maxQuaternionError<.00002f&&a.maxPositionErrorMm<.01f
                &&a.maxSocketErrorMm<.01f&&a.holdDriftMm<.01f&&a.lastKeyMm<.01f&&a.liveReturnMm<.01f
                &&Math.Abs(a.floorMm-ground)<.01f&&Math.Abs(a.heightMm-expected)<.01f
                &&(armored?(Math.Abs(a.closedHeightMm-expected)<.01f&&Math.Abs(a.bayStartMm-102)<.01f
                    &&Math.Abs(a.bayEndMm-300)<.01f&&Math.Abs(a.extractionMm-490)<.01f)
                    :(a.radiusMm<175 && a.closedHeightMm<350));
            Debug.Log("PLAY17 "+JsonUtility.ToJson(a));
        }
    }
    readonly List<Instance> models=new();
    int first=-1,seen=-1;
    Report report;
    Camera cam;
    RenderTexture rt;
    Texture2D pic;
    Texture2D pair;
    FileStream videoCache;
    ColorSpace displaySpace;
    int warmup;
    int background=-1;
    void Studio(){
        foreach(var c in Camera.allCameras)c.enabled=false;
        foreach(var l in Object.FindObjectsByType<Light>())l.enabled=false;
        RenderSettings.ambientMode=AmbientMode.Flat;
        displaySpace=QualitySettings.activeColorSpace;
        bool linear=displaySpace==ColorSpace.Linear;
        RenderSettings.ambientLight=linear?new Color(.62f,.65f,.70f):new Color(.42f,.445f,.48f);
        RenderSettings.ambientIntensity=1;
        RenderSettings.fog=false;
        foreach(var p in new[]{(38f,-154f,linear?.87f:.54f),(25f,50f,linear?.42f:.27f)}){
            var l=new GameObject("Softbox").AddComponent<Light>();l.type=LightType.Directional;
            l.transform.rotation=Quaternion.Euler(p.Item1,p.Item2,0);l.intensity=p.Item3;
        }
        cam=new GameObject("WIP17 view").AddComponent<Camera>();cam.enabled=false;
        cam.orthographic=true;cam.nearClipPlane=.05f;cam.farClipPlane=15;
        cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.819f,.862f,.9f);
        cam.allowHDR=false;cam.allowMSAA=true;
        rt=new RenderTexture(576,576,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};
        rt.Create();cam.targetTexture=rt;
        pic=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);
        pair=new Texture2D(1728,1728,TextureFormat.RGBA32,false);
        videoCache=new FileStream(Path.Combine(dir,"pair.raw"),FileMode.Create,FileAccess.ReadWrite,FileShare.None,65536,FileOptions.DeleteOnClose);
    }
    void Encode(){
        videoCache.Flush();videoCache.Position=0;
        var bytes=new byte[1728*1728*4];
        using var encoder=new MediaEncoder(Path.Combine(dir,"7274-9-cycle.mp4"),new VideoTrackAttributes{
            width=1728,height=1728,frameRate=new MediaRational(24),includeAlpha=false
        });
        for(int i=0;i<204;i++){
            int p=0;
            while(p<bytes.Length){
                int count=videoCache.Read(bytes,p,bytes.Length-p);
                if(count==0)throw new EndOfStreamException("truncated capture");
                p+=count;
            }
            pair.LoadRawTextureData(bytes);pair.Apply(false);
            if(!encoder.AddFrame(pair))throw new Exception("Video write failed at "+i);
            report.videoFrames++;
        }
        videoCache.Dispose();videoCache=null;
    }
    void Photograph(Instance m,int f, bool video=false){
        float size=m.armored ? (m.row.model.Contains("182")?2.48f:2.18f) : (f==0?.432f:f==87?m.expected*.00138f:1.12f);
        var target=new Vector3(0,(m.armored||f==87?m.expected/2000f+m.ground/1000f:(f==0?.1747f:.31f)),m.armored&&f==87?.065f:0);
        var eye=new Vector3(-.48f,.235f,1f).normalized;
        if(video){
            float t=Math.Min(f,204-f);
            float u=Mathf.SmoothStep(0,1,Mathf.Clamp01((t-6)/57));
            size=.55f+.42f*u+.235f*Mathf.Sin(Mathf.PI*u);
            target=new Vector3(0,Mathf.Lerp(.1747f,m.expected/2000f,u),0);
            eye=new Vector3(-.33f-.10f*u,.75f-.52f*u,1f).normalized;
        }else if(m.armored && f==87)eye=new Vector3(-.94f,.285f,1).normalized;
        cam.orthographicSize=size*.5f;
        cam.transform.position=target+eye*4f; cam.transform.LookAt(target);
        cam.cullingMask=1<<m.layer;
        bool previous=GL.sRGBWrite;GL.sRGBWrite=rt.sRGB;
        cam.Render();
        var saved=RenderTexture.active;RenderTexture.active=rt;
        var tex=video?pair:pic;
        tex.ReadPixels(new Rect(0,0,rt.width,rt.height),video?(m.layer-6)%3*576:0,video?(2-(m.layer-6)/3)*576:0,false);
        RenderTexture.active=saved;GL.sRGBWrite=previous;
        if(video)return;
        pic.Apply(false);
        File.WriteAllBytes(Path.Combine(dir,m.row.model+"-F"+(f+1).ToString("000")+".png"),pic.EncodeToPNG());
        report.screens++;
    }
    Texture2D closeups;
    void Detail(int f){
        if(f==0)closeups=new Texture2D(2304,1152,TextureFormat.RGBA32,false);
        for(int row=0;row<2;row++){
            var schedule=row==0?new[]{57,66,72,88}:new[]{48,61,73,88};
            int col=Array.IndexOf(schedule,f+1);
            if(col<0)continue;
            var target=row==0?new Vector3(0,.438f,.13f):new Vector3(0,.124f,.156f);
            var eye=row==0?new Vector3(-.39f,.32f,1):new Vector3(-.13f,.08f,1);
            cam.orthographicSize=row==0?.141f:.167f;
            cam.transform.position=target+eye.normalized*4f;
            cam.transform.LookAt(target);
            cam.cullingMask=1<<models[3+row].layer;
            var saved=RenderTexture.active;
            bool previous=GL.sRGBWrite;GL.sRGBWrite=rt.sRGB;
            cam.Render();
            RenderTexture.active=rt;
            closeups.ReadPixels(new Rect(0,0,576,576),576*col,576*(1-row),false);
            RenderTexture.active=saved;GL.sRGBWrite=previous;
        }
        if(f==87){
            closeups.Apply(false);
            File.WriteAllBytes(Path.Combine(dir,"124-189-motion.png"),closeups.EncodeToPNG());
            Object.Destroy(closeups);
        }
    }
    void LateUpdate(){
        try{
            // The batch editor may still report Gamma in its first LateUpdate
            // even if subsequent game frames run in Linear. Allocate the RT
            // only when the game view has initialized its graphics context.
            if(warmup==0){
                var tag="Assets/Units/7274IS381-WIP.vrm";
                var initial=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(tag));
                Object.Destroy(initial,2f/24f);
            }
            if(warmup++<8)return;
            if(first<0){
                first=Time.frameCount;
                Directory.CreateDirectory(dir);
                report=new Report {unity=Application.unityVersion,device=SystemInfo.graphicsDeviceName,graphics=SystemInfo.graphicsDeviceType.ToString(),playMode=Application.isPlaying,fps=Time.captureFramerate};
                if(!report.playMode || report.graphics=="Null")throw new Exception("Need GPU Play Mode");
                Studio();
                foreach(bool a in new[]{false})for(int i=0;i<ids.Length;i++)models.Add(new Instance(i,a,models.Count));
            }
            int f=Time.frameCount-first;
            if(QualitySettings.activeColorSpace!=displaySpace)throw new Exception("Color space changed after warm-up");
            if(f!=seen+1)throw new Exception("Skipped frame "+f);
            seen=f;report.updateIntervals=f;
            if(f>0)report.maxStepError=Math.Max(report.maxStepError,Math.Abs(Time.deltaTime*24-1));
            foreach(var m in models)m.Observe(f);
            if(f<204){
                foreach(var m in models)Photograph(m,f,true);
                var frame=pair.GetRawTextureData();
                if(f==0)background=frame[0];
                if(Math.Abs(frame[0]-background)>3 || background<195)throw new Exception("Unstable GPU readback "+frame[0]);
                if(f<3 || f%24==0)Debug.Log($"LIGHT {f} {frame[0]} {frame[1]} {frame[2]} {QualitySettings.activeColorSpace} {rt.sRGB}");
                videoCache.Write(frame,0,frame.Length);
                if(f==0||f==41||f==87){
                    pair.Apply(false);
                    File.WriteAllBytes(Path.Combine(dir,"nine-F"+(f+1).ToString("000")+".png"),pair.EncodeToPNG());
                }
            }
            if(f==0||f==41||f==87){
                foreach(var m in models)Photograph(m,f);
                Debug.Log("PLAY17 captured "+(f+1));
            }
            if(f<=87)Detail(f);
            if(f<204)return;
            Encode();
            foreach(var m in models){m.Finish();report.results.Add(m.row);}
            File.WriteAllText(Path.Combine(dir,"play.json"),JsonUtility.ToJson(report,true));
            bool passed=report.maxStepError<1e-5f&&report.screens==27&&report.results.Count==9&&report.results.All(a=>a.ok);
            Debug.Log("PLAY17 complete "+passed+" "+report.device);
            enabled=false;EditorApplication.Exit(passed?0:1);
        }catch(Exception e){Debug.LogException(e);enabled=false;videoCache?.Dispose();EditorApplication.Exit(2);}
    }
}
#endif
