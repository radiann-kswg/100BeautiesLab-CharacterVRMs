#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;

// Upload a rigid vertex once. Each pose adds only the world-Y row per joint.
sealed class ContactFloor : IDisposable
{
    readonly ComputeShader shader;
    readonly int kernel,count;
    readonly ComputeBuffer points,planes,result;
    readonly Transform[] joints;
    readonly Vector4[] rows;
    readonly int[] heights;
    int next;
    public ContactFloor(SkinnedMeshRenderer[] renderers,Transform[] bones,int samples){
        joints=bones;
        var map=new Dictionary<Transform,int>();
        for(int i=0;i<bones.Length;i++)map.Add(bones[i],i);
        var data=new List<Vector4>();
        foreach(var r in renderers){
            var mesh=r.sharedMesh;
            var w=mesh.boneWeights;var m=mesh.bindposes;
            var targets=r.bones;var v=mesh.vertices;
            if(w.Length!=v.Length)throw new Exception("Missing skin "+mesh.name);
            for(int i=0;i<v.Length;i++){
                if(Mathf.Abs(w[i].weight0-1)>1e-5f||w[i].weight1!=0)throw new Exception("Non-rigid skin");
                int b=w[i].boneIndex0;
                var p=m[b].MultiplyPoint3x4(v[i]);
                data.Add(new Vector4(p.x,p.y,p.z,map[targets[b]]));
            }
        }
        count=data.Count;
        rows=new Vector4[bones.Length*samples];
        heights=new int[samples];
        points=new ComputeBuffer(count,16);points.SetData(data);
        planes=new ComputeBuffer(rows.Length,16);
        result=new ComputeBuffer(samples,4);
        shader=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/ContactFloor.compute");
        kernel=shader.FindKernel("Floor");
    }
    public void Sample(int slot){
        if(slot!=next++)throw new Exception("Non-sequential pose "+slot);
        int start=slot*joints.Length;
        for(int i=0;i<joints.Length;i++)rows[start+i]=joints[i].localToWorldMatrix.GetRow(1);
    }
    public float[] Read(){
        if(next!=heights.Length)throw new Exception("Incomplete GPU sequence");
        planes.SetData(rows);
        Array.Fill(heights,int.MaxValue);
        result.SetData(heights);
        shader.SetBuffer(kernel,"points",points);
        shader.SetBuffer(kernel,"rows",planes);
        shader.SetBuffer(kernel,"lowest",result);
        shader.SetInt("count",count);
        shader.SetInt("bones",joints.Length);
        shader.Dispatch(kernel,(count+127)/128,next,1);
        result.GetData(heights);
        if(Array.Exists(heights,x=>Math.Abs(x)>=2000000000))throw new Exception("Missing GPU sample");
        return Array.ConvertAll(heights,x=>x*.00001f);
    }
    public void Dispose(){points.Dispose();planes.Dispose();result.Dispose();}
}
#endif
