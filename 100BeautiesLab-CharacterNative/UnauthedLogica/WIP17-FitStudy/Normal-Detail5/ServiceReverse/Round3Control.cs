#if UNITY_EDITOR
using UnityEngine;

// One instance per run. Distances in metres, positive travel along -X.
// The caller supplies the same unmodified 116 command as in Round2.
public struct Round3Control
{
    const int Hybrid = 556350305, Lead = 636350305, Replace = 656350305,
              LongLead = 676350305, Track = 696350305, Axial = 716350305, Recover = 736350305;
    const float Stroke = .055f;
    Round2Control core;
    bool veto;
    float first;

    public static bool UsesFeedback(int code) => code == Hybrid ||
        (code >= Lead && code <= Recover && (code-Lead)%20000000 == 0);
    public int Flags => core.Flags;
    public float Trigger => first;
    public float Restart => veto ? 0f : core.Restart;
    public float VetoSec => veto ? core.Restart : 0f;
    public float EdgeSec { get; private set; }
    public float LastEdge { get; private set; }
    public float ReturnSec { get; private set; }
    public float QuietSec { get; private set; }

    static float Ease(float x) => Mathf.SmoothStep(0f, 1f, x);
    static Vector3 Drive(float side) =>
        new Vector3(-Mathf.Sqrt(Stroke*Stroke-side*side), 0, side);

    public Vector3 Apply(int code, float t, float x, float z, Vector3 slow,
                         Quaternion attitude, Vector3 measured, Vector3 neutral, Vector3 original)
    {
        Vector3 u = core.Apply(Hybrid, t, x, z, slow, attitude, original);
        if (code == Hybrid) { first = core.Trigger; return u; }
        if (t <= 0f) return original;

        // Keep 556's inward restart. Compare the stock outward restart in Lead
        // against retaining thrust on the first ridge in the other profiles.
        if (core.Restart > 0f && core.Restart == t && slow.z < 0f && code != Lead)
            veto = true;
        bool replaceOutside = code != Lead && core.Flags == 2 && Restart == 0f;
        if (veto || replaceOutside) u = original;
        else if (core.Trigger > 0f && first == 0f) first = t;

        bool track = code == Track || code == Recover;
        if (t >= .6f && t < 3.25f)
        {
            // Predict the outside excursion continuously, independent of attitude at 285 mm.
            float lead = code == LongLead ? .30f : .20f;
            float risk = Ease((-(z+lead*slow.z)-.177f)/.038f);
            float gate = Ease((x-.255f)/.070f) * Ease((.750f-x)/.130f) * Ease((2.65f-t)/.38f);
            float gain = risk * gate * Ease((-slow.z-.024f)/.060f);
            float side = .025f;
            if (track)
            {
                // Retain steering beyond 510 mm while still drifting, release on return.
                side = Mathf.Clamp(-.55f*(z+.145f)-.18f*slow.z, 0f, .035f);
                gain = risk * Ease((x-.240f)/.060f) * Ease((.825f-x)/.165f) *
                       Ease((3.05f-t)/.42f) * Ease(-slow.z/.070f);
            }
            if (code == Axial || code == Recover)
            {
                // Avoid spending the remaining thrust on steering at near-zero speed.
                float weak = Ease((.270f+slow.x)/.150f) * Ease((x-.310f)/.065f);
                float end = code == Recover ? 3.25f : 2.50f;
                float push = weak * Ease((.640f-x)/.115f) * Ease((end-t)/.32f);
                if (z < -.165f && slow.z <= 0f)
                {
                    gain = Mathf.Max(gain, push);
                    side = Mathf.Lerp(side, .010f, weak);
                }
            }
            if (gain > 0f)
            {
                if (EdgeSec == 0f) EdgeSec = t;
                LastEdge = t;
                if (first == 0f) first = t;
                u = Vector3.Lerp(u, Drive(side), gain);
            }
            if (track && slow.z > .080f)
            {
                // Catch positive overswing without adding forward thrust near the target.
                float brake = Ease((x-.520f)/.140f) * Ease((z+.32f*slow.z-.110f)/.060f) *
                              Ease((slow.z-.080f)/.120f) * Ease((3.25f-t)/.35f);
                if (brake > 0f)
                {
                    if (ReturnSec == 0f) ReturnSec = t;
                    if (first == 0f) first = t;
                    u.z = Mathf.Lerp(u.z, -.023f, brake);
                }
            }
        }

        // When the raw velocity oscillates around a nearly stationary COM,
        // fade the angular feedback into the measured balance offset and slow COM feedback.
        if (code != Lead && t >= 4.5f)
        {
            float low = Ease((.019f-Mathf.Sqrt(slow.x*slow.x+slow.z*slow.z))/.010f);
            if (QuietSec == 0f && low >= .99f && measured.x*measured.x+measured.z*measured.z > .013f*.013f)
                QuietSec = t;
            if (QuietSec > 0f)
            {
                if (first == 0f) first = t;
                float damping = code == Axial || code == Recover ? .12f : .25f;
                Vector3 quiet = new Vector3(neutral.x-damping*slow.x, 0, neutral.z-damping*slow.z);
                u = Vector3.Lerp(u, quiet, low*Ease((t-QuietSec)/.20f));
            }
        }
        return first == 0f ? original : Vector3.ClampMagnitude(u, Stroke);
    }
}
#endif
