"""Controller variants against the PadDrive baseline. 100000s field selects the new loop."""
from pathlib import Path
import shutil
OUT=Path(__file__).resolve().parent
PAD=OUT.parent/'PadDrive'
RUN=OUT.parents[4]/'.cache/guard-drive'
if __name__=='__main__':
    dest=RUN/'Steer'
    dest.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(PAD/'Drive/hulls.json',dest/'hulls.json')
    cs=(PAD/'Drive/PadDrive.cs').read_text(encoding='utf8').replace('PadDrive','GuardDrive')
    cs=cs.replace("int requested=profile;", """int requested=profile;
        int loop=profile/100000;
        profile%=100000;""")
    anchor="if(tick==0)prev=system;"
    assert cs.count(anchor)==1
    cs=cs.replace(anchor,"""if(loop>0 && t>=0 && direction!=0){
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
            """+anchor)
    (OUT/'GuardDrive.cs').write_text(cs,encoding='utf8')

