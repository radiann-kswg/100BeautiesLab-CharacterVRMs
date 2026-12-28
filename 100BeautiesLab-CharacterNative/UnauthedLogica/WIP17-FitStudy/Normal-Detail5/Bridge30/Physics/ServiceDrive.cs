#if UNITY_EDITOR
// Adapted from the normal-16 Control/StableRun test; independent local PhysicsScene.
using System;
using System.IO;
using System.Text;
using System.Globalization;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEditor;

public sealed class ServiceDrive : MonoBehaviour
{
    [Serializable] public class Layer { public float[] xyz; public int[] tri; [NonSerialized] public Mesh runtime; }
    [Serializable] public class Hull {
        public Layer[] extra;
        public int forwardCode,reverseCode;
        public bool specified;
        public string id,sha;
        public int budget;
        public float mass,phi,err,bank;
        public float[] xyz,cg;
        public int[] tri;
    }
    [Serializable] public class Inputs { public Hull[] hulls; }
    Vector3 impulse;
    float slip;
    int contacts;
    void OnCollisionEnter(Collision c) => Measure(c);
    void OnCollisionStay(Collision c) => Measure(c);
    void Measure(Collision c) {
        if(c.contactCount==0)return;
        // Keep the reported contact impulse separate. It need not include the friction contribution.
        impulse+=c.impulse;
        var v=GetComponent<Rigidbody>().GetPointVelocity(c.GetContact(0).point);
        slip+=Mathf.Sqrt(v.x*v.x+v.z*v.z);
        contacts++;
    }

