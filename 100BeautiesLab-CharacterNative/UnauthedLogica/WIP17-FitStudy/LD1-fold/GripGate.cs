// LD1 study. Advance once per 24 Hz tick. No Unity dependencies.
using System;
public sealed class GripGate {
    public const int CoreHandoff = 36, Handover = 120, End = 145;
    public int Frame { get; private set; }
    public bool Split { get { return twin && Frame > Handover; } }
    readonly bool twin;
    readonly int stable;
    int ticks;
    public GripGate(bool toTwin, int stableTicks) {
        if (stableTicks < 1) throw new ArgumentOutOfRangeException("stableTicks");
        stable = stableTicks;
        twin = toTwin;
        Frame = 1;
    }
    public int Tick(bool receiverReady, bool rightLocked, bool leftLocked) {
        if (Frame == End) return Frame;
        if (Frame == CoreHandoff && !receiverReady) return Frame;
        if (Frame >= Handover) {
            if (!rightLocked || (twin && !leftLocked)) {
                ticks = 0;
                return Frame;
            }
            if (ticks < stable && ++ticks < stable) return Frame;
        }
        return ++Frame;
    }
}
#if LD1_GATE_TEST
public static class TestGripGate {
    static void Check(bool condition) {
        if (!condition) throw new Exception("Unexpected grip state");
    }
    public static void Main() {
        foreach (bool twin in new []{false,true}) {
            var g = new GripGate(twin,3);
            for(int i=0;i<60;i++) g.Tick(false,true,true);
            Check(g.Frame == 36);
            for(int i=0;i<150;i++) g.Tick(true,false,true);
            Check(g.Frame == 120 && !g.Split);
            if(twin) for(int i=0;i<100;i++) Check(g.Tick(true,true,false)==120);
            Check(g.Tick(true,true,true)==120);
            Check(g.Tick(true,true,true)==120);
            Check(g.Tick(true,false,true)==120);
            for(int i=0;i<3;i++) g.Tick(true,true,twin);
            Check(g.Frame==121 && g.Split==twin);
            for(int i=0;i<30;i++) Check(g.Tick(true,false,false)==121);
            for(int i=0;i<60;i++) g.Tick(true,true,twin);
            Check(g.Frame==145 && g.Split==twin);
        }
        Console.WriteLine("PASS 36 / 120 / debounce / release / lost contact / 145");
    }
}
#endif
