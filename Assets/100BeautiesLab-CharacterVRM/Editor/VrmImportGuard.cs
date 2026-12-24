using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace HundredBeautiesLab.Editor
{
    // Library を作り直した直後は、シェーダーの用意より先に VRM が読まれて
    // 「Value cannot be null. Parameter name: Shader」で取り込みに失敗することがある。
    // 失敗した VRM は Prefab から見ると参照切れになるので、エディターの起動ごとに読み直す。
    [InitializeOnLoad]
    static class VrmImportGuard
    {
        const string Root = "Assets/100BeautiesLab-CharacterVRM";
        const string TriesKey = "100BeautiesLab.VrmImportGuard.tries";
        const int MaxTries = 3;

        static VrmImportGuard()
        {
            if (SessionState.GetInt(TriesKey, 0) < MaxTries) EditorApplication.delayCall += Check;
        }

        static void Check()
        {
            if (EditorApplication.isCompiling || EditorApplication.isUpdating)
            {
                EditorApplication.delayCall += Check;
                return;
            }
            if (Failed().Length == 0)
            {
                SessionState.SetInt(TriesKey, MaxTries);
                return;
            }
            SessionState.SetInt(TriesKey, SessionState.GetInt(TriesKey, 0) + 1);
            Reimport();
        }

        [MenuItem("Tools/100BeautiesLab/Reimport Failed VRMs")]
        static void ReimportFromMenu()
        {
            if (Reimport() == 0) Debug.Log("取り込みに失敗している VRM はありません。");
        }

        static string[] Failed()
        {
            if (!Directory.Exists(Root)) return new string[0];
            return Directory.GetFiles(Root, "*.vrm", SearchOption.AllDirectories)
                .Select(path => path.Replace('\\', '/'))
                .Where(path => AssetDatabase.GetMainAssetTypeAtPath(path) != typeof(GameObject))
                .ToArray();
        }

        static int Reimport()
        {
            var failed = Failed();
            if (failed.Length == 0) return 0;
            foreach (var path in failed) AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
            int left = Failed().Length;
            string message = $"取り込みに失敗していた VRM {failed.Length} 個を読み直しました（残り {left} 個）。";
            if (left == 0) Debug.Log(message);
            else Debug.LogWarning(message + " Tools > 100BeautiesLab > Reimport Failed VRMs でもう一度試せます。");
            return failed.Length;
        }
    }
}
