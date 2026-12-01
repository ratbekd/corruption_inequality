
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import hashlib,json,pandas as pd
P=Path(__file__).resolve().parent;S=P/'data_audit/extracted/jpepublic';R=P/'results'
files={f.stem:pd.read_stata(f,convert_categoricals=False) for f in S.glob('*.dta')}
r=files['jperoaddata'];h=files['jpehouseholddata'];v=files['jperandomizationdata']
assert r.groupby('kecnum').audit.nunique().max()==1
assert h.groupby('desaid').audit.nunique().max()==1
assert r.desaid.is_unique and v.desaid.is_unique
joined=r[['desaid','audit','kecnum']].merge(v[['desaid','audit','kecnum']],on='desaid',how='left',suffixes=('_road','_baseline'),validate='one_to_one',indicator=True)
linked=joined._merge.eq('both')
assert joined.loc[linked,'audit_road'].eq(joined.loc[linked,'audit_baseline']).all() and joined.loc[linked,'kecnum_road'].eq(joined.loc[linked,'kecnum_baseline']).all()
counts=h.groupby('desaid').size()
result=dict(raw_files={k:dict(rows=len(d),villages=int(d.desaid.nunique()),subdistricts=int(d.kecnum.nunique())) for k,d in files.items()},archive_sha256=hashlib.sha256((P/'raw/roadsdata.zip').read_bytes()).hexdigest(),assignment_constant_within_subdistrict=True,village_linkage=dict(road_rows=len(joined),linked_to_balance_file=int(linked.sum()),unlinked_to_balance_file=int((~linked).sum()),assignment_agrees_for_linked_rows=True),households_per_village=dict(mean=float(counts.mean()),median=float(counts.median()),min=int(counts.min()),max=int(counts.max())),household_pce_proxy_nonmissing=int(h.zlhhexpcap.notna().sum()),resource_concentration_baseline='Not verified: no released population-baseline wealth Gini; predicted expenditure is measured in a late-project household survey.',baseline_poverty_field='zpercentpoorpra exists for 601 of 606 balance-file villages; poverty prevalence is not wealth concentration. Timing requires additional documentation before a moderator design.',new_heterogeneity_run=False,go_no_go='No-go for treating a sample Gini of late-project predicted expenditure as baseline wealth inequality. Archive reproduction supports an enforcement–extraction component; the four requested mechanisms require additional measurement/identification.')
(R/'readiness.json').write_text(json.dumps(result,indent=2), encoding='utf-8');print(json.dumps(result,indent=2))
# Compare journal rounded benchmarks with the reproduction, without overwriting either.
a=pd.read_csv(R/'table4_reproduction.csv');t=json.loads((P/'published_targets.json').read_text( encoding='utf-8'));rows=[]
lookup={'none':'none','engineer':'z7enumcode','audit randomization stratum':'auditstratnum'}
for p in t['specifications']:
 z=a[a.outcome.eq('lndiffeall4mainancil')&a.fixed_effects.eq(lookup[p['fixed_effects']])].iloc[0]
 rows.append(dict(fixed_effects=p['fixed_effects'],journal_coefficient=p['audit_coefficient'],archive_reproduced_coefficient=z.audit_estimate,journal_se=p['clustered_se'],archive_legacy_se=z.legacy_areg_se,fullrank_cr1_se=z.se,journal_p=p['published_p'],archive_legacy_p=z.legacy_areg_p,fullrank_cr1_p=z.p,journal_rounding_match=round(z.audit_estimate,3)==p['audit_coefficient'] and round(z.legacy_areg_se,3)==p['clustered_se']))
pd.DataFrame(rows).to_csv(R/'journal_archive_comparison.csv',index=False)
