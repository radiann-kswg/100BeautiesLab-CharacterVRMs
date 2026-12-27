using System;
using System.Collections.Generic;
using UnityEngine;

// Drive the actual UniVRM 1.0 skeleton after humanoid retargeting. One authoring unit = 1 m.
[DefaultExecutionOrder(10000)]
public sealed class AutomatonDeployment : MonoBehaviour
{
    [Serializable] sealed class Track
    {
        public string bone;
        public bool rotation;
        public float[] data;
        [NonSerialized] public Transform target;
        public Vector3 Position(int i) => new Vector3(data[3*i], data[3*i+1], data[3*i+2]);
        public Quaternion Rotation(int i) => new Quaternion(data[4*i], data[4*i+1], data[4*i+2], data[4*i+3]);
    }

    [Serializable] sealed class Motion
    {
        public string model;
        public int frames;
        public float fps;
        public Track[] tracks;
        public Support[] supports;
    }

    // A ball pivot followed by concentric sliding tubes. Reconcile the two
    // independently interpolated endpoints after applying all motion tracks.
    [Serializable] sealed class Support
    {
        public string[] chain;
        public string seat;
        public Vector3 endLocal, seatLocal;
        [NonSerialized] Transform[] tubes;
        [NonSerialized] Transform socket;

        public void Bind(Dictionary<string, Transform> bones)
        {
            if (chain == null || chain.Length < 2 || !bones.TryGetValue(seat, out socket))
                throw new ArgumentException("Invalid 7274 support: " + seat);
            tubes = new Transform[chain.Length];
            for (int i = 0; i < tubes.Length; i++)
                if (!bones.TryGetValue(chain[i], out tubes[i]) ||
                    (i > 0 && tubes[i].parent != tubes[i - 1]))
                    throw new ArgumentException("Invalid 7274 tube: " + chain[i]);
        }

        Vector3 Tip => tubes[tubes.Length - 1].TransformPoint(endLocal);
        Vector3 Seat => socket.TransformPoint(seatLocal);
        public float Error => Vector3.Distance(Tip, Seat);

        public void Align()
        {
            var pivot = tubes[0];
            var from = (Tip - pivot.position).normalized;
            var to = (Seat - pivot.position).normalized;
            // The baked pose is already close. Keep even small angular corrections.
            var axis = Vector3.Cross(from, to);
            var turn = new Quaternion(axis.x, axis.y, axis.z, 1f + Vector3.Dot(from, to));
            pivot.rotation = turn.normalized * pivot.rotation;
            float shift = Vector3.Dot(Seat - Tip, to) / (tubes.Length - 1);
            for (int i = 1; i < tubes.Length; i++)
                tubes[i].localPosition += tubes[i - 1].InverseTransformVector(to * shift);
        }
    }

    public float MaxSocketErrorMm()
    {
        float error = 0;
        if (clip?.supports != null)
            foreach (var support in clip.supports) error = Mathf.Max(error, support.Error);
        return error * 1000f;
    }

    public TextAsset motion;
    public bool autoCycle;
    [Range(0, 1)] public float deployment;
    Motion clip;
    float time;

    public void Bind(TextAsset asset)
    {
        if (!asset) throw new ArgumentNullException(nameof(asset));
        var value = JsonUtility.FromJson<Motion>(asset.text);
        if (value.frames != 205 || value.fps != 24 || value.tracks == null ||
            value.tracks.Length == 0 || (asset.name != value.model + "-motion" && asset.name != value.model + "-tray"))
            throw new ArgumentException("Invalid 7274 motion data");
        var bones = new Dictionary<string, Transform>();
        foreach (var t in GetComponentsInChildren<Transform>(true)) bones[t.name] = t;
        foreach (var track in value.tracks)
        {
            if (!bones.TryGetValue(track.bone, out track.target) ||
                track.data.Length != value.frames * (track.rotation ? 4 : 3))
                throw new ArgumentException("Motion does not match rig: " + track.bone);
        }
        if (value.supports != null)
            foreach (var support in value.supports) support.Bind(bones);
        clip = value;
        motion = asset;
        time = 0;
    }

    void Start()
    {
        if (clip == null) Bind(motion);
    }

    void LateUpdate()
    {
        if (clip == null) return;
        if (autoCycle)
        {
            time = Mathf.Repeat(time + Time.deltaTime * clip.fps, clip.frames - 1);
            Sample(time);
        }
        else Sample(deployment * 87);
    }

    // Zero-based. Frames 0, 87, 204 correspond to Blender frames 1, 88, 205.
    public void Sample(float frame)
    {
        frame = Mathf.Clamp(frame, 0, clip.frames - 1);
        int a = Mathf.FloorToInt(frame);
        int b = Mathf.Min(a+1, clip.frames-1);
        foreach (var t in clip.tracks)
        {
            if (t.rotation)
                t.target.localRotation = Quaternion.Slerp(t.Rotation(a), t.Rotation(b), frame-a);
            else
                t.target.localPosition = Vector3.Lerp(t.Position(a), t.Position(b), frame-a);
        }
        if (clip.supports != null)
            foreach (var support in clip.supports) support.Align();
    }
}
