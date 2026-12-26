using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UniVRM10;

// Place on the imported VRM root. The TextAssets share one model prefix. TrackDrive is for the ID1 tracks.
[DefaultExecutionOrder(14000)]
public sealed class ArmedMotion : MonoBehaviour {
    public enum Sequence { CoreTray, ArmsCycle, GuestDock, ToGatling, ToTwin, TrackDrive }
    public TextAsset tray, cycle, lights, dock, gatling, twin, drive;
    public Sequence sequence;
    public bool autoplay = true, loop = true;
    [Range(1,480)] public int frame = 1;
    [Serializable] class Clip { public string model; public int frames,fps; public Track[] tracks; }
    [Serializable] class Track { public string bone; public bool rotation; public float[] data; [NonSerialized] public Transform target; }
    [Serializable] class Lamps { public string model; public int frames, fps; public string[] expressions; }
    Clip service, action;
    Clip[] clips;
    public int Frames(Sequence seq)=>clips[(int)seq]?.frames??0;
    public float maxError;
    Vrm10Instance vrm;
    Vrm10Instance.UpdateTypes previous;
    ExpressionKey[] keys;
    public int LampCount=>keys.Length;
    public float lampError;
    public float ExpectedLight(int j)=>sequence==Sequence.ArmsCycle?power[frame-1][j]:sequence==Sequence.TrackDrive?power[0][j]:0;
    public string LightName(int j)=>JsonUtility.FromJson<Lamps>(lights.text).expressions[j];
    float[][] power;
    int prev=-1;
    double start;
    void Start() {
        if (!tray || !cycle || !lights) throw new InvalidOperationException("Assign tray, cycle and lights JSON.");
        var bones=new Dictionary<string,Transform>();
        foreach(var t in GetComponentsInChildren<Transform>(true))bones[t.name]=t;
        service=Read(tray,205,bones); action=Read(cycle,0,bones);
        clips=new[]{service,action,dock?Read(dock,145,bones):null,gatling?Read(gatling,145,bones):null,twin?Read(twin,145,bones):null,drive?Read(drive,289,bones):null};
        if(clips.Any(c=>c!=null && c.model!=service.model))throw new FormatException("Mixed VRM packet.");
        foreach(var m in GetComponentsInChildren<SkinnedMeshRenderer>())m.updateWhenOffscreen=true;
        var lamp=JsonUtility.FromJson<Lamps>(lights.text);
        if(lamp.model!=service.model || service.model!=action.model || lamp.frames!=action.frames || lamp.fps!=24)
            throw new InvalidOperationException("Different models or sample rates.");
        keys=lamp.expressions.Select(s=>ExpressionKey.CreateCustom(s)).ToArray();
        if(keys.Length>0){
            var text=lights.text;
            var pos=text.IndexOf("\"weights\"",StringComparison.Ordinal);
            if(pos<0)throw new FormatException("weights");
            int head=text.IndexOf('[',pos),depth=0,end=head;
            do{if(text[end]=='[')depth++;if(text[end]==']')depth--;end++;}while(depth!=0);
            text=text.Substring(head+1,end-head-1);
            power=text.Substring(0,text.LastIndexOf(']')).Split(']').Select(x=>x.Trim(' ',',','[','\n','\r','\t'))
                .Where(x=>x.Length>0).Select(x=>x.Split(',').Select(y=>float.Parse(y,System.Globalization.CultureInfo.InvariantCulture)).ToArray()).ToArray();
            if(power.Length!=action.frames || power.Any(w=>w.Length!=keys.Length))throw new FormatException("Wrong lamp frame count.");
        }
        vrm=GetComponent<Vrm10Instance>(); previous=vrm.UpdateType;
        vrm.UpdateType=Vrm10Instance.UpdateTypes.None;
        start=Time.timeAsDouble;
    }
    void OnDisable(){if(vrm)vrm.UpdateType=previous;}
    void OnEnable(){if(vrm){vrm.UpdateType=Vrm10Instance.UpdateTypes.None;prev=-1;}}
    static Clip Read(TextAsset src,int frames,Dictionary<string,Transform> bones){
        var c=JsonUtility.FromJson<Clip>(src.text);
        if(frames==0)frames=c.frames;
        if(c.frames!=frames||c.fps!=24||!src.name.StartsWith(c.model+"-",StringComparison.Ordinal))throw new FormatException(src.name);
        foreach(var t in c.tracks){
            t.target=bones[t.bone];
            if(t.data.Length!=frames*(t.rotation?4:3))throw new FormatException(t.bone);
        }
        return c;
    }
    static void Apply(Clip c,int f){
        foreach(var tr in c.tracks){
            var d=tr.data;
            if(tr.rotation)tr.target.localRotation=new Quaternion(d[4*f],d[4*f+1],d[4*f+2],d[4*f+3]).normalized;
            else tr.target.localPosition=new Vector3(d[3*f],d[3*f+1],d[3*f+2]);
        }
    }
    void LateUpdate(){
        if(prev!=(int)sequence){
            prev=(int)sequence; start=Time.timeAsDouble;
            foreach(var c in clips.Reverse())if(c!=null)Apply(c,0);
        }

        var clip=clips[(int)sequence];
        if(clip==null)throw new InvalidOperationException(sequence+" not present in packet.");
        // On the drive loop the final key equals the first. Play it only for a single pass.
        int period=sequence==Sequence.TrackDrive?clip.frames-1:clip.frames;
        double step=Math.Floor((Time.timeAsDouble-start)*24+1e-5);
        frame=autoplay?1+(int)(loop?step%period:Math.Min(step,clip.frames-1)):Mathf.Clamp(frame,1,clip.frames);
        Apply(clip,frame-1);
        for(int j=0;j<keys.Length;j++)vrm.Runtime.Expression.SetWeight(keys[j],ExpectedLight(j));
        vrm.Runtime.Process();
        for(int j=0;j<keys.Length;j++)
            lampError=Math.Max(lampError,Mathf.Abs(vrm.Runtime.Expression.GetWeight(keys[j])-ExpectedLight(j)));
        foreach(var t in clip.tracks){
            var d=t.data;int j=(frame-1)*(t.rotation?4:3);
            if(t.rotation){
                var q=new Quaternion(d[j],d[j+1],d[j+2],d[j+3]).normalized;
                maxError=Math.Max(maxError,Math.Max((q*Vector3.right-t.target.localRotation*Vector3.right).magnitude,(q*Vector3.up-t.target.localRotation*Vector3.up).magnitude));
            }else maxError=Math.Max(maxError,(t.target.localPosition-new Vector3(d[j],d[j+1],d[j+2])).magnitude);
        }
    }
}
