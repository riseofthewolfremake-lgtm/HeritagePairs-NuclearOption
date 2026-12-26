        // ------------------------------------------------------------------ FI-44 R1d (unity/gen_fi44_r1d.py 2): beacon glow = the stock blinking mesh light
        /// The stock MeshLightBlinking shader graph has no colour property: it draws its _LightShape glare texture over the mesh's UV0 and takes
        /// the colour from the vertex colours. The stock users (AssaultCarrier1 / FleetCarrier1 masthead, towers, hangar_med) put it on the
        /// stock PointLight_* meshes (three crossed quads, UV 0..1, red / white / blue vertex colours) with a MeshLightSettings component that
        /// writes _Frequency / _OnOffFrequency / _Delay into the renderer's own material copy at Awake. R1c put a copy of the material on the
        /// beacon lens (atlas UVs, no vertex colours): nothing drew. Here each beacon gets that stock pair as a child object, switched by its
        /// NavLights entry (objects[]), and the lens itself takes the stock steady red navlight_L material when lit.
        static GameObject BeaconGlowR1d(string lensName, float upSign, float delay)
        {
            var lens = Find(lensName);
            var rr = lens.GetComponent<MeshRenderer>();
            var b = rr.bounds;
            var at = b.center + root.transform.up * (upSign * b.extents.y);
            var g = NewGO(lensName + "_glow", lens, at, root.transform.rotation, lens.gameObject.layer);
            var ls = lens.lossyScale;
            g.transform.localScale = new Vector3(BeaconGlowScaleR1d / ls.x, BeaconGlowScaleR1d / ls.y, BeaconGlowScaleR1d / ls.z);
            g.AddComponent<MeshFilter>().sharedMesh = Asset<Mesh>("Mesh/PointLight_Red_PLACEHOLDER.asset");
            var mr = g.AddComponent<MeshRenderer>();
            mr.sharedMaterial = Asset<Material>("Material/MeshLightBlinking_PLACEHOLDER.mat");
            mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; mr.receiveShadows = false;
            var mls = g.AddComponent<global::MeshLightSettings>();
            mls.blink_freq = BeaconBlinkFreqR1c; mls.on_off_freq = BeaconOnOffFreqR1c; mls.delay = delay; mls.randomized_delay = false;
            g.SetActive(false);   // NavLights.Toggle switches it with the entry; MeshLightSettings.Awake runs at the first switch-on
            L($"R1d beacon glow {g.name}: stock PointLight_Red + MeshLightBlinking + MeshLightSettings (blink {BeaconBlinkFreqR1c}, on-off {BeaconOnOffFreqR1c}, delay {delay}), " +
              $"{BeaconGlowScaleR1d * 8.8f:F2} m across, at {root.transform.InverseTransformPoint(at).ToString("F3")}");
            return g;
        }

