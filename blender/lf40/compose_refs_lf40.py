"""LF-40 R2 / R3 reference sheets: one sheet per new exterior part from render_refs_lf40.py panels (columns = subjects, rows = views), PIL.

  python blender/lf40/compose_refs_lf40.py <dir>     -> <dir>/ref_<sheet>.png

Captions say what each column is. All panels share the plain clay look (shape only). Real contra-prop photographs (Gannet, Wyvern,
An-22) are NOT in these sheets: fetching them is a download the user has to approve (design 15 asks for them as visual reference).
"""
import os, re, sys
from PIL import Image, ImageDraw

d = sys.argv[1]
LABEL = {
    'lf40': 'LF-40 R2 (ours)', 'lf40spin': 'LF-40 R2 split spinner only (aft piece | front cone)',
    'a6m2': 'A6M2 r8o (shipped; the parent)', 'a6m2spin': 'A6M2 r8o spinner only',
    'msb17': 'MSB-17 contra hub (shipped; in-project contra precedent)', 'msb17spin': 'MSB-17 contra spinners only',
    'ci22': 'stock CI-22 Cricket (modern turboprop; pusher, view mirrored)', 'ci22spin': 'stock CI-22 spinner only',
    'ta30': 'stock T/A-30 nose (modern sensor fit)',
    # R3 (render_refs_r3_lf40.py)
    'lf40inner': 'LF-40 R3 inner pylon (wing_inner)', 'lf40outer': 'LF-40 R3 outer pylon (wing_mid)', 'lf40centre': 'LF-40 R3 centreline pylon',
    'fs20in': 'stock FS-20 Vortex inner pylon', 'fs20out': 'stock FS-20 Vortex outer pylon', 'a19': 'stock A-19 Brawler pylon / leg',
    'fs12': 'stock FS-12 Revoker', 'fs20inner': 'stock FS-20 inner pylon', 'fs20outer': 'stock FS-20 outer pylon',
    'lf40r3': 'LF-40 R3 (ours)', 'ci22py': 'stock CI-22 Cricket pylon', 'ci22gun': 'stock CI-22 gun mount', 'kr67': 'stock KR-67 Ifrit gun muzzle', 'lf40fin': 'LF-40 R3 fin strip (lit look)',
}
TITLE = {
    'hub': 'Contra hub + split spinner: LF-40 R2 vs the A6M2 it replaces, the shipped MSB-17 contra rows and the stock CI-22 hub',
    'sensor': 'Sensor windows in the cowl troughs: LF-40 R2 (left IRST faceted window, right camera + laser) vs the A6M2 troughs (Type 97) and stock modern sensor noses',
    'exhaust': 'Exhaust slots: LF-40 R2 flattened ejector slots vs the A6M2 collector stubs and the stock CI-22 turboprop exhausts',
    'intake': 'Intake: LF-40 R2 annular intake (gearbox nose case, splitter, two compressor faces) vs the A6M2 cowl (Sakae) and the stock CI-22 intake',
    'pylon': 'Pylons: LF-40 R3 inner / outer / centreline vs stock modern pylons (FS-20, A-19, CI-22); each panel scaled to its own part',
    'muzzle': 'Wing gun: LF-40 R3 30 mm barrel + muzzle device + blast fairing vs the A6M2 Type 99 barrel, the stock FS-12 gun, CI-22 gun mount, KR-67 muzzle',
    'gear': 'Main gear: LF-40 R3 strengthened leg (slider / fork +17 %, brake line, link turned in, strips) vs the A6M2 leg and stock FS-12 / A-19 legs',
    'strip': 'Gear-down strips: LF-40 R3 fin strip vs the stock FS-12 tail slime lights and the A-19 slime lights',
    'pylonwing': 'Pylons ON THEIR WING at TRUE COMMON SCALE (skin = dark clay; side / below 2.2 m across, front 0.8 m): LF-40 R3 attempt 3 vs stock FS-20 / A-19',
    'pylonscale': 'Pylons at TRUE COMMON SCALE: every side / below panel is 2.2 m across, every front panel 0.8 m (not scaled per part)',
}
pat = re.compile(r'panel_([a-z]+)_(\d)([a-z0-9]+)_([a-z0-9]+)\.png$')
panels = {}
for f in os.listdir(d):
    m = pat.match(f)
    if m:
        sheet, idx, subj, view = m.groups()
        panels.setdefault(sheet, {}).setdefault((idx, subj), {})[view] = os.path.join(d, f)
made = []
for sheet, subs in panels.items():
    cols = sorted(subs)
    views = sorted({v for s in subs.values() for v in s})
    pw, ph = 600, 467
    W, H = pw * len(cols) + 10 * (len(cols) - 1), 50 + (ph + 30) * len(views)
    out = Image.new('RGB', (W, H), (30, 30, 30))
    dr = ImageDraw.Draw(out)
    dr.text((10, 14), TITLE.get(sheet, sheet) + '  (plain clay: shape only; matching view directions)', fill=(240, 240, 240))
    for ci, key in enumerate(cols):
        for vi, v in enumerate(views):
            x, y = ci * (pw + 10), 50 + vi * (ph + 30)
            dr.text((x + 6, y + 6), f'{LABEL.get(key[1], key[1])} - {v}', fill=(230, 230, 230))
            p = subs[key].get(v)
            if p:
                out.paste(Image.open(p).convert('RGB').resize((pw, ph)), (x, y + 24))
    p = os.path.join(d, f'ref_{sheet}.png'); out.save(p); made.append(p)
print('[refs] composed', len(made), 'sheets:', ', '.join(os.path.basename(m) for m in made))
