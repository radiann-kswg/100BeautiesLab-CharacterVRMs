#if UNITY_EDITOR
using UnityEngine;

// Overlay on calibrated 336350305. Progress is positive in -X, SI units.
public struct ReverseControl
{
    public static bool UsesFeedback(int code) => code == 576350305 || code == 596350305 || code == 616350305;
    public float Trigger { get; private set; }
    static float Ease(float x) => Mathf.SmoothStep(0f,1f,x);
    public Vector3 Apply(int code,float t,float travel,float z,Vector3 slow,Vector3 original)
    {
        if(t<.6f || t>=2.65f || travel<.255f || travel>.75f) return original;
        float lead = code==616350305 ? .30f : .20f;
        float risk = Ease((-(z+lead*slow.z)-.177f)/.038f);
        float gate = Ease((travel-.255f)/.070f)*Ease((.75f-travel)/.13f)*Ease((2.65f-t)/.38f);
        float gain = risk*gate*Ease((-slow.z-.024f)/.06f);
        if(gain<=0) return original;
        if(Trigger==0) Trigger=t;
        // Keep the longitudinal impulse as the first ridge passes.
        float side = code==576350305 ? .012f : .025f;
        Vector3 target = new Vector3(-Mathf.Sqrt(.055f*.055f-side*side),0,side);
        return Vector3.ClampMagnitude(Vector3.Lerp(original,target,gain),.055f);
    }
}
#endif
