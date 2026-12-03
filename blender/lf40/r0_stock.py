"""LF-40 round 0: read stock prefab / mesh data from the user's AssetRipper export at run time (numpy only, no bpy).

Nothing read here is written into the repo: callers keep only derived numbers (bounds, clearances) in the study folder.

  P = Prefab(path)                     # parsed Unity YAML prefab
  P.find('helmetCamPoint')             # GameObject fileIDs with that name (document order)
  P.world(go)                          # 4x4 world matrix of a GameObject in the prefab root frame (Unity: x right, y up, z fwd)
  posed_skin(P, smr_fid, mesh)         # linear-blend-skinned vertices of a SkinnedMeshRenderer in the prefab pose
  mesh_bounds_in(P, root_go)           # (min, max) of every enabled MeshRenderer mesh under root_go, in root_go's frame

Unity -> our Blender frame: (x, y, z) -> (x, z, y)  (x right, y forward, z up), as every generator of the pack.
"""
import os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'tools'))
from unity_mesh_asset import read_mesh  # noqa: E402

AR = r'C:\Users\User\nuclearoption-ref\tools\assetripper\NUCLEAROPTIONEXPORTS\ExportedProject\Assets'
F3 = r'\{x: ([-+\d.eE]+), y: ([-+\d.eE]+), z: ([-+\d.eE]+)\}'
F4 = r'\{x: ([-+\d.eE]+), y: ([-+\d.eE]+), z: ([-+\d.eE]+), w: ([-+\d.eE]+)\}'


def quat_mat(x, y, z, w):
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def trs(pos, rot, sc):
    M = np.eye(4)
    M[:3, :3] = quat_mat(*rot) @ np.diag(sc)
    M[:3, 3] = pos
    return M


def u2b(a):
    a = np.asarray(a, float)
    return a[..., [0, 2, 1]]


def apply(M, P):
    P = np.asarray(P, float)
    return P @ M[:3, :3].T + M[:3, 3]


_GUIDS = {}


def mesh_path(guid, root=AR):
    if root not in _GUIDS:
        d = {}
        md = os.path.join(root, 'Mesh')
        for f in os.listdir(md):
            if f.endswith('.asset.meta'):
                g = re.search(r'guid: (\w+)', open(os.path.join(md, f), encoding='utf-8', errors='ignore').read())
                if g:
                    d[g.group(1)] = os.path.join(md, f[:-5])
        _GUIDS[root] = d
    return _GUIDS[root].get(guid)


class Prefab:
    def __init__(self, path):
        self.path = path
        txt = open(path, encoding='utf-8', errors='ignore').read()
        docs = re.split(r'\n--- !u!(\d+) &(\d+)[^\n]*\n', txt)
        self.objs = {docs[i + 1]: (docs[i], docs[i + 2]) for i in range(1, len(docs) - 1, 3)}
        self.name, self.active, self.layer, self.tr, self.go2tr, self.comps = {}, {}, {}, {}, {}, {}
        for k, (cls, body) in self.objs.items():
            if cls == '1':
                self.name[k] = re.search(r'm_Name: (.*)', body).group(1).strip()
                self.active[k] = not re.search(r'm_IsActive: 0', body)
                m = re.search(r'm_Layer: (\d+)', body)
                self.layer[k] = int(m.group(1)) if m else 0
            m = re.search(r'm_GameObject: \{fileID: (\d+)\}', body)
            if m and cls != '1':
                self.comps.setdefault(m.group(1), []).append(k)
            if cls in ('4', '224'):
                pos = tuple(map(float, re.search(r'm_LocalPosition: ' + F3, body).groups()))
                rot = tuple(map(float, re.search(r'm_LocalRotation: ' + F4, body).groups()))
                sc = tuple(map(float, re.search(r'm_LocalScale: ' + F3, body).groups()))
                par = re.search(r'm_Father: \{fileID: (\d+)\}', body).group(1)
                self.tr[k] = dict(go=m.group(1), pos=pos, rot=rot, sc=sc, par=par)
                self.go2tr[m.group(1)] = k

    # ---- lookup
    def find(self, name):
        return [g for g, n in self.name.items() if n == name]

    def comp(self, go, cls):
        return [c for c in self.comps.get(go, []) if self.objs[c][0] == str(cls)]

    def body(self, fid):
        return self.objs[fid][1]

    def parent_go(self, go):
        t = self.tr.get(self.go2tr.get(go))
        return self.tr[t['par']]['go'] if t and t['par'] in self.tr else None

    def chain(self, go):
        out = []
        while go:
            out.append(self.name.get(go, '?'))
            go = self.parent_go(go)
        return '/'.join(reversed(out))

    def under(self, go, root):
        while go:
            if go == root:
                return True
            go = self.parent_go(go)
        return False

    def children_all(self, root):
        return [g for g in self.name if self.under(g, root)]

    def visible(self, go):
        while go:
            if not self.active.get(go, True):
                return False
            go = self.parent_go(go)
        return True

    # ---- transforms
    def local(self, tfid):
        t = self.tr[tfid]
        return trs(t['pos'], t['rot'], t['sc'])

    def world_tr(self, tfid):
        M = np.eye(4)
        while tfid in self.tr:
            M = self.local(tfid) @ M
            tfid = self.tr[tfid]['par']
        return M

    def world(self, go):
        return self.world_tr(self.go2tr[go])

    def field_fid(self, fid, field):
        m = re.search(field + r': \{fileID: (\d+)', self.body(fid))
        return m.group(1) if m else None

    def mesh_of(self, go):
        """(mesh asset path, enabled) of the MeshFilter + MeshRenderer on go, or (None, False)."""
        mf = self.comp(go, 33)
        if not mf:
            return None, False
        m = re.search(r'm_Mesh: \{fileID: \d+, guid: (\w+)', self.body(mf[0]))
        mr = self.comp(go, 23)
        en = bool(mr) and not re.search(r'm_Enabled: 0', self.body(mr[0]))
        return (mesh_path(m.group(1)) if m else None), en


