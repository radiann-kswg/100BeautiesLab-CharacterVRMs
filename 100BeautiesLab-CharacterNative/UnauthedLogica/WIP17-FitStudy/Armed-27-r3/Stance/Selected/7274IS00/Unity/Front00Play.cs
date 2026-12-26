#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UniVRM10;
using Object = UnityEngine.Object;
using Seq = StanceMotion.Sequence;

// One model only. Owner's StanceMotion runs before the sampling code.
[DefaultExecutionOrder(31000)]
public sealed class Front00Play : MonoBehaviour {
    const string Flag="Front00C.armed";
    const string Prefix="Assets/Selected/7274IS00-Armored-";
    const int W=1280,H=1080;
    static string Out=>Path.GetFullPath("Front00Results");
    public static void Begin(){
        if(!Application.isBatchMode || !Application.dataPath.Replace('\\','/').EndsWith("/.cache/front00c/Player/Assets"))
            throw new InvalidOperationException("Isolated test only.");
        PlayerSettings.colorSpace=ColorSpace.Linear;
        EditorApplication.delayCall+=()=>EditorApplication.delayCall+=Launch;
    }
    static void Launch(){
        if(EditorApplication.isUpdating||EditorApplication.isCompiling){EditorApplication.delayCall+=Launch;return;}
        // The initial clean import can see the VRM before the package shaders.
        // Retry only that asset, once, after all shader imports and recompiles.
        if(!AssetDatabase.LoadAssetAtPath<GameObject>(Prefix+"WIP.vrm")){
            AssetDatabase.ImportAsset(Prefix+"WIP.vrm",ImportAssetOptions.ForceUpdate|ImportAssetOptions.ForceSynchronousImport);
            if(!AssetDatabase.LoadAssetAtPath<GameObject>(Prefix+"WIP.vrm")){
                Debug.LogError("VRM still missing after delayed import.");EditorApplication.Exit(3);return;
            }
        }
        SessionState.SetBool(Flag,true);Resume();EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod]static void Resume(){
        EditorApplication.update-=Go;
        if(SessionState.GetBool(Flag,false))EditorApplication.update+=Go;
    }
    static void Go(){
        if(!Application.isPlaying||EditorApplication.isCompiling)return;
        EditorApplication.update-=Go;SessionState.EraseBool(Flag);
        Time.captureFramerate=24;QualitySettings.vSyncCount=0;
        new GameObject("00 C").AddComponent<Front00Play>();
    }
    [Serializable] public class Report{
        public string unity,device,api,pipeline,shader;
        public bool play,humanoid,ok;
        public int trayFrames,armsFrames,lights,expressions,bones,renderers,triangles,lipMeshes,lipTriangles;
        public float trackError,lampError,scaleError,holdError,trayReturnError,cycleReturnError,travelMm,cycleMovement;
        public float lipMovementMm;
        public Vector3 lipMinMm,lipMaxMm,restMinMm,restMaxMm;
    }
    Report report=new Report();
    StanceMotion driver;
    GameObject model;
    Transform[] bones;
    Transform tray;
    SkinnedMeshRenderer[] meshes,lip;
    Camera cam;
    RenderTexture rt;
    Texture2D shot;
    Vector3[] trayStart,hold,armsStart;
    Vector3 seat;
    Bounds rest;
    Vector3[] lipStart;
    void Boot(){
        Directory.CreateDirectory(Out);
        report.unity=Application.unityVersion;report.device=SystemInfo.graphicsDeviceName;
        report.api=SystemInfo.graphicsDeviceType.ToString();
        report.pipeline=GraphicsSettings.currentRenderPipeline?GraphicsSettings.currentRenderPipeline.GetType().Name:"Built-in";
        report.play=Application.isPlaying;
        var asset=AssetDatabase.LoadAssetAtPath<GameObject>(Prefix+"WIP.vrm");
        if(!asset)throw new InvalidOperationException("00 VRM missing");
        model=Object.Instantiate(asset);
        var an=model.GetComponentInChildren<Animator>();
        report.humanoid=an&&an.avatar&&an.avatar.isHuman&&an.avatar.isValid;
        meshes=model.GetComponentsInChildren<SkinnedMeshRenderer>();
        bones=meshes.SelectMany(r=>r.bones).Distinct().ToArray();
        tray=bones.Single(x=>x.name=="Tray");
        lip=meshes.Where(r=>Enumerable.Range(224,4).Any(i=>r.name.StartsWith("Service chest "+i))).ToArray();
        report.renderers=meshes.Length;report.bones=bones.Length;report.lipMeshes=lip.Length;
        report.triangles=meshes.Sum(r=>r.sharedMesh.triangles.Length/3);
        report.lipTriangles=lip.Sum(r=>r.sharedMesh.triangles.Length/3);
        report.shader=string.Join(",",meshes.SelectMany(r=>r.sharedMaterials).Select(m=>m.shader.name).Distinct());
        Debug.Log("FRONT00 meshes="+report.renderers+" lip="+report.lipMeshes+" tris="+report.lipTriangles);
        if(lip.Length!=4)throw new Exception("Expected four chest additions. Last: "+string.Join(",",meshes.Skip(Math.Max(0,meshes.Length-10)).Select(r=>r.name)));
        foreach(var o in model.GetComponentsInChildren<Transform>(true))o.gameObject.layer=8;
        TextAsset Read(string suffix)=>AssetDatabase.LoadAssetAtPath<TextAsset>(Prefix+suffix+".json");
        driver=model.AddComponent<StanceMotion>();driver.loop=false;
        driver.tray=Read("tray");driver.cycle=Read("cycle");driver.lights=Read("lights");
        foreach(var c in Camera.allCameras)c.enabled=false;
        foreach(var light in Object.FindObjectsByType<Light>())light.enabled=false;
        RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.53f,.57f,.63f);RenderSettings.fog=false;
        foreach(var a in new[]{(39f,-145f,.89f),(24f,42f,.45f)}){
            var l=new GameObject("Studio").AddComponent<Light>();l.type=LightType.Directional;
            l.transform.rotation=Quaternion.Euler(a.Item1,a.Item2,0);l.intensity=a.Item3;
        }
        cam=new GameObject("Ortho").AddComponent<Camera>();cam.enabled=false;cam.orthographic=true;
        cam.cullingMask=1<<8;cam.nearClipPlane=.05f;cam.farClipPlane=25;
        cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.17f,.225f,.29f);
        rt=new RenderTexture(W,H,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};
        rt.Create();cam.targetTexture=rt;shot=new Texture2D(W,H,TextureFormat.RGBA32,false);
    }
    Vector3[] Pose()=>bones.SelectMany(b=>new[]{b.position,b.right,b.up}).ToArray();
    static float MaxDiff(Vector3[] a, Vector3[] b){
        float worst=0;
        for(int k=0;k<a.Length;k++)worst=Math.Max(worst,(a[k]-b[k]).magnitude);
        return worst*1000;
    }
    static Vector3[] Bake(SkinnedMeshRenderer[] parts){
        var mesh=new Mesh();
        var results=new System.Collections.Generic.List<Vector3>();
        foreach(var r in parts){
            r.BakeMesh(mesh);
            var matrix=r.localToWorldMatrix;
            foreach(var v in mesh.vertices)results.Add(matrix.MultiplyPoint3x4(v));
        }
        Object.Destroy(mesh);
        return results.ToArray();
    }
    static Bounds Box(Vector3[] points){
        var b=new Bounds(points[0],Vector3.zero);
        foreach(var p in points)b.Encapsulate(p);
        return b;
    }
    void Capture(string name, Vector3 direction){
        var box=Box(Bake(meshes));var center=box.center;
        cam.transform.position=center+direction.normalized*6;cam.transform.LookAt(center);
        float Fit(Vector3 axis)=>Mathf.Abs(axis.x)*box.extents.x+Mathf.Abs(axis.y)*box.extents.y+Mathf.Abs(axis.z)*box.extents.z;
        cam.orthographicSize=Math.Max(Fit(cam.transform.right)*H/W,Fit(cam.transform.up))*1.05f;
        cam.Render();
        var old=RenderTexture.active;RenderTexture.active=rt;
        shot.ReadPixels(new Rect(0,0,W,H),0,0,false);RenderTexture.active=old;
        File.WriteAllBytes(Path.Combine(Out,name+".png"),shot.EncodeToPNG());
    }
    void LateUpdate(){try{
        if(!driver){Boot();return;}
        int f=driver.frame;
        foreach(var bone in bones)report.scaleError=Math.Max(report.scaleError,(bone.lossyScale-Vector3.one).magnitude);
        var pose=Pose();
        var lp=Bake(lip);
        if(lipStart==null){
            lipStart=lp;var b=Box(lp);report.lipMinMm=b.min*1000;report.lipMaxMm=b.max*1000;
        }
        report.lipMovementMm=Math.Max(report.lipMovementMm,MaxDiff(lp,lipStart));
        if(driver.sequence==Seq.CoreTray){
            if(f!=++report.trayFrames)throw new Exception("Tray frame "+f+" expected "+report.trayFrames);
            if(f==1){
                seat=tray.position;trayStart=pose;rest=Box(Bake(meshes));
                report.restMinMm=rest.min*1000;report.restMaxMm=rest.max*1000;
                report.expressions=model.GetComponent<Vrm10Instance>().Runtime.Expression.ExpressionKeys.Count(x=>x.Preset==ExpressionPreset.custom);
                report.lights=driver.LampCount;
            }
            if(f==88){
                hold=pose;report.travelMm=(tray.position-seat).magnitude*1000;
                Capture("00-CoreTray-F088",new Vector3(-.68f,.52f,-1));
            }
            if(f>=88&&f<=118)report.holdError=Math.Max(report.holdError,MaxDiff(pose,hold));
            if(f==205){report.trayReturnError=MaxDiff(pose,trayStart);driver.sequence=Seq.ArmsCycle;}
        }else{
            if(f!=++report.armsFrames)throw new Exception("Cycle frame "+f+" expected "+report.armsFrames);
            if(f==1){armsStart=pose;Capture("00-ArmsCycle-F001",new Vector3(-.268f,0,1));}
            if(f==6)Capture("00-ArmsCycle-F006",new Vector3(-1,.36f,1));
            report.cycleMovement=Math.Max(report.cycleMovement,MaxDiff(pose,armsStart));
            if(f==96){
                report.cycleReturnError=MaxDiff(pose,armsStart);report.trackError=driver.maxError*1000;report.lampError=driver.lampError;
                report.ok=report.play&&report.humanoid&&report.trayFrames==205&&report.armsFrames==96&&
                    report.expressions==report.lights&&report.scaleError<.00003f&&report.holdError<.02f&&
                    report.trayReturnError<.02f&&report.travelMm>100&&report.trackError<.05f&&report.cycleReturnError<.05f&&
                    report.lipTriangles==344&&report.triangles==245370&&report.lipMovementMm<.02f&&
                    Math.Abs(report.lipMinMm.y-583.5f)<.05f&&Math.Abs(report.lipMinMm.z-351)<.05f&&
                    Math.Abs(report.lipMaxMm.z-697)<.05f&&report.cycleMovement>1&&report.lampError<1e-4&&
                    SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Null;
                File.WriteAllText(Path.Combine(Out,"play.json"),JsonUtility.ToJson(report,true));
                Debug.Log("FRONT00 final "+report.ok);enabled=false;
                EditorApplication.Exit(report.ok?0:1);
            }
        }
    }catch(Exception e){enabled=false;Debug.LogException(e);EditorApplication.Exit(2);}}
}
#endif
