"""Rebuild from cached selected interviews, or optionally from the original archives."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import subprocess,sys,argparse
P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--from-archives',action='store_true');a=ap.parse_args()
scripts=(['extract_metadata.py','harmonize.py','coverage_followup.py'] if a.from_archives else [])+['build_samples.py','analyse.py','verify.py','report.py','write_insert.py']
for script in scripts:
 print('Running',script,flush=True);subprocess.run([sys.executable,str(P/script)],cwd=P,check=True)
print('Completed coverage audit, fixed-specification diagnostics and report.')
