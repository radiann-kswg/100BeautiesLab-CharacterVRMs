using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UniGLTF;
using UnityEditor;
using UnityEditor.IMGUI.Controls;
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
        string[] units, motionNames;
        string[] paths;
        [SerializeField] int motionIndex;
        static readonly string[] Forms = { "通常・コア変形", "武装・内部コア", "合体" };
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
        Motion motion;
        bool playing;
        double last;
        Bounds bounds;
        float turnRadius, fullRadius;
        string loaded;
        const float Fps = 24f;
        int LastFrame => motion != null ? 1 + Mathf.RoundToInt(motion.Length * Fps) : 1;
        string SelectedPath => Numbers ? numberPath : unitPath;
        [SerializeField] string unitPath;
        string Tag => Path.GetFileNameWithoutExtension(SelectedPath);

        [MenuItem("Tools/" + WindowTitle + "/Review")]
        public static void Open()
        {
            GetWindow<AutomatonReview>(WindowTitle).Show();
        }

        void OnEnable()
        {
            // Keep the existing window type and script GUID so docked 7274 tabs migrate in place.
            titleContent = new GUIContent(WindowTitle);
            minSize = new Vector2(500, 390);
            RefreshCatalog();
        }

        void OnProjectChange()
        {
            RefreshCatalog();
            loaded = null;
            Repaint();
        }

        // Include machines that have only a VRM, as well as those with a training prefab.
        static int FormOf(string path) => path.Contains("/Docked/") ? 2 : path.Contains("/Armed/") ? 1 : 0;
        static string UnitOf(string path) => Path.GetFileName(Path.GetDirectoryName(path));

        void RefreshCatalog()
        {
            paths = AssetDatabase.IsValidFolder(UnitRoot)
                ? AssetDatabase.FindAssets("", new[] { UnitRoot }).Select(AssetDatabase.GUIDToAssetPath)
                    .Where(path => path.EndsWith(".vrm", StringComparison.OrdinalIgnoreCase))
                    .OrderBy(path => UnitOf(path), Comparer<string>.Create(EditorUtility.NaturalCompare))
                    .ThenBy(path => path, StringComparer.Ordinal).ToArray()
                : Array.Empty<string>();
            units = paths.Select(UnitOf).Distinct().ToArray();
            if (!units.Contains(unitId)) unitId = units.FirstOrDefault();
            SelectForm(form);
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
            numberLabels = entries.Select(e => NumberLabel(e.number) +
                (e.version == "" ? "" : "   ·   " + e.version)).ToArray();
            if (!numberPaths.Contains(numberPath))
            {
                numberPath = numberPaths.FirstOrDefault();
                expression = 0;
            }
        }

        void SelectForm(int preferred)
        {
            string selected = paths.FirstOrDefault(p => UnitOf(p) == unitId && FormOf(p) == preferred)
                ?? paths.FirstOrDefault(p => UnitOf(p) == unitId);
            if (unitPath != selected) motionIndex = 0;
            unitPath = selected;
            if (selected != null) form = FormOf(selected);
        }

        static string PathFor(string tag)
        {
            string id = tag.EndsWith("-Armored") ? tag.Substring(0, tag.Length - 8) : tag;
            string family = id.StartsWith("7274IS") ? "7274Automatons" :
                id.StartsWith("72TS") ? "72TSAutomatons" : "755IUAutomatons";
            return $"{UnitRoot}/{family}/{(tag == id ? "Normal" : "Armed")}/{id}/{tag}-cycle.prefab";
        }

        // <family>/<Normal|Armed>/<machine>: 7274Automatons/Normal/7274IS181, ...
        public static string[] FindUnits() => new[] { "7274Automatons", "755IUAutomatons" }
            .SelectMany(family => AssetDatabase.GetSubFolders($"{UnitRoot}/{family}/Normal"))
            .Select(Path.GetFileName)
            .OrderBy(name => name.StartsWith("7274IS") ? 0 : 1)
            .ThenBy(name => name.StartsWith("7274IS") && int.TryParse(name.Substring(6), out int n) ? n : 0)
            .ThenBy(name => name, StringComparer.Ordinal).ToArray();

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

        void LoadAutomaton()
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(unitPath);
            if (!asset) throw new InvalidOperationException("VRM が未取込です。Unity のインポート結果を確認してください。");

            using var data = new AutoGltfFileParser(unitPath).Parse();
            var animations = data.GLTF.animations;
            var names = animations?.Select((a, i) => string.IsNullOrEmpty(a.name) ? $"動作 {i + 1}" : a.name)
                .ToList() ?? new List<string>();

            // The training driver accepts 205-frame clips. Docking uses the VRM tracks.
            string tag = unitId + (form == 1 ? "-Armored" : "");
            int prefabIndex = names.Count;
            if (form != 2 && File.Exists(PathFor(tag))) names.Add("制作版 Prefab");
            motionNames = names.ToArray();
            motionIndex = Mathf.Clamp(motionIndex, 0, Mathf.Max(0, names.Count - 1));
            if (motionIndex == prefabIndex && prefabIndex < names.Count)
            {
                var driver = Spawn(studio, tag);
                model = driver.gameObject;
                motion = new Motion(driver);
            }
            else
            {
                model = studio.InstantiatePrefabInScene(asset);
                foreach (var renderer in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                    renderer.updateWhenOffscreen = true;
                if (names.Count > 0) motion = new Motion(data, animations[motionIndex], model.transform);
            }
            frame = Mathf.Clamp(frame, 1, LastFrame);
        }

        // Keep the selected channels only. UniVRM 1.0 imports the rest pose but not
        // the glTF animation clips. Some mesh nodes share a name with a joint.
        sealed class Motion
        {
            readonly List<Action<float>> tracks = new List<Action<float>>();
            public float Length { get; }

            public Motion(AutomatonDeployment driver)
            {
                Length = 204f / Fps;
                tracks.Add(t => driver.Sample(t * Fps));
            }

            public Motion(GltfData data, glTFAnimation clip, Transform root)
            {
                var axes = Axes.X.Create(); // Match Vrm10Importer.
                var times = new Dictionary<int, float[]>();
                var bones = new Dictionary<int, Transform>();
                foreach (var channel in clip.channels)
                {
                    var sampler = clip.samplers[channel.sampler];
                    bool step = sampler.interpolation == "STEP";
                    if (!step && !string.IsNullOrEmpty(sampler.interpolation) && sampler.interpolation != "LINEAR")
                        throw new NotSupportedException("未対応の補間方式 " + sampler.interpolation);

                    int id = channel.target.node;
                    if (!bones.TryGetValue(id, out var bone))
                    {
                        var nodes = data.GLTF.nodes;
                        var path = AnimationImporterUtil.RelativePathFrom(nodes, null, nodes[id]);
                        bone = root.Find(path);
                        if (!bone) throw new InvalidDataException("対象のボーンがありません " + path);
                        bones.Add(id, bone);
                    }
                    if (!times.TryGetValue(sampler.input, out var keys))
                    {
                        keys = data.GetArrayFromAccessor<float>(sampler.input).ToArray();
                        if (keys.Length == 0) throw new InvalidDataException("空の動作データです。");
                        times.Add(sampler.input, keys);
                        Length = Mathf.Max(Length, keys[keys.Length - 1]);
                    }
                    if (channel.target.path == "translation")
                    {
                        var values = data.GetArrayFromAccessor<Vector3>(sampler.output).ToArray();
                        for (int i = 0; i < values.Length; ++i) values[i] = axes.InvertVector3(values[i]);
                        Add(keys, values, step, Vector3.Lerp, v => bone.localPosition = v);
                    }
                    else if (channel.target.path == "rotation")
                    {
                        var values = data.GetArrayFromAccessor<Quaternion>(sampler.output).ToArray();
                        for (int i = 0; i < values.Length; ++i) values[i] = axes.InvertQuaternion(values[i]).normalized;
                        Add(keys, values, step, Quaternion.Slerp, q => bone.localRotation = q);
                    }
                    else throw new NotSupportedException("未対応のチャンネル " + channel.target.path);
                }
            }

            void Add<T>(float[] keys, T[] values, bool step, Func<T, T, float, T> blend, Action<T> apply)
            {
                if (values.Length != keys.Length) throw new InvalidDataException("動作データの長さが一致しません。");
                tracks.Add(t =>
                {
                    int i = Array.BinarySearch(keys, t);
                    if (i >= 0) { apply(values[i]); return; }
                    int right = ~i;
                    if (right == 0 || right == keys.Length || step) apply(values[Math.Max(0, right - 1)]);
                    else apply(blend(values[right - 1], values[right],
                        Mathf.InverseLerp(keys[right - 1], keys[right], t)));
                });
            }

            public void Sample(float t)
            {
                foreach (var track in tracks) track(t);
            }
        }

        void Sample(float f)
        {
            motion?.Sample((f - 1) / Fps);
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

        void OnDisable() => ReleasePreview();

        void ReleasePreview()
        {
            studio?.Cleanup();
            studio = null;
            model = null;
            importPending = false;
            loaded = loadError = null;
            motion = null;
            motionNames = null;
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
                throw new InvalidOperationException("メッシュまたは材質が不足しています。Prefab の参照先を確認してください。");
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

        // UniVRM can leave a DefaultAsset after a failed initial import. Only retry
        // the selected model, outside OnGUI, once per selection or explicit reload.
        string attemptedImport;
        bool importPending;

        void Load()
        {
            ReleasePreview();
            if (attemptedImport != SelectedPath) attemptedImport = null;
            if (!Numbers && attemptedImport == null &&
                AssetDatabase.GetMainAssetTypeAtPath(unitPath) == typeof(DefaultAsset))
            {
                loaded = attemptedImport = unitPath;
                importPending = true;
                return;
            }
            try
            {
                studio = new PreviewRenderUtility();
                if (Numbers) LoadNumber();
                else LoadAutomaton();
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
            loaded = SelectedPath;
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
            Sample(frame);
            bounds = Measure(model);
            if (playing && motion != null)
            {
                for (int i = 0; i <= 8; i++)
                {
                    Sample(1 + (LastFrame - 1) * i / 8f);
                    bounds.Encapsulate(Measure(model));
                }
                Sample(frame);
            }
        }

        void Seek(float f)
        {
            playing = false;
            frame = f;
            Fit();
        }
        void Update()
        {
            if (importPending && !EditorApplication.isCompiling && !EditorApplication.isUpdating)
            {
                importPending = false;
                if (!Numbers && unitPath == attemptedImport &&
                    AssetDatabase.GetMainAssetTypeAtPath(unitPath) == typeof(DefaultAsset))
                {
                    try { AssetDatabase.ImportAsset(unitPath, ImportAssetOptions.ForceUpdate); }
                    catch (Exception ex) { loadError = ex.Message; }
                }
                if (loadError == null) loaded = null;
                Repaint();
                return;
            }
            if (!playing || !model) return;
            var now = EditorApplication.timeSinceStartup;
            float elapsed = (float)(now-last);
            if (Numbers) yaw = Mathf.Repeat(yaw + elapsed * 30, 360);
            else frame = 1 + Mathf.Repeat(frame - 1 + elapsed * Fps, Mathf.Max(1, LastFrame - 1));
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
            Sample(frame);
            var area = new Rect(0,0,size,size);
            studio.BeginStaticPreview(area);
            PositionCamera(area);
            studio.Render(true);
            return studio.EndStaticPreview();
        }

        void Capture()
        {
            playing = false;
            var suffix = Numbers ? expressionLabels[expression] : (motion != null ? motionNames[motionIndex] + "-" : "") + "F" + Mathf.RoundToInt(frame);
            var dest = EditorUtility.SaveFilePanel("PNG", "", Tag+"-"+suffix, "png");
            if (string.IsNullOrEmpty(dest)) return;
            var shot = RenderShot(1440);
            try { File.WriteAllBytes(dest, shot.EncodeToPNG()); }
            finally { DestroyImmediate(shot); }
        }

        // CreationsDB Works_NumberTales/db_Primary.json (Name_JP). New badges still work by number.
        static string NumberLabel(int number) => $"#{number}" + (number switch
        {
            4 => " モチ", 5 => " イズ", 6 => " ムイ", 16 => " ソロク", 20 => " ハツカ",
            22 => " フジ", 23 => " ツグミ", 25 => " フィズ", 49 => " ヨチカ", 57 => " イズナ",
            58 => " イソヤ", 75 => " シチゴ", 85 => " ハッコ / パコ", 93 => " クミ",
            _ => ""
        });

        sealed class ModelPicker : AdvancedDropdown
        {
            // AddChild can regenerate Unity IDs, so carry the catalog key on the item.
            sealed class ModelItem : AdvancedDropdownItem
            {
                public readonly string Key;
                public ModelItem(string label, string key) : base(label) => Key = key;
            }

            readonly AutomatonReview owner;
            readonly string[] keys, labels;
            readonly bool numbers;

            public ModelPicker(AutomatonReview owner) : base(new AdvancedDropdownState())
            {
                this.owner = owner;
                numbers = owner.Numbers;
                keys = numbers ? owner.numberPaths : owner.units;
                labels = numbers ? owner.numberLabels : owner.units;
                minimumSize = new Vector2(290, 350);
            }

            static string Group(string id)
            {
                if (id.StartsWith("7274IS") && int.TryParse(id.Substring(6).Split('-')[0], out int n))
                {
                    int start = n / 100 * 100;
                    return $"7274IS   {start:00}–{start + 99}";
                }
                if (id.StartsWith("755IU")) return "755IU";
                if (id.StartsWith("72IUS")) return "72IUS";
                if (id.StartsWith("72TS")) return "72TS";
                return "その他";
            }

            protected override AdvancedDropdownItem BuildRoot()
            {
                var root = new AdvancedDropdownItem(numbers ? "番号・名前で検索" : "系列・機番で検索");
                var groups = new Dictionary<string, AdvancedDropdownItem>();
                for (int i = 0; i < keys.Length; i++)
                {
                    var parent = root;
                    string label = labels[i];
                    if (!numbers)
                    {
                        string group = Group(keys[i]);
                        if (!groups.TryGetValue(group, out parent))
                        {
                            parent = new AdvancedDropdownItem(group);
                            groups.Add(group, parent);
                            root.AddChild(parent);
                        }
                        var forms = owner.paths.Where(p => UnitOf(p) == keys[i]).Select(FormOf).OrderBy(f => f);
                        label += "    " + string.Join("・", forms.Select(f => Forms[f].Split('・')[0]));
                    }
                    if (keys[i] == (numbers ? owner.numberPath : owner.unitId)) label += "    ✓";
                    parent.AddChild(new ModelItem(label, keys[i]));
                }
                return root;
            }

            protected override void ItemSelected(AdvancedDropdownItem item)
            {
                if (owner && owner.Numbers == numbers && item is ModelItem modelItem)
                    owner.SelectModel(modelItem.Key);
            }
        }

        void SelectModel(string key)
        {
            if (Numbers)
            {
                if (numberPath == key || !numberPaths.Contains(key)) return;
                numberPath = key;
                expression = 0;
                strength = 1;
            }
            else
            {
                if (unitId == key || !units.Contains(key)) return;
                unitId = key;
                SelectForm(form);
            }
            Repaint();
        }

        void DrawModelPicker()
        {
            var keys = Numbers ? numberPaths : units;
            int i = Array.IndexOf(keys, Numbers ? numberPath : unitId);
            if (i < 0) return;
            if (GUILayout.Button("前", EditorStyles.toolbarButton, GUILayout.Width(32)))
                SelectModel(keys[(i + keys.Length - 1) % keys.Length]);
            var content = new GUIContent(Numbers ? numberLabels[i] : units[i],
                Numbers ? "番号・名前で検索" : "系列・機番で検索");
            var rect = GUILayoutUtility.GetRect(content, EditorStyles.toolbarPopup,
                Numbers ? GUILayout.ExpandWidth(true) : GUILayout.Width(154));
            if (EditorGUI.DropdownButton(rect, content, FocusType.Keyboard, EditorStyles.toolbarPopup))
                new ModelPicker(this).Show(rect);
            if (GUILayout.Button("次", EditorStyles.toolbarButton, GUILayout.Width(32)))
                SelectModel(keys[(i + 1) % keys.Length]);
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
                using (new EditorGUILayout.HorizontalScope(EditorStyles.toolbar))
                {
                    GUILayout.Label("コアフォルダ", GUILayout.Width(88));
                    DrawModelPicker();
                }
            }
            else
            {
                if (units.Length == 0)
                {
                    if (studio != null) ReleasePreview();
                    EditorGUILayout.HelpBox("アンオースドロジカの VRM が見つかりません。", MessageType.Info);
                    return;
                }
                using (new EditorGUILayout.HorizontalScope(EditorStyles.toolbar))
                {
                    DrawModelPicker();
                    for (int i = 0; i < Forms.Length; i++)
                    {
                        int choice = i;
                        using (new EditorGUI.DisabledScope(!paths.Any(p => UnitOf(p) == unitId && FormOf(p) == choice)))
                            if (GUILayout.Toggle(form == i, Forms[i], EditorStyles.toolbarButton) && i != form)
                                SelectForm(i);
                    }
                }
            }
            if (importPending ? attemptedImport != SelectedPath : loaded != SelectedPath || (!model && loadError == null))
                Load();
            if (importPending)
            {
                EditorGUILayout.HelpBox("VRM を再インポートしています…", MessageType.Info);
                return;
            }
            if (loadError != null)
            {
                EditorGUILayout.HelpBox(Tag + "   " + loadError, MessageType.Warning);
                if (GUILayout.Button("再読み込み")) { RefreshCatalog(); attemptedImport = loaded = null; }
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
                Sample(frame);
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
                using (new EditorGUI.DisabledScope(motion == null))
                {
                    int next = EditorGUILayout.Popup(motionIndex, motionNames);
                    if (next != motionIndex)
                    {
                        motionIndex = next;
                        frame = 1;
                        loaded = null; // Recreate the clone so no tracks leak across clips.
                        playing = false;
                        Repaint();
                    }
                }
                if (GUILayout.Button("正面")) SetView(0, 0);
                if (GUILayout.Button("側面")) SetView(90, 0);
                if (GUILayout.Button("背面")) SetView(180, 0);
                if (GUILayout.Button("上面")) SetView(0, 90);
                if (GUILayout.Button("斜め")) SetView(32, 16);
                if (GUILayout.Button("全体")) Fit();
                if (GUILayout.Button("PNG", GUILayout.Width(46))) Capture();
            }
            using (new EditorGUI.DisabledScope(LastFrame <= 1))
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button(playing ? "停止" : "再生", GUILayout.Width(48)))
                {
                    playing = !playing;
                    Fit();
                    last = EditorApplication.timeSinceStartup;
                }
                if (GUILayout.Button("先頭", GUILayout.Width(44))) Seek(1);
                if (GUILayout.Button("−1", GUILayout.Width(34))) Seek(Mathf.Max(1, Mathf.Round(frame) - 1));
                EditorGUI.BeginChangeCheck();
                float v = EditorGUILayout.Slider(frame, 1, LastFrame);
                if (EditorGUI.EndChangeCheck()) Seek(v);
                if (GUILayout.Button("+1", GUILayout.Width(34))) Seek(Mathf.Min(LastFrame, Mathf.Round(frame) + 1));
                if (GUILayout.Button("末尾", GUILayout.Width(44))) Seek(LastFrame);
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                foreach (int f in new[] { 1, 42, 62, 88, 205 })
                    if (f <= LastFrame && GUILayout.Button("F" + f, GUILayout.Width(44))) Seek(f);
                EditorGUILayout.LabelField(Tag + "    /    " + LastFrame + " コマ・24 fps");
            }
        }
    }
}
