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
public sealed class FleetPlay : MonoBehaviour
{
    const string Flag="Fleet27.Play";
    [Serializable] class Unit { public string id,model,version,file,sha,motion; }
    [Serializable] class ListFile { public Unit[] units; }
    static string dir => Path.Combine(Directory.GetParent(Application.dataPath).Parent.FullName,"FleetResults");
    public static void Begin(){
        if(!Application.isBatchMode || !Application.dataPath.Replace('\\','/').EndsWith("/.cache/pr8-core35/Project/Assets"))
            throw new Exception("Use the isolated .cache/pr8-core35/Project batch project only.");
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
        new GameObject("Fleet27 Play Mode inspection").AddComponent<FleetPlay>();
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
            minDuringMm=1e6f,holdDriftMm,cycleDistanceMm,maxBakeDeltaMm,lowestFrame,
            heightAt118,peakReverseMm;
        public string id,sha,version;
        public float[] gpuFloorMm;
        public int badShaders,checkedMaterials,pairedMaps;
        public bool floorOK;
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
        public FleetFloor floor;
        public Dictionary<int,float> baked=new();
        public Bounds photo;
        public Track[] tracks;
        public Row row;
        public int layer;
        public Vector3[][] baseline;
        public Vector3[] hold,initial;
        public Instance(Unit u,int n){
            layer=6+n;
            string tag=u.model;
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(u.file);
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
            row.id=u.id;row.sha=u.sha;row.version=u.version;
            foreach(var mat in renderers.SelectMany(r=>r.sharedMaterials).Distinct()){
                row.checkedMaterials++;
                if(!mat || !mat.shader || !mat.shader.isSupported || mat.shader.name.Contains("InternalErrorShader")){
                    row.badShaders++;continue;
                }
                if(mat.HasProperty("_MainTex") && mat.GetTexture("_MainTex")
                   && mat.HasProperty("_MetallicGlossMap") && mat.GetTexture("_MetallicGlossMap"))row.pairedMaps++;
            }
            floor=new FleetFloor(renderers,bones);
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
            if(f==0||f==13||f==42||f==87||f==117||f==162||f==204)Bake(f);
            floor.Sample(f*4);
            if(f<204){
                for(int j=1;j<4;j++){
                    driver.Sample(f+j*.25f);
                    floor.Sample(f*4+j);
                }
                driver.Sample(f);
            }
        }
        public void Bake(int f){
            var mesh=new Mesh();float low=1e6f,high=-1e6f,err=0;
            bool firstPoint=true;
            if(f==0)baseline=new Vector3[renderers.Length][];
            for(int j=0;j<renderers.Length;j++){
                var r=renderers[j]; r.BakeMesh(mesh);
                var verts=mesh.vertices;var m=r.localToWorldMatrix;
                for(int k=0;k<verts.Length;k++){
                    var v=verts[k]=m.MultiplyPoint3x4(verts[k])*1000;
                    if(!float.IsFinite(v.sqrMagnitude))throw new Exception("Non-finite geometry "+row.model);
                    if(firstPoint){photo=new Bounds(v,Vector3.zero);firstPoint=false;}else photo.Encapsulate(v);
                    low=Math.Min(low,v.y);high=Math.Max(high,v.y);
                    if(f==0)row.radiusMm=Math.Max(row.radiusMm,(v-new Vector3(0,174.7f,0)).magnitude);
                    if(f==204||f==205||f==207)err=Math.Max(err,Vector3.Distance(baseline[j][k],v));
                }
                if(f==0){baseline[j]=verts;row.vertices+=verts.Length;}
            }
            Object.Destroy(mesh);
            if(f==0)row.closedHeightMm=high-low;
            if(f==87){row.heightMm=high-low;row.floorMm=low;}
            if(f==117)row.heightAt118=high-low;
            if(f<=204)baked.Add(4*f,low);
            if(f==204)row.liveReturnMm=err;
            if(f==205)row.lastKeyMm=err;
        }
        public void Finish(){
            // Verify the final authored key separately AFTER observing the automatic wrap.
            driver.Sample(204);Bake(205);
            driver.autoCycle=false;driver.deployment=0;
        }
        public void Verdict(){
            var a=row;
            a.gpuFloorMm=floor.Read();
            foreach(var kv in baked)
                a.maxBakeDeltaMm=Mathf.Max(a.maxBakeDeltaMm,Mathf.Abs(a.gpuFloorMm[kv.Key]-kv.Value));
            for(int k=0;k<817;k++){
                if(a.gpuFloorMm[k]<a.minDuringMm){a.minDuringMm=a.gpuFloorMm[k];a.lowestFrame=1+k*.25f;}
                a.peakReverseMm=Mathf.Max(a.peakReverseMm,Mathf.Abs(a.gpuFloorMm[k]-a.gpuFloorMm[816-k]));
            }
            a.floorOK=a.minDuringMm>=-.001f;
            a.ok=a.validAvatar && a.checks==205 && a.channels>0 && a.vertices>0 && a.cycleDistanceMm>50
                && a.maxScaleError<.00002f && a.maxQuaternionError<.00005f && a.maxPositionErrorMm<.01f
                && a.maxSocketErrorMm<.01f && a.holdDriftMm<.01f && a.lastKeyMm<.01f && a.liveReturnMm<.01f
                && Mathf.Abs(a.heightAt118-a.heightMm)<.01f && a.radiusMm<175 && a.closedHeightMm<350
                && a.maxBakeDeltaMm<.001f && a.badShaders==0;
            Debug.Log($"FLEET {a.id} play={a.ok} y={a.minDuringMm} frame={a.lowestFrame} shader={a.badShaders} gpu={a.maxBakeDeltaMm}");
            floor.Dispose();
            Object.Destroy(root);
        }
    }
    Unit[] inputs;
    int current;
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
        cam=new GameObject("Fleet27 view").AddComponent<Camera>();cam.enabled=false;
        cam.orthographic=true;cam.nearClipPlane=.05f;cam.farClipPlane=15;
        cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.819f,.862f,.9f);
        cam.allowHDR=false;cam.allowMSAA=true;
        rt=new RenderTexture(800,800,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};
        rt.Create();cam.targetTexture=rt;
        pic=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);
    }
    void Photograph(Instance m,int f,string view=""){
        var eye=new Vector3(-.63f,f==204?.43f:.23f,1f).normalized;
        var target=m.photo.center*.001f;
        var right=Vector3.Cross(Vector3.up,eye).normalized;
        var up=Vector3.Cross(eye,right);
        float Range(Vector3 v)=>Vector3.Dot(m.photo.size,new Vector3(Math.Abs(v.x),Math.Abs(v.y),Math.Abs(v.z)));
        float size=f==204?.465f:Math.Max(Range(right),Range(up))*.00109f;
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
    void StartGroup(){
        for(int i=0;i<4 && current<inputs.Length;i++)models.Add(new Instance(inputs[current++],i));
        first=Time.frameCount;seen=-1;
    }
    void LateUpdate(){
        try{
            if(warmup++<8)return;
            if(inputs==null){
                inputs=JsonUtility.FromJson<ListFile>(File.ReadAllText(Path.Combine(dir,"input.json"))).units;
                if(inputs.Length==0 || inputs.Select(u=>u.model).Distinct().Count()!=inputs.Length)throw new Exception("Check input list");
                report=new Report{unity=Application.unityVersion,device=SystemInfo.graphicsDeviceName,graphics=SystemInfo.graphicsDeviceType.ToString(),playMode=Application.isPlaying,fps=Time.captureFramerate};
                if(!report.playMode || !SystemInfo.supportsComputeShaders || report.graphics=="Null")throw new Exception("Need GPU Play Mode");
                Studio();
            }
            if(models.Count==0)StartGroup();
            int f=Time.frameCount-first;
            if(f!=seen+1 || QualitySettings.activeColorSpace!=displaySpace)throw new Exception("Invalid update "+f);
            seen=f;
            if(f>0){
                report.updateIntervals++;
                report.maxStepError=Math.Max(report.maxStepError,Math.Abs(Time.deltaTime*24-1));
            }
            foreach(var m in models){
                m.Observe(f);
                if(f==87 || f==162 || f==204)Photograph(m,f);
            }
            if(f<204)return;
            foreach(var m in models){
                m.Finish();m.Verdict();report.results.Add(m.row);
            }
            models.Clear();
            File.WriteAllText(Path.Combine(dir,"play.json"),JsonUtility.ToJson(report,true));
            if(current<inputs.Length){Resources.UnloadUnusedAssets();return;}
            bool passed=report.maxStepError<1e-5f&&report.screens==3*inputs.Length&&report.results.All(a=>a.ok);
            Debug.Log("FLEET complete "+passed+" "+report.device);
            enabled=false;EditorApplication.Exit(passed?0:1);
        }catch(Exception e){Debug.LogException(e);enabled=false;EditorApplication.Exit(2);}
    }
}
#endif
