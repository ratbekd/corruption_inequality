"""Reproduce the audited handling of the supplied, incomplete 2024 extract."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import hashlib,json
import pandas as pd
P=Path(__file__).resolve().parent
source=P/'raw/wbes_indicators_20241111_original.csv'
d=pd.read_csv(source,encoding='latin-1',low_memory=False)
valid=d.cabr.astype(str).str.fullmatch('[A-Z]{3}') & pd.to_numeric(d.year,errors='coerce').notna()
audit=json.loads((P/'results/wbes_file_audit.json').read_text( encoding='utf-8'))
assert hashlib.sha256(source.read_bytes()).hexdigest()==audit['sha256'], 'Unexpected source: re-audit before processing'
assert len(d)==1048576 and valid.sum()==1048575
clean=d.loc[valid & ~((d.cabr=='SVK') & (pd.to_numeric(d.year,errors='coerce')==2019))].copy()
clean.to_csv(P/'raw/wbes_indicators_20241111.csv',index=False)
print('Excluded malformed final record and whole partial SVK 2019 survey; wrote',len(clean),'rows')
