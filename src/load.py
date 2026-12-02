import openpyxl, pandas as pd, numpy as np
def load(path):
    wb=openpyxl.load_workbook(path,data_only=True)
    out={}
    for ws in wb.worksheets:
        rows=[r for r in ws.iter_rows(min_row=2,values_only=True) if r[0] is not None]
        s=pd.Series([r[1] for r in rows],index=pd.to_datetime([r[0] for r in rows])).sort_index()
        out[ws.title]=s.astype(float)
    return out
