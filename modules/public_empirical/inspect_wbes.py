
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import argparse,json,pandas as pd
ap=argparse.ArgumentParser();ap.add_argument('file',type=Path);a=ap.parse_args()
d=pd.read_csv(a.file,nrows=5,dtype=str,encoding='utf-8-sig')
print(json.dumps({'columns':list(d.columns),'first_rows':d.fillna('').to_dict('records')},indent=2))
