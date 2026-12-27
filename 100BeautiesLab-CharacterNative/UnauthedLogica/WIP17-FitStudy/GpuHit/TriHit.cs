// Unity を -batchmode -executeMethod TriHit.Serve で起動すると、環境変数 TRIHIT_DIR のフォルダを見張って交差の仕事を GPU で解く。
// job.bin  種類 0: メッシュを載せる (int n, 各 [int 三角面数, float 9×枚数])   種類 1: 仕事 (int n, 各 [int a, int b, float 12])  → res.bin (byte ×n)
// stop という名前のファイルを置くと終わる。
using System; using System.IO; using System.Threading; using UnityEditor; using UnityEngine;
public static class TriHit {
    public static void Serve() {
        string dir = Environment.GetEnvironmentVariable("TRIHIT_DIR"); var cs = AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Editor/TriHit.compute"); int k = cs.FindKernel("Hit");
        ComputeBuffer V = null, M = null; int[] cnt = null; File.WriteAllText(Path.Combine(dir, "ready"), SystemInfo.graphicsDeviceName);
        string job = Path.Combine(dir, "job.bin"), res = Path.Combine(dir, "res.bin"), stop = Path.Combine(dir, "stop");
        while (!File.Exists(stop)) {
            if (!File.Exists(job)) { Thread.Sleep(5); continue; }
            byte[] raw; try { raw = File.ReadAllBytes(job); } catch (IOException) { Thread.Sleep(5); continue; }
            File.Delete(job); int kind = BitConverter.ToInt32(raw, 0), n = BitConverter.ToInt32(raw, 4); byte[] outp;
            if (kind == 0) {
                cnt = new int[n]; var m = new int[n * 2]; int o = 8, tot = 0;
                for (int i = 0; i < n; i++) { cnt[i] = BitConverter.ToInt32(raw, o); m[i * 2] = tot; m[i * 2 + 1] = cnt[i]; tot += cnt[i]; o += 4 + cnt[i] * 36; }
                var v = new float[tot * 9]; o = 8; int w = 0;
                for (int i = 0; i < n; i++) { o += 4; Buffer.BlockCopy(raw, o, v, w, cnt[i] * 36); o += cnt[i] * 36; w += cnt[i] * 36; }
                V?.Release(); M?.Release(); V = new ComputeBuffer(tot * 3, 12); V.SetData(v); M = new ComputeBuffer(n * 2, 4); M.SetData(m); outp = BitConverter.GetBytes(tot);
            } else {
                var t = new byte[n * 56]; Buffer.BlockCopy(raw, 8, t, 0, n * 56); var T = new ComputeBuffer(Math.Max(n, 1), 56); T.SetData(t); var H = new ComputeBuffer(Math.Max(n, 1), 4); var h = new uint[Math.Max(n, 1)]; H.SetData(h);
                cs.SetBuffer(k, "V", V); cs.SetBuffer(k, "M", M); cs.SetBuffer(k, "T", T); cs.SetBuffer(k, "H", H);
                int b0 = 0;
                while (b0 < n) {   // 1回の発行は、仕事 4096 件までか、三角面の組の見積もり 3e8 まで
                    int b1 = b0, maxA = 1; double work = 0;
                    while (b1 < n && b1 - b0 < 4096) { int a = BitConverter.ToInt32(t, b1 * 56), b = BitConverter.ToInt32(t, b1 * 56 + 4); work += (double)cnt[a] * cnt[b]; if (b1 > b0 && work > 3e8) break; maxA = Math.Max(maxA, cnt[a]); b1++; }
                    cs.SetInt("taskBase", b0); cs.SetInt("taskCount", b1 - b0); cs.Dispatch(k, (maxA + 63) / 64, b1 - b0, 1); b0 = b1;
                }
                H.GetData(h); outp = new byte[n]; for (int i = 0; i < n; i++) outp[i] = (byte)h[i]; T.Release(); H.Release();
            }
            File.WriteAllBytes(res + ".tmp", outp); File.Move(res + ".tmp", res);
        }
        V?.Release(); M?.Release(); File.Delete(stop); EditorApplication.Exit(0);
    }
}
