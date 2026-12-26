using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace UnauthedLogica.Editor
{
    // The preview owns its scene. No changes to the open scene, selection, or prefab assets.
    public sealed class AutomatonReview : EditorWindow
    {
        const string WindowTitle = "100BtysLabVRM";
        const string NumberRoot = "Assets/100BeautiesLab-CharacterVRM/NumberTales/Corefolder";
        static readonly string[] Series = { "アンオースドロジカ", "ナンバーテールズ" };
        const string UnitRoot = "Assets/100BeautiesLab-CharacterVRM/UnauthedLogica";
        string[] units;
        static readonly string[] Forms = { "通常・コア変形", "武装・内部コア" };
        [SerializeField] string unitId = "7274IS182";
        [SerializeField] int form;
        [SerializeField] float frame = 88f, yaw = 32f, pitch = 16f, zoom = 1f;
        [SerializeField] int series;
        [SerializeField] string numberPath;
        [SerializeField] int expression;
        [SerializeField] float strength = 1f;
        string[] numberPaths, numberLabels, expressionLabels;
        VRM.BlendShapeClip[] clips;
        GameObject model;
        string loadError;
        bool Numbers => series == 1;
        PreviewRenderUtility studio;
        AutomatonDeployment driver;
        bool playing;
        double last;
        Bounds bounds;
        float turnRadius, fullRadius;
        string loaded;
        string Tag => Numbers ? Path.GetFileNameWithoutExtension(numberPath) : unitId+(form==1 ? "-Armored" : "");
        static string PathFor(string tag)
        {
            string id = tag.EndsWith("-Armored") ? tag.Substring(0, tag.Length - 8) : tag;
            string family = id.StartsWith("7274IS") ? "7274Automatons" : "755IUAutomatons";
            return $"{UnitRoot}/{family}/{(tag == id ? "Normal" : "Armed")}/{id}/{tag}-cycle.prefab";
        }

        [MenuItem("Tools/" + WindowTitle + "/Review")]
        public static void Open()
        {
            GetWindow<AutomatonReview>(WindowTitle).Show();
        }

        void OnEnable()
        {
            // Keep the existing window type and script GUID so docked 7274 tabs migrate in place.
            titleContent = new GUIContent(WindowTitle);
            minSize = new Vector2(440, 390);
            RefreshNumbers();
        }

        void OnProjectChange()
        {
            RefreshNumbers();
            if (loadError != null) loaded = null;
            Repaint();
        }

        // <family>/<Normal|Armed>/<machine>: 7274Automatons/Normal/7274IS181, ...
        public static string[] FindUnits() => new[] { "7274Automatons", "755IUAutomatons" }
            .SelectMany(family => AssetDatabase.GetSubFolders($"{UnitRoot}/{family}/Normal"))
            .Select(Path.GetFileName)
            .OrderBy(name => name.StartsWith("7274IS") ? 0 : 1)
            .ThenBy(name => name.StartsWith("7274IS") && int.TryParse(name.Substring(6), out int n) ? n : 0)
            .ThenBy(name => name, StringComparer.Ordinal).ToArray();

        void RefreshNumbers()
        {
            units = FindUnits();
            if (!units.Contains(unitId)) unitId = units.FirstOrDefault();
            var guids = AssetDatabase.IsValidFolder(NumberRoot)
                ? AssetDatabase.FindAssets("t:Prefab", new[] { NumberRoot })
                : Array.Empty<string>();
            var entries = guids.Select(AssetDatabase.GUIDToAssetPath)
                .Where(path => path.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase)
                    && File.Exists(Path.ChangeExtension(path, ".vrm")))
                .Select(path =>
                {
                    var parts = path.Substring(NumberRoot.Length + 1).Split('/');
                    const string prefix = "Corefolder-";
                    int number = -1;
                    if (parts[0].StartsWith(prefix, StringComparison.OrdinalIgnoreCase)
                        && int.TryParse(parts[0].Substring(prefix.Length), out int id)) number = id;
                    string version = parts.Length > 2 ? parts[1] : "";
                    return (path, number, version);
                })
                .Where(e => e.number >= 0)
                .OrderBy(e => e.number).ThenBy(e => e.version, StringComparer.Ordinal)
                .ToArray();
            numberPaths = entries.Select(e => e.path).ToArray();
            numberLabels = entries.Select(e => $"#{e.number}" +
                (e.version == "" ? "" : "   ·   " + e.version)).ToArray();
            if (!numberPaths.Contains(numberPath))
            {
                numberPath = numberPaths.FirstOrDefault();
                expression = 0;
            }
        }

        static AutomatonDeployment Spawn(PreviewRenderUtility view, string tag)
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(PathFor(tag));
            if (!asset) throw new InvalidOperationException("Missing prefab "+tag);
            var instance = view.InstantiatePrefabInScene(asset);
            var d = instance.GetComponent<AutomatonDeployment>();
            // Armed prefabs play through ArmedMotion. The preview only samples their core tray clip.
            if (d) d.Bind(d.motion);
            else (d = instance.AddComponent<AutomatonDeployment>()).Bind(instance.GetComponent<ArmedMotion>().tray);
            foreach (var r in instance.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                r.updateWhenOffscreen = true;
            return d;
        }

        static Bounds Measure(AutomatonDeployment d, float f)
        {
            d.Sample(f-1);
            return Measure(d.gameObject);
        }

        static Bounds Measure(GameObject instance, List<Vector3> points = null)
        {
            Bounds b = default;
            bool first = true;
            var mesh = new Mesh();
            try
            {
                foreach (var r in instance.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    r.BakeMesh(mesh);
                    if (mesh.vertexCount > 0)
                    {
                        if (points != null)
                        {
                            var toWorld = r.transform.localToWorldMatrix;
                            foreach (var vertex in mesh.vertices) points.Add(toWorld.MultiplyPoint3x4(vertex));
                        }
                        mesh.RecalculateBounds();
                        var local = mesh.bounds;
                        for (int i=0; i<8; ++i)
                        {
                            var point = r.transform.TransformPoint(new Vector3(
                                (i&1)==0 ? local.min.x : local.max.x,
                                (i&2)==0 ? local.min.y : local.max.y,
                                (i&4)==0 ? local.min.z : local.max.z));
                            if (first) { b = new Bounds(point, Vector3.zero); first = false; }
                            else b.Encapsulate(point);
                        }
                    }
                }
            }
            finally { DestroyImmediate(mesh); }
            if (first) throw new InvalidOperationException("No skinned geometry");
            return b;
        }

        public static string Inspect(string tag)
        {
            var view = new PreviewRenderUtility();
            try
            {
                var d = Spawn(view, tag);
                var a = d.GetComponentInChildren<Animator>().avatar;
                var idle = Measure(d, 1);
                var open = Measure(d, 88);
                var closed = Measure(d, 205);
                var mats = d.GetComponentsInChildren<Renderer>(true).SelectMany(x=>x.sharedMaterials).Distinct().ToList();
                if (!a || !a.isHuman || !a.isValid || mats.Count==0 ||
                    mats.Any(m=>!m || !m.shader || !m.shader.isSupported || m.shader.name.Contains("ErrorShader")) ||
                    (idle.size-closed.size).magnitude>.00001f || (idle.center-closed.center).magnitude>.00001f)
                    throw new InvalidOperationException("Check avatar, material or closure "+tag);
                return $"{tag} {idle.size.y*1000:F3} {open.size.y*1000:F3} {closed.size.y*1000:F3} mm | {mats.Count} materials";
            }
            finally { view.Cleanup(); }
        }

        void OnDisable() => ReleasePreview();

        void ReleasePreview()
        {
            studio?.Cleanup();
            studio = null;
            model = null;
            loaded = loadError = null;
            driver = null;
            clips = null;
            playing = false;
        }

        void LoadNumber()
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(numberPath);
            if (!prefab) throw new InvalidOperationException("Prefab が見つかりません。");
            model = studio.InstantiatePrefabInScene(prefab);
            var skins = model.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            if (skins.Length == 0 || skins.Any(r => !r.sharedMesh || r.sharedMaterials.Any(m => !m)))
                throw new InvalidOperationException("メッシュまたは材質が不足しています。scripts/restore-numbertales-assets.ps1 を確認してください。");
            foreach (var r in skins) r.updateWhenOffscreen = true;

            var proxy = model.GetComponent<VRM.VRMBlendShapeProxy>();
            clips = proxy && proxy.BlendShapeAvatar
                ? proxy.BlendShapeAvatar.Clips.Where(c => c && c.Values.Length > 0).ToArray()
                : Array.Empty<VRM.BlendShapeClip>();
            expressionLabels = new[] { "通常" }.Concat(clips.Select(c => c.BlendShapeName)).ToArray();
            expression = Mathf.Clamp(expression, 0, clips.Length);
            SetExpression(expression, strength);
        }

        // Only the preview instance receives the mesh weights. Never edit shared materials.
        void SetExpression(int index, float amount)
        {
            if (index == 0) return;
            var clip = clips[index - 1];
            if (clip.IsBinary) amount = amount >= .5f ? 1 : 0;
            foreach (var binding in clip.Values)
            {
                var node = model.transform.Find(binding.RelativePath);
                var skin = node ? node.GetComponent<SkinnedMeshRenderer>() : null;
                if (skin && binding.Index >= 0 && binding.Index < skin.sharedMesh.blendShapeCount)
                    skin.SetBlendShapeWeight(binding.Index, amount * binding.Weight);
            }
        }

        void Load()
        {
            ReleasePreview();
            try
            {
                studio = new PreviewRenderUtility();
                if (Numbers) LoadNumber();
                else
                {
                    driver = Spawn(studio, Tag);
                    model = driver.gameObject;
                }
                studio.camera.orthographic = true;
                studio.camera.nearClipPlane = .01f;
                studio.camera.farClipPlane = 20;
                studio.camera.clearFlags = CameraClearFlags.SolidColor;
                studio.camera.backgroundColor = new Color(.22f,.275f,.33f);
                studio.ambientColor = new Color(.50f,.54f,.60f);
                studio.lights[0].transform.rotation = Quaternion.Euler(42,150,0);
                studio.lights[0].intensity = 1.18f;
                studio.lights[1].transform.rotation = Quaternion.Euler(18,-42,0);
                studio.lights[1].intensity = .84f;
                Fit();
            }
            catch (Exception ex)
            {
                ReleasePreview();
                loadError = ex.Message;
            }
            loaded = Numbers ? numberPath : Tag;
        }

        void Fit()
        {
            zoom = 1;
            if (Numbers)
            {
                // The tail tips can lie outside both axis-aligned widths during a turn.
                var points = new List<Vector3>();
                bounds = Measure(model, points);
                turnRadius = fullRadius = 0;
                foreach (var point in points)
                {
                    var delta = point - bounds.center;
                    fullRadius = Mathf.Max(fullRadius, delta.sqrMagnitude);
                    turnRadius = Mathf.Max(turnRadius, delta.x * delta.x + delta.z * delta.z);
                }
                fullRadius = Mathf.Sqrt(fullRadius);
                turnRadius = Mathf.Sqrt(turnRadius);
                return;
            }
            bounds = Measure(driver, frame);
            if (playing)
                foreach (int f in new[]{1,42,62,88}) bounds.Encapsulate(Measure(driver,f));
        }

        void Seek(float f)
        {
            playing = false;
            frame = f;
            Fit();
        }
        void Update()
        {
            if (!playing || !model) return;
            var now = EditorApplication.timeSinceStartup;
            float elapsed = (float)(now-last);
            if (Numbers) yaw = Mathf.Repeat(yaw + elapsed * 30, 360);
            else frame = 1+Mathf.Repeat(frame-1+elapsed*24,204);
            last = now;
            Repaint();
        }

        void PositionCamera(Rect area)
        {
            var cam = studio.camera;
            var rot = Quaternion.Euler(pitch,180f+yaw,0);
            cam.transform.SetPositionAndRotation(bounds.center-rot*Vector3.forward*4f,rot);
            if (Numbers)
            {
                float angle = Mathf.Abs(pitch) * Mathf.Deg2Rad;
                float height = bounds.extents.y * Mathf.Cos(angle) + turnRadius * Mathf.Sin(angle);
                cam.orthographicSize = 1.08f * zoom * Mathf.Max(turnRadius * area.height / area.width,
                    Mathf.Min(height, fullRadius));
                return;
            }
            float width = Mathf.Max(bounds.size.x,bounds.size.z);
            cam.orthographicSize = .66f*zoom*Mathf.Max(width*area.height/area.width, width, bounds.size.y);
        }

        Texture2D RenderShot(int size)
        {
            if (driver) driver.Sample(frame-1);
            var area = new Rect(0,0,size,size);
            studio.BeginStaticPreview(area);
            PositionCamera(area);
            studio.Render(true);
            return studio.EndStaticPreview();
        }

        void Capture()
        {
            playing = false;
            var suffix = Numbers ? expressionLabels[expression] : "F"+Mathf.RoundToInt(frame);
            var dest = EditorUtility.SaveFilePanel("PNG", "", Tag+"-"+suffix, "png");
            if (string.IsNullOrEmpty(dest)) return;
            var shot = RenderShot(1440);
            try { File.WriteAllBytes(dest, shot.EncodeToPNG()); }
            finally { DestroyImmediate(shot); }
        }

        void DrawNumberSelector()
        {
            using (new EditorGUILayout.HorizontalScope(EditorStyles.toolbar))
            {
                GUILayout.Label("コアフォルダ", GUILayout.Width(88));
                int index = Array.IndexOf(numberPaths, numberPath);
                if (GUILayout.Button("前", EditorStyles.toolbarButton, GUILayout.Width(32)))
                    index = (index + numberPaths.Length - 1) % numberPaths.Length;
                index = EditorGUILayout.Popup(index, numberLabels, EditorStyles.toolbarPopup);
                if (GUILayout.Button("次", EditorStyles.toolbarButton, GUILayout.Width(32)))
                    index = (index + 1) % numberPaths.Length;
                if (numberPath != numberPaths[index])
                {
                    numberPath = numberPaths[index];
                    expression = 0;
                    strength = 1;
                }
            }
        }

        void DrawNumberControls()
        {
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button(playing ? "回転停止" : "自動回転"))
                {
                    playing = !playing;
                    last = EditorApplication.timeSinceStartup;
                }
                if (GUILayout.Button("正面")) SetView(0, 0);
                if (GUILayout.Button("側面")) SetView(90, 0);
                if (GUILayout.Button("背面")) SetView(180, 0);
                if (GUILayout.Button("上面")) SetView(0, 90);
                if (GUILayout.Button("斜め")) SetView(32, 16);
                if (GUILayout.Button("全体")) Fit();
                if (GUILayout.Button("PNG", GUILayout.Width(46))) Capture();
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                GUILayout.Label("表情", GUILayout.Width(34));
                EditorGUI.BeginChangeCheck();
                int next = EditorGUILayout.Popup(expression, expressionLabels, GUILayout.Width(116));
                using (new EditorGUI.DisabledScope(next == 0))
                    strength = EditorGUILayout.Slider(strength, 0, 1);
                if (EditorGUI.EndChangeCheck())
                {
                    SetExpression(expression, 0);
                    expression = next;
                    SetExpression(expression, strength);
                    Repaint();
                }
            }
            EditorGUILayout.LabelField(Tag+"    /    ドラッグで回転・ホイールで拡大");
        }

        void SetView(float angle, float elevation)
        {
            playing = false;
            yaw = angle;
            pitch = elevation;
            Repaint();
        }

        void OnGUI()
        {
            int next = GUILayout.Toolbar(series, Series, EditorStyles.toolbarButton);
            if (next != series)
            {
                series = next;
                SetView(Numbers ? 0 : 32, Numbers ? 0 : 16);
            }
            if (Numbers)
            {
                if (numberPaths.Length == 0)
                {
                    if (studio != null) ReleasePreview();
                    EditorGUILayout.HelpBox("ナンバーテールズの VRM と同名の Prefab がありません。", MessageType.Info);
                    return;
                }
                DrawNumberSelector();
            }
            else
            {
                using (new EditorGUILayout.HorizontalScope(EditorStyles.toolbar))
                {
                    unitId = units[EditorGUILayout.Popup(Array.IndexOf(units, unitId), units,
                        EditorStyles.toolbarPopup, GUILayout.Width(110))];
                    form = GUILayout.Toolbar(form, Forms, EditorStyles.toolbarButton);
                }
            }
            if (loaded != (Numbers ? numberPath : Tag) || (!model && loadError == null)) Load();
            if (loadError != null)
            {
                EditorGUILayout.HelpBox(Tag + "   " + loadError, MessageType.Warning);
                if (GUILayout.Button("再読み込み")) { RefreshNumbers(); loaded = null; }
                return;
            }
            var area = GUILayoutUtility.GetRect(1,1,GUILayout.ExpandWidth(true),GUILayout.ExpandHeight(true));
            var e = Event.current;
            if (area.Contains(e.mousePosition))
            {
                if (e.type==EventType.MouseDrag && e.button==0)
                {
                    if (Numbers) playing = false;
                    yaw += e.delta.x*.55f;
                    pitch = Mathf.Clamp(pitch+e.delta.y*.45f,-89,90);
                    e.Use(); Repaint();
                }
                if (e.type==EventType.ScrollWheel)
                {
                    zoom = Mathf.Clamp(zoom*Mathf.Exp(e.delta.y*.05f),.22f,3);
                    e.Use(); Repaint();
                }
            }
            if (e.type==EventType.Repaint && area.width>1 && area.height>1)
            {
                if (driver) driver.Sample(frame-1);
                studio.BeginPreview(area, GUIStyle.none);
                PositionCamera(area);
                studio.Render(true);
                GUI.DrawTexture(area,studio.EndPreview(),ScaleMode.StretchToFill,false);
            }
            if (Numbers) DrawNumberControls();
            else DrawAutomatonControls();
        }

        void DrawAutomatonControls()
        {
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button(playing?"停止":"再生")) { playing=!playing; last=EditorApplication.timeSinceStartup; Fit(); }
                foreach (int f in new[]{1,42,62,88,205}) if (GUILayout.Button("F"+f)) Seek(f);
                if (GUILayout.Button("正面")) { yaw=pitch=0; }
                if (GUILayout.Button("上面")) { yaw=0; pitch=90; }
                if (GUILayout.Button("斜め")) { yaw=32; pitch=16; }
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("−1",GUILayout.Width(34))) Seek(Mathf.Max(1, Mathf.Round(frame)-1));
                EditorGUI.BeginChangeCheck();
                float v = EditorGUILayout.Slider(frame,1,205);
                if (EditorGUI.EndChangeCheck()) Seek(v);
                if (GUILayout.Button("+1",GUILayout.Width(34))) Seek(Mathf.Min(205, Mathf.Round(frame)+1));
                if (GUILayout.Button("PNG",GUILayout.Width(46))) Capture();
            }
            EditorGUILayout.LabelField(Tag+"    /    24 fps    /    ドラッグで回転・ホイールで拡大");
        }
    }
}
