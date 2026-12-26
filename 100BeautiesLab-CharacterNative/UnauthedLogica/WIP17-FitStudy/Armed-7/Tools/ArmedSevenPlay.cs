#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEditor;
using UnityEditor.Media;
using UnityEngine.Rendering;
using UniVRM10;
using Object=UnityEngine.Object;

[DefaultExecutionOrder(30000)]
public sealed class ArmedSevenPlay : MonoBehaviour {
    static readonly string[] ids={"82","89","93","124","189","225","280"};
    static readonly int[] top={1540,1540,1460,1460,1540,1550,1470};
    const string flag="7274.ArmedSeven";
    static string Out=>Path.GetFullPath("SevenPlay");
    public static void Begin(){
        if(!Application.isBatchMode || !Application.dataPath.Replace('\\','/').EndsWith("/.cache/wip17/Unity/Assets"))
            throw new Exception("Use the isolated WIP17 project.");
        PlayerSettings.colorSpace=ColorSpace.Linear;
        EditorApplication.delayCall+=()=>EditorApplication.delayCall+=Launch;
    }
    static void Launch(){
        if(EditorApplication.isUpdating||EditorApplication.isCompiling){EditorApplication.delayCall+=Launch;return;}
        SessionState.SetBool(flag,true);Resume();EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod]static void Resume(){EditorApplication.update-=Go;if(SessionState.GetBool(flag,false))EditorApplication.update+=Go;}
    static void Go(){
        if(!Application.isPlaying||EditorApplication.isCompiling)return;
        EditorApplication.update-=Go;SessionState.EraseBool(flag);
        Time.captureFramerate=24;QualitySettings.vSyncCount=0;
        new GameObject("Armored demonstration").AddComponent<ArmedSevenPlay>();
    }
    [Serializable]public class Result {
        public string id;public bool avatar,ok;
        public int trayFrames,armsFrames,expressions;public float bottom,top,stroke,drift,hold,scaleError,armsReturn,pitchStep;
    }
    [Serializable]public class Summary {
        public string unity,gpu;public Result[] units=new Result[7];public int even,odd,frames;
    }
    readonly Summary report=new();
    class Unit {
        public ArmedSeven driver;public Result r;public Transform tray;public Vrm10Instance vrm;
        public Transform[] bones; Vector3[] start,hold,baseArm;Quaternion[] rotations; Vector3 seat;
        public Unit(int i){
            var tag="7274IS"+ids[i]+"-Armored";
            var url="Assets/Units/"+tag+"-";
            var root=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(url+"WIP.vrm"));
            var an=root.GetComponentInChildren<Animator>();
            vrm=root.GetComponent<Vrm10Instance>();
            var rs=root.GetComponentsInChildren<SkinnedMeshRenderer>();
            foreach(var m in rs)m.updateWhenOffscreen=true;
            bones=rs.SelectMany(x=>x.bones).Distinct().OrderBy(x=>x.name).ToArray();
            foreach(var t in root.GetComponentsInChildren<Transform>(true))t.gameObject.layer=i+8;
            tray=bones.Single(b=>b.name=="Tray");
            driver=root.AddComponent<ArmedSeven>();
            driver.tray=AssetDatabase.LoadAssetAtPath<TextAsset>(url+"tray.json");
            driver.cycle=AssetDatabase.LoadAssetAtPath<TextAsset>(url+"cycle.json");
            driver.lights=AssetDatabase.LoadAssetAtPath<TextAsset>(url+"lights.json");
            r=new Result{id=ids[i],avatar=an&&an.avatar&&an.avatar.isValid&&an.avatar.isHuman};
        }
        public void Inspect(int t){
            int f=t<205?t:t-205;
            if(driver.frame!=f+1)throw new Exception(r.id+" unexpected frame "+driver.frame+" at "+t);
            if(t==0){
                r.expressions=vrm.Runtime.Expression.ExpressionKeys.Count(x=>x.Preset==ExpressionPreset.custom);
                var mesh=new Mesh();r.bottom=1e5f;r.top=-1e5f;
                foreach(var m in driver.GetComponentsInChildren<SkinnedMeshRenderer>()){
                    m.BakeMesh(mesh);var mat=m.localToWorldMatrix;
                    foreach(var v in mesh.vertices){float y=1000*mat.MultiplyPoint3x4(v).y;
                        r.bottom=Math.Min(y,r.bottom);r.top=Math.Max(y,r.top);}
                }
                Object.Destroy(mesh);seat=tray.position;start=Points();rotations=bones.Select(b=>b.rotation).ToArray();
            }
            if(t<205)r.trayFrames++;else r.armsFrames++;
            if(t==87){r.stroke=1000*Vector3.Distance(tray.position,seat);hold=Points();}
            if(t==205)baseArm=Points();
            for(int j=0;j<bones.Length;j++){
                var b=bones[j];r.scaleError=Math.Max(r.scaleError,(b.lossyScale-Vector3.one).magnitude);
                if(t>=87&&t<=117)r.hold=Math.Max(r.hold,1000*Vector3.Distance(b.position,hold[j]));
                if(t==204)r.drift=Math.Max(r.drift,Error(b,start[j],rotations[j]));
                if(t==300){
                    int k=j;
                    if(b.name.StartsWith("Pallet",StringComparison.Ordinal)){
                        k=(j+1<bones.Length&&bones[j+1].name.StartsWith("Pallet",StringComparison.Ordinal))?j+1:Array.FindIndex(bones,a=>a.name=="Pallet00");
                        r.pitchStep=Math.Max(r.pitchStep,1000*Vector3.Distance(b.position,baseArm[j]));
                    }
                    r.armsReturn=Math.Max(r.armsReturn,Error(b,baseArm[k],rotations[k]));
                }
            }
        }
        Vector3[] Points()=>bones.Select(b=>b.position).ToArray();
        static float Error(Transform t,Vector3 p,Quaternion q)=>1000*(Vector3.Distance(t.position,p)+Vector3.Distance(q*Vector3.one,t.rotation*Vector3.one));
    }
    Unit[] units;Camera camera7;RenderTexture rt;Texture2D photo,grid;MediaEncoder video;int n=-1;
    void Setup(){
        Directory.CreateDirectory(Out);report.unity=Application.unityVersion;report.gpu=SystemInfo.graphicsDeviceName;
        foreach(var c in Camera.allCameras)c.enabled=false;
        foreach(var light in Object.FindObjectsByType<Light>())light.enabled=false;
        RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.55f,.58f,.63f);RenderSettings.fog=false;
        foreach(var p in new[]{(38f,-154f,.85f),(25f,50f,.38f)}){
            var l=new GameObject("Studio").AddComponent<Light>();l.type=LightType.Directional;
            l.transform.rotation=Quaternion.Euler(p.Item1,p.Item2,0);l.intensity=p.Item3;
        }
        camera7=new GameObject("Ortho").AddComponent<Camera>();camera7.enabled=false;camera7.orthographic=true;
        camera7.nearClipPlane=.05f;camera7.farClipPlane=16;camera7.clearFlags=CameraClearFlags.SolidColor;
        camera7.backgroundColor=new Color(.24f,.29f,.36f);
        rt=new RenderTexture(480,540,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};rt.Create();
        camera7.targetTexture=rt;photo=new Texture2D(480,540,TextureFormat.RGBA32,false);
        grid=new Texture2D(1920,1080,TextureFormat.RGBA32,false);
        units=Enumerable.Range(0,7).Select(i=>new Unit(i)).ToArray();
        video=new MediaEncoder(Path.Combine(Out,"Armed-7.mp4"),new VideoTrackAttributes{width=1920,height=1080,frameRate=new MediaRational(24),includeAlpha=false});
    }
    Color32[] Take(int i,float yaw,float size,float y,float forward=0){
        var dir=new Vector3(Mathf.Sin(yaw),.25f,Mathf.Cos(yaw));
        camera7.cullingMask=1<<(8+i);camera7.orthographicSize=size/2;
        var p=new Vector3(0,y,forward);
        camera7.transform.position=p+dir.normalized*5;camera7.transform.LookAt(p);camera7.Render();
        var old=RenderTexture.active;RenderTexture.active=rt;photo.ReadPixels(new Rect(0,0,480,540),0,0);photo.Apply();RenderTexture.active=old;
        return photo.GetPixels32();
    }
    void Lamps(){
        var v=units[6].vrm;
        Color32[] Lamp(int state){
            v.Runtime.Expression.SetWeight(ExpressionKey.CreateCustom("even"),state==1?1:0);
            v.Runtime.Expression.SetWeight(ExpressionKey.CreateCustom("odd"),state==2?1:0);v.Runtime.Process();
            return Take(6,0,1.55f,.99f);
        }
        var off=Lamp(0);
        int Compare(Color32[] a)=>a.Where((c,i)=>Math.Abs(c.r-off[i].r)+Math.Abs(c.g-off[i].g)+Math.Abs(c.b-off[i].b)>55).Count();
        report.even=Compare(Lamp(1));report.odd=Compare(Lamp(2));Lamp(0);
    }
    void LateUpdate(){try{
        if(n<0){if(n==-1)Setup();n++;return;}
        if(n<301){
            bool service=n<205;
            float yaw=service?2.48f:-.4f;
            for(int i=0;i<7;i++){
                var a=units[i];a.Inspect(n);
                var pixels=Take(i,yaw,(service&&i==5)?2.35f:2.04f,(service&&i==5)?1.0f:.8f);
                grid.SetPixels32(i%4*480,i<4?540:0,480,540,pixels);
                if(n==0||n==87||n==205||n==244)File.WriteAllBytes(Path.Combine(Out,ids[i]+"-"+n+".png"),photo.EncodeToPNG());
                if(n==204)a.driver.sequence=ArmedSeven.Sequence.ArmsCycle;
            }
            grid.SetPixels32(1440,0,480,540,service?Take(4,2.22f,1.16f,1,-.32f):Take(5,-.25f,1.32f,1.08f,.3f));
            grid.Apply();
            if(n==0||n==87||n==205||n==244)File.WriteAllBytes(Path.Combine(Out,"grid-"+n+".png"),grid.EncodeToPNG());
            if(!video.AddFrame(grid))throw new Exception("video encoder");
            report.frames++;
        }else{
            video.Dispose();video=null;Lamps();
            for(int i=0;i<7;i++){
                var r=report.units[i]=units[i].r;
                r.ok=r.avatar&&r.expressions==(i==6?2:0)&&r.trayFrames==205&&r.armsFrames==96&&r.scaleError<.00002f&&
                    Math.Abs(r.top-top[i])<.02f&&Math.Abs(r.bottom-(i==6?60:0))<.02f&&Math.Abs(r.stroke-490)<.01f&&r.drift<.01f&&r.hold<.01f&&r.armsReturn<.01f;
            }
            File.WriteAllText(Path.Combine(Out,"play.json"),JsonUtility.ToJson(report,true));
            enabled=false;EditorApplication.Exit(report.units.All(r=>r.ok)&&report.odd>10&&report.even>10?0:1);
        }
        n++;
    }catch(Exception ex){Debug.LogException(ex);video?.Dispose();enabled=false;EditorApplication.Exit(2);}}
}
#endif
