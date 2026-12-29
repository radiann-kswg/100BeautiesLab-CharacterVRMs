using UnityEngine;
using System;
using System.Linq;
using System.Collections.Generic;

// Attach beside the VRM root, then supply the matching -motion or -tray text asset.
// Samples all three types of R08 tracks after humanoid retargeting.
[DefaultExecutionOrder(27000)]
public sealed class DockR08Playback : MonoBehaviour
{
    [Serializable] public class Track
    {
        public string bone;
        public bool rotation;
        public float[] data;
        [NonSerialized] public Transform joint;
        Vector3 P(int f) => new(data[f*3], data[f*3+1], data[f*3+2]);
        Quaternion Q(int f) => new(data[f*4], data[f*4+1], data[f*4+2], data[f*4+3]);
        public void Apply(int i,int j,float t)
        {
            if (rotation) joint.localRotation=Quaternion.Slerp(Q(i),Q(j),t);
            else joint.localPosition=Vector3.Lerp(P(i),P(j),t);
        }
    }
    [Serializable] public class Motion
    {
        public string model;
        public int frames;
        public float fps;
        public Track[] tracks;
    }
    public TextAsset motion;
    public bool play=true;
    public float frame;
    public Motion Clip { get; private set; }
    public void Bind(TextAsset file)
    {
        var m=JsonUtility.FromJson<Motion>(file.text);
        if((file.name!=m.model+"-motion" && file.name!=m.model+"-tray") ||
            m.frames!=(m.model=="7274IS284-285-FuseR08"?601:205) || m.fps!=24 || m.tracks.Length==0)
            throw new ArgumentException("Mismatched R08 clip "+file.name);
        var map=GetComponentsInChildren<Transform>(true).ToLookup(t=>t.name);
        foreach(var tr in m.tracks)
        {
            tr.joint=map[tr.bone].Single();
            if(tr.data.Length!=m.frames*(tr.rotation?4:3)||tr.data.Any(v=>!float.IsFinite(v)))
                throw new ArgumentException("Invalid track "+tr.bone);
        }
        motion=file;Clip=m;Sample(0);
    }
    public void Sample(float f)
    {
        frame=Mathf.Clamp(f,0,Clip.frames-1);
        int i=Mathf.FloorToInt(frame);
        foreach(var tr in Clip.tracks)tr.Apply(i,Math.Min(i+1,Clip.frames-1),frame-i);
    }
    void Start(){if(Clip==null && motion)Bind(motion);}
    void LateUpdate()
    {
        if(Clip!=null && play)Sample(Mathf.Repeat(frame+Time.deltaTime*Clip.fps,Clip.frames-1));
    }
}
