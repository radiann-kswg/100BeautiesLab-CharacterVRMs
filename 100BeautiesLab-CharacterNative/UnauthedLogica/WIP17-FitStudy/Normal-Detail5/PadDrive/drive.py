"""Generate a separate Unity harness from the exact Contact5 source and inputs."""
from pathlib import Path
import json,sys
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'Contact5'
def build(dest):
    dest.mkdir(parents=True,exist_ok=True)
    cs=(BASE/'ContactDrive.cs').read_text(encoding='utf8').replace('ContactDrive','PadDrive')
    def patch(old,new):
        nonlocal cs
        assert cs.count(old)==1,old
        cs=cs.replace(old,new)
    patch('int requested=profile;', '''int requested=profile;
        int test=profile/10000;
        profile%=10000;
        var prediction=new float[hz/10+2];
        float fired=-1, leastRoom=.055f;''')
    patch('float look=tune==4?.73f:tune==5?.59f:.68f;', '''float look=tune==4?.73f:tune==5?.59f:.68f;
                        if(direction>0 && test>0)look=test==1?.76f:test==2?.82f:.88f;''')
    patch('if(tick==0)prev=system;', '''if(test>0 && t>=0){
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
            if(tick==0)prev=system;''')
    patch(',miss,onset"',',miss,onset,fired,leastRoom"')
    patch(',brakingAt));',',brakingAt,fired,leastRoom));')
    (dest/'PadDrive.cs').write_text(cs,encoding='utf8')
    data=[]
    for n,src in [('27','Final'),('30','Trim')]:
        for h in json.loads((BASE/src/'hulls.json').read_bytes())['hulls']:
            if h['id'].startswith(n+'_') and h['id'].endswith('_3'):
                h['specified']=False
                data.append(h)
    assert len(data)==4
    (dest/'hulls.json').write_text(json.dumps(dict(hulls=data)),encoding='utf8')
if __name__=='__main__':build(Path(sys.argv[1]))
