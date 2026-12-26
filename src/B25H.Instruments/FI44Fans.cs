// FI-44 ENG2 (2026-12-24; user review: "the engine front fans are static"): spins the turbofan fans of the FI-44 Schwalbe.
// Ship-gated until 2.0.0 (file name FI44*: left out of the public tree by tools/make_public_tree.py '*FI44*').
//
// Fact (decompile 0.35.3): only the stock Turbofan turns its fan (private class Rotator: Rotate(6 * deltaTime * rpm * forward, Space.Self), and
// above fastThreshold it swaps slowMesh for a blurred fastMesh). The FI-44 flies on the stock Turbojet, which has no fan animation. The engine class
// stays (flight approved); this piece reads Turbojet.GetRPM() and turns the model only. It writes nothing the simulation reads: no force, no value,
// no network state. The Turbojet runs its rpm on every client, so other players' FI-44s turn too.
//   fan_face_L / _R  blades + spinner of one engine (blender/fi44/fi44_engine2.py): local forward = the engine axis, origin on it
//   fan_blur_L / _R  child, inactive in the prefab: quick blur (silvery see-through disc of smeared blades, the spinner spiral as a short comet)
//   fan_full_L / _R  child, inactive in the prefab: full power (denser disc, stronger sheen, the comet drawn out most of a turn), just ahead of fan_blur
// Look by shown rpm (idle 400, full 3000): blades -> quick blur over 70..190 rpm (the blades darken away under it, so the see-through disc does not
// pop when they go), quick blur -> full-power disc over 600..2400 rpm. The spiral never fades out: with it gone and the disc painted dark, full power
// read as a still black plate in the game (test 2 of 2026-12-24).
// Turning: a true 50 turns per second cannot be shown at 60 frames; the visible rate is true up to about 110 rpm, then grows slower (idle 4, full 13
// turns per second), and never more than 82 deg per frame: the one-armed spiral and the bow-tie sheen (one bright, one weaker wing) read forward up
// to there at 30, 60 and 144 fps. While the blades are seen (16.4 deg pitch) the step is held to 6 deg.
// Below CoastRpm the shown speed falls at CoastRate, so a fan runs down for a few seconds; it rests with the engine off, destroyed or torn off.
// Lookup: the game takes the AeroParts (the nacelles with their Turbojets) out of the aircraft's hierarchy at spawn (game test 2026-12-24: 0 fans
// under a.transform), so Unit.partLookup is walked too, as A6M2WingFold.FindFoldHinges does, and an aircraft with missing fans is looked at again.
// Own BepInPlugin (GUID b25h.fi44.fans, config b25h.fi44.fans.cfg), no line in any shared plugin file, no Harmony patch. Flag: [FI44] FanSpin =
// Auto / On / Off; Auto = ON since the lookup, start, run-down, engine kill, nacelle loss, pause and live Off ran without an exception in the game
// (2026-12-24); the look and the visible rate of this version are newer than that test. Off: no aircraft is looked up and no object is touched.
// Any exception puts the blades back and switches the piece off for the session.
using System.Collections.Generic;
using BepInEx;
using UnityEngine;

