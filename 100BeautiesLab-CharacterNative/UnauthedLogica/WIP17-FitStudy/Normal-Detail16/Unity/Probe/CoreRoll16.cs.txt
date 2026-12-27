using System;
using UnityEngine;

// Place on the dedicated, unit-scale, unrotated parent of one VRM instance.
// AutomatonDeployment must be on that child, bound to the matching deployment data.
// The file contains Unity-local translations in metres and xyzw rotations of this parent.
[DefaultExecutionOrder(20000)]
public sealed class CoreRoll16 : MonoBehaviour
{
    [Serializable] sealed class RollKeys
    {
        public int fps;
        public int frames;
        public float[] position;
        public float[] rotation;
    }

    public AutomatonDeployment driver;
    public TextAsset roll;
    public bool playOnStart;
    public bool IsPlaying { get; private set; }
    public float Frame { get; private set; }
    // Public time always uses 24 fps. Each refined interval contains 8 root keys.
    public int Frames => keys == null ? 0 : (keys.frames-1)/Stride+1;
    public int SourceFps => keys?.fps ?? 0;
    int Stride => keys.fps/24;
    RollKeys keys;
    Vector3 origin;
    Quaternion basis;
    bool tracking;

    // With an instance already wired through the Inspector, the first authored roll
    // pose is held for one rendered frame before the time accumulator advances.
    void Start()
    {
        if (keys == null && playOnStart) { Bind(driver, roll); Play(); }
    }

    public void Bind(AutomatonDeployment source, TextAsset clip)
    {
        if (!source || source.transform.parent != transform || !source.enabled)
            throw new ArgumentException("A direct child with an active AutomatonDeployment is required.");
        if (!clip) throw new ArgumentNullException(nameof(clip));
        if (tracking) throw new InvalidOperationException("Restore the initial pose before rebinding.");
        var data = JsonUtility.FromJson<RollKeys>(clip.text);
        if (data == null || (data.fps != 24 && data.fps != 192) || data.frames < 2 ||
            (data.frames-1)%(data.fps/24) != 0 ||
            data.position == null || data.rotation == null ||
            data.position.LongLength != 3L * data.frames || data.rotation.LongLength != 4L * data.frames)
            throw new ArgumentException("Invalid CoreRoll16 frame layout.");
        for (int i=0; i<data.frames; ++i)
        {
            int q=i*4, k=i*3;
            float square=0;
            for (int j=0;j<4;++j) square += data.rotation[q+j]*data.rotation[q+j];
            if (!float.IsFinite(square) || Mathf.Abs(square-1f)>.0002f ||
                !float.IsFinite(data.position[k]) || !float.IsFinite(data.position[k+1]) ||
                !float.IsFinite(data.position[k+2]))
                throw new ArgumentException("Invalid CoreRoll16 pose at frame "+i);
        }
        driver=source;roll=clip;keys=data;IsPlaying=false;Frame=0;
    }
    Vector3 Pos(int i) => new Vector3(keys.position[i*3],keys.position[i*3+1],keys.position[i*3+2]);
    Quaternion Rot(int i) => new Quaternion(keys.rotation[i*4],keys.rotation[i*4+1],keys.rotation[i*4+2],keys.rotation[i*4+3]).normalized;

    public void Sample(float frame)
    {
        if (keys == null || !driver) throw new InvalidOperationException("Bind the roll and deployment first.");
        if (!float.IsFinite(frame)) throw new ArgumentException("Non-finite frame.");
        if (!tracking) { origin=transform.localPosition;basis=transform.localRotation;tracking=true; }
        driver.autoCycle=false;
        driver.deployment=0;
        driver.Sample(0);
        Frame=Mathf.Clamp(frame,0f,Frames-1);
        float sample=Frame*Stride;
        int i=Mathf.FloorToInt(sample),j=Math.Min(i+1,keys.frames-1);
        float t=sample-i;
        transform.SetLocalPositionAndRotation(origin+basis*Vector3.Lerp(Pos(i),Pos(j),t),
            basis*Quaternion.Slerp(Rot(i),Rot(j),t));
    }
    public void Play() { Sample(0); IsPlaying=true; holdFirst=true; }
    public void Pause() { IsPlaying=false; }
    public void Restore()
    {
        IsPlaying=false;
        if (tracking) transform.SetLocalPositionAndRotation(origin,basis);
        tracking=false;Frame=0;
    }
    bool holdFirst;
    void LateUpdate()
    {
        if (!IsPlaying) return;
        if (holdFirst) { holdFirst=false; Sample(0); return; }
        Sample(Frame+Time.deltaTime*24f);
        if (Frame >= Frames-1) IsPlaying=false;
    }
}

