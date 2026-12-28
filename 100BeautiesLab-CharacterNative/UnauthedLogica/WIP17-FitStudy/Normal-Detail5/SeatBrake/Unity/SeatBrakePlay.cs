#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;

using UnityEngine.Rendering;
using Object = UnityEngine.Object;

// Editor-only harness. Copy to the top level of Assets in the disposable project.
[DefaultExecutionOrder(30000)]
public sealed class SeatBrakePlay : MonoBehaviour
{
    const string Flag="SeatBrake.Play";
    static readonly string[] ids={"11","273","30","27","280"};
    static readonly int[] normal={730,630,760,744,604};
    static string dir => Path.Combine(Directory.GetParent(Application.dataPath).Parent.FullName,"SeatBrakeResult");
    public static void Begin(){
        if(!Application.isBatchMode || !Application.dataPath.Replace('\\','/').EndsWith("/.cache/contact5/Project/Assets"))
            throw new Exception("Use the isolated .cache/contact5/Project batch project only.");
        // UniGLTF expects Linear. Set it in the disposable copy before any VRM starts.
        if(PlayerSettings.colorSpace!=ColorSpace.Linear)PlayerSettings.colorSpace=ColorSpace.Linear;
        EditorApplication.delayCall+=()=>EditorApplication.delayCall+=Launch;
    }
    static void Launch(){
        if(EditorApplication.isUpdating || EditorApplication.isCompiling){EditorApplication.delayCall+=Launch;return;}
        // VRM shaders may still have been importing during the first refresh.
        foreach(var id in ids){
            var path="Assets/SeatBrakeTrial/7274IS"+id+"-WIP.vrm";
            if(!AssetDatabase.LoadAssetAtPath<GameObject>(path)){
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
                if(!AssetDatabase.LoadAssetAtPath<GameObject>(path))throw new Exception("No VRM after shader refresh "+path);
            }
        }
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
        new GameObject("Normal-Detail5 Play Mode inspection").AddComponent<SeatBrakePlay>();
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
            restFloorMm,restReturnMm,minDuringMm=1e6f,maxTouchMm,holdDriftMm,cycleDistanceMm;
        public int rockChecks, pairedMaps,rideChecks;public float gpuCpuMm;
        public float rideFloorMin=1e5f,rideFloorMax=-1e5f,forwardMm,reverseMm,resetMm;
        public float gpuMinMm, gpuFrame; public string sha;
        public float maxRockFloorErrorMm;
        public bool validAvatar,ok;
    }
    [Serializable] class Report{
        public string unity,device,graphics;
        public bool playMode;
        public int fps,updateIntervals,screens;
        public float maxStepError;
        public List<Row> results=new();
    }
    sealed class Instance{
        public GameObject root;
        public AutomatonDeployment driver;
        public SkinnedMeshRenderer[] renderers;
        public Transform[] bones;
        public ContactFloor gpu;
        public CoreBalance rock; public CoreRide ride;
        public Track[] tracks;
        public Row row;
        public int layer,handover;
        public List<(int key,float y)> witness=new();
        public float lastLow;

        public float expected,ground;
        public Vector3[][] baseline;
        public Vector3[] hold,initial;
        public Instance(int i,int n){
            layer=6+n;expected=normal[i];handover=new[]{46,48,50,43,47}[i];
            ground=ids[i]=="280"||ids[i]=="27"?16:0;
            string tag="7274IS"+ids[i];
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/SeatBrakeTrial/"+tag+"-WIP.vrm");
            var motion=new TextAsset(File.ReadAllText(Path.Combine(dir,tag+"-motion.json"))) {name=tag+"-motion"};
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
            gpu=new ContactFloor(renderers,bones,817+49+398);
            var materials=renderers.SelectMany(x=>x.sharedMaterials).Distinct();
            foreach(var mat in materials) {
                if(!mat||!mat.shader||!mat.shader.isSupported||mat.shader.name.Contains("InternalErrorShader"))
                    throw new Exception("Invalid material "+tag);
                if(mat.HasProperty("_MainTex") && mat.GetTexture("_MainTex") &&
                   mat.HasProperty("_MetallicGlossMap") && mat.GetTexture("_MetallicGlossMap")) row.pairedMaps++;
            }
            using(var hasher=System.Security.Cryptography.SHA256.Create())
                row.sha=BitConverter.ToString(hasher.ComputeHash(File.ReadAllBytes("Assets/SeatBrakeTrial/"+tag+"-WIP.vrm"))).Replace("-","").ToLowerInvariant();
            rock=root.AddComponent<CoreBalance>();
            string json=File.ReadAllText(Path.Combine(dir,tag+"-balance.json"));
            if(!json.Contains(row.sha))throw new Exception("Wrong balance version "+tag);
            rock.Bind(new TextAsset(json){name=tag+"-balance"});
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
            if(f==0 || f==87 || f==204)Bake(f);
            gpu.Sample(f*4);
            if(f<204){
                for(int j=1;j<=3;j++){driver.Sample(f+.25f*j);gpu.Sample(4*f+j);}
                driver.Sample(f);
            }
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
                    if(f==0)row.radiusMm=Math.Max(row.radiusMm,(v-new Vector3(0,174.7f,0)).magnitude);
                    if(f==204||f==205||f==207||f==210)err=Math.Max(err,Vector3.Distance(baseline[j][k],v));
                }
                if(f==0){baseline[j]=verts;row.vertices+=verts.Length;}
            }
            Object.Destroy(mesh);
            if(f==0)row.closedHeightMm=high-low;
            if(f==87){row.heightMm=high-low;row.floorMm=low;}
            if(f<=87)row.minDuringMm=Math.Min(row.minDuringMm,low);
            if(ground==0 && f>=16 && f<=75)row.maxTouchMm=Math.Max(row.maxTouchMm,low);
            if(f==206)row.restFloorMm=low;

