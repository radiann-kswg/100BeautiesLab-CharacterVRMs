#if UNITY_EDITOR
// 武装姿 VRM の Unity 検査。隔離した .cache/units10/Unity の Assets 直下に .cs として置き、
//   Unity.exe -batchmode -force-d3d11 -projectPath <隔離プロジェクト> -executeMethod BladeReceipt.Begin（環境変数 UNIT=182 または 382）
using System;using System.IO;using System.Linq;using System.Collections.Generic;
using UnityEngine;using UnityEditor;using UnityEditor.Media;using UnityEngine.Rendering;using UniVRM10;
using Object=UnityEngine.Object;
[DefaultExecutionOrder(30000)]
public sealed class BladeReceipt:MonoBehaviour{
    const string Flag="Lukka.Play7274";const float Tall=1380;static string Unit=>Environment.GetEnvironmentVariable("UNIT");static string Tag=>"7274IS"+Unit+"-Armored";static int Sel=>Unit=="382"?6:0;
    static string Out=>Path.GetFullPath("BladeReceipt/"+Unit);
    public static void Begin(){
        if(!Application.isBatchMode||!Application.dataPath.Contains("/.cache/wip17/Unity"))throw new Exception("isolated project only");
        PlayerSettings.colorSpace=ColorSpace.Linear;EditorApplication.delayCall+=()=>EditorApplication.delayCall+=Launch;
    }
    static void Launch(){
        if(EditorApplication.isUpdating||EditorApplication.isCompiling){EditorApplication.delayCall+=Launch;return;}
        SessionState.SetBool(Flag,true);Resume();EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod]static void Resume(){EditorApplication.update-=Go;if(SessionState.GetBool(Flag,false))EditorApplication.update+=Go;}
    static void Go(){
        if(!Application.isPlaying||EditorApplication.isCompiling)return;
        EditorApplication.update-=Go;SessionState.EraseBool(Flag);Time.captureFramerate=24;QualitySettings.vSyncCount=0;
        new GameObject("Armed inspection").AddComponent<BladeReceipt>();
    }
    [Serializable]class Track{public string bone;public bool rotation;public float[] data;}
    [Serializable]class Motion{public int frames;public Track[] tracks;}
    [Serializable]class Report{
        public string unity,device,shader,pipeline;public bool avatar,ok;public int trayFrames,cycleFrames,expressions,videoFrames;
        public float heightMm,floorMm,trayMoveMm,trayReturnMm,trayHoldMm,cycleReturnMm,scaleError,offEmission,oneDigitPeak,cyclePeak;
        public int minFeet=4;public float lowMm;public bool lampsOk=true;public string lampPixels="";
    }
    Report rep=new();GameObject root;Vrm10Instance vrm;Dictionary<string,Transform> map;SkinnedMeshRenderer[] rs;Transform[] bones;
    Motion tray,cycle;float[][] lights;Vector3[] start,hold;Camera cam;RenderTexture rt;Texture2D pic;MediaEncoder video;Bounds box;int n=-8;
    Motion Load(string s)=>JsonUtility.FromJson<Motion>(Text(s));
    string Text(string s)=>AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Units/"+Tag+"-"+s+".json").text;
    void Pose(Motion m,int f){foreach(var t in m.tracks){var b=map[t.bone];var d=t.data;
        if(t.rotation)b.localRotation=new Quaternion(d[4*f],d[4*f+1],d[4*f+2],d[4*f+3]).normalized;else b.localPosition=new Vector3(d[3*f],d[3*f+1],d[3*f+2]);}}
    void Light(float[] w){for(int i=0;i<Sel;i++)vrm.Runtime.Expression.SetWeight(ExpressionKey.CreateCustom(keys[i]),w[i]);vrm.Runtime.Process();}
    float[] One(int i){var w=new float[8];if(i>=0)w[i]=1;return w;}
    (float,int) Emission(){float p=0;int c=0;foreach(var m in rs.SelectMany(r=>r.sharedMaterials).Distinct())foreach(var name in new[]{"_EmissionColor","_EmissionFactor"})if(m.HasProperty(name)){var e=m.GetColor(name).maxColorComponent;p=Math.Max(p,e);if(e>.01f)c++;}return(p,c);}
    Vector3[] Points()=>bones.Select(b=>b.position).ToArray();
    // 骨の原点は回転で動かないので、骨から1m離れた点でも比べる
    float Diff(Vector3[] a,Quaternion[] qa){float e=0;for(int i=0;i<bones.Length;i++)e=Math.Max(e,1000*(Vector3.Distance(a[i],bones[i].position)+Vector3.Distance(qa[i]*Vector3.one,bones[i].rotation*Vector3.one)));return e;}
    Quaternion[] q0,qh;Quaternion[] Turns()=>bones.Select(b=>b.rotation).ToArray();
    void Shot(string file,Vector3 target,Vector3 eye,float size){
        cam.orthographicSize=size/2;cam.transform.position=target+eye.normalized*6;cam.transform.LookAt(target);cam.Render();
        var o=RenderTexture.active;RenderTexture.active=rt;pic.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0,false);pic.Apply(false);RenderTexture.active=o;
        if(file!=null)File.WriteAllBytes(Path.Combine(Out,file),pic.EncodeToPNG());
    }
    // 材質の値だけでは、シェーダーが発光を描いたか分からない。灯を消した絵と比べて変わった画素を数える

    int Changed(Color32[] a,Color32[] b){int c=0;for(int i=0;i<a.Length;i++)if(Math.Abs(a[i].r-b[i].r)+Math.Abs(a[i].g-b[i].g)+Math.Abs(a[i].b-b[i].b)>60)c++;return c;}
    static readonly string[] keys={"carry0","carry1","carry2","carry3","cn4","ovr"};
    readonly string[] feet={"rightHand","rightFoot","leftFoot","leftHand"};
    Mesh scratchMesh; Color32[][] dark;
    Color32[][] Views(){
        var result=new List<Color32[]>();
        foreach(var eye in new[]{new Vector3(-.65f,.5f,1),new Vector3(.65f,.5f,-1),new Vector3(0,.18f,1)}){
            Shot(null,box.center,eye,1.9f);result.Add(pic.GetPixels32());
        }
        return result.ToArray();
    }
    void Support(){
        if(!scratchMesh)scratchMesh=new Mesh();
        int count=0;
        foreach(var group in feet){
            float low=float.PositiveInfinity;
            foreach(var r in rs){
                if(!r.name.StartsWith(group+" "))continue;
                r.BakeMesh(scratchMesh);var m=r.transform.localToWorldMatrix;
                foreach(var v in scratchMesh.vertices)low=Math.Min(low,m.MultiplyPoint3x4(v).y*1000);
            }
            if(float.IsInfinity(low))throw new Exception("No part "+group);
            if(Math.Abs(low)<.01f)count++;
            rep.lowMm=Math.Min(rep.lowMm,low);
        }
        rep.minFeet=Math.Min(rep.minFeet,count);
    }
    void Setup(){
        Directory.CreateDirectory(Out);rep.unity=Application.unityVersion;rep.pipeline=GraphicsSettings.currentRenderPipeline?GraphicsSettings.currentRenderPipeline.GetType().Name:"Built-in";rep.device=SystemInfo.graphicsDeviceName;
        root=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Units/"+Tag+"-WIP.vrm"));
        vrm=root.GetComponent<Vrm10Instance>();vrm.UpdateType=Vrm10Instance.UpdateTypes.None;
        var an=root.GetComponentInChildren<Animator>();rep.avatar=an&&an.avatar&&an.avatar.isValid&&an.avatar.isHuman;
        map=new();foreach(var t in root.GetComponentsInChildren<Transform>(true))map[t.name]=t;
        rs=root.GetComponentsInChildren<SkinnedMeshRenderer>(true);foreach(var r in rs)r.updateWhenOffscreen=true;
        bones=rs.SelectMany(r=>r.bones).Distinct().ToArray();
        rep.shader=string.Join(",",rs.SelectMany(r=>r.sharedMaterials).Select(m=>m.shader.name).Distinct());
        tray=Load("tray");cycle=Load("cycle");rep.trayFrames=tray.frames;rep.cycleFrames=cycle.frames;
        // JsonUtility は二重配列を読めない
        var s=Text("lights");s=s.Substring(s.IndexOf("\"weights\"")+9);s=s.Substring(s.IndexOf('['));int depth=0,end=0;for(int i=0;i<s.Length;i++){if(s[i]=='[')depth++;if(s[i]==']'&&--depth==0){end=i;break;}}
        lights=s.Substring(1,end-1).Split(']').Select(x=>x.Trim(' ','\n','\r',',','[')).Where(x=>x.Length>0).Select(x=>x.Split(',').Select(v=>float.Parse(v,System.Globalization.CultureInfo.InvariantCulture)).ToArray()).ToArray();
        if(Sel>0&&(lights.Length!=96||lights.Any(x=>x.Length!=6)))throw new Exception("lights "+lights.Length);
        rep.expressions=vrm.Runtime.Expression.ExpressionKeys.Count(k=>k.Preset==ExpressionPreset.custom);
        foreach(var c in Camera.allCameras)c.enabled=false;foreach(var l in Object.FindObjectsByType<Light>())l.enabled=false;
        RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.50f,.53f,.58f);RenderSettings.fog=false;
        foreach(var p in new[]{(38f,-154f,.8f),(25f,50f,.35f)}){var l=new GameObject("L").AddComponent<Light>();l.type=LightType.Directional;l.transform.rotation=Quaternion.Euler(p.Item1,p.Item2,0);l.intensity=p.Item3;}
        cam=new GameObject("C").AddComponent<Camera>();cam.enabled=false;cam.orthographic=true;cam.nearClipPlane=.05f;cam.farClipPlane=20;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.42f,.46f,.52f);cam.allowMSAA=true;
        rt=new RenderTexture(1080,1080,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};rt.Create();cam.targetTexture=rt;pic=new Texture2D(1080,1080,TextureFormat.RGBA32,false);
    }
    void Measure(){
        float lo=1e9f,hi=-1e9f;var mesh=new Mesh();box=new Bounds();bool first=true;
        foreach(var r in rs){r.BakeMesh(mesh);var m=r.localToWorldMatrix;foreach(var v in mesh.vertices){var p=m.MultiplyPoint3x4(v);lo=Math.Min(lo,p.y);hi=Math.Max(hi,p.y);if(first){box=new Bounds(p,Vector3.zero);first=false;}else box.Encapsulate(p);}}
        rep.floorMm=lo*1000;rep.heightMm=(hi-lo)*1000;
    }
    Vector3 trayStart;void LateUpdate(){try{
        if(n<0){if(n==-8)Setup();n++;return;}
        foreach(var b in bones)rep.scaleError=Math.Max(rep.scaleError,(b.lossyScale-Vector3.one).magnitude);
        if(n<205){
            Pose(tray,n);if(n==0){Light(One(-1));trayStart=map["Tray"].position;rep.offEmission=Emission().Item1;start=Points();q0=Turns();Measure();Shot("stand.png",box.center,new Vector3(-.5f,.25f,1),1.9f);}
            if(n==87){hold=Points();qh=Turns();rep.trayMoveMm=1000*Vector3.Distance(trayStart,map["Tray"].position);Shot("tray.png",box.center+new Vector3(0,0,0),new Vector3(-.6f,.3f,1),2f);}
            if(n>87&&n<=117)rep.trayHoldMm=Math.Max(rep.trayHoldMm,Diff(hold,qh));
            if(n==204)rep.trayReturnMm=Diff(start,q0);
        }else if(n<215){
            int d=n-205;if(Sel>0){
                if(d==0){Light(One(-1));dark=Views();}
                else if(d<=Sel){
                    Light(One(d-1));var on=Views();int pixels=0;
                    for(int j=0;j<on.Length;j++)pixels+=Changed(dark[j],on[j]);
                    rep.lampPixels+=keys[d-1]+":"+pixels+" ";rep.lampsOk&=pixels>10;
                }
            }
        }else if(n<311){
            int f=n-215;Pose(cycle,f);Support();if(Sel>0)Light(lights[f]);rep.cyclePeak=Math.Max(rep.cyclePeak,Emission().Item1);
            if(f==0){start=Points();q0=Turns();video=new MediaEncoder(Path.Combine(Out,"cycle.mp4"),new VideoTrackAttributes{width=1080,height=1080,frameRate=new MediaRational(24),includeAlpha=false});}
            Shot(f==65?"cycle65.png":null,box.center,new Vector3(-.5f,.25f,1),1.9f);
            if(!video.AddFrame(pic))throw new Exception("video "+f);rep.videoFrames++;

            if(f==95)rep.cycleReturnMm=Diff(start,q0);
        }else{
            video.Dispose();video=null;
            rep.ok=rep.minFeet>=3&&rep.lowMm>-.01f&&rep.avatar&&rep.expressions==Sel&&rep.trayFrames==205&&rep.cycleFrames==96&&Math.Abs(rep.heightMm-Tall)<.01f&&Math.Abs(rep.floorMm)<.01f&&Math.Abs(rep.trayMoveMm-490)<.01f&&rep.trayReturnMm<.01f&&rep.trayHoldMm<.01f&&rep.cycleReturnMm<.01f&&rep.scaleError<2e-5f&&rep.lampsOk&&rep.cyclePeak<=1.001f&&rep.videoFrames==96;
            File.WriteAllText(Path.Combine(Out,"play.json"),JsonUtility.ToJson(rep,true));Debug.Log("ARMED "+JsonUtility.ToJson(rep));enabled=false;EditorApplication.Exit(rep.ok?0:1);
        }
        n++;
    }catch(Exception e){Debug.LogException(e);video?.Dispose();enabled=false;EditorApplication.Exit(2);}}
}
#endif
