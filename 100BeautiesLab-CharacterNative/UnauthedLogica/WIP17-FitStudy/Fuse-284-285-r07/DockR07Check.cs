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
public sealed class DockR07Check : MonoBehaviour
{
    const string Flag="R07.Play";
    static string dir => Path.GetFullPath(Path.Combine(Application.dataPath,"../../DockR07Output"));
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
        new GameObject("R07 Play Mode inspection").AddComponent<DockR07Check>();
    }


    [Serializable] class Result {
        public string model,sha;
        public bool humanoid,materials;
        public int tracks,frames,meshes,checks;
        public float returnMm,peakRotation,peakTravelMm;
        public List<Bounds> poses=new();
    }
    [Serializable] class Report {
        public string unity,gpu,api;
        public bool play;
        public List<Result> checks=new();
    }
    readonly Report report=new();
    int index=-1,f;
    readonly string[] ids={"7274IS284","7274IS285","7274IS284-Armored","7274IS285-Armored","7274IS284-285-Fuse"};
    DockR07Playback player;
    SkinnedMeshRenderer[] skins;
    Result row;
    Vector3[][] first;
    Vector3[] origin;
    Quaternion[] orientations;
    Camera cam;
    void Start(){
        try{
            report.unity=Application.unityVersion;
            report.gpu=SystemInfo.graphicsDeviceName;
            report.api=SystemInfo.graphicsDeviceType.ToString();
            report.play=Application.isPlaying;
            Directory.CreateDirectory(dir);
            foreach(var c in Camera.allCameras)c.enabled=false;
            foreach(var l in Object.FindObjectsByType<Light>())l.enabled=false;
            RenderSettings.ambientMode=AmbientMode.Flat;
            RenderSettings.ambientLight=new Color(.45f,.47f,.5f);
            var light=new GameObject("Key").AddComponent<Light>();
            light.type=LightType.Directional;light.intensity=1.3f;
            light.transform.rotation=Quaternion.Euler(38,142,0);
            cam=new GameObject("Study").AddComponent<Camera>();
            cam.enabled=false;cam.orthographic=true;
            cam.cullingMask=1<<6;
            cam.clearFlags=CameraClearFlags.SolidColor;
            cam.backgroundColor=new Color(.79f,.85f,.9f);
            cam.targetTexture=new RenderTexture(900,900,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB){antiAliasing=4};
            cam.targetTexture.Create();
            Next();
        }catch(Exception e){Fail(e);}
    }
    void Fail(Exception e){Debug.LogException(e);enabled=false;EditorApplication.Exit(2);}
    void Next(){
        if(player){player.gameObject.SetActive(false);Destroy(player.gameObject);}
        if(++index==ids.Length){
            enabled=false;
            bool ok=report.checks.All(r=>r.humanoid&&r.materials&&r.checks==r.frames&&r.returnMm<.1f&&r.peakTravelMm>.1f);
            Debug.Log("R07 COMPLETE "+ok+" "+report.gpu);
            EditorApplication.Exit(ok?0:1);return;
        }
        f=0;
        string id=ids[index],file="Assets/DockR07/"+id+"-WIP.vrm";
        var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(file);
        if(!prefab)throw new Exception("Failed to load "+file);
        var root=Instantiate(prefab);
        foreach(var t in root.GetComponentsInChildren<Transform>(true))t.gameObject.layer=6;
        var animator=root.GetComponentInChildren<Animator>(true);
        skins=root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
        foreach(var sm in skins)sm.updateWhenOffscreen=true;
        player=root.AddComponent<DockR07Playback>();player.play=false;
        player.Bind(AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/DockR07/"+id+(id.EndsWith("Armored")?"-tray":"-motion")+".json"));
        if(player.Clip.model!=id || skins.Length==0)throw new Exception(id);
        row=new Result{model=id,humanoid=animator&&animator.avatar&&animator.avatar.isValid&&animator.avatar.isHuman,
            materials=skins.SelectMany(sm=>sm.sharedMaterials).All(m=>m&&m.shader&&m.shader.isSupported&&!m.shader.name.Contains("InternalError")),
            tracks=player.Clip.tracks.Length,frames=player.Clip.frames,meshes=skins.Length};
        using(var sha=System.Security.Cryptography.SHA256.Create())
            row.sha=BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(file))).Replace("-","").ToLowerInvariant();
        origin=player.Clip.tracks.Select(t=>t.joint.localPosition).ToArray();
        orientations=player.Clip.tracks.Select(t=>t.joint.localRotation).ToArray();
        report.checks.Add(row);
    }
    void Bake(){
        var b=new Bounds();
        bool initial=true;
        if(f==0)first=new Vector3[skins.Length][];
        for(int j=0;j<skins.Length;j++){
            var mesh=new Mesh();skins[j].BakeMesh(mesh);
            var pts=mesh.vertices;
            for(int k=0;k<pts.Length;k++){
                var p=pts[k]=skins[j].transform.TransformPoint(pts[k]);
                if(!float.IsFinite(p.sqrMagnitude))throw new Exception("Nonfinite vertex");
                if(initial){b=new Bounds(p,Vector3.zero);initial=false;}else b.Encapsulate(p);
                if(f==row.frames-1)row.returnMm=Mathf.Max(row.returnMm,Vector3.Distance(p,first[j][k])*1000);
            }
            if(f==0)first[j]=pts;
            Destroy(mesh);
        }
        row.poses.Add(b);
        if(f==row.frames-1)return;
        cam.orthographicSize=Mathf.Max(b.size.x,b.size.y)*.62f;
        cam.transform.position=b.center+new Vector3(.28f,.15f,1f)*6f;
        cam.transform.LookAt(b.center);
        var save=RenderTexture.active;
        cam.Render();RenderTexture.active=cam.targetTexture;
        var tex=new Texture2D(900,900,TextureFormat.RGB24,false);
        tex.ReadPixels(new Rect(0,0,900,900),0,0);tex.Apply();
        File.WriteAllBytes(Path.Combine(dir,row.model+"-"+(f+1)+".png"),tex.EncodeToPNG());
        Destroy(tex);RenderTexture.active=save;
    }
    void LateUpdate(){
        try{
            player.Sample(f);
            for(int i=0;i<row.tracks;i++){
                var t=player.Clip.tracks[i].joint;
                row.peakTravelMm=Mathf.Max(row.peakTravelMm,Vector3.Distance(t.localPosition,origin[i])*1000);
                row.peakRotation=Mathf.Max(row.peakRotation,Quaternion.Angle(t.localRotation,orientations[i]));
                if((t.localScale-Vector3.one).sqrMagnitude>1e-6f)throw new Exception("Scale "+t.name);
            }
            row.checks++;
            if(f==0||f==row.frames-1||f==(index==4?300:87)||(index==4&&(f==122||f==177||f==217)))Bake();
            if(++f==row.frames){
                Debug.Log("R07 played "+row.model+" "+f+" return "+row.returnMm);
                File.WriteAllText(Path.Combine(dir,"play.json"),JsonUtility.ToJson(report,true));
                Next();
            }
        }catch(Exception e){Fail(e);}
    }
}
#endif
