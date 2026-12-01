"""Reproduce the supplied archive's Table 4 and readiness audit."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import argparse,subprocess,sys,zipfile
P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--archive',type=Path,default=P/'raw/roadsdata.zip');args=ap.parse_args()
root=P/'data_audit/extracted';root.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(args.archive) as z:
 for n in z.namelist():
  r=Path(n)
  if r.is_absolute() or '..' in r.parts:raise ValueError(n)
  if not n.endswith('/'):(root/r).parent.mkdir(parents=True,exist_ok=True);(root/r).write_bytes(z.read(n))
# No archived Stata programs are executed.
subprocess.run([sys.executable,str(P/'audit_archive.py'),str(args.archive)],check=True)
for name in ['reproduce_table4.py','assess_readiness.py','build_report.py']:
 subprocess.run([sys.executable,str(P/name)],check=True)