def bindposes(path):
    txt = open(path, encoding='utf-8', errors='ignore').read()
    blk = txt.split('m_BindPose:', 1)[1].split('m_BoneNameHashes', 1)[0]
    vals = re.findall(r'e(\d)(\d): ([-+\d.eE]+)', blk)
    out = []
    for i in range(0, len(vals), 16):
        M = np.zeros((4, 4))
        for r, c, v in vals[i:i + 16]:
            M[int(r), int(c)] = float(v)
        out.append(M)
    return out


def skin_weights(m):
    """(weights (N,4), indices (N,4)) of a skinned mesh read by read_mesh (channels 12 / 13)."""
    return m.get('w'), m.get('j')


def read_skinned(path):
    """read_mesh + blend weights / indices (VertexAttribute 12 / 13) + bind poses."""
    m = read_mesh(path)
    txt = open(path, encoding='utf-8', errors='ignore').read()
    vc = int(re.search(r'm_VertexCount: (\d+)', txt).group(1))
    chans = [tuple(int(v) for v in c) for c in re.findall(r'- stream: (\d+)\s+offset: (\d+)\s+format: (\d+)\s+dimension: (\d+)', txt)]
    data = bytes.fromhex(re.search(r'_typelessdata: ([0-9a-f]*)', txt).group(1))
    FMT = {0: (np.float32, 4), 1: (np.float16, 2), 2: (np.uint8, 1), 4: (np.uint16, 2), 6: (np.uint8, 1), 8: (np.uint16, 2), 10: (np.uint32, 4), 11: (np.int32, 4)}
    streams = sorted(set(c[0] for c in chans if c[3] & 0xF))
    stride = {s: max(c[1] + FMT[c[2]][1] * (c[3] & 0xF) for c in chans if c[0] == s and c[3] & 0xF) for s in streams}
    base, off = {}, 0
    for s in streams:
        base[s] = off
        off = (off + stride[s] * vc + 15) // 16 * 16
    def chan(k):
        s, o, f, d = chans[k]
        d &= 0xF
        dt, sz = FMT[f]
        buf = np.frombuffer(data, dtype=np.uint8, count=stride[s] * vc, offset=base[s]).reshape(vc, stride[s])
        a = buf[:, o:o + sz * d].copy().view(dt).reshape(vc, d).astype(np.float64)
        return a / 255.0 if f == 2 else a
    m['w'], m['j'] = chan(12), chan(13).astype(int)
    m['bind'] = bindposes(path)
    m['vc'] = vc
    return m


def lbs(pos, w, j, bone_world, bind):
    """linear blend skinning: sum_i w_i (B_i @ bind_i) p."""
    S = [bw @ bp if bw is not None else None for bw, bp in zip(bone_world, bind)]
    out = np.zeros((len(pos), 3))
    tot = np.zeros(len(pos))
    for k in range(w.shape[1]):
        for b, M in enumerate(S):
            if M is None:
                continue
            sel = (j[:, k] == b) & (w[:, k] > 0)
            if sel.any():
                out[sel] += w[sel, k:k + 1] * apply(M, pos[sel])
                tot[sel] += w[sel, k]
    return out / np.maximum(tot, 1e-9)[:, None]


def posed_skin(P, smr_fid, path=None):
    """vertices of the SkinnedMeshRenderer smr_fid in the prefab root frame, in the pose the prefab stores."""
    body = P.body(smr_fid)
    if path is None:
        path = mesh_path(re.search(r'm_Mesh: \{fileID: \d+, guid: (\w+)', body).group(1))
    m = read_skinned(path)
    bones = re.findall(r'- \{fileID: (\d+)\}', body.split('m_Bones:', 1)[1].split('m_BlendShapeWeights', 1)[0])
    bw = [P.world_tr(b) if b in P.tr else None for b in bones]
    return lbs(m['pos'], m['w'], m['j'], bw, m['bind']), m


def mesh_bounds_in(P, root, include_disabled=False):
    """(min, max) over every MeshFilter mesh under root (enabled renderers on active objects), in root's frame; plus the list."""
    Minv = np.linalg.inv(P.world(root))
    lo, hi, used = np.full(3, 1e9), np.full(3, -1e9), []
    for g in P.children_all(root):
        path, en = P.mesh_of(g)
        if not path or not (en and P.visible(g) or include_disabled):
            continue
        v = apply(Minv @ P.world(g), read_mesh(path)['pos'])
        lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
        used.append(P.name[g])
    return lo, hi, used
