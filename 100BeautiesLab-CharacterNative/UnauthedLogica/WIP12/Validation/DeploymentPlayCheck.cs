using UnityEngine;
using UnityEditor;
using System;
using System.IO;
using System.Linq;
public static class DeploymentPlayCheck {
    const string Key="7274.Play";
    static GameObject[] robots;
    static int first;
    static float[] baseline, deployed;
    public static void Begin(){
        // Let the editor finish its startup callbacks before the Play domain reload.
        EditorApplication.delayCall += () => EditorApplication.delayCall += EnterAfterImport;
    }
    static void EnterAfterImport(){
        if(EditorApplication.isUpdating || EditorApplication.isCompiling){
            EditorApplication.delayCall += EnterAfterImport;
            return;
        }
        SessionState.SetBool(Key,true);
        // With domain reload disabled the initializer will not run again.
        Connect();
        EditorApplication.EnterPlaymode();
    }
    [InitializeOnLoadMethod] static void Connect(){
        EditorApplication.update-=Tick;
        if(SessionState.GetBool(Key,false))EditorApplication.update+=Tick;
    }
    static float Height(GameObject o, out float bottomMm){
        var mesh=new Mesh();
        float min=1000, max=-1000;
        foreach (var r in o.GetComponentsInChildren<SkinnedMeshRenderer>(true)){
            r.BakeMesh(mesh);
            foreach(var v in mesh.vertices){
                float y=r.transform.TransformPoint(v).y;
                min=Math.Min(min,y);max=Math.Max(max,y);
            }
        }
        UnityEngine.Object.Destroy(mesh);
        bottomMm=min*1000;
        return (max-min)*1000;
    }
    static string Tag(GameObject robot){
        const string suffix="-cycle(Clone)";
        if(!robot.name.EndsWith(suffix,StringComparison.Ordinal))throw new Exception(robot.name);
        return robot.name.Substring(0,robot.name.Length-suffix.Length);
    }
    // Preserve PLAYCHECK's three readings: height for normal, |Bay_L.x| for armored.
    static float Measure(GameObject robot, bool deployedPose=false){
        string tag=Tag(robot);
        float height=Height(robot,out float bottomMm);
        if(deployedPose)Check7274.CheckBottom(tag,bottomMm,.05f);
        if(!tag.EndsWith("-Armored",StringComparison.Ordinal))return height;
        float expected=Check7274.ExpectedHeight(tag);
        if(!(Mathf.Abs(height-expected)<.05f))
            throw new Exception($"{tag} expected {expected:F4} mm, measured {height:F4} mm");
        var bay=robot.GetComponentsInChildren<Transform>(true).Single(t=>t.name=="Bay_L");
        return Mathf.Abs(bay.position.x)*1000;
    }
    static void Tick(){
        if(!Application.isPlaying || EditorApplication.isCompiling) return;
        try{
            if(robots==null){
                Time.captureFramerate=24;
                robots=Directory.GetFiles("Assets/100BeautiesLab-CharacterVRM/7274Automata","*-cycle.prefab", SearchOption.AllDirectories).Select(path=>UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path))).ToArray();
                if(robots.Length!=26)throw new Exception("Missing prefabs");
                // F2 already moves the wheels of 181. Compare F1 and F205,
                // then let the normal driver run a full 204-frame interval.
                foreach(var robot in robots){
                    var driver=robot.GetComponent<AutomatonDeployment>();
                    if(!driver || !driver.autoCycle)throw new Exception(robot.name);
                    driver.Bind(driver.motion);
                    driver.Sample(0);
                }
                baseline=robots.Select(r=>Measure(r)).ToArray();
                first=Time.frameCount; return;
            }
            int f=Time.frameCount-first;
            if(f>90 && deployed==null)deployed=robots.Select(r=>Measure(r,true)).ToArray();
            if(f<204)return;
            Debug.Log("CYCLE frames " + f);
            int fails=0;
            for(int i=0;i<robots.Length;i++){
                var finish=Measure(robots[i]);
                var tag=Tag(robots[i]);
                bool ok=tag.EndsWith("-Armored",StringComparison.Ordinal)
                    ? Mathf.Abs(baseline[i]-102)<.05f && Mathf.Abs(deployed[i]-300)<.05f && Mathf.Abs(finish-102)<.05f
                    : baseline[i]>0 && baseline[i]<350 && Mathf.Abs(deployed[i]-Check7274.ExpectedHeight(tag))<.05f;
                ok &= Mathf.Abs(finish-baseline[i])<.05f;
                if(!ok)fails++;
                Debug.Log($"PLAYCHECK {robots[i].name} {baseline[i]:F3} {deployed[i]:F3} {finish:F3} {ok}");
            }
            Finish(fails==0?0:1);
        }catch(Exception e){Debug.LogException(e);Finish(1);}
    }
    static void Finish(int status){
        SessionState.EraseBool(Key);
        EditorApplication.update-=Tick;
        EditorApplication.Exit(status);
    }
}