namespace B25H.Instruments
{
    public static class FI44FanMath
    {
        public const string Key = "FI44";
        public const bool AutoOn = true;                             // game test 2026-12-24 (study copy with the partLookup walk)
        public const float BlurFrom = 70f, BlurTo = 190f;            // rpm: blades -> quick blur (the FI-44 idles at 400)
        public const float FullFrom = 600f, FullTo = 2400f;          // rpm: quick blur -> full-power disc (full power 3000)
        public const float BladeStepDeg = 6f;                        // per frame while blades are seen: under half the 16.4 deg pitch
        public const float BlurStepDeg = 82f;                        // per frame on the blurred layers: under a quarter turn, no divisor of a turn
        public const float RateFull = 4800f, RateFullRpm = 3000f, RatePow = 0.6f;   // visible deg per second at full power, and how it falls off below
        public const float CoastRpm = 300f, CoastRate = 60f;
        public const int LookTries = 10;                             // one look per second at an aircraft whose two fans are not there yet
        public static bool Active(string mode) => mode == "On" || (mode == "Auto" && AutoOn);
        /// the shown rpm: follows the engine; below CoastRpm it falls no faster than CoastRate (rpm per second)
        public static float Shown(float shown, float rpm, float dt)
        {
            if (float.IsNaN(rpm) || rpm < 0f) rpm = 0f;
            if (rpm >= shown) return rpm;
            float from = Mathf.Min(shown, Mathf.Max(CoastRpm, rpm));
            return Mathf.Max(rpm, from - CoastRate * Mathf.Max(dt, 0f));
        }
        static float Smooth(float a, float b, float x) { x = Mathf.Clamp01((x - a) / (b - a)); return x * x * (3f - 2f * x); }
        /// opacity of the quick blur over the blades / of the full-power disc over the quick blur; rpm as seen (x time scale)
        public static float BlurAlpha(float seen) => Smooth(BlurFrom, BlurTo, seen);
        public static float FullAlpha(float seen) => Smooth(FullFrom, FullTo, seen);
        /// the quick blur under a full-power disc of opacity full: leaves as that one comes, together they stay about as dense
        public static float UnderFull(float full) => 1f - full * full;
        /// brightness of the blades under a quick blur of opacity blur: black (as the plate behind them) when they are switched off
        public static float BladeLight(float blur) => 1f - Smooth(0.4f, 1f, blur);
        /// degrees to turn this frame: the stock rate 6 * rpm at low speed, then the visible rate, limited per frame; the limit opens as the blades
        /// disappear (last fifth of the fade)
        public static float Step(float shown, float dt, float blurAlpha)
        {
            shown = Mathf.Max(shown, 0f);
            float raw = Mathf.Max(dt, 0f) * Mathf.Min(6f * shown, RateFull * Mathf.Pow(shown / RateFullRpm, RatePow));
            float cap = BladeStepDeg + (BlurStepDeg - BladeStepDeg) * Mathf.Clamp01((blurAlpha - 0.8f) / 0.2f);
            return raw / Mathf.Pow(1f + Mathf.Pow(raw / cap, 4f), 0.25f);
        }
    }

    [BepInPlugin("b25h.fi44.fans", "Heritage Pairs FI-44 fans", "2.0.0")]
    public class FI44FansPlugin : BaseUnityPlugin
    {
        class Layer
        {
            public GameObject go; public Renderer r; MaterialPropertyBlock b; float alpha = -1f;
            public void Show(bool on, float a)
            {
                if (go.activeSelf != on) go.SetActive(on);
                if (!on || a == alpha) return;
                if (b == null) b = new MaterialPropertyBlock();
                b.SetColor("_BaseColor", new Color(1f, 1f, 1f, a)); r.SetPropertyBlock(b); alpha = a;
            }
        }
        class Fan
        {
            public Turbojet tj; public Transform t; public Renderer blades; public Layer blur, full; public float shown, a1, a2; public int stage;
            MaterialPropertyBlock dark; float light = 1f;
            public void Show(float blurA, float fullA)
            {
                if (blur == null) blurA = 0f;              // an older model without the disc keeps its blades
                if (full == null || blurA < 1f) fullA = 0f;
                a1 = blurA; a2 = fullA;
                if (blur != null) blur.Show(blurA > 0f && fullA < 1f, blurA * FI44FanMath.UnderFull(fullA));
                if (full != null) full.Show(fullA > 0f, fullA);
                if (blades == null) return;
                if (blades.enabled != blurA < 1f) blades.enabled = blurA < 1f;
                float l = FI44FanMath.BladeLight(blurA);
                if (l == light || blurA >= 1f) return;
                light = l;
                if (l >= 1f) { blades.SetPropertyBlock(null); return; }         // the material as built again
                if (dark == null) dark = new MaterialPropertyBlock();
                dark.SetColor("_BaseColor", new Color(l, l, l, 1f)); blades.SetPropertyBlock(dark);
            }
        }
        BepInEx.Configuration.ConfigEntry<string> mode;
        readonly List<Fan> fans = new List<Fan>();
        readonly Dictionary<Aircraft, int> looked = new Dictionary<Aircraft, int>();   // looks so far; LookTries = done
        float nextScan;
        bool broken;
        int logs;

