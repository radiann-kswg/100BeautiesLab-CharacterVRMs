using System;
using System.Collections.Generic;
using UnityEngine;

// Place on the imported combined VRM root. Frame values start at 1.
[DefaultExecutionOrder(18000)]
public sealed class Dock90Player : MonoBehaviour
{
    public TextAsset dock, blades, cycle;
    public bool play = true;
    public bool repeatWeapons = true;
    [Range(1f,301f)] public float frame=1;
    [Serializable] sealed class Key {
        public string bone;
        public bool rotation;
        public float[] data;
        [NonSerialized] public Transform joint;
        public Quaternion Q(int n) => new Quaternion(data[n*4],data[n*4+1],data[n*4+2],data[n*4+3]).normalized;
        public Vector3 P(int n) => new Vector3(data[n*3],data[n*3+1],data[n*3+2]);
    }
    [Serializable] sealed class Clip {
        public string model;
        public int frames,fps;
        public Key[] tracks;
    }
    Clip main,arms,guns;
    public void Bind(){
        var bones=new Dictionary<string,Transform>();
        foreach(var t in GetComponentsInChildren<Transform>(true)) bones[t.name]=t;
        Clip Load(TextAsset file,int count){
            if(!file)throw new ArgumentException("Missing Dock90 JSON");
            var c=JsonUtility.FromJson<Clip>(file.text);
            if(c.model!="7274IS181-182-Docked" || c.fps!=24 || c.frames!=count || c.tracks.Length==0)
                throw new ArgumentException(file.name);
            foreach(var k in c.tracks){
                if(!bones.TryGetValue(k.bone,out k.joint)|| k.data.Length!=count*(k.rotation?4:3))
                    throw new ArgumentException("Rig mismatch "+k.bone);
            }
            return c;
        }
        main=Load(dock,205);arms=Load(blades,96);guns=Load(cycle,96);
    }
    static void Pose(Clip c,float t){
        int i=Mathf.FloorToInt(t),j=Math.Min(c.frames-1,i+1);
        foreach(var k in c.tracks){
            if(k.rotation) k.joint.localRotation=Quaternion.Slerp(k.Q(i),k.Q(j),t-i);
            else k.joint.localPosition=Vector3.Lerp(k.P(i),k.P(j),t-i);
        }
    }
    public void Sample(float key){
        if(main==null)Bind();
        frame=Mathf.Clamp(key,1,301);
        float t=Mathf.Max(0,frame-206);
        Pose(guns,t);
        if(frame<=205){
            Pose(arms,0);
            Pose(main,frame-1);
        }else {
            Pose(main,204);
            Pose(arms,t);
        }
    }
    void Start(){Sample(frame);}
    void LateUpdate(){
        if(play){
            float next=frame+24*Time.deltaTime;
            if(next>301 && repeatWeapons)next=206+Mathf.Repeat(next-206,96);
            Sample(next);
        }else Sample(frame);
    }
}
