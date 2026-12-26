// Bind two VRM 1.0 instances after import. Units are Unity metres, +Z front.
// This component drives both clips. Do not add a second animation driver.
using System;
using System.Collections.Generic;
using UnityEngine;
using UniVRM10;

[DefaultExecutionOrder(14100)]
public sealed class LD1Docking : MonoBehaviour
{
    public bool autoplay = true;
    public bool allowLeft = true, allowRight = true, allowCore = true;
    public bool makeHardware = true;
    public Transform hostRoot, guestRoot;
    public TextAsset hostDock, guestFold;
    public int Frame { get { return gate == null ? 0 : gate.Frame; } }
    public int Step { get; private set; }
    public int HostFrame { get; private set; }
    public bool Complete { get { return Frame == GripGate.End; } }
    public bool CoreReady { get; private set; }
    public bool LeftLocked { get; private set; }
    public bool RightLocked { get; private set; }
    public bool Split { get { return gate != null && gate.Split; } }
    public float CoreGapMm { get; private set; }
    public float LeftGapMm { get; private set; }
    public float RightGapMm { get; private set; }
    public bool Twin { get; private set; }
    public string Phase { get { return phase.ToString(); } }

    [Serializable] sealed class Track {
        public string bone = null;
        public bool rotation = false;
        public float[] data = null;
        [NonSerialized] public Transform target;
    }
    [Serializable] sealed class Clip {
        public string model = null;
        public int frames = 0, fps = 0;
        public Track[] tracks = null;
        public static Clip Read(TextAsset src, Dictionary<string,Transform> skeleton) {
            var c = JsonUtility.FromJson<Clip>(src.text);
            if(c == null || c.frames != 145 || c.fps != 24 || c.tracks == null)
                throw new FormatException("Expected a 145-frame 24 fps docking or folding track.");
            foreach(var t in c.tracks){
                if(!skeleton.TryGetValue(t.bone, out t.target))
                    throw new FormatException("Missing bone " + t.bone);
                if(t.data.Length != c.frames * (t.rotation ? 4 : 3))
                    throw new FormatException("Malformed track " + t.bone);
            }
            return c;
        }
        public void Set(int frame) {
            foreach(var t in tracks) {
                int i = (frame-1) * (t.rotation ? 4 : 3);
                var x = t.data;
                if(t.rotation) t.target.localRotation = new Quaternion(x[i],x[i+1],x[i+2],x[i+3]).normalized;
                else t.target.localPosition = new Vector3(x[i],x[i+1],x[i+2]);
            }
        }
    }

