#if UNITY_EDITOR
// Based on the normal-core team StableRun pilot. Dimensions in m and kg.
using System;
using System.IO;
using System.Text;
using System.Globalization;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEditor;

public sealed class ShiftFive : MonoBehaviour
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
        SessionState.SetBool("ShiftFive",true);
        Register();
        EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod]
    static void Register() {
        EditorApplication.update-=Begin;
        if(SessionState.GetBool("ShiftFive",false))EditorApplication.update+=Begin;
    }
    static void Begin() {
        if(!Application.isPlaying || EditorApplication.isCompiling)return;
        EditorApplication.update-=Begin;
        SessionState.EraseBool("ShiftFive");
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
        string mode,int hz,float mu,float mass,int distribution,float direction,StreamWriter rows,StreamWriter traces,float frequency=0)
    {
        ground.enabled=mode!="free";
        var mat=new PhysicsMaterial("floor"){dynamicFriction=mu,staticFriction=mu,bounciness=0};
        ground.sharedMaterial=mat;
        var b=Dynamic(h.id,new Vector3(0,-min+0.0003f,0),h.mass-mass);
        var col=b.gameObject.AddComponent<MeshCollider>();
        col.convex=true;col.sharedMesh=mesh;col.sharedMaterial=mat;col.contactOffset=.0003f;
        var feedback=b.gameObject.AddComponent<ShiftFive>();
        var a=Dynamic("Internal",b.position,mass);
        a.centerOfMass=Vector3.zero; a.inertiaTensor=Vector3.one*.002f;
        var cg=distribution<0 ? Vector3.zero : V(h.cg,distribution);
        b.centerOfMass=cg*h.mass/b.mass;
        b.inertiaTensorRotation=Quaternion.identity;
        b.inertiaTensor=Vector3.one*(.4f*b.mass*.175f*.175f);
        bool legacy=mode=="old";bool balance=!legacy && mode!="rate" && mode!="settle" && mode!="cruise" && mode!="idle";
        // Position the slider once before the simulation, so that the initial total COM is on the vertical axis.
        Vector3 Offset() {
            var q=b.rotation*cg;
            return new Vector3(-q.x,0,-q.z)*(h.mass/mass);
        }
        if(balance)a.position=b.position+Vector3.ClampMagnitude(Offset(),.055f);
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
            if(t>=0 && t<3.25f){
                float speed=-b.angularVelocity.z;
                float s=Mathf.SmoothStep(0,1,t/.23f)*Mathf.SmoothStep(0,1,(3.25f-t)/.25f);
                float goal=direction*2*Mathf.PI-(theta-beginRoll);
                target=direction==0 ? 0 : s*Mathf.Clamp(.075f*goal-.052f*speed,-.055f,.055f);
            }
            if(direction!=0 && !mode.StartsWith("open") && t>=0 && t<3.5f) {
                var bank=-(b.rotation*Vector3.forward).y;
                float feedbackZ=-.15f*bank-.042f*b.angularVelocity.x;
                side=Mathf.Clamp(feedbackZ,-.035f,.035f)*Mathf.SmoothStep(0,1,t/.15f)*Mathf.SmoothStep(0,1,(3.5f-t)/.4f);
            }
            Vector3 setpoint=new Vector3(target,0,side);
            if(!legacy && (mode!="cruise" || t>=1.35f)) {
                Vector3 speed=(b.linearVelocity*b.mass+a.linearVelocity*mass)/h.mass;
                filter+= (speed-filter)*(1-Mathf.Exp(-dt*28));
                float lateral=system.z-beginZ, longitudinal=system.x-beginX;
                float desired=direction*1.04f-longitudinal;
                float aim=Mathf.Sign(desired)*Mathf.Min(.56f,Mathf.Sqrt(.74f*Mathf.Abs(desired)),3f*Mathf.Abs(desired));
                float lateralRate=.7f*filter.z+.3f*b.angularVelocity.x*.17f;
                float forwardRate=.7f*filter.x-.3f*b.angularVelocity.z*.17f;
                float zLimit=.041f;
                float k=mode=="soft"?.38f:.60f;
                float sideForce=-k*(lateralRate+1.90f*lateral);
                float forwardForce=.49f*(aim-forwardRate);
                if(t>=2.25f)forwardForce=.54f*(Mathf.Clamp(2f*desired,-.33f,.33f)-forwardRate);
                if(t>=3.45f)forwardForce=-.62f*forwardRate;
                if(t>=3.45f)sideForce=-.62f*lateralRate;
                if(t<0 || direction==0)forwardForce=sideForce=0;
                side=Mathf.Clamp(sideForce,-zLimit,zLimit);
                target=Mathf.Clamp(forwardForce,-.06f,.06f)*Mathf.SmoothStep(0,1,t/.12f);
                setpoint=Vector3.ClampMagnitude(new Vector3(target,0,side)+(balance?Offset():Vector3.zero),.055f);
            }
            if(legacy || mode=="cruise")setpoint=Vector3.ClampMagnitude(setpoint,.055f);
            if(frequency>0 && t>=0 && t<.85f) {
                float drive=.055f*direction*Mathf.Sin(2*Mathf.PI*t*frequency);
                float blend=Mathf.SmoothStep(0,1,(.85f-t)/.10f);
                setpoint=Vector3.Lerp(setpoint,new Vector3(drive,0,0),blend);
            }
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
            if(tick==0)prev=system;
            if(tick==9*hz/4){
                brakeX=system.x-beginX;brakeZ=system.z-beginZ;brakeV=finalV;
            }
            Vector3 dx=a.position-b.position;
            Vector3 dv=a.linearVelocity-b.GetPointVelocity(b.position);
            Vector3 force=-mass*Physics.gravity+reduced*(3600*(setpoint-dx)-120*dv);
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
            if((tick+1)%(hz/24)==0 && distribution==0 && mu==.5f && direction!=0 && hz==480 && (mode=="cruise" || mode=="old" || mode=="active" || mode=="heavy" || mode=="rate"))
                traces.WriteLine(Line(h.id,mode,hz,direction,t+dt,system.x,system.z,v.x,v.z,yaw,theta,dx.x,dx.z,setpoint.x,setpoint.z,b.position.x,b.position.y,b.position.z,b.rotation.x,b.rotation.y,b.rotation.z,b.rotation.w));
        }
        var momentum=b.linearVelocity*b.mass+a.linearVelocity*mass-p0;
        rows.WriteLine(Line(h.id,h.sha,mode,h.budget,hz,mu,mass,distribution,direction,beginX,beginZ,beginRoll,
            distance,z,theta-beginRoll,peakX,maxZ,peakRoll,maxTilt,peak,peakForce,finalV,b.angularVelocity.magnitude,
            feedback.contacts,feedback.slip/Math.Max(1,feedback.contacts),feedback.impulse.x,feedback.impulse.z,
            momentum.x,momentum.z,cook,brakeX,brakeZ,brakeV,stopTravel,settle,at4,z4,s4,tailX,tailZ,afterTravel,tailSpeed,yawMax,vPeak));
        DestroyImmediate(a.gameObject);DestroyImmediate(b.gameObject);
        ground.enabled=true;ground.sharedMaterial=null; DestroyImmediate(mat);
    }
    static void Run() {
        try {
            if(!Application.isPlaying)throw new InvalidOperationException();
            var path=Arg("-hulls");

            var data=JsonUtility.FromJson<Inputs>(File.ReadAllText(path));
            var scene=SceneManager.CreateScene("DriveFive",new CreateSceneParameters(LocalPhysicsMode.Physics3D));
            SceneManager.SetActiveScene(scene);
            PhysicsScene sim=scene.GetPhysicsScene();
            var ground=new GameObject("Plane").AddComponent<MeshCollider>();
            ground.sharedMesh=new Mesh(){vertices=new[]{new Vector3(-8,0,-6),new Vector3(0,0,9),new Vector3(8,0,-6)},triangles=new[]{0,1,2}};
            ground.contactOffset=.0003f;
            Physics.gravity=Vector3.down*9.81f;
            Debug.Log("ShiftFive start "+Application.unityVersion+" playing="+Application.isPlaying+" separate="+(sim!=Physics.defaultPhysicsScene));
            using(var rows=new StreamWriter(Path.Combine(Path.GetDirectoryName(path),"trials.csv")))
            using(var tr=new StreamWriter(Path.Combine(Path.GetDirectoryName(path),"traces.csv"))) {
                rows.WriteLine("id,sha,mode,vertices,hz,friction,ballast,distribution,direction,x0,z0,roll0,x,z,roll,peakX,maxZ,peakRoll,maxBankSin,stroke,force,endSpeed,endSpin,contacts,slip,impulseX,impulseZ,deltaPx,deltaPz,cookError,brakeX,brakeZ,brakeV,stopTravel,lastMoving,x4,z4,s4,tailX,tailZ,tailTravel,tailSpeed,yawPeak,vPeak");
                tr.WriteLine("id,mode,hz,direction,s,x,z,vx,vz,yaw,roll,dx,dz,target,side,bx,by,bz,qx,qy,qz,qw");
                foreach(var h in data.hulls) {
                    if(Arg("-only")!="" && h.id!=Arg("-only"))continue;
                    var v=new Vector3[h.xyz.Length/3];float min=1;
                    for(int i=0;i<v.Length;i++){v[i]=V(h.xyz,i);min=Mathf.Min(min,v[i].y);}
                    var mesh=new Mesh(){vertices=v,triangles=h.tri};
                    mesh.RecalculateBounds();
                    void Test(string tag,float sign=1,float mu=.5f,float kg=6,int cg=0,int hz=240) =>
                        Trial(sim,ground,h,mesh,min,tag,hz,mu,kg,cg,sign,rows,tr);
                    if(h.id.Contains("_scan")) {
                        foreach(int hz in new[]{240,480})
                        foreach(int sign in new[]{1,-1})
                        foreach(string mode in new[]{"rate","calm","settle","cruise"})
                            Test(mode,sign,hz:hz);
                    }
                    else if(h.budget==80) {
                        Test("coarse",1);Test("coarse",-1);
                    }
                    if(h.budget==120 && !h.id.Contains("_scan")) {
                        foreach(int hz in new[]{240,480})
                        foreach(int sign in new[]{1,-1})
                        foreach(string mode in new[]{"old","rate","active","soft","cruise","calm","settle"})
                            Test(mode,sign,hz:hz);
                        foreach(int hz in new[]{240,480}) {
                            Test("idle",0,hz:hz);Test("active",0,hz:hz);Test("free",hz:hz);
                            Test("ice",1,0,hz:hz);Test("iceIdle",0,0,hz:hz);
                            foreach(int sign in new[]{1,-1}){
                                Test("repeat",sign,hz:hz);Test("light",sign,kg:3,hz:hz);
                                Test("heavy",sign,kg:9,hz:hz);
                                Test("lowGrip",sign,mu:.2f,hz:hz);
                                Test("bottom",sign,cg:1,hz:hz);Test("top",sign,cg:2,hz:hz);
                                if(!h.id.Contains("_"))foreach(int kg in new[]{6,9})
                                foreach(float f in new[]{1.5f,2.5f,2.75f,3.25f,3.75f})
                                    Trial(sim,ground,h,mesh,min,"start"+Number(f),hz,.5f,kg,0,sign,rows,tr,f);
                            }
                        }
                        Debug.Log("ShiftFive done "+h.id+" "+h.sha);
                    }
                    DestroyImmediate(mesh);rows.Flush();tr.Flush();
                }
            }
            Debug.Log("ShiftFive complete");
            EditorApplication.Exit(0);
        } catch(Exception e){ Debug.LogException(e);EditorApplication.Exit(1); }
    }
}
#endif
