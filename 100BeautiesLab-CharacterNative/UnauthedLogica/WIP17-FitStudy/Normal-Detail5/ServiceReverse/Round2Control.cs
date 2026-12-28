#if UNITY_EDITOR
using UnityEngine;

// One instance per run. Travel is positive in -X. Angles are direction cosines.
// The input is the 116350305 command before the original force limiter.
public struct Round2Control
{
    const int Gate = 416350305, Earlier = 436350305, Strong = 456350305,
              Lane = 476350305, Blend = 496350305, Thrust = 516350305,
              Rock = 536350305, Hybrid = 556350305;
    const float Stroke = .055f;
    bool sampled175, sampled285, risk, outward, passed;
    public int Flags => (risk ? 1 : 0) | (outward ? 2 : 0);
    public float Trigger { get; private set; }
    public float Restart { get; private set; }

    public static bool UsesFeedback(int code) =>
        code >= Gate && code <= Hybrid && (code - Gate) % 20000000 == 0;

    static float Ramp(float x) => Mathf.SmoothStep(0f, 1f, x);

    static Vector3 Drive(float side)
    {
        float x = Mathf.Sqrt(Stroke*Stroke - side*side);
        return new Vector3(-x, 0f, side);
    }

    public Vector3 Apply(int code, float t, float travel, float z, Vector3 slow,
                         Quaternion attitude, Vector3 original)
    {
        if (t <= 0f || passed || t >= 2.45f) return original;
        if (travel >= .510f) { passed = true; return original; }

        // Sample once on first passage. Later rotations must not reclassify the launch.
        if (!sampled175 && travel >= .175f)
        {
            sampled175 = true;
            risk = (attitude * Vector3.up).y <= .190f && z < -.140f && slow.z <= -.085f;
        }
        if (!sampled285 && travel >= .285f)
        {
            sampled285 = true;
            outward = (attitude * Vector3.forward).z > .550f && z < -.140f && slow.z < -.090f;
        }

        float speed = -slow.x;
        float expiry = Ramp((2.45f-t)/.35f) * Ramp((.510f-travel)/.095f);
        float projected = z + .18f*slow.z;
        Vector3 command = original;
        float weight = 0f;
        if (risk)
        {
            // Gate uses the old -25 mm pulse geometry only for the early warning.
            bool earlier = code == Earlier || code == Strong || code == Hybrid;
            float rise = earlier ? Ramp((travel-.175f)/.055f) : Ramp((travel-.185f)/.065f);
            float demand = Ramp(((earlier ? .48f : .46f) - speed)/.22f);
            float side = -.025f;
            if (code == Strong)
                side -= .010f * Ramp((.345f-travel)/.070f);
            if (code == Lane || code == Blend || code == Hybrid)
            {
                // Signed feedback about a temporary lane, released after the ridge.
                float lane = -.168f + .038f * Ramp((travel-.365f)/.100f);
                float steer = Mathf.Clamp(.90f*(lane-z) - .26f*slow.z, -.038f, .032f);
                float mix = code == Lane ? 1f : Ramp((travel-.235f)/.105f);
                side = Mathf.Lerp(side, steer, mix);
            }
            if (code == Thrust)
            {
                // Spend most of the available stroke on progress, even at low speed.
                side *= 1f - .90f*Ramp((travel-.260f)/.105f);
                demand = Mathf.Max(demand, Ramp((.415f-speed)/.095f));
            }
            // A negative command must not continue through a large outward excursion.
            if (side < 0f) side *= Ramp((projected+.205f)/.025f);
            weight = rise*demand*expiry;
            command = Vector3.Lerp(original, Drive(side), weight);
        }
        if (outward)
        {
            // Reserve stroke for Z even if the longitudinal stage was saturated.
            float steer = Mathf.Clamp(-.52f*(z+.145f) - .20f*slow.z, -.024f, .036f);
            float amount = Ramp((travel-.285f)/.042f) * Ramp((-.145f-projected)/.038f) * expiry;
            float gain = code == Earlier || code == Blend || code == Rock ? .48f : .82f;
            command = Vector3.Lerp(command, Drive(steer), amount*gain);
            weight = Mathf.Max(weight, amount*gain);
        }

        if (code == Rock || code == Hybrid)
        {
            // One short reverse stroke, then accelerate through the ridge. Never loop.
            bool sliding = (z > -.110f && slow.z > .150f) || (z < -.185f && slow.z < -.035f);
            if (Restart == 0f && t < 1.95f && travel >= .330f && travel < .455f &&
                speed < (code == Rock ? .120f : .160f) && sliding)
                Restart = t;
            if (Restart > 0f)
            {
                float age = t - Restart;
                float duration = code == Rock ? .085f : .135f;
                float back = 1f - Ramp((age-duration)/.035f);
                float side = Mathf.Clamp(-.30f*(z+.115f) - .13f*slow.z, -.022f, .022f);
                Vector3 kick = Drive(side);
                kick.x = Mathf.Lerp(kick.x, .047f, back);
                float pulse = Ramp(age/.030f) * Ramp((duration+.440f-age)/.105f) * expiry;
                command = Vector3.Lerp(command, kick, pulse);
                weight = Mathf.Max(weight, pulse);
            }
        }
        if (weight <= 0f) return original;
        if (Trigger == 0f) Trigger = t;
        return Vector3.ClampMagnitude(command, Stroke);
    }
}
#endif
