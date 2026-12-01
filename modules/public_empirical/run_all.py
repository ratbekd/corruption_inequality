
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import subprocess,sys,json
P=Path(__file__).resolve().parent
def run(script,*args):subprocess.run([sys.executable,str(P/script),*map(str,args)],cwd=P,check=True)
run('check_analysis.py')
run('prepare_wbes.py')
run('analyse_wbes.py',P/'raw/wbes_indicators_20241111.csv','--mapping',P/'config/wbes_mapping.json')
run('analyse_afro.py',P/'raw/afrobarometer_round9.sav')
# Also recreate the selected numeric extract and source dictionary for verification.
run('read_sav_local.py',P/'raw/afrobarometer_round9.sav',P/'raw/afro_selected')
run('verify_real_data.py')
run('build_report.py')
(P/'results/status.json').write_text(json.dumps(dict(status='Completed real-data diagnostics',Afrobarometer_respondents=53444,Afrobarometer_countries=39,WBES_primary_countries=92,WBES_scope='Incomplete supplied November 2024 extract; whole partial SVK2019 excluded',main_manuscript_changed=False),indent=2)+'\n', encoding='utf-8')
print('Completed analyses and report rebuilt from original supplied inputs.')
