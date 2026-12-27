using System;
using UnityEngine;

// Attach beside AutomatonDeployment. Replay an exported motion on a closed model.
[DefaultExecutionOrder(11010)]
public sealed class CoreRide : MonoBehaviour
{
    [Serializable] sealed class Track {
        public float[] position,rotation;
        public Vector3 P(int i)=>new Vector3(position[3*i],position[3*i+1],position[3*i+2]);
        public Quaternion Q(int i)=>new Quaternion(rotation[4*i],rotation[4*i+1],rotation[4*i+2],rotation[4*i+3]);
    }
    [Serializable] sealed class Motion {
        public string model,trial;
        public int fps,sub;
        public Track forward,reverse;
    }
    public TextAsset recording;
    public const int End=210;
    public bool Playing {get;private set;}
    Motion data;
    Track active;
    Vector3 origin;
    Quaternion basis;
    AutomatonDeployment deploy;
    float frame;
    public void Bind(TextAsset clip){
        if(Playing || !clip)throw new InvalidOperationException("Bind at rest.");
        var d=JsonUtility.FromJson<Motion>(clip.text);
        if(d==null || d.fps!=24 || d.sub!=60 || clip.name!=d.model+"-ride")
            throw new ArgumentException("Use the matching 7274ISxx-ride.json.");
        foreach(var tr in new[]{d.forward,d.reverse}){
            int n=End*d.sub+1;
            if(tr?.position?.Length!=3*n || tr.rotation?.Length!=4*n)
                throw new ArgumentException("Incomplete travel data.");
        }
        deploy=GetComponent<AutomatonDeployment>();
        origin=transform.localPosition; basis=transform.localRotation;
        data=d; recording=clip;
    }
    [ContextMenu("Forward")] public void Forward()=>StartRide(true);
    [ContextMenu("Reverse")] public void Reverse()=>StartRide(false);
    public void StartRide(bool forward){
        if(data==null)Bind(recording);
        if(!deploy || deploy.autoCycle || deploy.deployment!=0 || Playing)
            throw new InvalidOperationException("Stop other motion and close CoreDeploy before starting.");
        active=forward?data.forward:data.reverse;
        Playing=true;frame=0;
        Sample(0);
    }
    public void Sample(float tick){
        if(active==null)throw new InvalidOperationException("Call Forward or Reverse first.");
        float t=Mathf.Clamp(tick,0,End)*data.sub;
        int i=Math.Min((int)t,End*data.sub-1);
        transform.SetLocalPositionAndRotation(origin+basis*Vector3.Lerp(active.P(i),active.P(i+1),t-i),
            basis*Quaternion.Slerp(active.Q(i),active.Q(i+1),t-i));
    }
    [ContextMenu("Restore dock")] public void Restore(){
        if(data!=null)transform.SetLocalPositionAndRotation(origin,basis);
        Playing=false;
    }
    void LateUpdate(){
        if(!Playing)return;
        if(!deploy || deploy.autoCycle || deploy.deployment!=0){Restore();return;}
        frame=Mathf.Min(End,frame+Time.deltaTime*24);
        Sample(frame);
        if(frame>=End)Playing=false;
    }
    void OnDisable(){if(Playing)Restore();}
}
