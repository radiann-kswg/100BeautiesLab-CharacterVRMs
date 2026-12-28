#if UNITY_EDITOR
using UnityEngine;

// Overlay on calibrated 336350305. Progress is positive in -X, SI units.
public struct ReverseControl
{
    public static bool UsesFeedback(int code) => code == 616350305 || code == 636350305 || code == 656350305 || code == 676350305;
    public float Trigger { get; private set; }
    static float Ease(float x) => Mathf.SmoothStep(0f,1f,x);
    public Vector3 Apply(int code,float t,float travel,float z,Vector3 slow,Vector3 original)
    {
        // Limit residual swing during braking using a damped transverse request.
        if(code==676350305 && t>=2.65f && t<4.6f && travel>.60f){
            float v = Ease((t-2.65f)/.22f)*Ease((4.60f-t)/.52f);
            float pull = Mathf.Clamp(-slow.z*.082f-z*.030f,-.012f,.012f);
            return Vector3.ClampMagnitude(original+new Vector3(0,0,v*pull),.055f);
        }
        if(t<.6f || t>=2.65f || travel<.255f || travel>.75f) return original;
        float lead = code==636350305 ? .25f : .30f;
        float risk = Ease((-(z+lead*slow.z)-.177f)/.038f);
        float gate = Ease((travel-.255f)/.070f)*Ease((.75f-travel)/.13f)*Ease((2.65f-t)/.38f);
        float gain = risk*gate*Ease((-slow.z-.024f)/.06f);
        if(gain<=0) return original;
        if(Trigger==0) Trigger=t;
        // Keep the longitudinal impulse as the first ridge passes.
        float side=.025f;
        if(code!=616350305){
            float margin=Ease((-z-.147f)/.055f);
            float lateral=Ease((-slow.z-.045f)/.085f);
            side+=margin*lateral*(code==636350305?.012f:.022f);
        }
        Vector3 target = new Vector3(-Mathf.Sqrt(.055f*.055f-side*side),0,side);
        return Vector3.ClampMagnitude(Vector3.Lerp(original,target,gain),.055f);
    }
}
#endif