            if(f==207)row.restReturnMm=err;
            if(f==209)lastLow=low;
            if(f==210)row.resetMm=Mathf.Max(row.resetMm,err);
            if(f==204)row.liveReturnMm=err;
            if(f==205)row.lastKeyMm=err;
        }
        public void Finish(){
            // Verify the final authored key separately AFTER observing the automatic wrap.
            driver.Sample(204);Bake(205);
            driver.autoCycle=false;driver.deployment=0;
            rock.Play();
        }
        public void Verdict(){
            var a=row;
            var h=gpu.Read();
            gpu.Dispose();
            foreach(var w in witness)a.gpuCpuMm=Mathf.Max(a.gpuCpuMm,Mathf.Abs(w.y-h[w.key]));
            a.gpuMinMm=h.Take(817).Min();
            a.gpuFrame=1+.25f*Array.IndexOf(h,a.gpuMinMm);
            a.minDuringMm=a.gpuMinMm;
            if(ground==0)a.maxTouchMm=h.Skip(64).Take(237).Max();
            a.rockChecks=49;
            a.maxRockFloorErrorMm=h.Skip(817).Take(49).Max(x=>Mathf.Abs(x));
            a.rideChecks=h.Length-866;
            a.rideFloorMin=h.Skip(866).Min();a.rideFloorMax=h.Skip(866).Max();
            a.ok=witness.Count==8 && a.gpuCpuMm<.001f && a.rideChecks==398 && a.rideFloorMin>-.001f && a.rideFloorMax<.01f && a.forwardMm>400 && a.reverseMm>400 && a.resetMm<.01f && a.pairedMaps>=2 && a.gpuMinMm>=-.001f && !rock.Playing && a.rockChecks==49&&a.maxRockFloorErrorMm<.01f&&a.validAvatar&&a.checks==205&&a.channels>0&&a.vertices>0&&a.cycleDistanceMm>100
                &&a.maxScaleError<.00002f&&a.maxQuaternionError<.00002f&&a.maxPositionErrorMm<.01f
                &&a.maxSocketErrorMm<.01f&&a.holdDriftMm<.01f&&a.lastKeyMm<.01f&&a.liveReturnMm<.01f
                &&Math.Abs(a.floorMm-ground)<.01f&&Math.Abs(a.heightMm-expected)<.01f
                &&a.radiusMm<175 && a.closedHeightMm<350
                &&a.minDuringMm>-.01f && Math.Abs(a.restFloorMm)<.01f && a.restReturnMm<.01f;
            Debug.Log("SERVICE5 "+JsonUtility.ToJson(a));
        }
    }
    readonly List<Instance> models=new();
    int first=-1,seen=-1;
    Report report;
    Camera cam;
    RenderTexture rt;
    Texture2D pic;
    ColorSpace displaySpace;
    int warmup;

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
        cam=new GameObject("Normal-Detail5 view").AddComponent<Camera>();cam.enabled=false;
        cam.orthographic=true;cam.nearClipPlane=.05f;cam.farClipPlane=15;
        cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.819f,.862f,.9f);
        cam.allowHDR=false;cam.allowMSAA=true;
        rt=new RenderTexture(960,960,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};
        rt.Create();cam.targetTexture=rt;
        pic=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);
    }
    // An inspection camera sees only the selected shell and its rod, using
    // their live transforms and original materials. All layers are restored.
    void InspectGuide(Instance m,int f,bool upper,bool right) {
        string side=right?"R":"L";
        string rod="Rail door rod "+side+(upper?" 490":" 400");
        string shell=upper?"V2_rail top "+(right?"A":"B"):"V2_"+side+" window";
        SkinnedMeshRenderer FindPart(string key) => m.renderers.Single(r=>r.name==key || r.sharedMesh.name==key || r.sharedMesh.name==key+".001");
        var bar=FindPart(rod);
        var face=FindPart(shell); var slide=FindPart("Seat"+side+(upper?"490":"400")+" insert"); int priorSlide=slide.gameObject.layer;
        Mesh temp=new Mesh();
        int beforeBar=bar.gameObject.layer,beforeFace=face.gameObject.layer;
        bool srgb=GL.sRGBWrite;var saved=RenderTexture.active;
        try {
            bar.BakeMesh(temp);
            var centre=bar.transform.TransformPoint(temp.bounds.center);
            slide.gameObject.layer=bar.gameObject.layer=face.gameObject.layer=29;
            cam.cullingMask=1<<29;
            cam.orthographicSize=upper?.018f:.014f;
            cam.transform.position=centre+new Vector3(0,0,-2f);
            cam.transform.LookAt(centre);
            GL.sRGBWrite=rt.sRGB;cam.Render();
            RenderTexture.active=rt;pic.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);pic.Apply(false);
            File.WriteAllBytes(Path.Combine(dir,m.row.model+"-F"+(f+1).ToString("000")+"-"+side+(upper?"490":"400")+".png"),pic.EncodeToPNG());
            report.screens++;
        } finally {
            RenderTexture.active=saved;GL.sRGBWrite=srgb;
            slide.gameObject.layer=priorSlide;bar.gameObject.layer=beforeBar;face.gameObject.layer=beforeFace;
            Object.Destroy(temp);
        }
    }
    void Photograph(Instance m,int f,string view=""){
        float size=f>=204?.45f:f==87?m.expected*.00150f:f==11?.76f:1.04f;
        var target=new Vector3(0,f>=204?.17f:f==87?m.expected/2000f+m.ground/1000f:f==11?.245f:.32f,0);
        var eye=new Vector3(-.63f,f>=204?.36f:f==87?.24f:.095f,1f).normalized;
        if(view=="-Bearing"){
            size=.38f;target=new Vector3(0,.152f,0);eye=new Vector3(-.96f,.085f,.32f).normalized;
            if(m.row.model=="7274IS273")size=.465f;
        }
        if(view=="-Shoe"){
            size=.140f;target=new Vector3(0,.008f,0);eye=new Vector3(.23f,-1f,.42f).normalized;
        }
        if(view=="-Slide"){
            size=f<4?.071f:.138f;target=new Vector3(.099f,.222f,-.130f);eye=new Vector3(.9f,.62f,-1f).normalized;
        }
        if(view=="-Side"){
            size=f==87?.52f:.402f;
            target=new Vector3(0,f==87?m.expected*.00070f+m.ground*.001f:.176f,0);
            eye=new Vector3(-1,.43f,.29f).normalized;
        }
        if(view=="-Forward"||view=="-Reverse"){
            target=m.root.transform.TransformPoint(new Vector3(0,.1747f,0));
            target.y=.177f;size=.457f;
            eye=new Vector3(-.72f,.21f,.83f).normalized;
        }
        if(view=="-Pads"){
            if(m.row.model=="7274IS273"){
                size=.204f;target=new Vector3(0,.19f,.15f);eye=new Vector3(.31f,.23f,1).normalized;
            }else{
                size=f<3?.072f:.122f;target=new Vector3(.113f,.116f,-.112f);eye=new Vector3(.89f,-.52f,-1).normalized;
            }
        }
        if(view=="-Gate"||view=="-GateAlt"){
            float y=f==0?.2227f:f==21?.231f:f==58?.4974f:.52565f;
            float x=(f==0?.073f:f==87?.095f:.124f)*(view=="-Gate"?1:-1);
            float z=f==0?-.143f:f==87?-.106f:-.110f;
            target=new Vector3(x,y,z);
            size=.082f;
            eye=(f==0||f==87)?new Vector3(.45f*Mathf.Sign(x),.15f,-1f).normalized:new Vector3(Mathf.Sign(x),.15f,-.63f).normalized;
        }
        cam.orthographicSize=size*.5f;
        cam.transform.position=target+eye*4f; cam.transform.LookAt(target);
        cam.cullingMask=1<<m.layer;
        bool previous=GL.sRGBWrite;GL.sRGBWrite=rt.sRGB;
        cam.Render();
        var saved=RenderTexture.active;RenderTexture.active=rt;
        pic.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);
        RenderTexture.active=saved;GL.sRGBWrite=previous;
        pic.Apply(false);
        File.WriteAllBytes(Path.Combine(dir,m.row.model+"-F"+(f+1).ToString("000")+view+".png"),pic.EncodeToPNG());
        report.screens++;
    }
    void LateUpdate(){
        try{
            // The batch editor may still report Gamma in its first LateUpdate
            // even if subsequent game frames run in Linear. Allocate the RT
            // only when the game view has initialized its graphics context.
            if(warmup==0){
                var tag="Assets/SeatBrakeTrial/7274IS11-WIP.vrm";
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
                for(int i=0;i<ids.Length;i++)models.Add(new Instance(i,models.Count));
            }
            int f=Time.frameCount-first;
            if(QualitySettings.activeColorSpace!=displaySpace)throw new Exception("Color space changed after warm-up");
            if(f!=seen+1)throw new Exception("Skipped frame "+f);
            seen=f;report.updateIntervals=f;
            if(f>0)report.maxStepError=Math.Max(report.maxStepError,Math.Abs(Time.deltaTime*24-1));
            if(f<=204){
                foreach(var m in models)m.Observe(f);
                foreach(var m in models)
                    if(f==11 || f==36 || f+1==m.handover || f==62 || f==87 || f==204)Photograph(m,f);
                if(f==0||f==2||f==6||f==9||f==11||f==16||f==21||f==24){
                    foreach(bool right in new[]{false,true}){
                        if(f<=2||f==11||f==16)InspectGuide(models[2],f,false,right);
                        InspectGuide(models[2],f,true,right);
                    }
                }
                if(f==0||f==21||f==58||f==87){Photograph(models[2],f,"-Gate");Photograph(models[2],f,"-GateAlt");} if(f==0 || f==2 || f==5)foreach(int idx in new[]{0,1,4})Photograph(models[idx],f,"-Pads"); if(f==0 || f==3 || f==5 || f==9)Photograph(models[2],f,"-Slide");
                if(f==87 || f==204)foreach(var m in models)Photograph(m,f,"-Side");
                if(f==87)foreach(var m in models)Photograph(m,f,"-Bearing");
                if(f==204)foreach(var m in models){
                    Photograph(m,f,"-Shoe");
                    m.Finish();
                }
                return;
            }
            int t=f-204;
            foreach(var m in models){

                if(t>=12 && t<=60)m.gpu.Sample(817+t-12);
                if(t==24 || t==48)Photograph(m,f,"-Rock");
                if(t==12){m.Bake(206);Photograph(m,f);}
                if(t==72){
                    m.Bake(207);m.rock.Restore();
                    string json=File.ReadAllText(Path.Combine(dir,m.row.model+"-ride.json"));
                    if(!json.Contains(m.row.sha))throw new Exception("Mismatched run");
                    m.ride=m.root.AddComponent<CoreRide>();
                    m.ride.Bind(new TextAsset(json){name=m.row.model+"-ride"});
                }
            }
            if(t<72)return;
            int tick=t-72, span=CoreRide.End+1;
            bool forward=tick<span;
            int pos=tick%span;
            foreach(var m in models){
                if(pos==0)m.ride.StartRide(forward);
                if((pos<CoreRide.End)!=m.ride.Playing)throw new Exception("Lost playback");
                if(pos>=12)m.gpu.Sample(866+(forward?0:199)+pos-12);
                if(pos==12||pos==60||pos==138||pos==210){
                    m.Bake(209);
                    m.witness.Add((866+(forward?0:199)+pos-12,m.lastLow));
                }
                if(pos==12||pos==60||pos==138)Photograph(m,f,forward?"-Forward":"-Reverse");
                if(pos==CoreRide.End){
                    var c=m.root.transform.TransformPoint(new Vector3(0,.1747f,0));
                    float horizontal=1000*new Vector2(c.x,c.z).magnitude;
                    if(forward)m.row.forwardMm=horizontal;else m.row.reverseMm=horizontal;
                    m.ride.Restore();m.Bake(210);
                    if(!forward){m.Verdict();report.results.Add(m.row);}
                }
            }
            if(tick<2*span-1)return;
            File.WriteAllText(Path.Combine(dir,"play.json"),JsonUtility.ToJson(report,true));
            bool passed=report.maxStepError<1e-5f&&report.screens==140&&report.results.Count==5&&report.results.All(a=>a.ok);
            Debug.Log("SERVICE5 complete "+passed+" "+report.device);
            enabled=false;EditorApplication.Exit(passed?0:1);
        }catch(Exception e){Debug.LogException(e);enabled=false;EditorApplication.Exit(2);}
    }
}
#endif
