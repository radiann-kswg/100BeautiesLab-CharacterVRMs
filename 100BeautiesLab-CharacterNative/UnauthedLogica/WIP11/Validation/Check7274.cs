using System;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEditor;
using System.Collections.Generic;
public class Check7274
{
    // Physical spans in mm from Height_cm by about_EN. Exclude hover clearance.
    static readonly Dictionary<string,(float normal, float armored)> Heights = new()
    {
        ["7274IS00"] = (740, 1450),
        ["7274IS05"] = (780, 1500),
        ["7274IS06"] = (740, 1460),
        ["7274IS07"] = (770, 1470),
        ["7274IS11"] = (730, 1430),
        ["7274IS14"] = (740, 1450),
        ["7274IS20"] = (760, 1500),
        ["7274IS27"] = (744, 1480),
        ["7274IS30"] = (760, 1500),
        ["7274IS112"] = (620, 1420),
        ["7274IS181"] = (580, 1500),
        ["7274IS182"] = (520, 1380),
        ["7274IS273"] = (630, 1530),
    };

    internal static float ExpectedHeight(string tag)
    {
        const string suffix = "-Armored";
        bool armored = tag.EndsWith(suffix, StringComparison.Ordinal);
        string id = armored ? tag.Substring(0, tag.Length-suffix.Length) : tag;
        var pair = Heights[id];
        return armored ? pair.armored : pair.normal;
    }

    internal static void CheckBottom(string tag, float bottomMm, float toleranceMm)
    {
        float expected = tag=="7274IS27" ? 16f : tag=="7274IS27-Armored" ? 60f : 0f;
        if(!(Mathf.Abs(bottomMm-expected)<=toleranceMm))
            throw new Exception($"{tag} bottom expected {expected:F4} mm, measured {bottomMm:F4} mm");
    }

    public static void Run()
    {
        int count = 0;
        const string folder="Assets/100BeautiesLab-CharacterVRM/7274Automata";
        const string parent="Assets/100BeautiesLab-CharacterVRM";
        if(!AssetDatabase.IsValidFolder(parent))AssetDatabase.CreateFolder("Assets","100BeautiesLab-CharacterVRM");
        if(!AssetDatabase.IsValidFolder(folder))AssetDatabase.CreateFolder(parent,"7274Automata");
        foreach(var path in Directory.GetFiles("Assets","7274IS*").Where(p=>!p.EndsWith(".meta")).Concat(new[]{"Assets/AutomatonDeployment.cs"})){
            if(!File.Exists(path))continue;
            var err=AssetDatabase.MoveAsset(path.Replace('\\','/'),folder+"/"+Path.GetFileName(path));
            if(err!="")throw new Exception(err);
        }
        AssetDatabase.Refresh();
        foreach (string file in Directory.GetFiles(folder,"7274IS*-WIP.vrm"))
        {
            string tag = Path.GetFileNameWithoutExtension(file).Replace("-WIP","");
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(file);
            var root=(GameObject)PrefabUtility.InstantiatePrefab(prefab);
            var avatar=root.GetComponentInChildren<Animator>().avatar;
            var driver=root.AddComponent<AutomatonDeployment>();
            driver.Bind(AssetDatabase.LoadAssetAtPath<TextAsset>(folder+"/"+tag+"-motion.json"));
            driver.autoCycle=true;
            EditorUtility.SetDirty(driver);
            PrefabUtility.SaveAsPrefabAsset(root,folder+"/"+tag+"-cycle.prefab");
            var renderers=root.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            var meshes=renderers.Select(r=>new Mesh()).ToArray();
            Vector3[] first=null;
            float height=0, core=0, err=0, scale=0;
            for (int f=0; f<=408; f++){
                driver.Sample(f*.5f);
                foreach(var t in root.GetComponentsInChildren<Transform>(true))
                    scale=Mathf.Max(scale,(t.lossyScale-Vector3.one).magnitude);
                if(f!=0 && f!=174 && f!=408) continue;
                var pts=renderers.SelectMany((r,i)=>{
                    r.BakeMesh(meshes[i]);return meshes[i].vertices.Select(v=>r.transform.TransformPoint(v));}).ToArray();
                float minY=pts.Min(p=>p.y);
                float span=(pts.Max(p=>p.y)-minY)*1000;
                if(f==0){first=pts;core=span;}
                if(f==174){
                    height=span;
                    CheckBottom(tag,minY*1000,.01f);
                }
                if(f==408)err=first.Zip(pts,(p,q)=>(p-q).magnitude*1000).Max();
            }
            Debug.Log($"RIGTEST {tag} valid={avatar.isValid} human={avatar.isHuman} meshes={meshes.Length} coreHeight={core:F4} height={height:F4} err={err:F6} scaleError={scale:F7}");
            float expected = ExpectedHeight(tag);
            bool closed = tag.EndsWith("-Armored", StringComparison.Ordinal)
                ? Mathf.Abs(core-expected)<.01f && Mathf.Abs(height-core)<.01f
                : core>0 && core<350;
            if(!avatar.isValid || !avatar.isHuman || err>.01 || scale>1e-5 ||
               !closed || !(Mathf.Abs(height-expected)<.01f))
                throw new Exception($"{tag} expected {expected:F4} mm, measured {height:F4} mm");
            foreach(var m in meshes) UnityEngine.Object.DestroyImmediate(m);
            UnityEngine.Object.DestroyImmediate(root);
            count++;
        }
        if(count!=26) throw new Exception("Missing rigs");
        AssetDatabase.SaveAssets();
        AssetDatabase.ExportPackage(folder,Path.GetFullPath("7274Automata-WIP.unitypackage"),ExportPackageOptions.Recurse);
    }
}
