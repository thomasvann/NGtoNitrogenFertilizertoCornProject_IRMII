"""Folder locations. Override with environment variables DATA_DIR, OUT_DIR, UFC_XLSX or BBG_XLSX."""
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DATA = os.environ.get('DATA_DIR', os.path.join(ROOT, 'data'))
OUT = os.environ.get('OUT_DIR', os.path.join(ROOT, 'output'))
BBG_XLSX = os.environ.get('BBG_XLSX', os.path.join(DATA, 'BloombergData.xlsx'))
_ufc = os.path.join(DATA, 'UFC1_1.xlsx')
# UFC1_1.xlsx and BloombergData.xlsx share identical Sheet1/Spot/ammonia/Corn 1/nat gas/Crude sheets, so either works here
UFC_XLSX = os.environ.get('UFC_XLSX', _ufc if os.path.exists(_ufc) else BBG_XLSX)
FIG = os.path.join(OUT, 'figures')        # write-up figures (Figs 1-13)
POSTER = os.path.join(OUT, 'poster')      # poster figures
RES = os.path.join(OUT, 'results')        # JSON results behind every figure
TMP = os.path.join(OUT, 'intermediate')   # files passed between scripts
for _d in (FIG, POSTER, RES, TMP): os.makedirs(_d, exist_ok=True)
