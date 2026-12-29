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
public sealed class StampCheck : MonoBehaviour
{
    const string Flag="72TS.Play";
    static string dir => Path.GetFullPath(Path.Combine(Application.dataPath,"../../StampOutput"));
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
        new GameObject("72TS Play Mode inspection").AddComponent<StampCheck>();
    }


    [Serializable] public class Meta {
        public string model,sha;
        public float[] outer,cap,tray,flank;
        public float flankHeight,height,stroke,nominalMm;
        public int triangles;
    }
    [Serializable] class Mark {
        public string id;
        public int pixels;
        public float iou,mirrorX,mirrorY,precision,recall,light,dark,contrast;
    }
    [Serializable] class Asset {
        public string id,sha;
        public bool human,shaders;
        public int meshes,triangles,fps,frames,lamps;
        public float heightMm,returnMm,excursionMm,lightError;
    }
    [Serializable] class Report {
        public string unity,gpu,api;
        public bool play,compute;
        public List<Asset> models=new();
        public List<Mark> marks=new();
    }
    readonly Report report=new();
    const string Base="Assets/StampStudy/";
    ComputeShader shader;
    Camera cam;
    Light key;
    Texture2D shoh,sym;
    RenderTexture target;
    string[] ids;
    int index=-1,frame;
    Meta meta;
    Asset current;
    GameObject body;
    bool armed;
    SkinnedMeshRenderer[] skins;
    Transform moving;
    Vector3 origin;
    ArmedMotion arm;
    AutomatonDeployment normal;
    Vector3 Mm(float[] p)=>new Vector3(-p[0],p[2],-p[1])*.001f;
    void Prepare(){
        foreach(var c in Camera.allCameras)c.enabled=false;
        foreach(var l in Object.FindObjectsByType<Light>())l.enabled=false;
        RenderSettings.ambientMode=AmbientMode.Flat;
        RenderSettings.ambientLight=new Color(.53f,.55f,.58f);
        key=new GameObject("Key").AddComponent<Light>();
        key.type=LightType.Directional;key.intensity=1.23f;
        cam=new GameObject("Study").AddComponent<Camera>();
        cam.enabled=false;cam.orthographic=true;cam.cullingMask=1<<6;
        cam.nearClipPlane=.008f;cam.farClipPlane=15;
        cam.clearFlags=CameraClearFlags.SolidColor;
        cam.backgroundColor=new Color(.76f,.82f,.87f);
        Texture2D Art(string s){
            var t=new Texture2D(2,2,TextureFormat.RGBA32,false,true);
            if(!t.LoadImage(File.ReadAllBytes(Base+s+"-128.png")))throw new Exception(s);
            return t;
        }
        shader=AssetDatabase.LoadAssetAtPath<ComputeShader>(Base+"StampCheck.compute");
        shoh=Art("ShohBai");sym=Art("Symphony-XVI");
        ids=File.ReadAllLines(Base+"batch.txt").Where(s=>s.Length>0).ToArray();
    }
    void Start(){
        try{
            report.unity=Application.unityVersion;report.gpu=SystemInfo.graphicsDeviceName;
            report.api=SystemInfo.graphicsDeviceType.ToString();
            report.play=Application.isPlaying;report.compute=SystemInfo.supportsComputeShaders;
            if(!report.compute || !report.play)throw new Exception("Play Mode with a GPU is required.");
            Directory.CreateDirectory(dir);
            Prepare();Next();
        }catch(Exception e){Fail(e);}
    }
    void Fail(Exception e){Debug.LogException(e);enabled=false;EditorApplication.Exit(2);}
    void Next(){
        if(body){body.SetActive(false);Destroy(body);}
        if(++index==ids.Length){
            enabled=false;Debug.Log("72TS COMPLETE "+report.gpu+" models="+report.models.Count);
            EditorApplication.Exit(0);return;
        }
        string id=ids[index];
        meta=JsonUtility.FromJson<Meta>(File.ReadAllText(Base+id+"-check.json"));
        string file=Base+id+"-WIP.vrm";
        string hash;
        using(var h=System.Security.Cryptography.SHA256.Create())hash=BitConverter.ToString(h.ComputeHash(File.ReadAllBytes(file))).Replace("-","").ToLowerInvariant();
        if(hash!=meta.sha||meta.model!=id)throw new Exception("Mixed files "+id);
        var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(file);
        if(!prefab)throw new Exception("Cannot import "+id);
        body=Instantiate(prefab);armed=id.Contains("-Armored");
        foreach(var t in body.GetComponentsInChildren<Transform>(true))t.gameObject.layer=6;
        skins=body.GetComponentsInChildren<SkinnedMeshRenderer>(true);
        foreach(var s in skins)s.updateWhenOffscreen=true;
        var a=body.GetComponentInChildren<Animator>(true);
        current=new Asset{id=id,sha=hash,fps=24,human=a&&a.avatar&&a.avatar.isValid&&a.avatar.isHuman,meshes=skins.Length,
           shaders=skins.SelectMany(s=>s.sharedMaterials).All(m=>m&&m.shader&&m.shader.isSupported&&!m.shader.name.Contains("InternalError")),
           triangles=skins.Sum(s=>Enumerable.Range(0,s.sharedMesh.subMeshCount).Sum(i=>(int)s.sharedMesh.GetIndexCount(i)/3))};
        if(!current.shaders||!current.human||current.triangles!=meta.triangles)throw new Exception("Avatar, shaders or triangle count "+JsonUtility.ToJson(current));
        report.models.Add(current);frame=-1;
        TextAsset FileOf(string suffix)=>AssetDatabase.LoadAssetAtPath<TextAsset>(Base+id+"-"+suffix+".json");
        moving=body.GetComponentsInChildren<Transform>().Single(t=>t.name==(armed?"Tray":"Crown"));
        origin=moving.position;
        if(armed){
            arm=body.AddComponent<ArmedMotion>();arm.autoplay=false;arm.tray=FileOf("tray");arm.lights=FileOf("lights");arm.cycle=FileOf("cycle");
        }else{
            normal=body.AddComponent<AutomatonDeployment>();normal.autoCycle=false;normal.Bind(FileOf("motion"));
        }
    }
    Bounds WorldBounds(){
        var m=new Mesh();var b=new Bounds();bool init=true;
        foreach(var s in skins){
            s.BakeMesh(m);m.RecalculateBounds();
            var bb=m.bounds;var size=bb.extents;var c=bb.center;
            for(int i=0;i<8;i++){
                var p=s.transform.TransformPoint(c+new Vector3((i&1)==0?size.x:-size.x,(i&2)==0?size.y:-size.y,(i&4)==0?size.z:-size.z));
                if(init){b=new Bounds(p,Vector3.zero);init=false;}else b.Encapsulate(p);
            }
        }
        Destroy(m);return b;
    }
    void Draw(string file,Vector3 at,Vector3 dirToCam,Vector3 up,float width,int n){
        if(!target || target.width!=n){
            if(target){cam.targetTexture=null;target.Release();Destroy(target);}
            target=new RenderTexture(n,n,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};
            target.Create();cam.targetTexture=target;
        }
        cam.orthographicSize=width*.5f;cam.transform.position=at+dirToCam.normalized*4;
        cam.transform.rotation=Quaternion.LookRotation(-dirToCam,up);
        key.transform.rotation=cam.transform.rotation*Quaternion.Euler(32,30,0);
        var save=RenderTexture.active;cam.Render();target.ResolveAntiAliasedSurface();
        if(file!=null){
            RenderTexture.active=target;var tex=new Texture2D(n,n,TextureFormat.RGB24,false);
            tex.ReadPixels(new Rect(0,0,n,n),0,0);tex.Apply();
            File.WriteAllBytes(Path.Combine(dir,file+".png"),tex.EncodeToPNG());Destroy(tex);
        }
        RenderTexture.active=save;
    }
    void Compare(string label,Texture2D art,int pixels,float aspect){
        int k=shader.FindKernel("Compare");
        using(var buf=new ComputeBuffer(8,4)){
            uint[] a=new uint[8];buf.SetData(a);
            shader.SetTexture(k,"Art",art);shader.SetTexture(k,"Capture",target);
            shader.SetBuffer(k,"Totals",buf);shader.SetInt("N",target.width);
            shader.SetFloat("Side",pixels);shader.SetFloat("Aspect",aspect);
            shader.Dispatch(k,(target.width+7)/8,(target.height+7)/8,1);
            buf.GetData(a);
            float union=Math.Max(1,a[1]+a[2]+a[3]);
            float light=a[4]/(4096f*Math.Max(1,a[0]+a[1])),dark=a[5]/(4096f*Math.Max(1,a[2]+a[3]));
            var v=new Mark{id=label,pixels=pixels,iou=a[3]/union,
               mirrorX=a[6]/(union+a[3]-a[6]),mirrorY=a[7]/(union+a[3]-a[7]),
               precision=a[3]/(float)Math.Max(1,a[1]+a[3]),recall=a[3]/(float)Math.Max(1,a[2]+a[3]),
               light=light,dark=dark,contrast=(light+.05f)/(dark+.05f)};
            report.marks.Add(v);
            if(pixels==128)Debug.Log("72TS MARK "+JsonUtility.ToJson(v));
        }
    }
    void Inspect(string label,Vector3 p,bool side,float size){
        bool front=(side&&(label.EndsWith("-C")||label.EndsWith("-F"))) || label.EndsWith("Normal-A");
        Vector3 normal=front?Vector3.forward:side?Vector3.left:Vector3.up;
        Vector3 up=(side||front)?Vector3.up:Vector3.back;
        var refArt=side?sym:shoh;
        float aspect=side?40f/37f:1f;
        foreach(int px in new[]{24,48,96,128}){
            Draw(label+"-"+px,p,normal,up,size*.001f*256/px,256);
            Compare(label,refArt,px,aspect);
        }
        Draw(label+"-detail",p,normal,up,size*.001f*(side&&size>55?2.5f:2.8f),640);
        Draw(label+"-angle",p,normal+(front?new Vector3(-.45f,.12f,0):.45f*Vector3.forward+.12f*Vector3.left),up,size*.003f,640);
    }
    void LateUpdate(){
        try{
            if(frame<0){frame=0;return;}
            if(!armed)normal.Sample(frame);
            if(frame==0){
                var b=WorldBounds();current.heightMm=b.size.y*1000;
                if(Mathf.Abs(current.heightMm-meta.nominalMm)>1)throw new Exception("Wrong height "+current.heightMm);
                Draw(meta.model+"-full",b.center,armed?new Vector3(-1,.37f,.73f):new Vector3(-.42f,.57f,1),Vector3.up,Mathf.Max(b.size.x,b.size.y,b.size.z)*1.43f,960);
                Draw(meta.model+"-locator",b.center,((meta.model.EndsWith("-C")||meta.model.EndsWith("-F"))||meta.model.EndsWith("Normal-A"))?Vector3.forward:armed?Vector3.left:Vector3.up,(armed||meta.model.EndsWith("Normal-A"))?Vector3.up:Vector3.back,Mathf.Max(b.size.x,b.size.y,b.size.z)*1.12f,960);
                foreach(var face in new[]{"front","side","back"}){
                    var dir=face=="front"?Vector3.forward:face=="side"?Vector3.left:Vector3.back;
                    Draw(meta.model+"-"+face,b.center,dir,Vector3.up,Mathf.Max(b.size.x,b.size.y,b.size.z)*1.12f,768);
                }
                Inspect(meta.model,Mm(meta.outer),armed,meta.height);
                if(meta.flankHeight>0){
                    Inspect(meta.model+"-left",Mm(meta.flank),true,meta.flankHeight);
                    Draw(meta.model+"-right",b.center,Vector3.right,Vector3.up,Mathf.Max(b.size.x,b.size.y,b.size.z)*1.12f,768);
                }
            }
            if(armed && frame==50 && meta.model.StartsWith("72TS4052")){
                var offset=Vector3.back*.450f;
                if(Mathf.Abs((moving.position-origin).magnitude-.45f)>.00015f)throw new Exception("Release position");
                Draw(meta.model.Replace("Armored","Core")+"-release",Mm(meta.tray)+offset,Vector3.up,Vector3.back,.407f,768);
            }
            if(armed&&frame==102){
                var shift=Vector3.back*meta.stroke*.001f;
                current.excursionMm=(moving.position-origin).magnitude*1000;
                if(Mathf.Abs(current.excursionMm-meta.stroke)>.15)throw new Exception("Tray offset "+current.excursionMm);
                var id=meta.model.Replace("Armored","Core");
                var p=Mm(meta.tray)+shift;
                Draw(id+"-full",p,new Vector3(-.11f,.99f,-.24f),Vector3.back,.432f,960);
                Draw(id+"-locator",p,Vector3.up,Vector3.back,.407f,960);
                Inspect(id,Mm(meta.cap)+shift,false,54);
                var bb=WorldBounds();
                Draw(id+"-service",bb.center,new Vector3(-.65f,.85f,-1),Vector3.up,Mathf.Max(bb.size.x,bb.size.y,bb.size.z)*1.5f,960);
            }
            if(frame==204)current.returnMm=1000*Vector3.Distance(moving.position,origin);
            current.frames++;
            if(armed && frame==269)Draw(meta.model+"-lit",Mm(meta.outer),(meta.model.EndsWith("-C")||meta.model.EndsWith("-F"))?Vector3.forward:Vector3.left,Vector3.up,.61f,640);
            if(++frame>=(armed?301:205)){
                if(armed){current.lamps=arm.LampCount;current.lightError=arm.lampError;if(current.lamps!=2||current.lightError>0.0001f)throw new Exception("Unexpected lamp sequence");}
                File.WriteAllText(Path.Combine(dir,"unity.json"),JsonUtility.ToJson(report,true));
                Debug.Log("72TS TEST "+JsonUtility.ToJson(current));
                Next();return;
            }
            if(armed){
                arm.sequence=frame<205?ArmedMotion.Sequence.CoreTray:ArmedMotion.Sequence.ArmsCycle;
                arm.frame=frame<205?frame+1:frame-204;
            }
        }catch(Exception e){Fail(e);}
    }
}
#endif
