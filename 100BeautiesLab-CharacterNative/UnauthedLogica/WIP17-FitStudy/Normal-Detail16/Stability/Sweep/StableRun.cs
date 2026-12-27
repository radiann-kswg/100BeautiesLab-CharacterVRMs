#if UNITY_EDITOR
using System;
using System.IO;
using System.Text;
using System.Globalization;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEditor;

public sealed class StableRun : MonoBehaviour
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
        SessionState.SetBool("Stable16",true);
        Register();
        EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod]
    static void Register() {
        EditorApplication.update-=Begin;
        if(SessionState.GetBool("Stable16",false))EditorApplication.update+=Begin;
    }
    static void Begin() {
        if(!Application.isPlaying || EditorApplication.isCompiling)return;
        EditorApplication.update-=Begin;
        SessionState.EraseBool("Stable16");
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
        string mode,int hz,float mu,float mass,int distribution,float direction,StreamWriter rows,StreamWriter traces)
    {
        ground.enabled=mode!="free";
        var mat=new PhysicsMaterial("floor"){dynamicFriction=mu,staticFriction=mu,bounciness=0};
        ground.sharedMaterial=mat;
        var b=Dynamic(h.id,new Vector3(0,-min+0.0003f,0),h.mass-mass);
        var col=b.gameObject.AddComponent<MeshCollider>();
        col.convex=true;col.sharedMesh=mesh;col.sharedMaterial=mat;col.contactOffset=.0003f;
        var feedback=b.gameObject.AddComponent<StableRun>();
        var a=Dynamic("Internal",b.position,mass);
        a.centerOfMass=Vector3.zero; a.inertiaTensor=Vector3.one*.002f;
        var cg=distribution<0 ? Vector3.zero : V(h.cg,distribution);
        b.centerOfMass=cg*h.mass/b.mass;
        b.inertiaTensorRotation=Quaternion.identity;
        b.inertiaTensor=Vector3.one*(.4f*b.mass*.175f*.175f);
        bool legacy=mode=="old",hold=mode=="hold";
        bool balance=!legacy;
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
        int alarms=0;
        float slow=0;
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
                float k=.42f;
                float sideForce=-k*(lateralRate+1.90f*lateral);
                float forwardForce=.49f*(aim-forwardRate);
                float brake=Mathf.Clamp(2f*desired,-.33f,.33f);
                if(h.id=="06"){
                    float mix=Mathf.SmoothStep(0,1,(t-2.15f)/.20f);
                    forwardForce=Mathf.Lerp(.49f,.54f,mix)*(Mathf.Lerp(aim,brake,mix)-forwardRate);
                }else if(t>=2.25f)forwardForce=.54f*(brake-forwardRate);
                if(h.id=="189" && t>=.5f && direction!=0) {
                    if(tick%(hz/20)==0){
                        bool wide=Mathf.Abs(lateral+.15f*speed.z)>.025f && lateral*speed.z>=0;
                        alarms=wide?alarms+1:0;
                    }
                    slow=Mathf.MoveTowards(slow,alarms>=2?1:0,dt*(alarms>=2?7:2));
                    forwardForce=(t>=2.25f?.54f:.49f)*((t>=2.25f?brake:aim)*(1-.36f*slow)-forwardRate);
                }
                if(t>=2.75f) {
                    float alpha=Mathf.SmoothStep(0,1,(t-2.75f)/.6f);
                    float drag=.255f;
                    forwardForce=Mathf.Lerp(forwardForce,-drag*filter.x,alpha);
                    sideForce=Mathf.Lerp(sideForce,-drag*filter.z,alpha);
                    if(h.id=="189" && direction!=0)sideForce-=alpha*.32f*Mathf.Clamp(lateral,-.09f,.09f);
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
            if(tick==0)prev=system;
            if(tick==9*hz/4){
                brakeX=system.x-beginX;brakeZ=system.z-beginZ;brakeV=finalV;
            }
            Vector3 dx=a.position-b.position;
            Vector3 dv=a.linearVelocity-b.GetPointVelocity(b.position);
            Vector3 force=-mass*Physics.gravity+reduced*(3600*(setpoint-dx)-120*dv);
            if(hold){
                force=-mass*Physics.gravity+reduced*(1200*(setpoint-dx)-60*dv);
            }else if(!legacy && t>=3.25f){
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
            if((tick+1)%(hz/20)==0)
                traces.WriteLine(Line(h.id,mode,hz,direction,t+dt,system.x,system.z,v.x,v.z,yaw,theta,dx.x,dx.z,setpoint.x,setpoint.z));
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
            var scene=SceneManager.CreateScene("Test16",new CreateSceneParameters(LocalPhysicsMode.Physics3D));
            SceneManager.SetActiveScene(scene);
            PhysicsScene sim=scene.GetPhysicsScene();
            var ground=new GameObject("Plane").AddComponent<MeshCollider>();
            ground.sharedMesh=new Mesh(){vertices=new[]{new Vector3(-8,0,-6),new Vector3(0,0,9),new Vector3(8,0,-6)},triangles=new[]{0,1,2}};
            ground.contactOffset=.0003f;
            Physics.gravity=Vector3.down*9.81f;
            Debug.Log("Stable16 start "+Application.unityVersion+" playing="+Application.isPlaying+" separate="+(sim!=Physics.defaultPhysicsScene));
            using(var rows=new StreamWriter(Path.Combine(Path.GetDirectoryName(path),"trials.csv")))
            using(var tr=new StreamWriter(Path.Combine(Path.GetDirectoryName(path),"traces.csv"))) {
                rows.WriteLine("id,sha,mode,vertices,hz,friction,ballast,distribution,direction,x0,z0,roll0,x,z,roll,peakX,maxZ,peakRoll,maxBankSin,stroke,force,endSpeed,endSpin,contacts,slip,impulseX,impulseZ,deltaPx,deltaPz,cookError,brakeX,brakeZ,brakeV,stopTravel,lastMoving,x4,z4,s4,tailX,tailZ,tailTravel,tailSpeed,yawPeak,vPeak");
                tr.WriteLine("id,mode,hz,direction,s,x,z,vx,vz,yaw,roll,dx,dz,target,side");
                foreach(var h in data.hulls) {
                    if(Arg("-only")!="" && h.id!=Arg("-only"))continue;
                    var v=new Vector3[h.xyz.Length/3];float min=1;
                    for(int i=0;i<v.Length;i++){v[i]=V(h.xyz,i);min=Mathf.Min(min,v[i].y);}
                    var mesh=new Mesh(){vertices=v,triangles=h.tri};
                    mesh.RecalculateBounds();
                    void Test(string tag,float sign=1,float mu=.5f,float kg=6,int cg=0,int hz=240) =>
                        Trial(sim,ground,h,mesh,min,tag,hz,mu,kg,cg,sign,rows,tr);
                    if(h.budget==120) {
                        string Profile(int sign) {
                            switch(h.id){
                                case "89": case "124": return "burst";
                                case "189": return sign<0?"buzz":"shove";
                                case "181": return "pump";
                                case "381": return "buzz";
                                case "LR3": return "snap";
                                case "LD1": case "LE2": case "LR1": return "glide";
                                case "05": case "06": case "82": case "93": case "182": case "382": case "ID1": return "shove";
                                default: throw new ArgumentException(h.id);
                            }
                        }
                        foreach(int hz in new[]{240,360,480})
                        foreach(int sign in new[]{1,-1}) {
                            Test("old",sign,hz:hz);
                            Test(Profile(sign),sign,hz:hz);
                        }
                        Test("old",0);
                        Test("hold",0);
                        Test(Profile(0),0);
                        Debug.Log("Stable16 done "+h.id+" "+h.sha);
                    }
                    DestroyImmediate(mesh);rows.Flush();tr.Flush();
                }
            }
            Debug.Log("Stable16 complete");
            EditorApplication.Exit(0);
        } catch(Exception e){ Debug.LogException(e);EditorApplication.Exit(1); }
    }
}
#endif
