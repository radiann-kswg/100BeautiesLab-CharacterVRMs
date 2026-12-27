#if UNITY_EDITOR
// Adapted from the normal-16 Control/StableRun test; independent local PhysicsScene.
using System;
using System.IO;
using System.Text;
using System.Globalization;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEditor;

public sealed class StageDrive : MonoBehaviour
{
    [Serializable] public class Hull {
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
        SessionState.SetBool("StageDrive",true);
        Register();
        EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod]
    static void Register() {
        EditorApplication.update-=Begin;
        if(SessionState.GetBool("StageDrive",false))EditorApplication.update+=Begin;
    }
    static void Begin() {
        if(!Application.isPlaying || EditorApplication.isCompiling)return;
        EditorApplication.update-=Begin;
        SessionState.EraseBool("StageDrive");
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
        string mode,int hz,float mu,float mass,int distribution,float direction,StreamWriter rows,StreamWriter traces,int profile=0)
    {
        ground.enabled=mode!="free";
        var mat=new PhysicsMaterial("floor"){dynamicFriction=mu,staticFriction=mu,bounciness=0};
        ground.sharedMaterial=mat;
        var b=Dynamic(h.id,new Vector3(0,-min+0.0003f,0),h.mass-mass);
        var col=b.gameObject.AddComponent<MeshCollider>();
        col.convex=true;col.sharedMesh=mesh;col.sharedMaterial=mat;col.contactOffset=.0003f;
        var feedback=b.gameObject.AddComponent<StageDrive>();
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
        int trial=profile;
        float stageZ=0;
        if(trial>=50){
            stageZ=new[]{.0295f,.0305f,.032f}[trial%10];
            profile=4;
        }
        bool launch=profile>=10;
        int plan=profile%10;
        float initial=profile<20?0f:profile<30?.25f:profile<40?.5f:1f;
        if(launch) a.position=b.position+new Vector3(0,0,initial*Offset().z);
        if(trial>=50)a.position=b.position+Vector3.forward*stageZ;
        Physics.SyncTransforms();
        float cook=0;
        foreach(var v in mesh.vertices) {
            var p=b.position+v;
            cook=Mathf.Max(cook,(col.ClosestPoint(p)-p).magnitude);
        }
        float dt=1f/hz, reduced=mass*b.mass/h.mass,theta=0,peak=0,peakForce=0,maxZ=0,maxTilt=0;
        float beginX=0,beginZ=0,beginRoll=0,peakRoll=0,finalV=0,distance=0,z=0,peakX=0;
        float runTime=5f;
        float yaw=0,yawMax=0,vPeak=0,tailSpeed=0,at4=0,s4=0,z4=0,brakeX=0,brakeZ=0,brakeV=0,tailX=0,tailZ=0,settle=2.25f,afterTravel=0,stopTravel=0;
        Vector3 prev=Vector3.zero;
        Vector3 filter=Vector3.zero;
        Vector3 p0=Vector3.zero;
        for(int tick=-hz/4; tick<hz*runTime; tick++) {
            float t=tick*dt;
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
                float onset=trial==70?1.84f:trial==80?1.65f:2.15f;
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
            if(trial>=50){
                // First balance over the narrow contact patch, then return the stroke to the drive.
                float release=Mathf.SmoothStep(0,1,(t+.005f)/(trial>=60?.26f:.11f));
                float bias=stageZ-.16f*Mathf.Clamp(.7f*filter.z+.3f*.17f*b.angularVelocity.x,-.1f,.1f)*Mathf.Clamp01(t/.08f);
                setpoint.z=Mathf.Lerp(bias,setpoint.z,release);
                setpoint=Vector3.ClampMagnitude(setpoint,.055f);
            }
            if(tick==0)prev=system;
            if(tick==9*hz/4){
                brakeX=system.x-beginX;brakeZ=system.z-beginZ;brakeV=finalV;
            }
            Vector3 dx=a.position-b.position;
            Vector3 dv=a.linearVelocity-b.GetPointVelocity(b.position);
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
            if((tick+1)%(hz/24)==0 && hz==480 && direction!=0 && mu==.5f && mode!="free")
                traces.WriteLine(Line(h.id,mode,trial,hz,direction,t+dt,system.x,system.z,v.x,v.z,yaw,theta,dx.x,dx.z,setpoint.x,setpoint.z,b.position.x,b.position.y,b.position.z,b.rotation.x,b.rotation.y,b.rotation.z,b.rotation.w));
        }
        var momentum=b.linearVelocity*b.mass+a.linearVelocity*mass-p0;
        rows.WriteLine(Line(h.id,h.sha,mode,h.budget,hz,mu,mass,distribution,direction,beginX,beginZ,beginRoll,
            distance,z,theta-beginRoll,peakX,maxZ,peakRoll,maxTilt,peak,peakForce,finalV,b.angularVelocity.magnitude,
            feedback.contacts,feedback.slip/Math.Max(1,feedback.contacts),feedback.impulse.x,feedback.impulse.z,
            momentum.x,momentum.z,cook,brakeX,brakeZ,brakeV,stopTravel,settle,at4,z4,s4,tailX,tailZ,afterTravel,tailSpeed,yawMax,vPeak,trial,reverse,terminalBack,Mathf.Abs(distance-direction*1.04f)));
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
            Debug.Log("StageDrive start "+Application.unityVersion+" playing="+Application.isPlaying+" separate="+(sim!=Physics.defaultPhysicsScene));
            using(var rows=new StreamWriter(Path.Combine(Path.GetDirectoryName(path),"trials.csv")))
            using(var tr=new StreamWriter(Path.Combine(Path.GetDirectoryName(path),"traces.csv"))) {
                rows.WriteLine("id,sha,mode,vertices,hz,friction,ballast,distribution,direction,x0,z0,roll0,x,z,roll,peakX,maxZ,peakRoll,maxBankSin,stroke,force,endSpeed,endSpin,contacts,slip,impulseX,impulseZ,deltaPx,deltaPz,cookError,brakeX,brakeZ,brakeV,stopTravel,lastMoving,x4,z4,s4,tailX,tailZ,tailTravel,tailSpeed,yawPeak,vPeak,profile,reverse,terminalBack,miss");
                tr.WriteLine("id,mode,profile,hz,direction,s,x,z,vx,vz,yaw,roll,dx,dz,target,side,bx,by,bz,qx,qy,qz,qw");
                foreach(var h in data.hulls) {
                    if(Arg("-only")!="" && h.id!=Arg("-only"))continue;
                    var v=new Vector3[h.xyz.Length/3];float min=1;
                    for(int i=0;i<v.Length;i++){v[i]=V(h.xyz,i);min=Mathf.Min(min,v[i].y);}
                    var mesh=new Mesh(){vertices=v,triangles=h.tri};
                    mesh.RecalculateBounds();
                    string unit=h.id.Split('_')[0];
                    foreach(int hz in new[]{240,360,480}){
                        foreach(int sign in new[]{1,-1}){
                            string basis=unit=="11"?(sign==1?"old":"settle"):unit=="273"?(sign==1?"shove":"rate"):unit=="30"?"old":unit=="27"?"settle":(sign==1?"settle":"calm");
                            if(Arg("-early")!=""){
                                if(unit=="30" && sign==1)
                                    foreach(int code in new[]{60,70,80})
                                    foreach(float mu in new[]{.45f,.50f,.55f})
                                        Trial(sim,ground,h,mesh,min,basis,hz,mu,6,0,sign,rows,tr,code);
                            }else if(Arg("-release")!=""){
                                if(unit=="30"){
                                    foreach(int code in new[]{50,51,52,60,61,62})
                                        Trial(sim,ground,h,mesh,min,basis,hz,.5f,6,0,sign,rows,tr,code);
                                }else if(unit=="27"){
                                    foreach(int code in sign==1?new[]{31}:new[]{21,31})
                                    foreach(float mu in new[]{.45f,.50f,.55f})
                                        Trial(sim,ground,h,mesh,min,basis,hz,mu,6,0,sign,rows,tr,code);
                                }
                            }else if(Arg("-repeat")!=""){
                                int active=Profile(unit,sign);
                                foreach(float mu in new[]{.50f,.45f,.55f}){
                                    Trial(sim,ground,h,mesh,min,basis,hz,mu,6,0,sign,rows,tr,0);
                                    if(active!=0)Trial(sim,ground,h,mesh,min,basis,hz,mu,6,0,sign,rows,tr,active);
                                }
                            }else if(Arg("-launch")==""){
                                for(int n=0;n<10;n++)Trial(sim,ground,h,mesh,min,basis,hz,.5f,6,0,sign,rows,tr,n);
                            }else if(unit=="30" || unit=="27" || (unit=="11" && sign==1)){
                                foreach(int x in unit=="30"?new[]{10,30,40}:unit=="11"?new[]{10,40}:new[]{10,20,30})
                                    foreach(int y in new[]{0,1,2,3})
                                        Trial(sim,ground,h,mesh,min,basis,hz,.5f,6,0,sign,rows,tr,x+y);
                            }
                        }
                        if(Arg("-release")!="" || Arg("-early")!="")continue;
                        if(Arg("-repeat")!=""){
                            Trial(sim,ground,h,mesh,min,"hold",hz,.5f,6,0,0,rows,tr);
                            Trial(sim,ground,h,mesh,min,"free",hz,.5f,6,0,1,rows,tr);
                            Trial(sim,ground,h,mesh,min,"ice",hz,0,6,0,1,rows,tr);
                        }else if(Arg("-launch")=="")Trial(sim,ground,h,mesh,min,"hold",hz,.5f,6,0,0,rows,tr);
                        else if(unit=="30" || unit=="27")
                            foreach(int i in new[]{10,20,30,40})Trial(sim,ground,h,mesh,min,"hold",hz,.5f,6,0,0,rows,tr,i);
                    }
                    Debug.Log("StageDrive done "+h.id);
                    DestroyImmediate(mesh);rows.Flush();tr.Flush();
                }
            }
            Debug.Log("StageDrive complete");
            EditorApplication.Exit(0);
        } catch(Exception e){ Debug.LogException(e);EditorApplication.Exit(1); }
    }
}
#endif