    enum Stage { Present, Raise, Extend, Seat, Retract, Close, Transit, Reach, Lift, Seated }
    Stage phase;
    GripGate gate;
    int elapsed;
    float clock;
    Clip host, guest;
    Dictionary<string,Transform> h, g;
    Vrm10Instance vrmHost, vrmGuest;
    Vrm10Instance.UpdateTypes oldHost, oldGuest;
    bool lr1;
    Vector3 start, docked;
    Quaternion facing;
    readonly Vector3[] wrist = new Vector3[2];
    readonly Quaternion[] elbowQ = new Quaternion[2], handQ = new Quaternion[2];
    Vector3 guestTrayLocal;
    readonly float[] jaw = new float[2];
    static readonly string[] sides = {"right","left"};
    const float Drop = .397742f;
    // Rest palm electrode is 16.5 mm below its marker. The gun shoe is
    // 14 mm below its marker. Provide 0.25 mm running clearance.
    const float StandOff = .00275f;
    const int Route = 168;
    const float MaxGap = .7f, MaxAngle = .25f;
    static float Smooth(float t) { return Mathf.SmoothStep(0f,1f,t); }
    static float Ramp(float f, float a, float b) { return Smooth((f-a)/(b-a)); }
    static Dictionary<string,Transform> Index(Transform root) {
        var m = new Dictionary<string,Transform>();
        foreach(var t in root.GetComponentsInChildren<Transform>(true)) m[t.name] = t;
        foreach(var r in root.GetComponentsInChildren<SkinnedMeshRenderer>(true)) {
            r.updateWhenOffscreen = true;
            foreach(var bone in r.bones) if(bone) m[bone.name] = bone;
        }
        return m;
    }
    void Start() {
        if(gate == null && hostRoot && guestRoot && hostDock && guestFold)
            Bind(hostRoot,guestRoot,hostDock,guestFold);
    }
    public void Bind(Transform receiver, Transform ld1, TextAsset dock, TextAsset fold) {
        if(gate != null) throw new InvalidOperationException("This take has already been bound. Use Restart().");
        if(!receiver || !ld1 || !dock || !fold || receiver == ld1 || receiver.parent != ld1.parent)
            throw new ArgumentException("Two independent sibling VRMs and two motion files are required.");
        if((receiver.localScale-Vector3.one).sqrMagnitude>1e-9f || (ld1.localScale-Vector3.one).sqrMagnitude>1e-9f)
            throw new ArgumentException("Use unit scale on each VRM.");
        hostRoot=receiver; guestRoot=ld1; hostDock=dock; guestFold=fold;
        h=Index(receiver); g=Index(ld1);
        host=Clip.Read(dock,h); guest=Clip.Read(fold,g);
        Twin = host.model == "755IU-LR3-Armored";
        lr1 = host.model == "755IU-LR1-Armored";
        if((!Twin && !lr1 && host.model != "755IU-LE2-Armored") || guest.model != "755IU-LD1-Armored" ||
           !fold.name.EndsWith(Twin ? "-twin" : "-gatling",StringComparison.OrdinalIgnoreCase) ||
           !dock.name.EndsWith("-dock",StringComparison.OrdinalIgnoreCase))
            throw new FormatException("Use LR3 + twin or LE2/LR1 + gatling, with the corresponding host dock JSON.");
        facing=ld1.localRotation;
        receiver.localRotation=facing;
        guestTrayLocal=h["GuestCore"].localPosition;
        for(int i=0; i<(Twin ? 2 : 1); i++){
            string side=sides[i];
            elbowQ[i]=h[side+"LowerArm"].localRotation;
            handQ[i]=Quaternion.Inverse(receiver.rotation)*h[side+"Hand"].rotation;
            wrist[i]=receiver.InverseTransformPoint(h[side+"Hand"].position);
        }
        PinGuards();
        vrmHost=receiver.GetComponent<Vrm10Instance>();
        vrmGuest=ld1.GetComponent<Vrm10Instance>();
        if(vrmHost) oldHost=vrmHost.UpdateType;
        if(vrmGuest) oldGuest=vrmGuest.UpdateType;
        PauseDrivers();
        host.Set(64);
        Vector3 rear=receiver.InverseTransformPoint(h["GuestCore"].position);
        start = new Vector3(0,0,.440f-rear.z);
        var socket=receiver.InverseTransformPoint(h["GunSocketR"].position);
        docked=new Vector3((Twin ? .522f : 0)-socket.x,0,-.150f-socket.z);
        for(int i=0;i<(Twin?2:1);i++)
            h[i==0?"GunSocketR":"GunSocketL"].localPosition-=Vector3.up*StandOff;
        if(makeHardware) BuildHardware();
        Restart();
    }
    void PauseDrivers() {
        if(vrmHost) vrmHost.UpdateType = Vrm10Instance.UpdateTypes.None;
        if(vrmGuest) vrmGuest.UpdateType = Vrm10Instance.UpdateTypes.None;
    }
    void OnEnable() { if(gate!=null) PauseDrivers(); }
    void OnDisable() {
        if(vrmHost) vrmHost.UpdateType=oldHost;
        if(vrmGuest) vrmGuest.UpdateType=oldGuest;
    }
    public void Restart() {
        if(host==null) throw new InvalidOperationException("Call Bind first.");
        gate=new GripGate(Twin,3);
        jaw[0]=jaw[1]=0;
        Step=elapsed=0; clock=0; HostFrame=1;
        phase=Stage.Present;
        Apply();
    }
    void Enter(Stage s) { phase=s; elapsed=0; }
    void LateUpdate() {
        if(gate==null || Complete || !autoplay) return;
        clock+=Mathf.Min(Time.deltaTime,.125f)*24f;
        while(clock>=1f && !Complete){ clock-=1f; Tick(); }
    }
    public int Tick() {
        if(gate==null) throw new InvalidOperationException("Call Bind first.");
        if(Complete) return Frame;
        elapsed++; Step++;
        // Sample the actual contact sensors. An unaligned or inhibited hand
        // cannot be replaced by a timeout or by the other hand.
        ReadSensors();
        switch(phase){
        case Stage.Present:
            gate.Tick(CoreReady,false,false);
            HostFrame=Mathf.Clamp(Frame,1,34);
            if(Frame>36) Enter(Stage.Raise);
            break;
        case Stage.Raise:
            gate.Tick(true,false,false);
            if(Frame==51) Enter(Stage.Extend);
            break;
        case Stage.Extend:
            HostFrame=34+Mathf.Max(0,elapsed-5);
            if(HostFrame>=64) Enter(Stage.Seat);
            break;
        case Stage.Seat:
            if(elapsed>=8){ HostFrame=82;Enter(Stage.Retract); }
            break;
        case Stage.Retract:
            gate.Tick(true,false,false);
            HostFrame=82+Mathf.RoundToInt((Frame-51)*29f/32f);
            if(Frame==83) Enter(Stage.Close);
            break;
        case Stage.Close:
            gate.Tick(true,false,false);
            HostFrame=111+Mathf.RoundToInt((Frame-83)*34f/28f);
            if(Frame==111) Enter(Stage.Transit);
            break;
        case Stage.Transit:
            if(elapsed>=Route) Enter(Stage.Reach);
            break;
        case Stage.Reach:
            jaw[0]=RightLocked ? Mathf.Min(1,jaw[0]+1f/3f) : 0;
            jaw[1]=LeftLocked ? Mathf.Min(1,jaw[1]+1f/3f) : 0;
            gate.Tick(true,RightLocked,LeftLocked);
            if(Frame>120) Enter(Stage.Lift);
            break;
        case Stage.Lift:
            gate.Tick(true,RightLocked,LeftLocked);
            if(Complete) Enter(Stage.Seated);
            break;
        }
        Apply();
        return Frame;
    }
    // The 39-degree L4 pocket sweeps behind the palm at the top of the
    // stroke. Keep 225 mm of extension. LR1 also needs room for its feet.
    float ApproachGap() {
        return Twin ? 0 : lr1 ? Mathf.Lerp(.330f,.225f,Ramp(Frame,124,144)) : .225f;
    }
    Vector3 HostPosition() {
        if(phase<Stage.Transit) return start;
        float run=phase==Stage.Transit ? elapsed : Route;
        float clear=ApproachGap();
        Vector3 target=docked+new Vector3(0,0,-clear);
        // The receiver goes around the folded armour on its transfer carriage.
        // Keep the forward and rear swept areas clear while moving sideways.
        Vector3 outside=new Vector3(-1.78f,0,start.z);
        Vector3 rear=new Vector3(-1.78f,0,-1.78f);
        Vector3 approach=new Vector3(target.x,0,rear.z);
        if(run<44) return Vector3.Lerp(start,outside,Ramp(run,0,44));
        if(run<104) return Vector3.Lerp(outside,rear,Ramp(run,44,104));
        if(run<142) return Vector3.Lerp(rear,approach,Ramp(run,104,142));
        return Vector3.Lerp(approach,target,Ramp(run,142,Route));
    }
    public float WristDrop { get; private set; }
    public float Extension { get; private set; }
    void Arms() {
        float reach = phase<Stage.Transit ? 0 : phase==Stage.Transit ? Ramp(elapsed,114,142) : 1;
        float close = Twin ? reach*(1-Ramp(Frame,135,145)) : 0;
        Extension = reach*ApproachGap();
        WristDrop = Drop*Ramp(Frame,111,120)*(1-Ramp(Frame,120,144));
        for(int i=0;i<(Twin ? 2 : 1);i++){
            var side=sides[i];
            float sign=i==0?1:-1;
            var arm=h[side+"LowerArm"];
            var hand=h[side+"Hand"];
            float angle = -sign*Mathf.Asin(.232f/.595f*close)*Mathf.Rad2Deg;
            arm.localRotation=Quaternion.AngleAxis(angle,Vector3.up)*elbowQ[i];
            hand.rotation=hostRoot.rotation*handQ[i];
            Vector3 pos=wrist[i]+new Vector3(-sign*.232f*close,StandOff-WristDrop,Extension-.047f*close);
            hand.position=hostRoot.TransformPoint(pos);
        }
    }
    Vector3 H(Vector3 local) { return hostRoot.TransformPoint(local); }
    Vector3 G(Vector3 local) { return guestRoot.TransformPoint(local); }
    void Handoff() {
        // After pickup the LD1 tray goes below the rear bay. This prevents
        // two tray plates from being forced into the same 4 mm layer.
        float stretch=Ramp(Frame,1,36);
        float park=Ramp(Frame,51,83);
        string[] keys={"BaseRail","SlideA","SlideB","Tray"};
        for(int i=0;i<keys.Length;i++) {
            var r=g[keys[i]];
            var x=guestRoot.InverseTransformPoint(r.position);
            if(phase<Stage.Transit) {
                x.z=Mathf.Lerp(.440f*stretch*i/3f,.974f,park);
                if(i==3)x.y=.61416f;
                r.position=G(x);
            } else {
                r.position=H(new Vector3(0,i==3?.61416f:x.y,-.430f));
            }
        }
        var cradle=h["GuestCore"];
        var core=g["Core"];
        float level=.790f+.125f*Ramp(Frame,36,51);
        if(phase==Stage.Extend) level+=.012f*Ramp(elapsed,0,5);
        if(phase==Stage.Seat) level+=.012f*(1-Ramp(elapsed,0,8));
        if(phase<Stage.Retract){
            cradle.position=H(new Vector3(0,level,-.964f));
            core.position=G(new Vector3(0,level,.440f*stretch));
        } else {
            cradle.localPosition=guestTrayLocal;
            core.SetPositionAndRotation(cradle.position,cradle.rotation);
        }
    }
    void ReadSensors() {
        CoreGapMm=1000*Vector3.Distance(g["Core"].position,h["GuestCore"].position);
        CoreReady=allowCore && CoreGapMm<=MaxGap &&
            Quaternion.Angle(g["Core"].rotation,h["GuestCore"].rotation)<=MaxAngle;
        RightLocked=Contact("R",out float rg) && allowRight;
        RightGapMm=rg;
        float lg=0;
        LeftLocked=Twin && Contact("L",out lg) && allowLeft;
        LeftGapMm=lg;
    }
    bool Contact(string side,out float gap) {
        var socket=h["GunSocket"+side];var grip=g["GunGrip"+side];
        gap=Vector3.Distance(socket.position,grip.position)*1000;
        return gap<=MaxGap && Quaternion.Angle(socket.rotation,grip.rotation)<=MaxAngle;
    }
    void Apply() {
        host.Set(HostFrame); guest.Set(Frame);
        hostRoot.localPosition=guestRoot.localPosition+facing*HostPosition();
        Arms(); Handoff(); ReadSensors();
        if(rig) UpdateHardware();
        if(vrmHost) vrmHost.Runtime.Process();
        if(vrmGuest) vrmGuest.Runtime.Process();
        ReadSensors();
    }

