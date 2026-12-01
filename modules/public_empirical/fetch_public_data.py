"""Download the two listed public inputs on a machine with permitted access."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import urllib.request,argparse,json,hashlib
P=Path(__file__).resolve().parent
FILES={
 'wbes':('https://datacatalogfiles.worldbank.org/ddh-published-v2/0037947/5/DR0094302/indicators_long_view_November_11_2024.csv','wbes_indicators_20241111.csv'),
 'afro':('https://www.afrobarometer.org/wp-content/uploads/2025/06/R9.Merge_39ctry.20Nov23.final_.release_Updated.4Jun25-3.sav','afrobarometer_round9.sav')}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--only',choices=FILES);a=ap.parse_args()
 raw=P/'raw';raw.mkdir(exist_ok=True);log=[]
 for name in ([a.only] if a.only else FILES):
  url,filename=FILES[name];dest=raw/filename
  try:
   if not dest.exists():
    part=dest.with_suffix(dest.suffix+'.part')
    with urllib.request.urlopen(url,timeout=30) as response,part.open('wb') as f:
     while True:
      b=response.read(1024*1024)
      if not b:break
      f.write(b)
    with part.open('rb') as f:head=f.read(512)
    if name=='afro' and head[:4] not in [b'$FL2',b'$FL3']:raise ValueError('Response is not an SPSS system file')
    if name=='wbes' and (b'<html' in head.lower() or b'<!doctype' in head.lower()):raise ValueError('Response is HTML, not the indicator CSV')
    part.replace(dest)
   h=hashlib.sha256()
   with dest.open('rb') as f:
    for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
   log.append(dict(dataset=name,status='downloaded',path=str(dest),source_url=url,sha256=h.hexdigest(),bytes=dest.stat().st_size))
  except Exception as e:
   log.append(dict(dataset=name,status='not_downloaded',source_url=url,error=str(e)))
 (P/'results/download_status.json').write_text(json.dumps(log,indent=2)+'\n', encoding='utf-8')
 print(json.dumps(log,indent=2))
if __name__=='__main__':main()
