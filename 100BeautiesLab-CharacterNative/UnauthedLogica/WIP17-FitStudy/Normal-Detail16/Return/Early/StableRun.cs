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
    Vector3 impulse,localPoint,floorUp;
    float normalImpulse;
    int pointCount;
    float slip;
    int contacts;
    void OnCollisionEnter(Collision c) => Measure(c);
    void OnCollisionStay(Collision c) => Measure(c);
    void Measure(Collision c) {
        if(c.contactCount==0)return;
        // Keep the reported contact impulse separate. It need not include the friction contribution.
        impulse+=c.impulse;
        Vector3 weighted=Vector3.zero;
        for(int i=0;i<c.contactCount;i++)weighted+=c.GetContact(i).point;
        localPoint=transform.InverseTransformPoint(weighted/c.contactCount);
        floorUp=transform.InverseTransformDirection(Vector3.up);
        normalImpulse=c.impulse.y;
        pointCount=c.contactCount;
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
        string test=mode;var words=mode.Split('_');mode=words[0];
        string law=words[1];
        bool legacy=mode=="old",hold=mode=="hold";
        bool enhanced=true;
        bool straight=enhanced && h.id=="189";
        float reverse=0,drawdown=0,top=0,wander=0;
        float single=0,backstep=0,peakTime=0,reboundTime=0;
        float distanceMax=0,atPeak=0,first700=-1,stop=-1,restart=-1,at5x=0,at5z=0,drift=0;
        int slowCount=0;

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
        float runTime=8f;
        float yaw=0,yawMax=0,vPeak=0,tailSpeed=0,at7=0,s7=0,z7=0,brakeX=0,brakeZ=0,brakeV=0,tailX=0,tailZ=0,settle=2.25f,afterTravel=0,stopTravel=0;
        bool ArgTrace=mu==.5f;
        Vector3 prev=Vector3.zero;
        Vector3 filter=Vector3.zero;
        Vector3 p0=Vector3.zero;
        bool stall=false,veer=false;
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
                bool rear=h.id=="189" && direction<0;
                float brake=rear?2.95f:2.25f, end=rear?3.55f:2.75f;
                if(rear && tick==9*hz/4 && law!="revised"){
                    stall=-longitudinal<.4f;
                    veer=lateral>.045f && filter.z>0;
                }
                float aim=Mathf.Sign(desired)*Mathf.Min(rear?.64f:.56f,Mathf.Sqrt(.74f*Mathf.Abs(desired)),3f*Mathf.Abs(desired));
                float lateralRate=.7f*filter.z+.3f*b.angularVelocity.x*.17f;
                float forwardRate=.7f*filter.x-.3f*b.angularVelocity.z*.17f;
                float zLimit=.041f;
                float k=.42f;
                float sideForce=-k*(lateralRate+1.90f*lateral);
                float forwardForce=.49f*(aim-forwardRate);
                if(t>=brake)forwardForce=.54f*(Mathf.Clamp(2f*desired,-.33f,.33f)-forwardRate);
                if(straight && !hold && t>=.5f && direction<0) {
                    float kS=.45f;
                    sideForce=-kS*(lateralRate+3f*lateral);
                }
                if(t>=end) {
                    float alpha=Mathf.SmoothStep(0,1,(t-end)/.6f);
                    float drag=enhanced && h.id=="06" ? (direction>0 ? .135f : .165f) : .255f;
                    forwardForce=Mathf.Lerp(forwardForce,-drag*filter.x,alpha);
                    sideForce=Mathf.Lerp(sideForce,-drag*filter.z,alpha);
                }
                if(straight && t>=end && !hold) {
                    float weight=Mathf.SmoothStep(0,1,(t-end)/.6f);
                    float ky=.42f;
                    sideForce-=weight*ky*Mathf.Clamp(lateral,-.055f,.055f);
                    forwardForce+=weight*(rear?.36f:.20f)*Mathf.Clamp(desired,-.06f,.06f);
                }
                if(h.id=="06" && direction>0 && t>=2.25f) {
                    float w=Mathf.SmoothStep(0,1,(longitudinal-1.059f)/.009f);
                    forwardForce+=w*Mathf.Clamp(-.3f*(filter.x-.07f),0,.036f)*Mathf.Clamp01((3.45f-t)*8);
                }
                if(h.id=="06" && t>=2.25f && t<4.5f){
                    float recoil=top-direction*longitudinal;
                    if(law=="revised")recoil+=Mathf.Clamp(-direction*filter.x*.075f,0,.0055f);
                    const float start=.0095f;
                    float p=Mathf.SmoothStep(0,1,(recoil-start)/.004f)*Mathf.Clamp01((4.5f-t)*5);
                    float damping=direction>0?(law=="prior"?.18f:.25f):.68f;
                    float correction=Mathf.Clamp(damping*(-direction*filter.x+.01f),0,.028f);
                    forwardForce+=direction*p*correction;
                }
                if(rear && t>=.5f && t<3.6f){
                    float severity=Mathf.SmoothStep(0,1,(Mathf.Abs(lateral)-.090f)/.04f);
                    zLimit+=severity*.023f;
                }
                if(rear && t>=.5f && t<3.55f){
                    // Recover the forward component only after the first support transition.
                    float lead=lateral+.16f*filter.z;
                    float crossing=Mathf.SmoothStep(0,1,(-longitudinal-.385f)/.035f);
                    float gain=crossing*Mathf.SmoothStep(0,1,(Mathf.Abs(lead)-.090f)/.04f);
                    // Restrict the response to outward drift on the negative Z side.
                    gain*=Mathf.Clamp01(-lead*25);
                    const float trim=.74f;
                    if(forwardForce<0)forwardForce=Mathf.Max(forwardForce,-.06f*(1-trim*gain));
                }
                if((stall || veer) && t<3.25f){
                    float rate=float.Parse(law,CultureInfo.InvariantCulture);
                    float w=Mathf.SmoothStep(0,1,(t-2.25f)/.06f)*Mathf.SmoothStep(0,1,(3.25f-t)/.16f);
                    if(stall){
                        forwardForce=Mathf.Lerp(forwardForce,-.055f,w);
                        sideForce=Mathf.Lerp(sideForce,rate*.001f,w);
                    }else{
                        forwardForce=Mathf.Lerp(forwardForce,-.001f*rate,w);
                        sideForce=Mathf.Lerp(sideForce,-.055f,w);
                        zLimit=Mathf.Lerp(zLimit,.055f,w);
                    }
                }
                if(hold) {
                    forwardForce=-.95f*longitudinal-.18f*forwardRate;
                    sideForce=-.95f*lateral-.18f*lateralRate;
                    if(enhanced){
                        float gain=3.2f;
                        float damper=.33f;
                        sideForce=-gain*lateral-damper*lateralRate;
                        forwardForce=-gain*longitudinal-damper*forwardRate;
                    }
                }
                if(t<0 || (direction==0 && !hold))forwardForce=sideForce=0;
                side=Mathf.Clamp(sideForce,-zLimit,zLimit);
                target=Mathf.Clamp(forwardForce,-.06f,.06f)*Mathf.SmoothStep(0,1,t/.12f);
                Vector3 drive=new Vector3(target,0,side);
                if(t>=0 && direction!=0) {
                    float q=t;
                    float u=q*(mode=="buzz" && law=="prior"?4f:3f);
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
                top=direction*(system.x-beginX);
                brakeX=system.x-beginX;brakeZ=system.z-beginZ;brakeV=finalV;
            }
            Vector3 dx=a.position-b.position;
            Vector3 dv=a.linearVelocity-b.GetPointVelocity(b.position);
            Vector3 force=-mass*Physics.gravity+reduced*(3600*(setpoint-dx)-120*dv);
            if(!enhanced && hold){
                force=-mass*Physics.gravity+reduced*(1200*(setpoint-dx)-60*dv);
            }else if(!enhanced && !legacy && t>=3.25f){
                float stiff=1750;
                force=-mass*Physics.gravity+reduced*(stiff*(setpoint-dx)-95*dv);
            }
            force=Vector3.ClampMagnitude(force,550);
            b.AddForceAtPosition(-force,a.worldCenterOfMass);
            a.AddForce(force);
            Quaternion old=b.rotation;
            feedback.pointCount=0;feedback.normalImpulse=0;sim.Simulate(dt);
            Quaternion dq=b.rotation*Quaternion.Inverse(old);
            theta-=2*Mathf.Atan2(dq.z,dq.w);
            system=(b.worldCenterOfMass*b.mass+a.worldCenterOfMass*mass)/h.mass;
            Vector3 v=(b.linearVelocity*b.mass+a.linearVelocity*mass)/h.mass;
            dx=a.position-b.position;
            peak=Mathf.Max(peak,dx.magnitude);peakForce=Mathf.Max(peakForce,force.magnitude);
            if(tick>=0) {
                distance=system.x-beginX;z=system.z-beginZ;
                if(direction*distance>distanceMax){distanceMax=direction*distance;atPeak=t+dt;}
                if(first700<0 && direction*distance>=.7f)first700=t+dt;
                if(tick==5*hz-1){at5x=distance;at5z=z;}
                if(tick>=5*hz)drift=Mathf.Max(drift,new Vector2(distance-at5x,z-at5z).magnitude);
                maxZ=Mathf.Max(maxZ,Mathf.Abs(z));peakX=Mathf.Max(peakX,Mathf.Abs(distance));
                peakRoll=Mathf.Max(peakRoll,Mathf.Abs(theta-beginRoll));
                maxTilt=Mathf.Max(maxTilt,Mathf.Abs((b.rotation*Vector3.forward).y));
                finalV=new Vector2(v.x,v.z).magnitude;
            }
            if(tick>=0){
                yaw+=b.angularVelocity.y*dt;
                yawMax=Mathf.Max(yawMax,Mathf.Abs(yaw));vPeak=Mathf.Max(vPeak,finalV);
                if(tick>=9*hz/4) {
                    if(finalV<=.03f)slowCount++;
                    else slowCount=0;
                    if(slowCount>=hz/4 && stop<0)stop=t+dt;
                    if(stop>=0 && finalV>.05f && restart<0)restart=t+dt;
                    float along=direction*(system.x-prev.x);
                    reverse+=Mathf.Max(-along,0);
                    backstep=along<0 ? backstep-along : 0;
                    if(backstep>single){single=backstep;peakTime=t+dt;}
                    if(top-direction*distance>drawdown)reboundTime=t+dt;
                    top=Mathf.Max(top,direction*distance);
                    drawdown=Mathf.Max(drawdown,top-direction*distance);
                    if(tick>=7*hz)wander=Mathf.Max(wander,new Vector2(distance-at7,z-z7).magnitude);
                    stopTravel+=new Vector2(system.x-prev.x,system.z-prev.z).magnitude;
                    if(finalV>.03f)settle=t+dt;
                }
                if(tick==7*hz-1){at7=distance;s7=finalV;z7=z;}
                if(tick>=7*hz) {
                    tailSpeed=Mathf.Max(finalV,tailSpeed);tailX=distance-at7;tailZ=z-z7;
                    afterTravel+=new Vector2(system.x-prev.x,system.z-prev.z).magnitude;
                }
                prev=system;
            }
            if(ArgTrace && tick>=0 && ((tick+1)%(hz/20)==0 || h.id=="182" || h.id=="382")){
                Vector3 rv=a.linearVelocity-b.GetPointVelocity(b.position);
                var fp=feedback.localPoint; var up=feedback.floorUp;
                traces.WriteLine(Line(h.id,h.sha,test,hz,direction,t+dt,system.x-beginX,system.z-beginZ,v.x,v.z,yaw,theta,dx.x,dx.z,setpoint.x,setpoint.z,
                    rv.x,rv.y,rv.z,feedback.pointCount,fp.x,fp.y,fp.z,up.x,up.y,up.z,feedback.normalImpulse));
            }
        }
        var momentum=b.linearVelocity*b.mass+a.linearVelocity*mass-p0;
        rows.WriteLine(Line(h.id,h.sha,test,h.budget,hz,mu,mass,distribution,direction,beginX,beginZ,beginRoll,
            distance,z,theta-beginRoll,peakX,maxZ,peakRoll,maxTilt,peak,peakForce,finalV,b.angularVelocity.magnitude,
            feedback.contacts,feedback.slip/Math.Max(1,feedback.contacts),feedback.impulse.x,feedback.impulse.z,
            momentum.x,momentum.z,cook,brakeX,brakeZ,brakeV,stopTravel,settle,at7,z7,s7,tailX,tailZ,afterTravel,tailSpeed,yawMax,vPeak,reverse,drawdown,wander,Mathf.Sqrt(Mathf.Pow(distance-direction*1.04f,2)+z*z),single,peakTime,reboundTime,distanceMax,atPeak,first700,stop,restart,drift));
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
                rows.WriteLine("id,sha,mode,vertices,hz,friction,ballast,distribution,direction,x0,z0,roll0,x,z,roll,peakX,maxZ,peakRoll,maxBankSin,stroke,force,endSpeed,endSpin,contacts,slip,impulseX,impulseZ,deltaPx,deltaPz,cookError,brakeX,brakeZ,brakeV,stopTravel,lastMoving,x7,z7,s7,tailX,tailZ,tailTravel,tailSpeed,yawPeak,vPeak,reverse,drawdown,wander,targetError,single,tSingle,tDrawdown,distanceMax,atPeak,first700,stop,restart,drift");
                tr.WriteLine("id,sha,mode,hz,direction,s,x,z,vx,vz,yaw,roll,dx,dz,target,side,rvx,rvy,rvz,count,px,py,pz,upx,upy,upz,normalImpulse");
                foreach(var h in data.hulls) {
                    if(Arg("-only")!="" && h.id!=Arg("-only"))continue;
                    var v=new Vector3[h.xyz.Length/3];float min=1;
                    for(int i=0;i<v.Length;i++){v[i]=V(h.xyz,i);min=Mathf.Min(min,v[i].y);}
                    var mesh=new Mesh(){vertices=v,triangles=h.tri};
                    mesh.RecalculateBounds();
                    void Test(string tag,float sign=1,float mu=.5f,float kg=6,int cg=0,int hz=240) =>
                        Trial(sim,ground,h,mesh,min,tag,hz,mu,kg,cg,sign,rows,tr);
                    if(h.budget==120 && h.id=="189") {
                        foreach(var law in new[]{"revised","-50","-40","-30","-20","-10","0","10","20","30","40","50","60"})
                            Test("buzz_"+law,-1,.45f,hz:220);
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