    // Rigid sleeves. Each piece is made once, then moved without changing scale.
    Transform rig;
    readonly List<Material> finishes=new List<Material>();
    readonly Dictionary<string,Transform> bars=new Dictionary<string,Transform>();
    Material dark,alloy,brass,teal;
    Material Finish(string id, Color c) {
        var shader=Shader.Find("Universal Render Pipeline/Lit");
        if(!shader) shader=Shader.Find("Standard");
        if(!shader) shader=Shader.Find("Unlit/Color");
        if(!shader) throw new InvalidOperationException("No supported material for carrier fittings.");
        var mat=new Material(shader) { name="LD1 "+id, color=c };
        if(mat.HasProperty("_Metallic")) mat.SetFloat("_Metallic",.38f);
        if(mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness",.48f);
        finishes.Add(mat);return mat;
    }
    Transform Block(string name, Vector3 extent, Material mat) {
        var ob=GameObject.CreatePrimitive(PrimitiveType.Cube);
        ob.name=name;
        var collider=ob.GetComponent<Collider>();collider.enabled=false;
        if(Application.isPlaying) Destroy(collider); else DestroyImmediate(collider);
        ob.transform.SetParent(rig,false);
        ob.transform.localScale=extent;
        ob.GetComponent<Renderer>().sharedMaterial=mat;
        bars.Add(name,ob.transform);
        return ob.transform;
    }
    void BuildHardware() {
        rig=new GameObject("LD1 receiver hardware").transform;
        rig.SetParent(hostRoot,false);
        dark=Finish("graphite",new Color(.14f,.17f,.19f));
        alloy=Finish("alloy",new Color(.59f,.59f,.56f));
        brass=Finish("brass",new Color(.74f,.53f,.27f));
        teal=Finish("lock",new Color(.04f,.72f,.72f));
        // A moving service platform keeps the one-piece feet on the floor.
        float len=Twin?1.30f:.94f;
        float wid=Twin?1.31f:.94f;
        float bias=Twin?-.14f:-.035f;
        Block("Carriage",new Vector3(wid,.027f,len),dark).localPosition=new Vector3(0,-.014f,bias);
        for(int side=0;side<2;side++) {
            float s=side==0 ? 1:-1;
            Block("Sill"+side,new Vector3(.016f,.018f,len-.06f),brass).localPosition=new Vector3(s*(wid*.5f+.006f),-.014f,bias);
            // Two low rails support the empty LD1 cassette independently.
            for(int j=0;j<4;j++) {
                Block("Rail"+side+j,new Vector3(.014f,.013f,.215f),j%2==0?dark:alloy);
            }
            Block("Bearing"+side,new Vector3(.012f,.0715f,.114f),dark).localPosition=new Vector3(s*.103f,.633f,-.435f);
            Block("Fork"+side,new Vector3(.014f,.012f,.207f),brass);
            for(int j=0;j<3;j++)
                Block("Jack"+side+j,new Vector3(.014f,.081f,.016f),j==1?brass:dark);
            if(side!=0&&!Twin) continue;
            for(int j=0;j<5;j++) {
                float thick=.058f-.008f*j;
                Block("Lift"+side+j,new Vector3(thick,.125f,thick),j%2==0?dark:alloy);
                if(!Twin) Block("Fore"+j,new Vector3(thick,thick,.123f),j%2==0?alloy:dark);
            }
            // LR3 also carries the paired service plate and its two pins here.
            Block("Wrist"+side,new Vector3(Twin?.0285f:.037f,.044f,Twin?.032f:.060f),brass);
            Block("Cross"+side,new Vector3(.182f,.029f,.042f),alloy);
            Block("Collar"+side,new Vector3(.061f,.039f,.064f),brass);
            for(int j=0;j<2;j++) {
                foreach(string suffix in new[]{"A","B"})
                    Block("Guide"+side+j+suffix,new Vector3(.020f,.015f,.016f),dark);
                Block("Latch"+side+j,new Vector3(.021f,.008f,.050f),brass);
                Block("Riser"+side+j,new Vector3(.008f,.018f,.048f),alloy);
                Block("Signal"+side+j,new Vector3(.001f,.009f,.041f),teal);
            }
        }
    }
    void UpdateHardware() {
        float slide=1-Ramp(Frame,51,83);
        float height=hostRoot.InverseTransformPoint(h["GuestCore"].position).y;
        float pick=phase<Stage.Retract ? 1:1-Ramp(Frame,51,57);
        float deck=Mathf.Lerp(.613f,height-.1495f,pick);
        for(int i=0;i<2;i++) {
            float s=i==0?1:-1;
            for(int j=0;j<4;j++){
                bars["Rail"+i+j].localPosition=new Vector3(s*(.063f+.014f*j),.60025f,-.430f-j*.178f*slide);
            }
            float reach=-.430f-.534f*slide;
            bars["Fork"+i].localPosition=new Vector3(s*.105f,deck,reach);
            for(int j=0;j<3;j++)
                bars["Jack"+i+j].localPosition=new Vector3(s*.105f,Mathf.Lerp(.625f,deck-.030f,j*.5f),reach+.090f);
            if(i!=0&&!Twin) continue;
            Vector3 centre=hostRoot.InverseTransformPoint(h[sides[i]+"Hand"].position);
            float outside=Twin ? s : -1;
            var a=centre+new Vector3(outside*.157f,0,-.052f);
            for(int j=0;j<5;j++) {
                bars["Lift"+i+j].localPosition=a+Vector3.up*(WristDrop*(1-j*.25f)+.039f);
                if(!Twin) bars["Fore"+j].localPosition=a+Vector3.up*(WristDrop+.102f)-Vector3.forward*(Extension*(1-j*.25f));
            }
            bars["Wrist"+i].localPosition=centre+new Vector3(outside*(Twin?.12975f:.1255f),.019f,Twin?-.048f:-.052f);
            bars["Collar"+i].localPosition=a+Vector3.up*(WristDrop+.112f);
            bars["Cross"+i].localPosition=a+new Vector3(-outside*.066f,WristDrop+.131f,-Extension);
            Vector3 socket=hostRoot.InverseTransformPoint(h["GunSocket"+(i==0?"R":"L")].position);
            bool closed=jaw[i]>=1 && (i==0?RightLocked:LeftLocked);
            for(int j=0;j<2;j++) {
                float x=j==0?1:-1;
                var guide=socket+new Vector3(x*.1232f,-.0015f,.038f);
                bars["Guide"+i+j+"A"].localPosition=guide+Vector3.forward*.015f;
                bars["Guide"+i+j+"B"].localPosition=guide-Vector3.forward*.015f;
                float offset=Mathf.Lerp(.11725f,.10925f,Smooth(jaw[i]));
                bars["Latch"+i+j].localPosition=socket+new Vector3(x*offset,-.02325f,.038f);
                var slider=socket+new Vector3(x*(offset+.012f),-.01825f,.038f);
                bars["Riser"+i+j].localPosition=slider;
                bars["Signal"+i+j].localPosition=slider+Vector3.right*(x*.0045f);
                bars["Signal"+i+j].GetComponent<Renderer>().sharedMaterial=closed?teal:dark;
            }
        }
    }
    // The two forearm inspection plates were rigidly weighted to each hand.
    // Keep them at the elbow on the runtime instance, without editing the VRM.
    // The highest point of the palm is 82 mm up. Both complete plates are
    // 87+ mm up and >70 mm behind the hand pivot, including their bolts.
    readonly List<(SkinnedMeshRenderer renderer, Mesh source, Mesh clone, Transform[] bones)> guards =
        new List<(SkinnedMeshRenderer, Mesh, Mesh, Transform[])>();
    public int GuardVertices { get; private set; }
    void PinGuards() {
        foreach(var r in hostRoot.GetComponentsInChildren<SkinnedMeshRenderer>(true)){
            var src=r.sharedMesh;
            var original=r.bones;
            if(!src || (Array.IndexOf(original,h["rightHand"])<0 &&
               (!Twin || Array.IndexOf(original,h["leftHand"])<0))) continue;
            if(!src.isReadable) {
                Debug.LogWarning("Enable mesh read access to keep the inspection plates on the forearms.",r);
                continue;
            }
            var bones=new List<Transform>(original);
            var bind=new List<Matrix4x4>(src.bindposes);
            var v=src.vertices;
            var weights=src.boneWeights;
            int changed=0;
            for(int i=0;i<(Twin?2:1);i++) {
                int hand=bones.IndexOf(h[sides[i]+"Hand"]);
                if(hand<0) continue;
                var forearm=h[sides[i]+"LowerArm"];
                int arm=bones.IndexOf(forearm);
                for(int j=0;j<weights.Length;j++) {
                    if(weights[j].boneIndex0!=hand || weights[j].weight0<.99999f) continue;
                    var p=bind[hand].MultiplyPoint3x4(v[j]);
                    if(p.y<=.085f || p.z>=-.070f) continue;
                    if(arm<0) {
                        arm=bones.Count;
                        bones.Add(forearm);
                        bind.Add(forearm.worldToLocalMatrix*r.localToWorldMatrix);
                    }
                    weights[j].boneIndex0=arm;
                    changed++;
                }
            }
            if(changed==0) continue;
            var clone=Instantiate(src);
            clone.bindposes=bind.ToArray();
            clone.boneWeights=weights;
            r.sharedMesh=clone;
            r.bones=bones.ToArray();
            guards.Add((r,src,clone,original));
            GuardVertices+=changed;
        }
    }
    void OnDestroy(){
        foreach(var g in guards){
            if(g.renderer && g.renderer.sharedMesh==g.clone) {
                g.renderer.sharedMesh=g.source;
                g.renderer.bones=g.bones;
            }
            if(g.clone) { if(Application.isPlaying) Destroy(g.clone); else DestroyImmediate(g.clone); }
        }
        if(rig){ if(Application.isPlaying) Destroy(rig.gameObject); else DestroyImmediate(rig.gameObject); }
        foreach(var mat in finishes) if(mat) { if(Application.isPlaying) Destroy(mat); else DestroyImmediate(mat); }
    }
}
