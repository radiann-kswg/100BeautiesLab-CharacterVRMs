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
            value.tracks.Length == 0 || asset.name != value.model + "-motion")
            throw new ArgumentException("Invalid 7274 motion data");
        var bones = new Dictionary<string, Transform>();
        foreach (var t in GetComponentsInChildren<Transform>(true)) bones[t.name] = t;
        foreach (var track in value.tracks)
        {
            if (!bones.TryGetValue(track.bone, out track.target) ||
                track.data.Length != value.frames * (track.rotation ? 4 : 3))
                throw new ArgumentException("Motion does not match rig: " + track.bone);
        }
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
    }
}
