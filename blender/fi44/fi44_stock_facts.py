"""FI-44 round 0 (offline, art side): stock meshes the FI-44 art is sized to, read from the user's AssetRipper export at run time (no bpy).

  python blender/fi44/fi44_stock_facts.py [<out dir>]        (default C:\\Users\\User\\nuclearoption-ref\\study\\fi44\\r0)

Writes <out>/stock_fi44.json (numbers only) and <out>/stock_fi44.npz (geometry, Blender frame x right / y fwd / z up, metres):
  - the stock IRM-S1 round (mesh SAM_IR1, the 'missile1' child of the IRMS1_single mount) in its own frame and the stock launcher
    rail (launcher_IRM-S1) with the missile's offset under it (D1: the 12-rail rack is sized to this round);
  - the stock 57 mm barrel (CAS1_barrel_57mm, the 'recoil' child of gun_57mm_pod) in the recoil frame + its muzzle point (D2);
  - the stock 30 mm rotary barrel cluster (CAS1_barrel_30mm) for scale only (the FI-44 30 mm pack uses four single barrels).
Both output files stay in the study folder, outside the repo: the geometry is the user's game data, never committed.
The reader is blender/lf40/r0_stock.py, imported read-only (the LF-40 R0 tool).
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lf40'))
import r0_stock as R  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\User\nuclearoption-ref\study\fi44\r0'


def child_mesh(P, root, name):
    """(points in the root frame, tris, local transform of the child in the root frame) for the first child called name."""
    g = [x for x in P.children_all(root) if P.name[x] == name][0]
    path, en = P.mesh_of(g)
    m = R.read_mesh(path)
    W = np.linalg.inv(P.world(root)) @ P.world(g)
    tris = m['idx'][:len(m['idx']) // 3 * 3].reshape(-1, 3)
    return R.u2b(R.apply(W, m['pos'])), tris, W, os.path.basename(path)[:-6], R.u2b(m['pos'])


def point(P, root, name):
    g = [x for x in P.children_all(root) if P.name[x] == name][0]
    W = np.linalg.inv(P.world(root)) @ P.world(g)
    return R.u2b(W[:3, 3][None])[0]


def radial_profile(pts, axis_c, nbin=30):
    """body radius along y: per y-bin the 25th percentile of the radial distance about the axis centre (fins excluded) and the max."""
    y = pts[:, 1]
    r = np.hypot(pts[:, 0] - axis_c[0], pts[:, 2] - axis_c[1])
    edges = np.linspace(y.min(), y.max(), nbin + 1)
    rows = []
    for a, b in zip(edges, edges[1:]):
        s = (y >= a) & (y <= b)
        if s.sum() >= 4:
            rows.append([round(float((a + b) / 2), 3), round(float(np.percentile(r[s], 25)), 4), round(float(r[s].max()), 4)])
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    facts, geom = {}, {}

    # ---- IRM-S1 (single mount: launcher on the mount root, missile child 'agm1')
    P = R.Prefab(os.path.join(R.AR, 'GameObject', 'IRMS1_single.prefab'))
    root = [g for g in P.name if P.parent_go(g) is None][0]
    lpath, _ = P.mesh_of(root)
    lm = R.read_mesh(lpath)
    lpts = R.u2b(lm['pos'])
    mpts, mtris, MW, mname, mloc = child_mesh(P, root, 'agm1')
    ltris = lm['idx'][:len(lm['idx']) // 3 * 3].reshape(-1, 3)
    off = R.u2b(MW[:3, 3][None])[0]
    rot_ok = bool(np.allclose(MW[:3, :3], np.eye(3), atol=1e-4))
    c = ((mpts[:, 0].min() + mpts[:, 0].max()) / 2, (mpts[:, 2].min() + mpts[:, 2].max()) / 2)
    prof = radial_profile(mpts, c)
    body_r = float(np.median([r[1] for r in prof[3:-3]]))
    span = float(max(mpts[:, 0].max() - mpts[:, 0].min(), mpts[:, 2].max() - mpts[:, 2].min()))
    # fin cross shape: angle of the outermost points about the axis (0 deg = +x)
    rr = np.hypot(mpts[:, 0] - c[0], mpts[:, 2] - c[1])
    far = mpts[rr > 0.85 * rr.max()]
    ang = sorted({int(round(np.degrees(np.arctan2(p[2] - c[1], p[0] - c[0])) / 15.0)) * 15 % 360 for p in far})
    geom['irms1_missile'] = mloc            # missile in its OWN frame (the frame a MountedMissile child carries)
    geom['irms1_missile_tris'] = mtris
    geom['irms1_launcher'] = lpts           # launcher in the mount frame
    geom['irms1_launcher_tris'] = ltris
    facts['irms1'] = dict(
        source='GameObject/IRMS1_single.prefab: root mesh ' + os.path.basename(lpath)[:-6] + ', child agm1 mesh ' + mname,
        missile_offset_under_launcher=off.round(4).tolist(), missile_child_rotation_identity=rot_ok,
        missile_bounds_own=[mloc.min(0).round(4).tolist(), mloc.max(0).round(4).tolist()],
        missile_length=round(float(mloc[:, 1].max() - mloc[:, 1].min()), 4), body_radius=round(body_r, 4), fin_span=round(span, 4),
        fin_angles_deg=ang, radial_profile_y_r25_rmax=prof,
        launcher_bounds_mount=[lpts.min(0).round(4).tolist(), lpts.max(0).round(4).tolist()],
        launcher_width=round(float(lpts[:, 0].max() - lpts[:, 0].min()), 4))
    # triple mount: launcher spacing the stock uses (for the rack pitch argument)
    T = R.Prefab(os.path.join(R.AR, 'GameObject', 'IRMS1_triple.prefab'))
    troot = [g for g in T.name if T.parent_go(g) is None][0]
    facts['irms1_triple_missiles'] = [point(T, troot, f'missile{i}').round(4).tolist() for i in (1, 2, 3)]

    # ---- 57 mm (gun_57mm_pod: 'recoil' child = barrel; 'muzzle' point)
    P = R.Prefab(os.path.join(R.AR, 'GameObject', 'gun_57mm_pod.prefab'))
    root = [g for g in P.name if P.parent_go(g) is None][0]
    bpts, btris, BW, bname, bloc = child_mesh(P, root, 'recoil')
    mz = point(P, root, 'muzzle')
    ax = ((bpts[:, 0].min() + bpts[:, 0].max()) / 2, None)
    # barrel axis: centre of the rearmost and foremost 5 % slices
    y = bpts[:, 1]
    def ctr(s):
        q = bpts[s]
        return [(q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 2].min() + q[:, 2].max()) / 2]
    yr, yf = np.percentile(y, 3), np.percentile(y, 97)
    c0, c1 = ctr(y <= yr), ctr(y >= yf)
    geom['b57_barrel'] = bpts               # in the pod (mount) frame; the recoil frame = pod frame (identity) - checked below
    geom['b57_barrel_tris'] = btris
    facts['b57'] = dict(source='GameObject/gun_57mm_pod.prefab child recoil mesh ' + bname, recoil_frame_identity=bool(np.allclose(BW, np.eye(4), atol=1e-4)),
                        bounds_pod=[bpts.min(0).round(4).tolist(), bpts.max(0).round(4).tolist()], muzzle_pod=mz.round(4).tolist(),
                        axis_rear_xz=np.round(c0, 4).tolist(), axis_front_xz=np.round(c1, 4).tolist(),
                        length=round(float(y.max() - y.min()), 4), radial_profile_y_r25_rmax=radial_profile(bpts, (c1[0], c1[1])))
    # ---- 30 mm rotary cluster (scale only)
    P = R.Prefab(os.path.join(R.AR, 'GameObject', 'gun_30mm_rotary_pod.prefab'))
    root = [g for g in P.name if P.parent_go(g) is None][0]
    p30, _, _, n30, _ = child_mesh(P, root, 'barrel')
    facts['b30_rotary'] = dict(source='GameObject/gun_30mm_rotary_pod.prefab child barrel mesh ' + n30,
                               bounds_pod=[p30.min(0).round(4).tolist(), p30.max(0).round(4).tolist()], muzzle_pod=point(P, root, 'muzzle').round(4).tolist())
    json.dump(facts, open(os.path.join(OUT, 'stock_fi44.json'), 'w'), indent=1)
    np.savez_compressed(os.path.join(OUT, 'stock_fi44.npz'), **geom)
    print('[fi44 stock]', json.dumps({k: {kk: vv for kk, vv in v.items() if 'profile' not in kk} if isinstance(v, dict) else v for k, v in facts.items()}))


if __name__ == '__main__':
    main()
