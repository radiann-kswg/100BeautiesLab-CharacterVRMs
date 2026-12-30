"""Sample the r12 dock and a separate normal clip. Time in seconds, glTF axes in metres."""
from pathlib import Path
import csv,io,json,math

HERE=Path(__file__).resolve().parent
FPS=24
HOLD=300
ACTIVE=204
END=600+ACTIVE


def sample(seconds):
    """Apply dock_time even during the hold. Draw exactly one representation of the payload."""
    if not math.isfinite(seconds):raise ValueError(seconds)
    f=max(0.,min(seconds*FPS,END))
    normal=HOLD<=f<=HOLD+ACTIVE
    dock=min(f,HOLD) if f<=HOLD+ACTIVE else f-ACTIVE
    return dict(dock_time=dock/FPS,normal_time=(f-HOLD)/FPS if normal else 0.,
                draw_closed=not normal,draw_normal=normal)


def timeline(k,center):
    """center is the stopped world-space center in X,right / Y,aft / Z,up millimetres."""
    assert abs(center[2]-174.7)<.001
    offset=[float(center[0]*.001),float((center[2]-174.7)*.001),float(-center[1]*.001)]
    rows=[]
    for f in range(END+1):
        state=sample(f/FPS)
        assert state['draw_normal']!=state['draw_closed']
        rows.append([f,round(state['dock_time']*FPS),round(state['normal_time']*FPS),
                     int(state['draw_closed']),int(state['draw_normal']),*offset])
    assert [r[1:5] for r in (rows[0],rows[300],rows[402],rows[504],rows[-1])]==[
        [0,0,1,0],[300,0,0,1],[300,102,0,1],[300,204,0,1],[600,0,1,0]]
    assert all(a[1]+b[1]==600 and (not a[4] or a[2]+b[2]==204) for a,b in zip(rows,rows[::-1]))
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow(['frame','dock_frame','normal_frame','draw_transfer_core','draw_normal','normal_glTF_X_m','normal_glTF_Y_m','normal_glTF_Z_m'])
    table.writerows(rows)
    return buf.getvalue()

