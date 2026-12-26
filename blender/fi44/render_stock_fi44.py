"""FI-44 round R6: the stock side-by-side renders for every FI-44 row, through blender/lf40/render_liveries_lf40.py --stock (READ ONLY, same
cameras / light / view transform as the FI-44 renders). The LF-40 table has no row for some FI-44 keys (BDF Navy Gray: the LF-40 flies Navy
Hex), so this wrapper adds fi44_liv.STOCK_REF to the LF-40 table in memory before running the LF-40 script; no file under blender/lf40 changes.

  blender --background --factory-startup --python-exit-code 1 --python blender/fi44/render_stock_fi44.py -- --out <dir> --stock --keys k,k
"""
import os, sys, runpy
HERE = os.path.dirname(os.path.abspath(__file__))
LF40 = os.path.join(os.path.dirname(HERE), 'lf40')
sys.path[:0] = [LF40, HERE]
import lf40_liv
import fi44_liv as LV
for k, v in LV.STOCK_REF.items():
    lf40_liv.STOCK_REF.setdefault(k, v)
runpy.run_path(os.path.join(LF40, 'render_liveries_lf40.py'), run_name='__main__')