        void Awake()
        {
            mode = Config.Bind("FI44", "FanSpin", "Auto", "FI-44: the engine fans turn with the engine speed (visual only). Auto = On; On / Off.");
        }

        void Update()
        {
            if (broken) return;
            if (!FI44FanMath.Active(mode.Value)) { if (fans.Count > 0 || looked.Count > 0) Release(); return; }
            try
            {
                if (Time.unscaledTime >= nextScan) { nextScan = Time.unscaledTime + 1f; Scan(); }
                float dt = Time.deltaTime, ts = Time.timeScale;
                for (int i = fans.Count - 1; i >= 0; i--)
                {
                    var f = fans[i];
                    if (f.t == null) { fans.RemoveAt(i); continue; }       // the nacelle is gone with its aircraft or its wreck
                    if (ts <= 0f || dt <= 0f) continue;                    // paused: the picture stays
                    f.shown = FI44FanMath.Shown(f.shown, f.tj != null ? f.tj.GetRPM() : 0f, dt);
                    f.Show(FI44FanMath.BlurAlpha(f.shown * ts), FI44FanMath.FullAlpha(f.shown * ts));
                    int stage = f.a2 >= 1f ? 2 : f.a1 >= 1f ? 1 : 0;
                    if (stage != f.stage) { f.stage = stage; if (logs++ < 40) Logger.LogInfo($"FI44 FANS {f.t.name} {(stage == 2 ? "full-power disc" : stage == 1 ? "quick blur" : "blades")} at {f.shown:F0} rpm"); }
                    if (f.shown > 0f) f.t.Rotate(0f, 0f, FI44FanMath.Step(f.shown, dt, f.a1), Space.Self);
                }
            }
            catch (System.Exception e) { broken = true; Release(); Logger.LogWarning("FI44 fans disabled: " + e.Message); }
        }

        void Scan()
        {
            List<Aircraft> gone = null;
            foreach (var a in looked.Keys) if (a == null) (gone ??= new List<Aircraft>()).Add(a);
            if (gone != null) foreach (var a in gone) looked.Remove(a);
            foreach (var a in UnitRegistry.allAircraft)
            {
                if (a == null || a.definition == null || a.definition.jsonKey != FI44FanMath.Key) continue;
                looked.TryGetValue(a, out int tries);
                if (tries >= FI44FanMath.LookTries) continue;
                int n = 0;
                foreach (var tj in FindEngines(a))
                    foreach (var t in tj.GetComponentsInChildren<Transform>(true))
                    {
                        if (!t.name.StartsWith("fan_face_")) continue;
                        n++;
                        if (fans.Exists(x => x.t == t)) continue;
                        fans.Add(new Fan { tj = tj, t = t, blades = t.GetComponent<Renderer>(), blur = Child(t, "fan_blur_"), full = Child(t, "fan_full_") });
                    }
                looked[a] = n >= 2 ? FI44FanMath.LookTries : tries + 1;
                if ((n >= 2 || tries + 1 >= FI44FanMath.LookTries) && logs++ < 40) Logger.LogInfo($"FI44 FANS {a.name}: {n} fans turning with their engines");
            }
        }

        /// the Turbojets under the aircraft AND under its parts: at spawn the game takes the AeroParts out of the aircraft's hierarchy
        static HashSet<Turbojet> FindEngines(Aircraft a)
        {
            var tjs = new HashSet<Turbojet>(a.GetComponentsInChildren<Turbojet>(true));
            if (a.partLookup != null)
                foreach (var p in a.partLookup)
                    if (p != null) foreach (var tj in p.GetComponentsInChildren<Turbojet>(true)) tjs.Add(tj);
            return tjs;
        }

        static Layer Child(Transform t, string prefix)
        {
            for (int k = 0; k < t.childCount; k++)
            {
                var c = t.GetChild(k); var r = c.name.StartsWith(prefix) ? c.GetComponent<Renderer>() : null;
                if (r != null) return new Layer { go = c.gameObject, r = r };
            }
            return null;
        }

        /// blades back, nothing left behind
        void Release()
        {
            foreach (var f in fans) { try { if (f.t != null) f.Show(0f, 0f); } catch { } }
            fans.Clear(); looked.Clear();
        }

        void OnDestroy() => Release();
    }
}
