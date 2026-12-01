"""Offline replication from bundled analytical inputs. No PDF is generated.

The electricity step needs one external input that the package cannot ship: the World Bank
Enterprise Surveys standardized file
WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta (see
modules/electricity_outages/README.md). Pass its path with --wbes-standardized, set
WBES_STANDARDIZED_DTA, or place it in modules/electricity_outages/input/. Without it the step
is reported as skipped and every other step still runs."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import argparse, json, os, subprocess, sys, time
ROOT=Path(__file__).resolve().parent
STEPS={
 'theory_original':['verify_original_model.py'],
 'theory_monitoring':['verify_revision.py'],
 'theory_cost':['verify_cost_sensitivity.py'],
 'positive_share':['modules/positive_share/scripts/reproduce.py'],
 'expanded':['expanded_analysis/firm_panel_expansion/run_all.py'],
 'hurdle_moments':['expanded_analysis/firm_panel_expansion/hurdle_bootstrap/reproduce.py','..'],
 'payment_fraction':['expanded_analysis/firm_panel_expansion/hurdle_bootstrap/payment_fraction_reliance.py','..'],
 'hurdle_bootstrap':['expanded_analysis/firm_panel_expansion/hurdle_bootstrap/hurdle_bounds.py','..'],
 'lee_pooled':['expanded_analysis/firm_panel_expansion/hurdle_bootstrap/lee_pooled.py','..'],
 'electricity':['modules/electricity_outages/scripts/run_all.py'],
 'public':['modules/public_empirical/run_all.py'],
 'audit':['monitoring_benchmark/run_all.py'],
 'pooled_swiid':['modules/pooled_swiid/reproduce_pooled_swiid.py'],
 'country':['modules/normalized_wgi_results/normalized_wgi/rerun_score.py'],
 'four_country':['modules/Firm_panel_followup_package/analyse_panel.py'],
 'deflator_invariance':['modules/Firm_panel_followup_package/validate_deflators.py'],
 'classification':['modules/Firm_panel_followup_package/classification_sensitivity.py'],
 'dispersion_replay':['modules/Firm_panel_followup_package/replay_dispersion.py'],
 'earlier_payment':['modules/Firm_mechanism_analysis/firm_mechanisms/analyse.py'],
 'earlier_growth':['modules/Differential_firm_growth_analysis/earnings_growth/analyse.py'],
 'earlier_growth_balanced':['modules/Differential_firm_growth_analysis/earnings_growth/bootstrap_balanced.py'],
 'earlier_growth_verify':['modules/Differential_firm_growth_analysis/earnings_growth/verify.py'],
 'saved_estimate_check':['verify_saved_estimates.py'],
 'stata_export':['export_stata_data.py'],
}
# Inputs that this public repository does not ship (provider terms bar redistribution).
# See DATA_ACCESS.md. A step whose inputs are missing is reported as skipped.
_EI='expanded_analysis/firm_panel_expansion/cache/analytical_interviews.csv'
_FP='modules/Firm_panel_followup_package/sources/panel_input.csv'
RESTRICTED_INPUTS={
 'positive_share':['modules/positive_share/data/wbes_share_source.csv'],
 'expanded':[_EI],'hurdle_moments':[_EI],'payment_fraction':[_EI],'hurdle_bootstrap':[_EI],'lee_pooled':[_EI],
 'public':['modules/public_empirical/raw/wbes_indicators_20241111.csv','modules/public_empirical/raw/afrobarometer_round9.sav'],
 'audit':['monitoring_benchmark/raw/roadsdata.zip'],
 'four_country':[_FP],'deflator_invariance':[_FP],'classification':[_FP],'dispersion_replay':[_FP],
 'earlier_payment':['modules/Firm_mechanism_analysis/firm_mechanisms/clean_firm_panel.csv'],
 'earlier_growth':['modules/Differential_firm_growth_analysis/earnings_growth/panel_input.csv'],
 'earlier_growth_balanced':['modules/Differential_firm_growth_analysis/earnings_growth/panel_input.csv'],
 'earlier_growth_verify':['modules/Differential_firm_growth_analysis/earnings_growth/panel_input.csv'],
 'stata_export':[_EI,_FP],
}
HEAVY={'hurdle_bootstrap','lee_pooled','earlier_payment','country','four_country','dispersion_replay','earlier_growth','earlier_growth_balanced','earlier_growth_verify','saved_estimate_check'}
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--quick',action='store_true',help='Skip heavy resampling and its dependent verification; this is NOT full replication.')
 p.add_argument('--only',nargs='+',choices=list(STEPS),help='Run selected steps, in pipeline order. Dependencies must already exist.')
 p.add_argument('--list',action='store_true')
 p.add_argument('--wbes-standardized',metavar='PATH',help='Path to WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta for the electricity step.')
 args=p.parse_args()
 if args.list:
  print('\n'.join(STEPS));return
 logs=ROOT/'replication_logs';logs.mkdir(exist_ok=True)
 env=os.environ.copy();env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',MPLBACKEND='Agg')
 if args.wbes_standardized:env['WBES_STANDARDIZED_DTA']=str(Path(args.wbes_standardized).resolve())
 EXIT_MISSING_INPUT=3
 summary=[]
 for name,command in STEPS.items():
  if args.only and name not in args.only:continue
  if args.quick and name in HEAVY:continue
  missing=[f for f in RESTRICTED_INPUTS.get(name,[]) if not (ROOT/f).is_file()]
  if missing:
   summary.append(dict(step=name,returncode=None,seconds=0,status='skipped: restricted input missing ('+', '.join(missing)+')'))
   (logs/'run_status.json').write_text(json.dumps(summary,indent=2), encoding='utf-8')
   print('SKIPPED '+name+': restricted input not present; see DATA_ACCESS.md',flush=True);continue
  script=ROOT/command[0];start=time.time();print('Running '+name,flush=True)
  with (logs/(name+'.log')).open('w', encoding='utf-8') as f:
   run=subprocess.run([sys.executable,str(script),*command[1:]],cwd=script.parent,env=env,stdout=f,stderr=subprocess.STDOUT)
  skipped=run.returncode==EXIT_MISSING_INPUT and name=='electricity'
  summary.append(dict(step=name,returncode=run.returncode,seconds=round(time.time()-start,2),
                      status='skipped: external input missing' if skipped else ('ok' if run.returncode==0 else 'failed')))
  (logs/'run_status.json').write_text(json.dumps(summary,indent=2), encoding='utf-8')
  if skipped:
   print('SKIPPED electricity: the standardized Enterprise Surveys file is not present; see modules/electricity_outages/README.md',flush=True);continue
  if run.returncode:raise SystemExit('FAILED '+name+'; see replication_logs/'+name+'.log')
 if any(r['status'].startswith('skipped') for r in summary):print('Some steps were skipped because their inputs are not present, so replication is incomplete. See DATA_ACCESS.md.')
 print('Selected steps completed. No PDF generated.')
if __name__=='__main__':main()
