using System;
using UnityEngine;

// Put on the unscaled model root. Call Sample only with CoreDeploy closed.
// Restore at step 0 before opening. In automatic mode leave deployment at 0.
public sealed class CoreRest : MonoBehaviour
{
    [Serializable] sealed class Motion { public int fps; public float[] offsetMm; }
    Vector3 dock;
    Motion clip;
    public void Bind(TextAsset rest)
    {
        var data = JsonUtility.FromJson<Motion>(rest.text);
        if (data.fps != 24 || data.offsetMm.Length != 13 || data.offsetMm[0] != 0)
            throw new ArgumentException("Invalid closed-core descent");
        clip = data;
        dock = transform.position;
    }
    public void Sample(float frame)
    {
        float t = Mathf.Clamp(frame, 0, 12);
        int a = Mathf.FloorToInt(t);
        float mm = Mathf.Lerp(clip.offsetMm[a], clip.offsetMm[Mathf.Min(a+1,12)], t-a);
        transform.position = dock + Vector3.up * (.001f * mm);
    }
}
