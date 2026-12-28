#if UNITY_EDITOR
using UnityEngine;

// Overlay on calibrated 336350305. Progress is positive in -X, SI units.
public struct ReverseControl
{
    public static bool UsesFeedback(int code) => (code>=1100000001 && code<=1110000030) || (code >= 916350305 && code <= 1096350305) || code == 616350305 || code == 636350305 || code == 656350305 || code == 676350305 || code == 756350305 || code == 776350305 || code == 796350305 || code == 816350305 || code == 836350305 || code == 856350305 || code == 876350305 || code == 896350305;
    public float Trigger { get; private set; }
    static float Ease(float x) => Mathf.SmoothStep(0f,1f,x);
    public Vector3 Apply(int code,float t,float travel,float z,Vector3 slow,Vector3 original)
    {
        if(code>=1110000001){
            int k=code-1110000000;
            var u=Apply(1100000002,t,travel,z,slow,original);
            float vx=-slow.x;
            // When the contact migrates sideways, align before climbing.
            float slipRisk=Ease((-z-.20f*slow.z-.136f)/.055f)*Ease((-slow.z+.012f)/.07f);
            float g=Ease((travel-.145f)/.062f)*Ease((.425f-travel)/.080f)*Ease((2.05f-t)/.35f);
            float sideStroke=k==1?.012f:k==2?.021f:k==3?.030f:k==4?.040f:k==5?.048f:.034f;
            if(k==6) g*=Ease((travel-.28f)/.045f);
            if(k==7 || k==9) g*=Ease((.29f-vx)/.105f);
            if(k==8) g*=Ease((vx-.225f)/.105f);
            if(slipRisk*g>0){
                Vector3 wanted=new Vector3(-Mathf.Sqrt(.055f*.055f-sideStroke*sideStroke),0,sideStroke);
                u=Vector3.Lerp(u,wanted,slipRisk*g);
            }
            if(k==9 && travel>.80f && vx>0){
                // Test predictive braking independently of the launch correction.
                float w=Ease((travel+.27f*vx-1.024f)/.090f);
                u.x+=.004f*w*Ease((travel-.80f)/.10f)*Ease((3.28f-t)/.32f)*Ease(vx/.18f);
            }
            return Vector3.ClampMagnitude(u,.055f);
        }
        if(code>=1100000001){
            int plan=code-1100000000;
            bool late=plan==2 || plan==4;
            float vx=-slow.x;
            // Enter only during outbound side slip. Preserve longitudinal drive at a ridge.
            Vector3 u=Apply(776350305,t,travel,z,slow,original);
            float predicted=-z-.26f*slow.z;
            float onsetRisk=Ease((predicted-.160f)/.045f)*Ease((-slow.z-.012f)/.075f);
            float taper=Ease((travel-(late?.255f:.225f))/.062f)*Ease((.84f-travel)/.23f)*Ease((2.8f-t)/.36f);
            float blend=onsetRisk*taper*Ease((vx-(late?.235f:.26f))/.085f);
            float lateral=Mathf.Max(u.z,plan==5?.028f:.034f);
            if(blend>0 && lateral<.055f)
                u=Vector3.Lerp(u,new Vector3(-Mathf.Sqrt(.055f*.055f-lateral*lateral),0,lateral),blend);
            if(plan>=3 && travel>.80f && vx>0){
                float anticipate=Ease((travel+.27f*vx-1.024f)/.090f);
                float fade=Ease((travel-.80f)/.10f)*Ease((3.28f-t)/.32f);
                u.x+=.004f*anticipate*fade*Ease(vx/.18f);
            }
            return Vector3.ClampMagnitude(u,.055f);
        }
        if(code>=916350305){
            int mode=(code-916350305)/20000000;
            Vector3 u=Apply(776350305,t,travel,z,slow,original);
            // Anticipate outward drift before the cam, not only after losing speed.
            float vx=-slow.x;
            float start=mode==0||mode==5?.175f:mode==1||mode==6?.205f:.225f;
            float width=mode==2||mode==5?.022f:mode==3?.046f:.034f;
            float aim=-z-.26f*slow.z;
            float demand=Ease((aim-.160f)/.045f)*Ease((-slow.z-.012f)/.075f);
            float ramp=Ease((travel-start)/.062f)*Ease((.84f-travel)/.23f)*Ease((2.8f-t)/.36f);
            if(mode>=8){
                // Blend out the transverse correction before it takes away the last
                // available stroke on a slow approach. Use velocity, not input IDs.
                demand*=Ease((vx-.235f)/.085f);
            }
            float lean=Mathf.Max(u.z,width);
            if(demand*ramp>0 && lean<.055f){
                float x=-Mathf.Sqrt(.055f*.055f-lean*lean);
                u=Vector3.Lerp(u,new Vector3(x,0,lean),demand*ramp);
            }
            // Recover only if speed has collapsed near the first obstacle.
            if(mode>=4 && mode<8 && t>1.54f && t<2.72f && travel>.32f && travel<.51f){
                float w=Ease((.175f-vx)/.11f)*Ease((t-1.54f)/.12f)*Ease((2.72f-t)/.25f);
                w*=Ease((travel-.32f)/.045f)*Ease((.51f-travel)/.06f);
                float rev=Mathf.Max(0,Mathf.Cos(2f*Mathf.PI*3.5f*(t-1.85f)));
                u=Vector3.Lerp(u,Vector3.ClampMagnitude(new Vector3(-.055f+.109f*rev,0,.014f),.055f),w);
            }
            if((mode==7 || mode==9) && travel>.74f && vx>0f){
                float w=Ease((travel+.31f*vx-1.035f)/.085f)*Ease((travel-.74f)/.12f)*Ease((3.40f-t)/.35f);
                u.x+=.006f*w*Ease(vx/.20f);
            }
            return Vector3.ClampMagnitude(u,.055f);
        }
        // Only reclaim forward stroke at a ridge when measured progress slows.
        // Never select by step rate, friction or shape.
        bool recover=code>=756350305 && code<=816350305;
        // Separate ridge test. A short reversal of the internal mass ends before
        // braking. Only spend stroke on oscillation when progression is stalling.
        if(code>=836350305){
            float phase = code==836350305?3f:code==856350305?4.5f:3.5f;
            float weight = Ease((t-1.52f)/.19f)*Ease((2.75f-t)/.29f)
                *Ease((travel-.245f)/.09f)*Ease((.66f-travel)/.16f)
                *Ease((.235f+slow.x)/.157f);
            float pulse=Mathf.Max(0f,Mathf.Cos(2f*Mathf.PI*phase*(t-1.85f)));
            float steer=Mathf.Clamp(-.065f*z-.055f*slow.z,-.019f,.019f);
            Vector3 targetPulse=Vector3.ClampMagnitude(new Vector3(-.055f+.109f*pulse,0,steer),.055f);
            if(code==896350305 && travel>.70f && t>=1.7f && t<3f){
                float predicted=travel-.28f*slow.x;
                float breakForce=Ease((predicted-1.015f)/.085f)*Ease(-slow.x/.3f);
                original.x+=.004f*breakForce;
                original=Vector3.ClampMagnitude(original,.055f);
            }
            if(weight>0) original=Vector3.Lerp(original,targetPulse,weight);
        }
        if(recover && t>1.28f && t<2.68f && travel>.32f && travel<.67f){
            float speed=-slow.x;
            float need=Ease((.230f-speed)/.135f)*Ease((travel-.32f)/.065f)*Ease((.67f-travel)/.14f);
            float duty=need*Ease((t-1.28f)/.15f)*Ease((2.68f-t)/.32f);
            float recoveryZ=code==756350305?0f:Mathf.Clamp(-z*.075f-slow.z*.09f,-.021f,.021f);
            if(code>=796350305) recoveryZ=Mathf.Clamp(-z*.065f-slow.z*.045f,-.016f,.016f);
            if(code==816350305) duty*=Ease((.127f-speed)/.080f);
            if(duty>.00001f) original=Vector3.Lerp(original,new Vector3(-Mathf.Sqrt(.055f*.055f-recoveryZ*recoveryZ),0,recoveryZ),duty);
        }
        // Apply gentle opposing feedback only when projected overrun is positive.
        if(code>=796350305 && code<=816350305 && t>1.75f && t<3.55f && travel>.78f && slow.x<0f){
            float overrun=Ease((travel-.36f*slow.x-1.032f)/.095f);
            float taper=Ease((travel-.78f)/.10f)*Ease((3.55f-t)/.26f);
            original.x+=.007f*overrun*taper*Ease(-slow.x/.17f);
            original=Vector3.ClampMagnitude(original,.055f);
        }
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
