#if UNITY_EDITOR
using UnityEngine;

// One instance per trial. SI units, travelling in -X. No hull, step or friction input.
public struct ReverseControl
{
    public const int Normal = 356350305, Strong = 376350305, Early = 396350305;
    public static bool UsesFeedback(int code) => code == Normal || code == Strong || code == Early;
    public float Trigger { get; private set; }
    bool released;

    public Vector3 Apply(int code, float t, float travel, float z, Vector3 slow, Vector3 original)
    {
        if (released || t < .35f || t >= 2.45f) return original;
        // A rapid return to the centre at the first ridge can stall the roll.
        // Keep the original steering on the outward leg. Latch only once.
        float threshold = code == Early ? .040f : .075f;
        if (Trigger == 0 && travel >= .232f && travel <= .328f && z < -.060f && slow.z >= threshold)
            Trigger = t;
        if (Trigger == 0) return original;

        float prediction = z + .20f * slow.z;
        if (travel >= .505f || prediction <= -.183f || t - Trigger >= .70f)
        {
            released = true;
            return original;
        }
        float rise = Mathf.SmoothStep(0, 1, (t - Trigger) / .045f);
        float fade = Mathf.SmoothStep(0, 1, (.505f - travel) / .090f)
                   * Mathf.SmoothStep(0, 1, (.70f - (t - Trigger)) / .16f)
                   * Mathf.SmoothStep(0, 1, (2.45f - t) / .35f);
        float margin = Mathf.SmoothStep(0, 1, (prediction + .183f) / .048f);
        float boost = Mathf.SmoothStep(0, 1, (.46f + slow.x) / .22f);
        float deflection = code == Strong ? -.038f : -.025f;
        Vector3 command = new Vector3(-Mathf.Sqrt(.055f*.055f - deflection*deflection), 0, deflection);
        return Vector3.ClampMagnitude(Vector3.Lerp(original, command, rise*fade*margin*boost), .055f);
    }
}
#endif
