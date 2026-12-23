using System;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace UnauthedLogica.Editor
{
    // The preview owns its scene. No changes to the open scene, selection, or prefab assets.
    public sealed class AutomatonReview : EditorWindow
    {
        static readonly string[] Codes = { "00","05","06","07","11","14","20","27","30","112","181","182","273" };
        static readonly string[] Forms = { "通常・コア変形", "武装・内部コア" };
        [SerializeField] int unit = 11, form;
        [SerializeField] float frame = 88f, yaw = 32f, pitch = 16f, zoom = 1f;
        PreviewRenderUtility studio;
        AutomatonDeployment driver;
        bool playing;
        double last;
        Bounds bounds;
        string loaded;
        string Tag => "7274IS"+Codes[unit]+(form==1 ? "-Armored" : "");
        static string PathFor(string tag) => "Assets/100BeautiesLab-CharacterVRM/7274Automata/"+tag+"-cycle.prefab";

        [MenuItem("Tools/7274/Review")]
        public static void Open()
        {
            var w = GetWindow<AutomatonReview>("7274");
            w.minSize = new Vector2(410, 410);
            w.Show();
        }

        static AutomatonDeployment Spawn(PreviewRenderUtility view, string tag)
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(PathFor(tag));
            if (!asset) throw new InvalidOperationException("Missing prefab "+tag);
            var instance = view.InstantiatePrefabInScene(asset);
            var d = instance.GetComponent<AutomatonDeployment>();
            d.Bind(d.motion);
            foreach (var r in instance.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                r.updateWhenOffscreen = true;
            return d;
        }

        static Bounds Measure(AutomatonDeployment d, float f)
        {
            d.Sample(f-1);
            Bounds b = default;
            bool first = true;
            var mesh = new Mesh();
            try
            {
                foreach (var r in d.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    r.BakeMesh(mesh);
                    if (mesh.vertexCount > 0)
                    {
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

        void OnDisable()
        {
            studio?.Cleanup();
            studio = null;
            loaded = null;
            driver = null;
            playing = false;
        }

        void Load()
        {
            OnDisable();
            studio = new PreviewRenderUtility();
            driver = Spawn(studio, Tag);
            loaded = Tag;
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

        void Fit()
        {
            bounds = Measure(driver,frame);
            if (playing)
                foreach (int f in new[]{1,42,62,88}) bounds.Encapsulate(Measure(driver,f));
            zoom = 1;
        }

        void Seek(float f)
        {
            playing = false;
            frame = f;
            Fit();
        }
        void Update()
        {
            if (!playing || !driver) return;
            var now = EditorApplication.timeSinceStartup;
            frame = 1+Mathf.Repeat(frame-1+(float)(now-last)*24,204);
            last = now;
            Repaint();
        }

        void Capture()
        {
            playing = false;
            var dest = EditorUtility.SaveFilePanel("PNG", "", Tag+"-F"+Mathf.RoundToInt(frame), "png");
            if (string.IsNullOrEmpty(dest)) return;
            driver.Sample(frame-1);
            studio.BeginStaticPreview(new Rect(0,0,1440,1440));
            studio.Render(true);
            var shot = studio.EndStaticPreview();
            try { System.IO.File.WriteAllBytes(dest, shot.EncodeToPNG()); }
            finally { DestroyImmediate(shot); }
        }

        void OnGUI()
        {
            using (new EditorGUILayout.HorizontalScope(EditorStyles.toolbar))
            {
                GUILayout.Label("7274IS",GUILayout.Width(56));
                unit = EditorGUILayout.Popup(unit, Codes, EditorStyles.toolbarPopup, GUILayout.Width(70));
                form = GUILayout.Toolbar(form, Forms, EditorStyles.toolbarButton);
            }
            if (loaded!=Tag || !driver) Load();
            var area = GUILayoutUtility.GetRect(1,1,GUILayout.ExpandWidth(true),GUILayout.ExpandHeight(true));
            var e = Event.current;
            if (area.Contains(e.mousePosition))
            {
                if (e.type==EventType.MouseDrag && e.button==0)
                {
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
                driver.Sample(frame-1);
                var cam = studio.camera;
                studio.BeginPreview(area, GUIStyle.none);
                var rot = Quaternion.Euler(pitch,180f+yaw,0);
                cam.transform.SetPositionAndRotation(bounds.center-rot*Vector3.forward*4f,rot);
                float width = Mathf.Max(bounds.size.x,bounds.size.z);
                cam.orthographicSize = .66f*zoom*Mathf.Max(width*area.height/area.width, width, bounds.size.y);
                studio.Render(true);
                GUI.DrawTexture(area,studio.EndPreview(),ScaleMode.StretchToFill,false);
            }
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
