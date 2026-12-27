using System;
using UnityEngine;

// Closed assembly, geometric support only. Use instead of CoreRest at its low stop.
// Bind before lowering, while still at the original dock. Sample(0..1) is one cycle.
public sealed class CoreRock : MonoBehaviour
{
    [Serializable] sealed class Table {
        public string model;
        public float azimuth;
        public int degrees;
        public float[] heightMm,alongMm;
    }
    Table data;
    Vector3 origin, direction, axis;
    Quaternion rotation;
    public void Bind(TextAsset table){
        data=JsonUtility.FromJson<Table>(table.text);
        if(data.degrees<1 || data.heightMm.Length!=40*data.degrees+1 ||
           data.heightMm.Length!=data.alongMm.Length)
            throw new ArgumentException("Check the matching closed-core rolling table");
        origin=transform.position;
        rotation=transform.rotation;
        float phi=data.azimuth*Mathf.Deg2Rad;
        direction=new Vector3(-Mathf.Sin(phi),0,Mathf.Cos(phi));
        axis=Vector3.Cross(Vector3.up,direction);
    }
    public void Sample(float progress){
        float f=Mathf.Clamp01(progress);
        float a=f==1?0:Mathf.Sin(2*Mathf.PI*f)*data.degrees;
        float k=Mathf.Clamp(20*(a+data.degrees),0,data.heightMm.Length-1);
        int i=Mathf.Min((int)k,data.heightMm.Length-2);
        float height=Mathf.Lerp(data.heightMm[i],data.heightMm[i+1],k-i);
        float distance=Mathf.Lerp(data.alongMm[i],data.alongMm[i+1],k-i);
        Quaternion q=Quaternion.AngleAxis(a,axis);
        Vector3 shift=direction*distance+Vector3.up*height-q*(174.7f*Vector3.up);
        transform.SetPositionAndRotation(origin+rotation*(shift*.001f),rotation*q);
    }
}
