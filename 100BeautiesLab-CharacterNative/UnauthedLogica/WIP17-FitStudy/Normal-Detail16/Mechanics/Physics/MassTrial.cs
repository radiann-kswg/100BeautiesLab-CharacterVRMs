#if UNITY_EDITOR
using System;
using System.IO;
using System.Text;
using System.Globalization;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEditor;

public sealed class MassTrial : MonoBehaviour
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
        SessionState.SetBool("Running16",true);
        Register();
        EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod]
    static void Register() {
        EditorApplication.update-=Begin;
        if(SessionState.GetBool("Running16",false))EditorApplication.update+=Begin;
    }
    static void Begin() {
        if(!Application.isPlaying || EditorApplication.isCompiling)return;
        EditorApplication.update-=Begin;
        SessionState.EraseBool("Running16");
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
        var feedback=b.gameObject.AddComponent<MassTrial>();
        var a=Dynamic("Internal",b.position,mass);
        a.centerOfMass=Vector3.zero; a.inertiaTensor=Vector3.one*.002f;
        var cg=distribution<0 ? Vector3.zero : V(h.cg,distribution);
        b.centerOfMass=cg*h.mass/b.mass;
        b.inertiaTensorRotation=Quaternion.identity;
        b.inertiaTensor=Vector3.one*(.4f*b.mass*.175f*.175f);
        bool balance=mode=="trim";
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
        float runTime=4.0f;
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
            if((mode.StartsWith("kick") || mode.StartsWith("pulse")) && t>=0 && t<.85f) {
                float freq=mode=="kickLow" ? 1.6f : (mode=="kickHigh" ? 4.0f : 2.75f);
                target=direction*.055f*Mathf.Sin(t*2*Mathf.PI*(frequency>0 ? frequency : freq));
            }
            Vector3 setpoint=Vector3.ClampMagnitude(new Vector3(target,0,side)+(balance?Offset():Vector3.zero),.055f);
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
            if((tick+1)%(hz/20)==0 && (mode=="forward" || mode=="reverse" || mode=="idle" || mode=="ice" || mode=="kick" || mode=="pulse"))
                traces.WriteLine(Line(h.id,mode,t+dt,system.x,system.y,system.z,theta,dx.x,dx.y,dx.z,target,b.angularVelocity.z));
        }
        var momentum=b.linearVelocity*b.mass+a.linearVelocity*mass-p0;
        rows.WriteLine(Line(h.id,h.sha,mode,h.budget,hz,mu,mass,distribution,direction,beginX,beginZ,beginRoll,
            distance,z,theta-beginRoll,peakX,maxZ,peakRoll,maxTilt,peak,peakForce,finalV,b.angularVelocity.magnitude,
            feedback.contacts,feedback.slip/Math.Max(1,feedback.contacts),feedback.impulse.x,feedback.impulse.z,
            momentum.x,momentum.z,cook));
        DestroyImmediate(a.gameObject);DestroyImmediate(b.gameObject);
        ground.enabled=true;ground.sharedMaterial=null; DestroyImmediate(mat);
    }
    static void Run() {
        try {
            if(!Application.isPlaying)throw new InvalidOperationException();
            var path=Arg("-hulls");
            bool tune=Arg("-tune16")=="yes",trim=Arg("-trim16")=="yes";
            var data=JsonUtility.FromJson<Inputs>(File.ReadAllText(path));
            var scene=SceneManager.CreateScene("Test16",new CreateSceneParameters(LocalPhysicsMode.Physics3D));
            SceneManager.SetActiveScene(scene);
            PhysicsScene sim=scene.GetPhysicsScene();
            var ground=new GameObject("Plane").AddComponent<MeshCollider>();
            ground.sharedMesh=new Mesh(){vertices=new[]{new Vector3(-8,0,-6),new Vector3(0,0,9),new Vector3(8,0,-6)},triangles=new[]{0,1,2}};
            ground.contactOffset=.0003f;
            Physics.gravity=Vector3.down*9.81f;
            Debug.Log("Trial16 start "+Application.unityVersion+" playing="+Application.isPlaying+" separate="+(sim!=Physics.defaultPhysicsScene));
            using(var rows=new StreamWriter(Path.Combine(Path.GetDirectoryName(path),trim ? "trim.csv":tune ? "sweep.csv":"trials.csv")))
            using(var tr=new StreamWriter(Path.Combine(Path.GetDirectoryName(path),trim ? "trimTraces.csv":tune ? "sweepTraces.csv":"traces.csv"))) {
                rows.WriteLine("id,sha,mode,vertices,hz,friction,ballast,distribution,direction,x0,z0,roll0,x,z,roll,peakX,maxZ,peakRoll,maxBankSin,stroke,force,endSpeed,endSpin,contacts,slip,impulseX,impulseZ,deltaPx,deltaPz,cookError");
                tr.WriteLine("id,mode,s,x,y,z,roll,dx,dy,dz,target,omegaZ");
                foreach(var h in data.hulls) {
                    if(Arg("-only")!="" && h.id!=Arg("-only"))continue;
                    var v=new Vector3[h.xyz.Length/3];float min=1;
                    for(int i=0;i<v.Length;i++){v[i]=V(h.xyz,i);min=Mathf.Min(min,v[i].y);}
                    var mesh=new Mesh(){vertices=v,triangles=h.tri};
                    mesh.RecalculateBounds();
                    void Test(string tag,float sign=1,float mu=.5f,float kg=6,int cg=0,int hz=240) =>
                        Trial(sim,ground,h,mesh,min,tag,hz,mu,kg,cg,sign,rows,tr);
                    if(trim){
                        if(h.budget==120){
                            foreach(int hz in new[]{240,480})
                            foreach(int kg in new[]{6,9})
                            foreach(int sign in new[]{1,-1,0})
                                Test("trim",sign,kg:kg,hz:hz);
                            Debug.Log("Trial16 balance "+h.id+" "+h.sha);
                        }
                    }
                    else if(tune){
                        if(h.budget==120 && (h.id=="189" || h.id=="06")){
                            foreach(int hz in new[]{240,480})
                            foreach(int kg in new[]{6,9})
                            foreach(int sign in new[]{1,-1})
                            foreach(float f in new[]{1.5f,1.75f,2f,2.25f,2.5f,2.75f,3f,3.25f,3.5f,3.75f,4f})
                                Trial(sim,ground,h,mesh,min,"kick_"+Number(f),hz,.5f,kg,0,sign,rows,tr,f);
                            Debug.Log("Trial16 tuned "+h.id+" "+h.sha);
                        }
                    }
                    else if(h.budget==80)Test("coarse");
                    else {
                        Test("idle",0); Test("forward"); Test("reverse",-1); Test("ice",1,0);
                        Test("fast",hz:480);Test("lowGrip",mu:.2f);Test("light",kg:3);Test("heavy",kg:9);
                        Test("center",cg:-1);Test("bottom",cg:1);Test("top",cg:2);
                        Test("iceIdle",0,0);Test("repeat");Test("open");Test("kick");Test("pulse",kg:9);
                        Test("kickLow");Test("kickHigh");Test("kickBack",-1);Test("pulseBack",-1,kg:9);
                        Test("free");Test("openBack",-1);Test("heavyBack",-1,kg:9);Test("pulseFast",hz:480,kg:9);
                        Test("kickFast",hz:480);Test("kickIce",mu:0);
                        Debug.Log("Trial16 done "+h.id+" "+h.sha);
                    }
                    DestroyImmediate(mesh);rows.Flush();tr.Flush();
                }
            }
            Debug.Log("Trial16 complete");
            EditorApplication.Exit(0);
        } catch(Exception e){ Debug.LogException(e);EditorApplication.Exit(1); }
    }
}
#endif

