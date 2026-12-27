using System;
using UnityEngine;

// Bind at the dock, at unit scale. Only play after closing the deployment rig.
[DefaultExecutionOrder(11000)]
public sealed class CoreBalance : MonoBehaviour
{
    [Serializable] sealed class Track {
        public string model, trial;
        public int fps, sub;
        public float[] position, rotation;
        public Vector3 P(int i) => new Vector3(position[3*i],position[3*i+1],position[3*i+2]);
        public Quaternion Q(int i) => new Quaternion(rotation[4*i],rotation[4*i+1],rotation[4*i+2],rotation[4*i+3]);
    }
    public TextAsset balance;
    public bool Playing { get; private set; }
    Track data;
    Vector3 origin;
    Quaternion basis;
    AutomatonDeployment deploy;
    float frame;
    public void Bind(TextAsset clip) {
        if (Playing || !clip) throw new InvalidOperationException("Bind a closed rig at rest.");
        var d=JsonUtility.FromJson<Track>(clip.text);
        if (d==null || d.fps!=24 || d.sub!=16 || clip.name!=d.model+"-balance" ||
            d.position?.Length!=3*(72*d.sub+1) || d.rotation?.Length!=4*(72*d.sub+1))
            throw new ArgumentException("Use the matching 7274ISxx-balance.json.");
        deploy=GetComponent<AutomatonDeployment>();
        origin=transform.localPosition;
        basis=transform.localRotation;
        data=d;
        balance=clip;
    }
    [ContextMenu("Play closed balance")]
    public void Play() {
        if(data==null) Bind(balance);
        if (!deploy || deploy.autoCycle || deploy.deployment!=0)
            throw new InvalidOperationException("Close CoreDeploy and turn off autoCycle first.");
        Playing=true;
        frame=0;
        Sample(0);
    }
    public void Sample(float tick) {
        if(data==null)throw new InvalidOperationException("Bind before sampling.");
        float t=Mathf.Clamp(tick,0,72)*data.sub;
        int i=Math.Min((int)t,72*data.sub-1);
        transform.SetLocalPositionAndRotation(origin+basis*Vector3.Lerp(data.P(i),data.P(i+1),t-i),
            basis*Quaternion.Slerp(data.Q(i),data.Q(i+1),t-i));
    }
    public void Restore() {
        if(data!=null)transform.SetLocalPositionAndRotation(origin,basis);
        Playing=false;
    }
    void LateUpdate() {
        if(!Playing)return;
        if(!deploy || deploy.autoCycle || deploy.deployment!=0){Restore();return;}
        frame=Mathf.Min(72,frame+Time.deltaTime*24);
        Sample(frame);
        if(frame>=72)Playing=false;
    }
    void OnDisable(){if(Playing)Restore();}
}