    static string Number(float v)=>v.ToString("G9",CultureInfo.InvariantCulture);
    static string Line(params object[] items) => string.Join(",",Array.ConvertAll(items,x=>x is float f ? Number(f) : x.ToString()));
    static string Arg(string key) {
        var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,key);
        return i>=0 ? a[i+1] : "";
    }
    public static void StartTrial() {
        if(!File.Exists(Arg("-hulls")))throw new FileNotFoundException(Arg("-hulls"));
        if(!Application.isBatchMode)throw new InvalidOperationException("Dedicated batch project only.");
        SessionState.SetBool("ServiceDrive",true);
        Register();
        EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod]
    static void Register() {
        EditorApplication.update-=Begin;
        if(SessionState.GetBool("ServiceDrive",false))EditorApplication.update+=Begin;
    }
    static void Begin() {
        if(!Application.isPlaying || EditorApplication.isCompiling)return;
        EditorApplication.update-=Begin;
        SessionState.EraseBool("ServiceDrive");
        Run();
    }
    static Rigidbody Dynamic(string name,Vector3 p,float m) {
        GameObject obj=new GameObject(name);
        obj.transform.position=p;
        Rigidbody b=obj.AddComponent<Rigidbody>();
        b.mass=m; b.sleepThreshold=0;
        b.linearDamping=0; b.angularDamping=0.04f;
        b.maxAngularVelocity=32; b.solverIterations=16; b.solverVelocityIterations=6;
        return b;
    }
    static Vector3 V(float[] a,int i) => new Vector3(a[3*i],a[3*i+1],a[3*i+2])*.001f;
    static void Trial(PhysicsScene sim,MeshCollider ground,Hull h,Mesh mesh,float min,
        string mode,int hz,float mu,float mass,int distribution,float direction,StreamWriter rows,BinaryWriter pose,BinaryWriter origin,bool savePose,bool exact,int profile=0)
    {
        ground.enabled=mode!="free";
        var mat=new PhysicsMaterial("floor"){dynamicFriction=mu,staticFriction=mu,bounciness=0};
        ground.sharedMaterial=mat;
        var b=Dynamic(h.id,new Vector3(0,-min+0.0003f,0),h.mass-mass);
        var col=b.gameObject.AddComponent<MeshCollider>();
        col.convex=true;col.sharedMesh=mesh;col.sharedMaterial=mat;col.contactOffset=.0003f;
        // Every shape on the same rigid body. Keep all visual meshes, mass and inertia unchanged.
        if(h.extra!=null)foreach(var e in h.extra){
            var layer=b.gameObject.AddComponent<MeshCollider>();
            layer.convex=true;layer.sharedMesh=e.runtime;layer.sharedMaterial=mat;layer.contactOffset=.0003f;
        }
        var feedback=b.gameObject.AddComponent<ServiceDrive>();
        var a=Dynamic("Internal",b.position,mass);
        a.centerOfMass=Vector3.zero; a.inertiaTensor=Vector3.one*.002f;
        var cg=distribution<0 ? Vector3.zero : V(h.cg,distribution);
        b.centerOfMass=cg*h.mass/b.mass;
        b.inertiaTensorRotation=Quaternion.identity;
        b.inertiaTensor=Vector3.one*(.4f*b.mass*.175f*.175f);
        float reverse=0,terminalBack=0;
        bool legacy=mode=="old",hold=mode=="hold";
        bool balance=!legacy && mode!="settle" && mode!="rate";
        // Position the slider once before the simulation, so that the initial total COM is on the vertical axis.
        Vector3 Offset() {
            var q=b.rotation*cg;
            return new Vector3(-q.x,0,-q.z)*(h.mass/mass);
        }
        if(balance)a.position=b.position+Vector3.ClampMagnitude(Offset(),.055f);
        int requested=profile;
        // Pre-calibrated for the two explicitly supplied test colliders only.
        if(requested==336350305)profile=h.id=="30_B_3"?296350305:116350305;
        var reverseGuard = new ReverseControl();
        bool guarded = ReverseControl.UsesFeedback(requested);
        if (guarded) profile = h.id=="30_B_3" ? 296350305 : 116350305;
        int trim=profile/20000000;
        profile%=20000000;
        int variantEdge=profile/2000000;
        profile%=2000000;
        int loop=profile/100000;
        profile%=100000;
        int test=profile/10000;
        profile%=10000;
        var prediction=new float[hz/10+2];
        float fired=-1, leastRoom=.055f;
        // Overlay only the final approach. Preserve the selected input until handover.
        int damping=profile>=1000 ? profile/1000 : 0;
        if(damping>0)profile%=1000;
        int trial=profile;
        bool tr=h.id.StartsWith("27_"), oct=h.id.StartsWith("30_");
        int adaptive=trial>=300?trial-300:0;
        int tune=adaptive>0?(tr?(direction>0?0:4):oct?(direction>0?6:4):0):trial>=200?trial-200:0;
        if(adaptive>0)profile=Profile(h.id.Split('_')[0],(int)direction);
        Vector3 lockLocal=Vector3.zero;

        int variant=trial>=100 && trial<200?trial%100:0;
        if(variant>0)profile=tr?(direction>0?8:6):4;
        bool preset=variant>0 && oct && (direction>0 ? variant!=9 : variant==7 || variant==8);
        float bankStart=0,brakingAt=2.15f;
        if(tune>0){
            profile=tr?(direction>0?8:6):4;
            if(oct && (direction>0 || tune>=6)) preset=true;
        }
        Vector3 slow=Vector3.zero;
        float stageZ=0;
        if((trial>=50 && trial<100)||preset){
            stageZ=preset?.0295f:new[]{.0295f,.0305f,.032f}[trial%10];
            profile=4;
        }
        bool launch=profile>=10;
        int plan=profile%10;
        if(tune>0 && tr) {
            stageZ=Offset().z*new[]{0f,.25f,.50f,.72f,.9f,0f,.5f,.5f,0f,.25f,.25f,.5f,0f}[tune];
            a.position=b.position+Vector3.forward*stageZ;
        }
        if(oct && tune>=6 && direction<0)stageZ=new[]{.011f,.020f,.026f,.028f,.029f,.015f,.025f}[tune-6];
        float initial=profile<20?0f:profile<30?.25f:profile<40?.5f:1f;
        if(launch) a.position=b.position+new Vector3(0,0,initial*Offset().z);
        if((trial>=50 && trial<100)||preset)a.position=b.position+Vector3.forward*stageZ;
        Physics.SyncTransforms();
        float cook=0;
        foreach(var v in mesh.vertices) {
            var p=b.position+v;
            cook=Mathf.Max(cook,(col.ClosestPoint(p)-p).magnitude);
        }
        float dt=1f/hz, reduced=mass*b.mass/h.mass,theta=0,peak=0,peakForce=0,maxZ=0,maxTilt=0;
        float beginX=0,beginZ=0,beginRoll=0,peakRoll=0,finalV=0,distance=0,z=0,peakX=0;
        float runTime=Arg("-long")!=""?8f:5f;
        float yaw=0,yawMax=0,vPeak=0,tailSpeed=0,at4=0,s4=0,z4=0,brakeX=0,brakeZ=0,brakeV=0,tailX=0,tailZ=0,settle=2.25f,afterTravel=0,stopTravel=0;
        Vector3 prev=Vector3.zero;
        Vector3 filter=Vector3.zero;
        Vector3 p0=Vector3.zero;
        for(int tick=-hz/4; tick<hz*runTime; tick++) {
            float t=tick*dt;
            var measured=(b.linearVelocity*b.mass+a.linearVelocity*mass)/h.mass;
            slow+=(measured-slow)*(1-Mathf.Exp(-dt*16f));
            Vector3 system=(b.worldCenterOfMass*b.mass+a.worldCenterOfMass*mass)/h.mass;
            if(tick==0){
                beginX=system.x;beginZ=system.z;beginRoll=theta;
                feedback.impulse=Vector3.zero;feedback.slip=0;feedback.contacts=0;
                p0=b.linearVelocity*b.mass+a.linearVelocity*mass;
            }
            // Internal gravity-referenced 3-axis stage. No net actuator force or moment.
            float target=0,side=0;
            if(legacy && t>=0 && t<3.25f){
                float speed=-b.angularVelocity.z;
                float s=Mathf.SmoothStep(0,1,t/.23f)*Mathf.SmoothStep(0,1,(3.25f-t)/.25f);
                float goal=direction*2*Mathf.PI-(theta-beginRoll);
                target=direction==0 ? 0 : s*Mathf.Clamp(.075f*goal-.052f*speed,-.055f,.055f);
            }
            if(direction!=0 && legacy && t>=0 && t<3.5f) {
                var bank=-(b.rotation*Vector3.forward).y;
                float feedbackZ=-.15f*bank-.042f*b.angularVelocity.x;
                side=Mathf.Clamp(feedbackZ,-.035f,.035f)*Mathf.SmoothStep(0,1,t/.15f)*Mathf.SmoothStep(0,1,(3.5f-t)/.4f);
            }
            Vector3 setpoint=new Vector3(target,0,side);
            if(!legacy) {
                Vector3 speed=(b.linearVelocity*b.mass+a.linearVelocity*mass)/h.mass;
                filter+= (speed-filter)*(1-Mathf.Exp(-dt*28));
                float lateral=system.z-beginZ, longitudinal=system.x-beginX;
                float desired=direction*1.04f-longitudinal;
                float aim=Mathf.Sign(desired)*Mathf.Min(.56f,Mathf.Sqrt(.74f*Mathf.Abs(desired)),3f*Mathf.Abs(desired));
                float lateralRate=.7f*filter.z+.3f*b.angularVelocity.x*.17f;
                float forwardRate=.7f*filter.x-.3f*b.angularVelocity.z*.17f;
                float zLimit=.041f;
                float k=mode=="rate"?.60f:.42f;
                float sideForce=-k*(lateralRate+1.90f*lateral);
                float forwardForce=.49f*(aim-forwardRate);
                if(t>=2.25f)forwardForce=.54f*(Mathf.Clamp(2f*desired,-.33f,.33f)-forwardRate);
                if(t>=2.75f) {
                    float alpha=Mathf.SmoothStep(0,1,(t-2.75f)/.6f);
                    float drag=.255f;
                    forwardForce=Mathf.Lerp(forwardForce,-drag*filter.x,alpha);
                    sideForce=Mathf.Lerp(sideForce,-drag*filter.z,alpha);
                }
                if(hold) {
                    forwardForce=-.95f*longitudinal-.18f*forwardRate;
                    sideForce=-.95f*lateral-.18f*lateralRate;
                }
                if(t<0 || (direction==0 && !hold))forwardForce=sideForce=0;
                side=Mathf.Clamp(sideForce,-zLimit,zLimit);
                target=Mathf.Clamp(forwardForce,-.06f,.06f)*Mathf.SmoothStep(0,1,t/.12f);
                Vector3 drive=new Vector3(target,0,side);
                if(t>=0 && direction!=0) {
                    float q=t;
                    float u=q*(mode=="buzz"?4f:3f);
                    if((mode=="buzz" || mode=="pump") && u<2f) {
                        float phase=2*Mathf.PI*u;
                        drive=new Vector3(direction*.058f*Mathf.Cos(phase), .052f*Mathf.Sin(phase),.45f*side);
                    }
                    if(mode=="shove" || mode=="snap" || mode=="burst"){
                        float a0=mode=="snap"?.06f:mode=="burst"?.25f:.18f;
                        float cycle=a0+.09f;
                        if(q>=0 && q<cycle){
                            bool back=(q%cycle)>=a0;
                            drive.x=direction*(back?-.056f:.056f)*(mode=="shove"?-1:1);
                            drive.y=back?.018f:0;
                        }
                    }
                }
                setpoint=Vector3.ClampMagnitude(drive+(balance?Offset():Vector3.zero),.055f);
            }
            if(legacy)setpoint=Vector3.ClampMagnitude(setpoint,.055f);
            if(mode=="calm" || mode=="settle"){
                // Velocity feedback in the direction of travel. Ease off as the requested terminal speed drops.
                float vx=.82f*filter.x-.18f*b.angularVelocity.z*.17f;
                float vz=.82f*filter.z+.18f*b.angularVelocity.x*.17f;
                float err=direction*.94f-(system.x-beginX);
                float refV=Mathf.Clamp(err*1.85f,-.56f,.56f);
                float gain=.19f;
                float lateral=system.z-beginZ;
                float speedLimit=1-Mathf.SmoothStep(0,1,(t-2.20f)/1.10f);
                float x=gain*(speedLimit*refV-vx);
                float steerZ=gain*(-Mathf.Clamp(1.65f*lateral,-.29f,.29f)*speedLimit-vz);
                if(t<0 || direction==0)x=steerZ=0;
                var control=new Vector3(x,0,steerZ);
                var balanceOffset=Vector3.ClampMagnitude(Offset(),.055f);
                if(mode=="settle")balanceOffset*=Mathf.SmoothStep(0,1,(t-1.2f)/.7f);
                setpoint=Vector3.ClampMagnitude(control*Mathf.SmoothStep(0,1,t/.15f)+balanceOffset,.055f);
            }
            // Compare against the same launch. Steering and braking have distinct gains.
            if(profile>=2 && !launch && t>=0 && direction!=0){
                float x=system.x-beginX,zNow=system.z-beginZ;
                float vx=.74f*filter.x-.26f*.17f*b.angularVelocity.z;
                float vz=.74f*filter.z+.26f*.17f*b.angularVelocity.x;
                float lateralGain=(profile==3 || profile==6 || profile==9)?.31f:.48f;
                float towardStart=profile==5 || profile==6 ? .24f : .62f;
                float steer=Mathf.SmoothStep(0,1,(t-towardStart)/.33f);
                if(variant>0 && oct){
                    float speed=Mathf.Max(0,slow.x*direction);
                    float remain=1.04f-x*direction;
                    if(tick==13*hz/8){
                        float margin=remain-.25f*speed-speed*speed/.5f;
                        brakingAt=Mathf.Lerp(1.65f,2.15f,Mathf.SmoothStep(0,1,(margin+.06f)/.29f));
                        if(variant==1)brakingAt-=.08f;
                        if(variant==2)brakingAt+=.09f;
                        if(variant==9)brakingAt=2f;
                    }
                    if(variant>=3 && variant<=8 && t>=1.35f && bankStart==0){
                        float eta=variant==4 || variant==7 ? .68f:variant==5?.42f:.54f;
                        float decel=variant==6?.60f:.86f;
                        if(t>=2.50f || remain<=speed*eta+speed*speed/(2*decel)){
                            bankStart=t;
                        }
                        brakingAt=bankStart>0?bankStart:2.50f;
                    }
                }
                if(tune>0 && oct){
                    float remain=1.04f-direction*x;
                    float speed=Mathf.Max(0,direction*slow.x);
                    if(tick==13*hz/8) {
                        float stopDist=.25f*speed+speed*speed/.5f;
                        float margin=remain-stopDist;
                        brakingAt=Mathf.Lerp(1.65f,tune==1?1.94f:tune==2?2.03f:2.11f,Mathf.SmoothStep(0,1,(margin+.06f)/.29f));
                    }
                    if(tune>=3 && t>=1.35f) {
                        float look=tune==4?.73f:tune==5?.59f:.68f;
                        if(direction>0 && test>0)look=test==1?.76f:test==2?.82f:.88f;
                        if(bankStart==0 && (remain<=speed*look+speed*speed/1.72f || t>=2.43f))bankStart=t;
                        brakingAt=bankStart>0?bankStart:2.5f;
                    }
                }
                float onset=trial==70?1.84f:trial==80?1.65f:brakingAt;
                float brake=Mathf.SmoothStep(0,1,(t-onset)/.80f);
                float last=Mathf.SmoothStep(0,1,(t-3.10f)/.4f);
                float err=direction*1.04f-x;
                float demand=Mathf.Clamp(err*1.9f,-.54f,.54f)*(1-brake);
                float drag=profile==4 || profile==9?.38f:profile==7?.135f:.245f;
                float dragZ=profile==8?.36f:drag;
                float forward=Mathf.Lerp(.34f,drag,brake)*(demand-vx);
                float steerForce=-Mathf.Lerp(lateralGain,dragZ,brake)*(vz+Mathf.Clamp(zNow*(profile==4?3.1f:1.85f),-.36f,.36f)*(1-brake));
                Vector3 center=Offset();
                if(profile==2 || profile==3 || profile==4 || profile==7) center*=Mathf.SmoothStep(0,1,(t-1.4f)/.8f);
                Vector3 next=new Vector3(Mathf.Clamp(forward,-.059f,.059f),0,Mathf.Clamp(steerForce,-.054f,.054f))+center;
                float weight=profile==8 || profile==9 ? Mathf.SmoothStep(0,1,(t-2.25f)/.40f):steer;
                if(profile==7)next-=center*last*.5f;
                setpoint=Vector3.Lerp(setpoint,Vector3.ClampMagnitude(next,.055f),weight);
            }
            if(launch){
                filter+=(legacy?1:0)*((b.linearVelocity*b.mass+a.linearVelocity*mass)/h.mass-filter)*(1-Mathf.Exp(-dt*28));
                float xs=system.x-beginX,zs=system.z-beginZ;
                float vx=.75f*filter.x-.25f*.17f*b.angularVelocity.z;
                float vz=.75f*filter.z+.25f*.17f*b.angularVelocity.x;
                // Blend into lateral feedback after initial placement.
                float fade=Mathf.SmoothStep(0,1,(t-.25f)/.45f);
                float ramp=Mathf.SmoothStep(0,1,(t-1.65f)/.75f);
                float coast=Mathf.SmoothStep(0,1,(t-2.35f)/.78f);
                float drag=plan==2?.36f:plan==3?.16f:.27f;
                float goal=(direction*1.04f-xs);
                float u=Mathf.Clamp(goal*2f,-.55f,.55f)*(1-coast);
                float gain=plan==1?.30f:.46f;
                float zForce=-Mathf.Lerp(gain,drag,coast)*(vz+Mathf.Clamp(2.2f*zs,-.32f,.32f)*(1-coast));
                float xForce=Mathf.Lerp(.34f,drag,coast)*(u-vx);
                float thrust=Mathf.Lerp(setpoint.x,Mathf.Clamp(xForce,-.060f,.060f),plan==3?ramp:fade);
                float preload=Mathf.Lerp(initial,1,plan==1?ramp:fade);
                float fz=Mathf.Clamp(zForce,-.052f,.052f)+Offset().z*preload;
                float fx=thrust+Offset().x*fade;
                if(t<0) {fx=0;fz=initial*Offset().z-(plan==1?0:.26f*vz);}
                else if(direction==0){fx=-.24f*vx;fz=Offset().z*initial-.26f*vz;}
                if(plan==2 && t>=0){
                    float lim=Mathf.Sqrt(Mathf.Max(0,.055f*.055f-fz*fz));
                    fx=Mathf.Clamp(fx,-lim,lim);
                }
                setpoint=Vector3.ClampMagnitude(new Vector3(fx,0,fz),.055f);
            }
            if((trial>=50 && trial<100)||preset){
                // First balance over the narrow contact patch, then return the stroke to the drive.
                float release=Mathf.SmoothStep(0,1,(t+.005f)/(trial>=60?.26f:.11f));
                float bias=stageZ-.16f*Mathf.Clamp(.7f*filter.z+.3f*.17f*b.angularVelocity.x,-.1f,.1f)*Mathf.Clamp01(t/.08f);
                setpoint.z=Mathf.Lerp(bias,setpoint.z,release);
                setpoint=Vector3.ClampMagnitude(setpoint,.055f);
            }
            if(variant>0 && t>=0){
                float lat=system.z-beginZ, along=system.x-beginX;
                float bank=-(b.rotation*Vector3.forward).y;
                float zr=.78f*slow.z+.22f*.17f*b.angularVelocity.x;
                float xr=.78f*slow.x-.22f*.17f*b.angularVelocity.z;
                float remain=direction*1.04f-along;
                Vector3 off=Offset();
                if(tr){
                    // Independent lateral handover. Respect available travel before spending thrust.
                    bool rear=direction<0;
                    float predicted=lat+.26f*zr+.022f*bank;
                    float danger=Mathf.SmoothStep(0,1,(Mathf.Abs(predicted)-.022f)/.100f);
                    float start=variant==1?.8f:variant==2?1.06f:variant==3?.41f:rear?.24f:.60f;
                    float rise=Mathf.SmoothStep(0,1,(t-start)/.35f);
                    float mix=rise*(variant<=3 ? 1f : Mathf.Lerp(.18f,1f,danger));
                    float k=variant==5 || variant==7?.26f:.42f;
                    float adjust=-k*(zr+Mathf.Clamp((variant==6?3f:1.9f)*lat,-.36f,.36f));
                    float zWant=Mathf.Clamp(adjust,-.054f,.054f)+off.z;
                    if(rear && variant<=3)zWant-=.13f*zr;
                    float rest=Mathf.Sqrt(Mathf.Max(0,.055f*.055f-setpoint.x*setpoint.x));
                    if(variant>=6)rest=Mathf.Max(rest,.017f);
                    setpoint.z=Mathf.Lerp(setpoint.z,Mathf.Clamp(zWant,-rest,rest),mix*(1-Mathf.SmoothStep(0,1,(t-2.25f)/.45f)));
                    if(variant>=7){
                        float end=variant==8?2.85f:2.55f;
                        float ramp=Mathf.SmoothStep(0,1,(t-(rear?.65f:1.1f))/.4f);
                        float cruise=1-Mathf.SmoothStep(0,1,(t-end)/.70f);
                        float pull=.31f*(Mathf.Clamp(remain*2.3f,-.58f,.58f)*cruise-xr)+off.x;
                        setpoint.x=Mathf.Lerp(setpoint.x,pull,ramp*(1-Mathf.SmoothStep(0,1,(t-3.2f)/.45f)));
                    }
                }
                if(oct && variant>=6){
                    float stop=1-Mathf.SmoothStep(0,1,(t-2.2f)/.9f);
                    float correct=-.34f*(zr+Mathf.Clamp(lat*2.7f,-.32f,.32f)*stop)+off.z;
                    float start=variant==8?.22f:.59f;
                    setpoint.z=Mathf.Lerp(setpoint.z,correct,Mathf.SmoothStep(0,1,(t-start)/.45f)*(1-Mathf.SmoothStep(0,1,(t-2.8f)/.6f)));
                }
                if(variant>=3 && t>=3.1f){
                    float k=variant==6 || variant==9?.145f:.215f;
                    var quiet=new Vector3(off.x-k*slow.x,0,off.z-k*slow.z);
                    setpoint=Vector3.Lerp(setpoint,quiet,Mathf.SmoothStep(0,1,(t-3.1f)/.50f));
                }
                setpoint=Vector3.ClampMagnitude(setpoint,.055f);
            }
            if(tune>0 && tr){
                if(t<0) setpoint=new Vector3(0,0,stageZ);
                else {
                    float lateral=system.z-beginZ;
                    float bank=-(b.rotation*Vector3.forward).y;
                    float vz=.78f*slow.z+.22f*.17f*b.angularVelocity.x;
                    float start=tune==5 || tune==8?.83f:tune==6?.42f:.60f;
                    float rise=Mathf.SmoothStep(0,1,(t-start)/.36f);
                    float amount=Mathf.SmoothStep(0,1,(Mathf.Abs(lateral+.31f*vz+.022f*bank)-.03f)/.08f);
                    float gain=tune==7 || tune==10?.29f:.48f;
                    float xroom=tune==12?.024f:tune==11?.012f:0;
                    float guard=Mathf.Max(xroom,Mathf.Sqrt(Mathf.Max(0,.055f*.055f-setpoint.x*setpoint.x)));
                    float desiredZ=Offset().z-Mathf.Clamp(gain*(vz+Mathf.Clamp(1.85f*lateral,-.36f,.36f)),-.054f,.054f);
                    float correction=Mathf.Clamp(desiredZ,-guard,guard);
                    if(tune==8 || tune==9)correction=Vector3.ClampMagnitude(new Vector3(setpoint.x,0,desiredZ),.055f).z;
                    float weight=rise*(1-Mathf.SmoothStep(0,1,(t-2.25f)/.4f));
                    if(tune>=6)weight*=amount;
                    if(tune>=5)setpoint.z=Mathf.Lerp(setpoint.z,correction,weight);
                    if(tune==8 || tune==10 || tune==11){
                        float more=Mathf.SmoothStep(0,1,(t-1.28f)/.3f)*(1-Mathf.SmoothStep(0,1,(t-2.25f)/.6f));
                        setpoint.x+=direction*.009f*more;
                    }
                    setpoint=Vector3.ClampMagnitude(setpoint,.055f);
                }
            }
            if(tune>=6 && oct && direction>0 && t>2.85f){
                float k=tune==6?.24f:tune==7?.48f:.15f;
                Vector3 correction=Offset()-k*new Vector3(.7f*slow.x-.3f*.17f*b.angularVelocity.z,0,.7f*slow.z+.3f*.17f*b.angularVelocity.x);
                setpoint=Vector3.Lerp(setpoint,Vector3.ClampMagnitude(correction,.055f),Mathf.SmoothStep(0,1,(t-2.85f)/.45f));
            }
            if(adaptive>0 && t>=0){
                var gap=system.z-beginZ;
                float rollSpeed=.84f*slow.z+.16f*.17f*b.angularVelocity.x;
                float bank=-(b.rotation*Vector3.forward).y;
                float look=gap+.35f*rollSpeed+.030f*bank;
                float xLeft=direction*1.04f-(system.x-beginX);
                Vector3 off=Offset();
                if(tr){
                    bool f=direction>0;
                    float lead=adaptive<=3?.23f:adaptive<=6?.58f:adaptive<=9?.90f:1.20f;
                    float cap=adaptive%3==0?.053f:adaptive%3==1?.044f:.049f;
                    float blend=Mathf.SmoothStep(0,1,(t-lead)/.24f)*(1-Mathf.SmoothStep(0,1,(t-2.35f)/.55f));
                    float need=Mathf.SmoothStep(0,1,(Mathf.Abs(look)-.012f)/.065f);
                    float zo=Mathf.Clamp(off.z-.18f*rollSpeed-.34f*look,-cap,cap);
                    float keep=Mathf.Sqrt(.055f*.055f-zo*zo);
                    float vx=.75f*slow.x-.25f*.17f*b.angularVelocity.z;
                    float xo=Mathf.Clamp(off.x+.31f*(Mathf.Clamp(2.5f*xLeft,-.59f,.59f)-vx),-keep,keep);
                    var want=new Vector3(xo,0,zo);
                    if(!f)need*=Mathf.SmoothStep(0,1,(Mathf.Abs(look)-.055f)/.080f);
                    setpoint=Vector3.Lerp(setpoint,want,blend*need);
                }
                if(oct){
                    float k=adaptive%3==1?.13f:adaptive%3==2?.24f:.36f;
                    float start=adaptive<=3?.55f:adaptive<=6?1.0f:adaptive<=9?1.5f:2.5f;
                    float fade=Mathf.SmoothStep(0,1,(t-start)/.26f)*(1-Mathf.SmoothStep(0,1,(t-2.55f)/.36f));
                    float aim=off.z-k*look-.12f*rollSpeed;
                    float rest=Mathf.Sqrt(Mathf.Max(0,.055f*.055f-setpoint.x*setpoint.x));
                    setpoint.z=Mathf.Lerp(setpoint.z,Mathf.Clamp(aim,-rest,rest),fade);
                }
                // Brake with internal feedback; compare late passive lock to active damping.
                if(tick==hz*13/4)lockLocal=Quaternion.Inverse(b.rotation)*setpoint;
                if(t>=3.25f){
                    float w=Mathf.SmoothStep(0,1,(t-3.25f)/.28f);
                    if(adaptive%3==1){
                        setpoint=Vector3.Lerp(setpoint,b.rotation*lockLocal,w);
                    }else if(adaptive%3==2){
                        var quiet=off-.28f*new Vector3(.75f*slow.x-.25f*.17f*b.angularVelocity.z,0,.75f*slow.z+.25f*.17f*b.angularVelocity.x);
                        setpoint=Vector3.Lerp(setpoint,quiet,w);
                    }
                }
                setpoint=Vector3.ClampMagnitude(setpoint,.055f);
            }
            if(damping>0 && t>2.85f){
                float gain=damping==1?.24f:.38f;
                float mix=Mathf.SmoothStep(0,1,(t-2.85f)/.39f);
                var vRoll=new Vector3(.80f*slow.x-.20f*.17f*b.angularVelocity.z,0,
                                      .80f*slow.z+.20f*.17f*b.angularVelocity.x);
                setpoint=Vector3.Lerp(setpoint,Vector3.ClampMagnitude(Offset()-gain*vRoll,.055f),mix);
            }
            if(test>0 && t>=0){
                float gap=system.z-beginZ;
                float vz=measured.z;
                float adjust=0;
                if(tr && direction<0) {
                    // Latch only sustained excursions, then release when returning.
                    int N=prediction.Length;
                    float lead=gap+.20f*vz;
                    prediction[tick%N]=lead;
                    float g=Mathf.Sign(lead);
                    if(t>=1.55f && t<=2.35f && gap*vz>0 && fired<0 &&
                       g*lead>=.15f && g*prediction[(tick-Mathf.RoundToInt(.025f*hz))%N]>=.15f &&
                       g*prediction[(tick-Mathf.RoundToInt(.05f*hz))%N]>=.15f) fired=t;
                    if(fired>=0 && gap*slow.z>0 && t<fired+.48f)
                        adjust=-slow.z*(test==1?.08f:test==2?.18f:test==3?.36f:.62f);
                }
                if(tr && direction>0 && gap*slow.z>0 && t>=1.55f){
                    float alpha=Mathf.SmoothStep(0,1,(t-1.55f)/.25f)*
                        (1-Mathf.SmoothStep(0,1,(t-3.1f)/.6f));
                    adjust=-alpha*slow.z*(test==1?.08f:test==2?.18f:test==3?.36f:.62f);
                }
                if(oct && direction<0 && t<.50f && gap*slow.z>0){
                    float alpha=1-Mathf.SmoothStep(0,1,(t-.37f)/.13f);
                    adjust=-alpha*slow.z*(test==1?.035f:test==2?.07f:test==3?.12f:.19f);
                }
                if(oct && direction<0 && test>=5) {
                    // Preserve the commanded forward throw. Let go when returning towards centre.
                    float ramp=Mathf.SmoothStep(0,1,(t-.35f)/.18f)*(1-Mathf.SmoothStep(0,1,(t-1.45f)/.35f));
                    float room=Mathf.Sqrt(Mathf.Max(0,.055f*.055f-setpoint.x*setpoint.x));
                    float gain=test==5?.14f:test==6?.32f:.60f;
                    if(gap*slow.z>0 && ramp>0 && Mathf.Abs(gap)>.04f)
                        setpoint.z=Mathf.Clamp(setpoint.z-ramp*gain*slow.z,-room,room);
                    adjust=0;
                }
                if(adjust!=0){
                    setpoint.z+=adjust;
                    setpoint=Vector3.ClampMagnitude(setpoint,.055f);
                }
            }
            if(t>=0 && t<=.5f)leastRoom=Mathf.Min(leastRoom,
                Mathf.Sqrt(Mathf.Max(0,.055f*.055f-setpoint.z*setpoint.z)));
            if(loop>0 && t>=0 && direction!=0){
                float sideError=system.z-beginZ;
                float pos=direction*(system.x-beginX);
                float rate=direction*slow.x;
                float vSide=.85f*slow.z+.15f*.17f*b.angularVelocity.x;
                float lead=sideError+.20f*vSide;
                bool early=loop==3||loop==4||loop==7||(loop>=9&&direction<0);
                float start=early?.52f:1.03f;
                bool strong=loop==2||loop==4||loop==6;
                float w=Mathf.SmoothStep(0,1,(t-start)/.32f)*(1-Mathf.SmoothStep(0,1,(t-3.05f)/.60f));
                if(loop!=5 && loop!=8 && w>0){
                    float amt=strong?.35f:.18f;
                    float desiredZ=Offset().z-amt*(vSide+Mathf.Clamp(lead*1.55f,-.31f,.31f));
                    float allow=(tr&&direction<0)?.33f:.24f;
                    float room=Mathf.Sqrt(Mathf.Max(0,.055f*.055f-setpoint.x*setpoint.x));
                    float cap=Mathf.Lerp(room,.055f,Mathf.SmoothStep(0,1,(pos-allow)/.19f));
                    if(loop>=9 && tr){
                        // Keep thrust on TriNOR and avoid steering back after the lateral velocity reverses.
                        cap=room;
                        w*=Mathf.SmoothStep(0,1,(Mathf.Abs(lead)-.015f)/.085f);
                        if(lead*vSide<0)w*=.35f;
                        if(loop==10)w*=.6f;
                    }
                    setpoint.z=Mathf.Lerp(setpoint.z,Mathf.Clamp(desiredZ,-cap,cap),w);
                }
                // Never slow down on the first ridge. Slide to a position-dependent braking law.
                if(loop>=5 && pos>.48f && t>=1.4f){
                    float remaining=1.04f-pos;
                    float mix=Mathf.SmoothStep(0,1,(pos-.48f)/.27f)*Mathf.SmoothStep(0,1,(t-1.40f)/.35f);
                    mix*=1-Mathf.SmoothStep(0,1,(t-3.12f)/.39f);
                    float guardV=Mathf.Clamp((remaining-.14f*rate)*(loop==8?1.18f:1.65f),-.11f,.51f);
                    float command=Offset().x+direction*.32f*(guardV-rate);
                    if(loop>=9){
                        float ahead=rate*.24f+Mathf.Max(rate,0)*Mathf.Max(rate,0)/.65f;
                        float demand=Mathf.SmoothStep(0,1,(ahead-remaining+.075f)/.16f);
                        mix*=demand*(loop==9?.48f:loop==10?.8f:1f);
                    }
                    setpoint.x=Mathf.Lerp(setpoint.x,Mathf.Clamp(command,-.055f,.055f),mix);
                }
                setpoint=Vector3.ClampMagnitude(setpoint,.055f);
            }
            if(variantEdge>0 && variantEdge<5 && t>=0 && direction!=0){
                float x=(system.x-beginX)*direction;
                float rate=slow.x*direction;
                float zEdge=system.z-beginZ;
                float zLead=zEdge+.17f*slow.z;
                float fadeEdge=1-Mathf.SmoothStep(0,1,(t-3.15f)/.45f);
                bool lateral=variantEdge!=2;
                bool brakeEdge=variantEdge!=1;
                if(lateral && fadeEdge>0){
                    float start=tr?.78f:.38f;
                    float w=Mathf.SmoothStep(0,1,(t-start)/.30f)*fadeEdge;
                    float fade=Mathf.SmoothStep(0,1,(Mathf.Abs(zLead)-.035f)/.070f);
                    float k=variantEdge==4?.26f:.12f;
                    float targetEdge=Offset().z-k*(slow.z+1.8f*zLead);
                    float room=Mathf.Sqrt(Mathf.Max(0,.055f*.055f-setpoint.x*setpoint.x));
                    if(slow.z*zEdge<0) w*=.33f;
                    setpoint.z=Mathf.Lerp(setpoint.z,Mathf.Clamp(targetEdge,-room,room),w*fade);
                }
                if(brakeEdge && x>.50f && fadeEdge>0){
                    float remain=1.04f-x;
                    float speed=Mathf.Max(0,rate);
                    float anticipated=.22f*speed+speed*speed/.80f;
                    float fade=Mathf.SmoothStep(0,1,(x-.50f)/.18f)*fadeEdge;
                    float urgency=Mathf.SmoothStep(0,1,(anticipated-remain+.07f)/.12f);
                    float goalSpeed=Mathf.Clamp(1.7f*remain-.18f*rate,-.12f,.44f);
                    float cmd=Offset().x+direction*.28f*(goalSpeed-rate);
                    float catchup=tr&&direction>0?.42f:.12f;
                    float weight=Mathf.Lerp(catchup,variantEdge==4?.60f:.32f,urgency);
                    setpoint.x=Mathf.Lerp(setpoint.x,Mathf.Clamp(cmd,-.055f,.055f),fade*weight);
                }
                setpoint=Vector3.ClampMagnitude(setpoint,.055f);
            }
            if(variantEdge>=5 && variantEdge<=7 && t>=1.05f && t<3.5f && direction!=0){
                float progress=direction*(system.x-beginX);
                float along=Mathf.Max(0,direction*slow.x);
                float lat=system.z-beginZ;
                float expiry=1-Mathf.SmoothStep(0,1,(t-3.08f)/.42f);
                float gapStop=progress+.17f*along+along*along/.95f-1.025f;
                if(progress>.66f && gapStop>0 && along>.025f){
                    float aEdge=Mathf.SmoothStep(0,1,(progress-.66f)/.155f)*Mathf.SmoothStep(0,1,gapStop/.095f);
                    float limitEdge=Offset().x-direction*(variantEdge==7?.18f:.105f)*along;
                    setpoint.x=Mathf.Lerp(setpoint.x,Mathf.Clamp(limitEdge,-.055f,.055f),aEdge*expiry*.43f);
                    setpoint=Vector3.ClampMagnitude(setpoint,.055f);
                }
                if(variantEdge!=6 && lat*slow.z>0 && progress>.3f){
                    float alphaEdge=expiry*Mathf.SmoothStep(0,1,(Mathf.Abs(lat+.18f*slow.z)-.125f)/.075f);
                    if(alphaEdge>0){
                        float maxEdge=Mathf.Sqrt(Mathf.Max(0,.055f*.055f-setpoint.x*setpoint.x));
                        float deltaEdge=(variantEdge==7?.38f:.18f)*slow.z;
                        setpoint.z=Mathf.Clamp(setpoint.z-alphaEdge*deltaEdge,-maxEdge,maxEdge);
                    }
                }
            }
            if(variantEdge==8 && t>=.95f && t<3.75f && direction!=0){
                float arc=(system.x-beginX)*direction;
                float speedF=direction*slow.x;
                float latZ=system.z-beginZ;
                float blendOut=1-Mathf.SmoothStep(0,1,(t-3.20f)/.55f);
                if(oct && direction<0 && arc<.47f && t>1.3f && speedF<.16f){
                    float urge=Mathf.SmoothStep(0,1,(t-1.30f)/.21f)*(1-Mathf.SmoothStep(0,1,(t-2.56f)/.32f));
                    setpoint.x=Mathf.Lerp(setpoint.x,-.055f,urge*.80f);
                    setpoint=Vector3.ClampMagnitude(setpoint,.055f);
                }
                if(arc>.55f){
                    float leadX=arc+Mathf.Max(0,speedF)*.31f;
                    float approach=Mathf.SmoothStep(0,1,(leadX-.92f)/.14f);
                    float behind=Mathf.SmoothStep(0,1,(.91f-leadX)/.18f);
                    float adjustEdge=direction*(-approach*.060f*Mathf.Max(0,speedF)+behind*.013f*Mathf.Clamp01((.28f-speedF)/.16f));
                    float rampEdge=Mathf.SmoothStep(0,1,(arc-.55f)/.10f)*blendOut;
                    setpoint.x+=adjustEdge*rampEdge;
                    if(Mathf.Abs(latZ)>.1f && latZ*slow.z>0)setpoint.z-=rampEdge*.16f*slow.z;
                    setpoint=Vector3.ClampMagnitude(setpoint,.055f);
                }
            }
            if(tick==0)prev=system;
            if(tick==9*hz/4){
                brakeX=system.x-beginX;brakeZ=system.z-beginZ;brakeV=finalV;
            }
            Vector3 dx=a.position-b.position;
            Vector3 dv=a.linearVelocity-b.GetPointVelocity(b.position);
            if(trim>=5 && t>1.55f && t<3.4f && direction!=0){
                float rangeNow=(system.x-beginX)*direction;
                float approachNow=rangeNow+.33f*direction*slow.x;
                float w=Mathf.SmoothStep(0,1,(approachNow-.935f)/.16f)*(1-Mathf.SmoothStep(0,1,(t-2.98f)/.42f));
                setpoint.x-=w*Mathf.Clamp(slow.x*.052f,-.017f,.017f);
                setpoint=Vector3.ClampMagnitude(setpoint,.055f);
            }
            if(trim>0 && trim<5 && t>.24f && t<3.70f && direction!=0){
                float advance=(system.x-beginX)*direction;
                float alongV=slow.x*direction;
                float crossZ=system.z-beginZ;
                float aheadZ=crossZ+.19f*slow.z;
                float blend=1-Mathf.SmoothStep(0,1,(t-3.03f)/.67f);
                // Command through the first step; on a lateral excursion only correct the outward component.
                float beginTrim=trim==1?.45f:trim==2?.68f:trim==3?.95f:.35f;
                float riskZ=Mathf.SmoothStep(0,1,(Mathf.Abs(aheadZ)-.044f)/.082f);
                if(aheadZ*slow.z>0 && t>beginTrim){
                    float u=riskZ*blend*Mathf.SmoothStep(0,1,(t-beginTrim)/.27f);
                    float gainZ=trim==3?.30f:trim==4?.095f:.17f;
                    float capacity=Mathf.Sqrt(Mathf.Max(0,.055f*.055f-setpoint.x*setpoint.x));
                    float desiredSide=setpoint.z-u*gainZ*slow.z;
                    if(trim==2 || trim==4)capacity=Mathf.Max(capacity,.024f);
                    setpoint.z=Mathf.Clamp(desiredSide,-capacity,capacity);
                }
                if(!oct && advance>.36f && advance<.88f && alongV<.33f && t>1.25f && trim!=1){
                    float addTrim=Mathf.SmoothStep(0,1,(.33f-alongV)/.25f)*Mathf.SmoothStep(0,1,(.88f-advance)/.19f);
                    setpoint.x+=direction*blend*addTrim*(trim==3?.022f:.011f);
                }
                setpoint=Vector3.ClampMagnitude(setpoint,.055f);
            }
            if(trim>=12 && oct && direction<0 && t>.35f && t<2.45f){
                float progressM=beginX-system.x;
                float deflect=trim==12?-.012f:trim==13?.012f:trim==14?-.025f:.025f;
                float feed=Mathf.SmoothStep(0,1,(progressM-.185f)/.065f)*(1-Mathf.SmoothStep(0,1,(progressM-.415f)/.095f));
                float boost=Mathf.SmoothStep(0,1,(.46f+slow.x)/.22f)*(1-Mathf.SmoothStep(0,1,(t-2.10f)/.35f));
                setpoint=Vector3.Lerp(setpoint,new Vector3(-Mathf.Sqrt(.055f*.055f-deflect*deflect),0,deflect),feed*boost);
            }
            if(trim>=9 && trim<12 && oct && direction<0 && t>1.0f && t<3.1f){
                float posNow=beginX-system.x;
                if(posNow>.285f && posNow<.525f){
                    float nearLip=Mathf.SmoothStep(0,1,(posNow-.285f)/.06f)*(1-Mathf.SmoothStep(0,1,(posNow-.41f)/.115f));
                    float inc=Mathf.SmoothStep(0,1,(.16f+slow.x)/.11f);
                    float a01=nearLip*inc*Mathf.SmoothStep(0,1,(t-1.0f)/.13f)*(1-Mathf.SmoothStep(0,1,(t-2.75f)/.35f));
                    float lateralSign=trim==9?1:-1;
                    float crossStep=trim==10?0f:.022f;
                    setpoint=Vector3.Lerp(setpoint,new Vector3(-Mathf.Sqrt(.055f*.055f-crossStep*crossStep),0,lateralSign*crossStep),a01);
                }
            }
            if(trim>=6 && trim<=8 && oct && direction<0 && t>.51f && t<3.0f){
                float xStep=beginX-system.x;
                if(xStep>.22f && xStep<.53f){
                    float limit=Mathf.SmoothStep(0,1,(xStep-.22f)/.085f)*(1-Mathf.SmoothStep(0,1,(xStep-.435f)/.095f));
                    float slowDown=Mathf.SmoothStep(0,1,(.37f+slow.x)/.19f);
                    float window=Mathf.SmoothStep(0,1,(t-.51f)/.17f)*(1-Mathf.SmoothStep(0,1,(t-2.55f)/.45f));
                    float amplitude=trim==6?0:.105f;
                    float pulse=amplitude*Mathf.Max(0,Mathf.Cos((t-.85f)*(trim==7?3.5f:5f)*2*Mathf.PI));
                    Vector3 rock=new Vector3(-.055f+pulse,0,0);
                    setpoint=Vector3.Lerp(setpoint,rock,limit*slowDown*window);
                }
            }
            if (guarded && direction < 0) {
                setpoint = reverseGuard.Apply(requested, t, beginX-system.x, system.z-beginZ, slow, setpoint);
                if (reverseGuard.Trigger > 0) fired = reverseGuard.Trigger;
            }
            Vector3 force=-mass*Physics.gravity+reduced*(3600*(setpoint-dx)-120*dv);
            if(hold){
                force=-mass*Physics.gravity+reduced*(1200*(setpoint-dx)-60*dv);
            }else if(profile==0 && !legacy && mode!="calm" && mode!="settle" && t>=3.25f){
                float stiff=1750;
                force=-mass*Physics.gravity+reduced*(stiff*(setpoint-dx)-95*dv);
            }
            force=Vector3.ClampMagnitude(force,550);
            b.AddForceAtPosition(-force,a.worldCenterOfMass);
            a.AddForce(force);
            Quaternion old=b.rotation;
            sim.Simulate(dt);
            Quaternion dq=b.rotation*Quaternion.Inverse(old);
            theta-=2*Mathf.Atan2(dq.z,dq.w);
            system=(b.worldCenterOfMass*b.mass+a.worldCenterOfMass*mass)/h.mass;
            Vector3 v=(b.linearVelocity*b.mass+a.linearVelocity*mass)/h.mass;
            dx=a.position-b.position;
            peak=Mathf.Max(peak,dx.magnitude);peakForce=Mathf.Max(peakForce,force.magnitude);
            if(tick>=0) {
                distance=system.x-beginX;z=system.z-beginZ;
                maxZ=Mathf.Max(maxZ,Mathf.Abs(z));peakX=Mathf.Max(peakX,Mathf.Abs(distance));
                peakRoll=Mathf.Max(peakRoll,Mathf.Abs(theta-beginRoll));
                maxTilt=Mathf.Max(maxTilt,Mathf.Abs((b.rotation*Vector3.forward).y));
                finalV=new Vector2(v.x,v.z).magnitude;
            }
            if(tick>=0){
                yaw+=b.angularVelocity.y*dt;
                yawMax=Mathf.Max(yawMax,Mathf.Abs(yaw));vPeak=Mathf.Max(vPeak,finalV);
                if(tick>=9*hz/4) {
                    reverse+=Mathf.Max(0,-direction*(system.x-prev.x));
                    if(tick>=13*hz/4)terminalBack+=Mathf.Max(0,-direction*(system.x-prev.x));
                    stopTravel+=new Vector2(system.x-prev.x,system.z-prev.z).magnitude;
                    if(finalV>.03f)settle=t+dt;
                }
                if(tick==4*hz-1){at4=distance;s4=finalV;z4=z;}
                if(tick>=4*hz) {
                    tailSpeed=Mathf.Max(finalV,tailSpeed);tailX=distance-at4;tailZ=z-z4;
                    afterTravel+=new Vector2(system.x-prev.x,system.z-prev.z).magnitude;
                }
                prev=system;
            }
            if(exact){
                origin.Write(b.position.x);origin.Write(b.position.y);origin.Write(b.position.z);
                origin.Write(b.rotation.x);origin.Write(b.rotation.y);origin.Write(b.rotation.z);origin.Write(b.rotation.w);
            }
            if(tick>=-1 && savePose){
                pose.Write(b.position.y);pose.Write(b.rotation.x);pose.Write(b.rotation.y);pose.Write(b.rotation.z);pose.Write(b.rotation.w);
                pose.Write(tick<0?0f:system.x-beginX);pose.Write(tick<0?0f:system.z-beginZ);
                pose.Write(v.x);pose.Write(v.z);
            }
        }
        var momentum=b.linearVelocity*b.mass+a.linearVelocity*mass-p0;
        rows.WriteLine(Line(h.id,h.sha,mode,h.budget,hz,mu,mass,distribution,direction,beginX,beginZ,beginRoll,
            distance,z,theta-beginRoll,peakX,maxZ,peakRoll,maxTilt,peak,peakForce,finalV,b.angularVelocity.magnitude,
            feedback.contacts,feedback.slip/Math.Max(1,feedback.contacts),feedback.impulse.x,feedback.impulse.z,
            momentum.x,momentum.z,cook,brakeX,brakeZ,brakeV,stopTravel,settle,at4,z4,s4,tailX,tailZ,afterTravel,tailSpeed,yawMax,vPeak,requested,reverse,terminalBack,Mathf.Abs(distance-direction*1.04f),brakingAt,fired,leastRoom));
        DestroyImmediate(a.gameObject);DestroyImmediate(b.gameObject);
        ground.enabled=true;ground.sharedMaterial=null; DestroyImmediate(mat);
    }
    // Same law for both input hulls and all integration rates, selected on the pilot set.
    static int Profile(string unit,int sign){
        switch(unit){
            case "11":return sign>0?13:0;
            case "273":return sign>0?5:1;
            case "30":return 4;
            case "27":return sign>0?8:6;
            case "280":return sign>0?6:3;
            default:throw new ArgumentException(unit);
        }
    }
    static void Run() {
        try {
            if(!Application.isPlaying)throw new InvalidOperationException();
            var path=Arg("-hulls");

            var data=JsonUtility.FromJson<Inputs>(File.ReadAllText(path));
            var scene=SceneManager.CreateScene("DriveDetailedFive",new CreateSceneParameters(LocalPhysicsMode.Physics3D));
            SceneManager.SetActiveScene(scene);
            PhysicsScene sim=scene.GetPhysicsScene();
            var ground=new GameObject("Plane").AddComponent<MeshCollider>();
            ground.sharedMesh=new Mesh(){vertices=new[]{new Vector3(-8,0,-6),new Vector3(0,0,9),new Vector3(8,0,-6)},triangles=new[]{0,1,2}};
            ground.contactOffset=.0003f;
            Physics.gravity=Vector3.down*9.81f;
            Debug.Log("ServiceDrive start "+Application.unityVersion+" playing="+Application.isPlaying+" separate="+(sim!=Physics.defaultPhysicsScene));
            bool savePose=Arg("-save")!="", exact=Arg("-exact")!="";
            using(var pose=new BinaryWriter(File.Create(Path.Combine(Path.GetDirectoryName(path),"poses.bin"))))
            using(var rows=new StreamWriter(Path.Combine(Path.GetDirectoryName(path),"trials.csv")))
            using(var origin=new BinaryWriter(File.Create(Path.Combine(Path.GetDirectoryName(path),"origins.bin")))) {
                rows.WriteLine("id,sha,mode,vertices,hz,friction,ballast,distribution,direction,x0,z0,roll0,x,z,roll,peakX,maxZ,peakRoll,maxBankSin,stroke,force,endSpeed,endSpin,contacts,slip,impulseX,impulseZ,deltaPx,deltaPz,cookError,brakeX,brakeZ,brakeV,stopTravel,lastMoving,x4,z4,s4,tailX,tailZ,tailTravel,tailSpeed,yawPeak,vPeak,profile,reverse,terminalBack,miss,onset,fired,leastRoom");
                foreach(var h in data.hulls) {
                    if(Arg("-only")!="" && h.id!=Arg("-only"))continue;
                    var v=new Vector3[h.xyz.Length/3];float min=1;
                    for(int i=0;i<v.Length;i++){v[i]=V(h.xyz,i);min=Mathf.Min(min,v[i].y);}
                    var mesh=new Mesh(){vertices=v,triangles=h.tri};
                    mesh.RecalculateBounds();
                    if(h.extra!=null)foreach(var layer in h.extra){
                        var pts=new Vector3[layer.xyz.Length/3];
                        for(int j=0;j<pts.Length;j++){pts[j]=V(layer.xyz,j);min=Mathf.Min(min,pts[j].y);}
                        layer.runtime=new Mesh(){vertices=pts,triangles=layer.tri};
                        layer.runtime.RecalculateBounds();
                    }
                    string unit=h.id.Split('_')[0];
                    foreach(int hz in Array.ConvertAll(Arg("-rates").Split(','),int.Parse)){
                        foreach(int sign in new[]{1,-1}){
                            string basis=unit=="11"?(sign==1?"old":"settle"):unit=="273"?(sign==1?"shove":"rate"):unit=="30"?"old":unit=="27"?"settle":(sign==1?"settle":"calm");
                            string presetCodes=Arg("-p"+unit+(sign>0?"f":"b"));
                            if(presetCodes=="skip")continue;
                            foreach(string token in presetCodes==""?new[]{"ref"}:presetCodes.Split(',')){
                                int code=token=="ref"?Profile(unit,sign):int.Parse(token);
                                if(h.specified)code=sign>0?h.forwardCode:h.reverseCode;
                                foreach(string m in Arg("-coeffs").Split(','))
                                    Trial(sim,ground,h,mesh,min,basis,hz,float.Parse(m,CultureInfo.InvariantCulture),6,0,sign,rows,pose,origin,savePose,exact,code);
                            }
                        }
                    }
                    Debug.Log("ServiceDrive done "+h.id);
                    if(h.extra!=null)foreach(var layer in h.extra)DestroyImmediate(layer.runtime);
                    DestroyImmediate(mesh); rows.Flush(); pose.Flush(); origin.Flush();
                }
            }
            Debug.Log("ServiceDrive complete");
            EditorApplication.Exit(0);
        } catch(Exception e){ Debug.LogException(e);EditorApplication.Exit(1); }
    }
}
#endif
