"""Inventory Olken's supplied replication ZIP without executing archived code.
Usage: python audit_archive.py /path/to/roadsdata.zip
This audits variables and source code; it does not claim to reproduce estimates.
"""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import argparse,hashlib,json,re,zipfile
import pandas as pd
P=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('archive',type=Path);args=parser.parse_args()
out=P/'data_audit';out.mkdir(exist_ok=True);raw=out/'extracted';raw.mkdir(exist_ok=True)
records=[];candidate_fields=[];code_lines=[]
terms=re.compile(r'wealth|inequal|gini|asset|land|poor|poverty|elite|educ|salary|audit|invit|comment|strat|district|engineer|missing|material|labor|labour',re.I)
with zipfile.ZipFile(args.archive) as z:
 for info in z.infolist():
  rel=Path(info.filename)
  if info.is_dir():continue
  if rel.is_absolute() or '..' in rel.parts:raise ValueError('Unsafe archive path: '+info.filename)
  rec=dict(path=info.filename,uncompressed_bytes=info.file_size)
  if rel.suffix.lower() not in ['.dta','.do','.txt','.csv','.log','.md','.r','.py']:
   rec['status']='listed, not opened';records.append(rec);continue
  data=z.read(info);f=raw/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data);rec['sha256']=hashlib.sha256(data).hexdigest()
  if rel.suffix.lower()=='.dta':
   try:
    reader=pd.read_stata(f,iterator=True,convert_categoricals=False);labels=reader.variable_labels();d=reader.read()
    rec.update(status='read',raw_rows=len(d),columns=len(d.columns),variable_labels=labels,missing_counts={k:int(d[k].isna().sum()) for k in d})
    for name in d:
     if terms.search(name+' '+labels.get(name,'')):candidate_fields.append(dict(file=info.filename,variable=name,label=labels.get(name,''),nonmissing=int(d[name].notna().sum()),timing_and_role='Unverified: candidate only; requires code/questionnaire confirmation.'))
   except Exception as e:rec.update(status='read failed',error=repr(e))
  elif rel.suffix.lower() in ['.do','.txt','.log','.md','.r','.py']:
   text=data.decode('utf-8',errors='replace');rec['status']='read as text; never executed'
   for i,line in enumerate(text.splitlines(),1):
    if terms.search(line) or re.search(r'\b(regress|reg|areg|xtreg|ivreg|cluster|vce)\b',line):code_lines.append(dict(file=info.filename,line=i,text=line))
  else:rec['status']='extracted; not interpreted'
  records.append(rec)
summary=dict(archive=str(args.archive),archive_sha256=hashlib.sha256(args.archive.read_bytes()).hexdigest(),files=records,candidate_fields=candidate_fields,matching_code_lines=code_lines,estimates_reproduced=False,interpretation='Raw rows are not analytical samples. Candidate names/labels do not establish baseline timing or the randomization design. No archived code has been executed.')
(out/'inventory.json').write_text(json.dumps(summary,indent=2,default=str), encoding='utf-8');print('Inventory saved:',out/'inventory.json')
