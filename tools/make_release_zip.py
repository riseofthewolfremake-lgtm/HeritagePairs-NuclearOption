"""Release zip for NOMM / NOMNOM: HeritagePairs_<ver>.zip with the .nobp and B25H.Instruments.dll at its ROOT (no wrapper folder, no meta.json:
NOMM extracts the archive as it is into <id>/ and writes its own meta.json; nomm Installer.kt / LocalMods.kt, checked at 8786356).

  python tools/make_release_zip.py <frozen dir> <out dir> <version>

Deterministic: fixed entry order and timestamps, so the same two files give the same zip bytes. Prints and writes the sha256.
Every release needs its OWN file date: BepInEx caches each DLL's plugin list by path and file date. With one shared date, 1.9.18 unpacked
over 1.9.17 loaded only the plugin 1.9.17 had, without an error (measured 2026-12-24). Add a line to DATES for each version.
"""
import sys, os, zipfile, hashlib

OLD = (2026, 11, 13, 0, 0, 0)    # every zip up to 1.9.17
DATES = {'1.9.18': (2026, 12, 24, 0, 0, 0), '2.0.0': (2026, 12, 26, 0, 0, 0), '2.0.1': (2026, 12, 27, 0, 0, 0)}

fz, out, ver = sys.argv[1], sys.argv[2], sys.argv[3]
if ver not in DATES:
    sys.exit(f'{ver} has no file date: add a new one to DATES in {__file__}')
if len({OLD, *DATES.values()}) != len(DATES) + 1:
    sys.exit('two releases share a file date in DATES')
PACK = {'2.0.1': '2.0.0'}    # plugin-only releases: the pack of this version goes in unchanged (lobbies match on the pack version)
names = ['B25H.Instruments.dll', f'Heritage Pairs_{PACK.get(ver, ver)}.nobp']
os.makedirs(out, exist_ok=True)
zp = os.path.join(out, f'HeritagePairs_{ver}.zip')
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for n in names:
        zi = zipfile.ZipInfo(n, date_time=DATES[ver])
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        with open(os.path.join(fz, n), 'rb') as f:
            z.writestr(zi, f.read(), compresslevel=6)
h = hashlib.sha256(open(zp, 'rb').read()).hexdigest()
open(zp + '.sha256', 'w', newline='\n').write(f'{h} *{os.path.basename(zp)}\n')
print(zp, os.path.getsize(zp), 'sha256', h)
