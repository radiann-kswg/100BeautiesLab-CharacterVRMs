#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;

sealed class FleetFloor : IDisposable
{
    readonly ComputeShader shader;
    readonly int kernel, count;
    readonly ComputeBuffer points, planes, result;
    readonly Transform[] bones;
    readonly Vector4[] rows;
    readonly int[] heights=new int[817];
    public FleetFloor(SkinnedMeshRenderer[] renderers,Transform[] joints){
        bones=joints;
        var map=new Dictionary<Transform,int>();
        for(int i=0;i<bones.Length;i++)map.Add(bones[i],i);
        var data=new List<Vector4>();
        foreach(var r in renderers){
            var m=r.sharedMesh;
            var weights=m.boneWeights;var matrices=m.bindposes;
            var targets=r.bones;var v=m.vertices;
            if(weights.Length!=v.Length)throw new Exception("Not skinned "+m.name);
            for(int i=0;i<v.Length;i++){
                var w=weights[i];
                if(Mathf.Abs(w.weight0-1)>1e-5f || w.weight1!=0)throw new Exception("Non-rigid "+m.name);
                var p=matrices[w.boneIndex0].MultiplyPoint3x4(v[i]);
                data.Add(new Vector4(p.x,p.y,p.z,map[targets[w.boneIndex0]]));
            }
        }
        count=data.Count;
        rows=new Vector4[bones.Length];
        Array.Fill(heights,int.MaxValue);
        points=new ComputeBuffer(count,16);points.SetData(data);
        planes=new ComputeBuffer(bones.Length,16);
        result=new ComputeBuffer(heights.Length,4);result.SetData(heights);
        shader=AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/FleetFloor.compute");
        kernel=shader.FindKernel("Floor");
    }
    public void Sample(int slot){
        for(int i=0;i<bones.Length;i++)rows[i]=bones[i].localToWorldMatrix.GetRow(1);
        planes.SetData(rows);
        shader.SetBuffer(kernel,"locations",points);
        shader.SetBuffer(kernel,"worldY",planes);
        shader.SetBuffer(kernel,"lows",result);
        shader.SetInt("frameSlot",slot);shader.SetInt("total",count);
        shader.Dispatch(kernel,(count+127)/128,1,1);
    }
    public float[] Read(){
        result.GetData(heights);
        if(Array.Exists(heights,x=>x>=2000000000))throw new Exception("Missing GPU frame");
        return Array.ConvertAll(heights,x=>x*.00001f);
    }
    public void Dispose(){points.Release();planes.Release();result.Release();}
}
#endif
