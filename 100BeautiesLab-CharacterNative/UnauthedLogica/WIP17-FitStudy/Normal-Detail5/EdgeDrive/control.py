"""Keep comparison inputs and internal force limits identical to GuardDrive."""
from pathlib import Path
import shutil
OUT=Path(__file__).resolve().parent
BASE=OUT.parent/'GuardDrive'
RUN=OUT.parents[4]/'.cache/edge-drive'
if __name__=='__main__':
    source=(BASE/'GuardDrive.cs').read_text(encoding='utf8').replace('GuardDrive','EdgeDrive')
    source=source.replace('int loop=profile/100000;', '''int variantEdge=profile/2000000;
        profile%=2000000;
        int loop=profile/100000;''')
    anchor="if(tick==0)prev=system;"
    assert source.count(anchor)==1
    source=source.replace(anchor,'''if(variantEdge>0 && t>=0 && direction!=0){
                float x=(system.x-beginX)*direction;
                float rate=slow.x*direction;
                float zEdge=system.z-beginZ;
                float zLead=zEdge+.17f*slow.z;
                float fadeEdge=1-Mathf.SmoothStep(0,1,(t-3.15f)/.45f);
                bool lateral=variantEdge!=2;
                bool distance=variantEdge!=1;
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
                if(distance && x>.50f && fadeEdge>0){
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
            '''+anchor)
    source=source.replace('bool distance=variantEdge','bool brakeEdge=variantEdge').replace('if(distance && x>','if(brakeEdge && x>')
    source=source.replace('variantEdge>0 && t>=0','variantEdge>0 && variantEdge<5 && t>=0')
    source=source.replace(anchor,'''if(variantEdge>=5 && t>=1.05f && t<3.5f && direction!=0){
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
            '''+anchor)
    source=source.replace('variantEdge>=5 && t>=1.05f','variantEdge>=5 && variantEdge<=7 && t>=1.05f')
    source=source.replace(anchor,'''if(variantEdge==8 && t>=.95f && t<3.75f && direction!=0){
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
            '''+anchor)
    (OUT/'EdgeDrive.cs').write_text(source,encoding='utf8')
    dest=RUN/'Sweep'
    dest.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(BASE/'Steer/hulls.json',dest/'hulls.json')
