using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UniVRM10;

// Place on the imported VRM root. The three TextAssets share one model prefix.
[DefaultExecutionOrder(14000)]
public sealed class ArmedSeven : MonoBehaviour {
    public enum Sequence { CoreTray, ArmsCycle }
    public TextAsset tray, cycle, lights;
    public Sequence sequence;
    public bool autoplay = true;
    [Range(1,205)] public int frame = 1;
    [Serializable] class Clip { public string model; public int frames,fps; public Track[] tracks; }
    [Serializable] class Track { public string bone; public bool rotation; public float[] data; [NonSerialized] public Transform target; }
    [Serializable] class Lamps { public string model; public int frames, fps; public string[] expressions; }
    Clip service, action;
    Vrm10Instance vrm;
    Vrm10Instance.UpdateTypes previous;
    ExpressionKey[] keys;
    float[][] power;
    int prev=-1;
    double start;
    void Start() {
        if (!tray || !cycle || !lights) throw new InvalidOperationException("Assign tray, cycle and lights JSON.");
        var bones=new Dictionary<string,Transform>();
        foreach(var t in GetComponentsInChildren<Transform>(true))bones[t.name]=t;
        service=Read(tray,205,bones); action=Read(cycle,96,bones);
        var lamp=JsonUtility.FromJson<Lamps>(lights.text);
        if(lamp.model!=service.model || service.model!=action.model || lamp.frames!=96 || lamp.fps!=24)
            throw new InvalidOperationException("Different models or sample rates.");
        keys=lamp.expressions.Select(s=>ExpressionKey.CreateCustom(s)).ToArray();
        if(keys.Length>0){
            var text=lights.text;
            var pos=text.IndexOf("\"weights\"",StringComparison.Ordinal);
            if(pos<0)throw new FormatException("weights");
            text=text.Substring(text.IndexOf('[',pos)+1);
            power=text.Substring(0,text.LastIndexOf(']')).Split(']').Select(x=>x.Trim(' ',',','[','\n','\r','\t'))
                .Where(x=>x.Length>0).Select(x=>x.Split(',').Select(y=>float.Parse(y,System.Globalization.CultureInfo.InvariantCulture)).ToArray()).ToArray();
            if(power.Length!=96 || power.Any(w=>w.Length!=keys.Length))throw new FormatException("Wrong lamp frame count.");
        }
        vrm=GetComponent<Vrm10Instance>(); previous=vrm.UpdateType;
        vrm.UpdateType=Vrm10Instance.UpdateTypes.None;
        start=Time.timeAsDouble;
    }
    void OnDisable(){if(vrm)vrm.UpdateType=previous;}
    void OnEnable(){if(vrm){vrm.UpdateType=Vrm10Instance.UpdateTypes.None;prev=-1;}}
    static Clip Read(TextAsset src,int frames,Dictionary<string,Transform> bones){
        var c=JsonUtility.FromJson<Clip>(src.text);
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
            Apply(action,0);Apply(service,0);
        }
        bool arms=sequence==Sequence.ArmsCycle;
        var clip=arms?action:service;
        frame=autoplay?1+(int)(Math.Floor((Time.timeAsDouble-start)*24+1e-5)%clip.frames):Mathf.Clamp(frame,1,clip.frames);
        Apply(clip,frame-1);
        for(int j=0;j<keys.Length;j++)vrm.Runtime.Expression.SetWeight(keys[j],arms?power[frame-1][j]:0);
        vrm.Runtime.Process();
    }
}
