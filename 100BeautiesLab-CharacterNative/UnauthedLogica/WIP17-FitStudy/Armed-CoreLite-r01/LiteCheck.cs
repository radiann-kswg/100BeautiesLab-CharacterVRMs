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
public sealed class LiteCheck : MonoBehaviour
{
    const string Flag="CoreLite.Play";
    static string dir => Path.GetFullPath(Path.Combine(Application.dataPath,"../../LiteOutput"));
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
        new GameObject("CoreLite Play Mode inspection").AddComponent<LiteCheck>();
    }


    const string Base="Assets/LiteStudy/";
    [Serializable] class Pair {public string unit,full,lite;public int samples,fullTris,liteTris,shots,changed,peak,covered; public float coreOffset,maxTrackError,lampError,travel;}
    [Serializable] class Log { public string gpu,unity;public bool play;public List<Pair> pairs=new();}
    Log log=new();Camera cam;Light sun;ComputeShader compare;
    int n=-1,f;Pair current; GameObject[] bodies=new GameObject[2];ArmedMotion[] arms=new ArmedMotion[2];Transform[] cores=new Transform[2];RenderTexture[] rt=new RenderTexture[2];
    Vector3 origin;
    void Start(){
      try{
        Directory.CreateDirectory(dir);log.gpu=SystemInfo.graphicsDeviceName;log.unity=Application.unityVersion;log.play=Application.isPlaying;
        if(!SystemInfo.supportsComputeShaders||!log.gpu.Contains("5060 Ti"))throw new Exception("GPU unavailable");
        foreach(var c in Camera.allCameras)c.enabled=false;
        foreach(var l in Object.FindObjectsByType<Light>())l.enabled=false;
        RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.55f,.55f,.6f);
        cam=new GameObject("Capture").AddComponent<Camera>();cam.enabled=false;cam.orthographic=true;cam.orthographicSize=.233f;
        cam.nearClipPlane=.01f;cam.farClipPlane=9;cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.68f,.75f,.82f,0);
        sun=new GameObject("Key").AddComponent<Light>();sun.type=LightType.Directional;sun.shadows=LightShadows.None;sun.intensity=1.25f;
        for(int j=0;j<2;j++){rt[j]=new RenderTexture(512,512,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);rt[j].Create();}
        compare=AssetDatabase.LoadAssetAtPath<ComputeShader>(Base+"LiteCheck.compute");Next();
      }catch(Exception e){Fail(e);}
    }
    void Fail(Exception e){Debug.LogException(e);enabled=false;EditorApplication.Exit(4);}
    void Next(){
        foreach(var o in bodies)if(o){o.SetActive(false);Destroy(o);}
        if(++n==2){File.WriteAllText(Path.Combine(dir,"comparison.json"),JsonUtility.ToJson(log,true));Debug.Log("LITE COMPLETE "+log.gpu);enabled=false;EditorApplication.Exit(0);return;}
        string u=n==0?"755IU-LD1":"755IU-LR1";
        current=new Pair{unit=u};log.pairs.Add(current);f=-1;
        for(int i=0;i<2;i++){
            string prefix=Base+(i==0?"Full/":"Lite/")+u+"-Armored-";
            string path=prefix+"WIP.vrm";
            var o=bodies[i]=Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path));
            var a=o.GetComponentInChildren<Animator>();
            if(!a.avatar.isHuman||!a.avatar.isValid)throw new Exception("humanoid");
            var skins=o.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            if(skins.SelectMany(r=>r.sharedMaterials).Any(m=>!m||!m.shader||!m.shader.isSupported))throw new Exception("materials");
            int tris=skins.Sum(s=>Enumerable.Range(0,s.sharedMesh.subMeshCount).Sum(k=>(int)s.sharedMesh.GetIndexCount(k)/3));
            string digest;
            using(var sha=System.Security.Cryptography.SHA256.Create())digest=BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(path))).Replace("-","").ToLowerInvariant();
            if(i==0){current.full=digest;current.fullTris=tris;}else{current.lite=digest;current.liteTris=tris;}
            var transforms=o.GetComponentsInChildren<Transform>(true);
            foreach(var child in transforms)child.gameObject.layer=6+i;
            cores[i]=transforms.Single(t=>t.name=="Core");
            var arm=arms[i]=o.AddComponent<ArmedMotion>();arm.autoplay=false;
            TextAsset Clip(string key)=>AssetDatabase.LoadAssetAtPath<TextAsset>(prefix+key+".json");
            arm.tray=Clip("tray");arm.cycle=Clip("cycle");arm.lights=Clip("lights");
        }
    }
    void Shoot(Vector3 from,string suffix=null){
        cam.transform.position=cores[0].position+2.75f*from.normalized;
        cam.transform.rotation=Quaternion.LookRotation(-from,Vector3.up);
        sun.transform.rotation=cam.transform.rotation*Quaternion.Euler(32,28,0);
        for(int i=0;i<2;i++){
            cam.cullingMask=1<<(6+i);cam.targetTexture=rt[i];cam.Render();
            if(suffix!=null){
                var prev=RenderTexture.active;RenderTexture.active=rt[i];var t=new Texture2D(512,512,TextureFormat.RGB24,false);t.ReadPixels(new Rect(0,0,512,512),0,0);t.Apply();
                File.WriteAllBytes(Path.Combine(dir,current.unit+"-"+suffix+(i==0?"-full":"-lite")+".png"),t.EncodeToPNG());
                Destroy(t);RenderTexture.active=prev;
            }
        }
        int k=compare.FindKernel("Compare");
        using(var buf=new ComputeBuffer(3,4)){
            uint[] vals=new uint[3];buf.SetData(vals);
            compare.SetBuffer(k,"Counters",buf);compare.SetTexture(k,"Full",rt[0]);compare.SetTexture(k,"Lite",rt[1]);compare.Dispatch(k,32,32,1);buf.GetData(vals);
            current.changed+=(int)vals[0];current.peak=Math.Max(current.peak,(int)vals[1]);current.covered+=(int)vals[2];current.shots++;
        }
    }
    void LateUpdate(){
        try{
            if(f<0){f=0;return;}
            if(f==0)origin=cores[0].position;
            current.samples++;current.travel=Mathf.Max(current.travel,Vector3.Distance(origin,cores[0].position));
            current.coreOffset=Mathf.Max(current.coreOffset,Vector3.Distance(cores[0].position,cores[1].position));
            current.maxTrackError=Mathf.Max(current.maxTrackError,arms[0].maxError,arms[1].maxError);
            current.lampError=Mathf.Max(current.lampError,arms[0].lampError,arms[1].lampError);
            if(f<=204)Shoot(new Vector3(.28f,.34f,-1f),f==102?"service":null);
            if(f==102)for(int j=0;j<12;j++)Shoot(Quaternion.Euler((j%3-1)*36,j*30,0)*Vector3.back,j==4?"angle":null);
            if(++f>=301){Debug.Log("LITE PAIR "+JsonUtility.ToJson(current));Next();return;}
            foreach(var arm in arms){arm.sequence=f<205?ArmedMotion.Sequence.CoreTray:ArmedMotion.Sequence.ArmsCycle;arm.frame=f<205?f+1:f-204;}
        }catch(Exception e){Fail(e);}
    }
}
#endif
