"""Official PIP Gini analysis; transparent source and comparability sensitivities."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import pandas as pd,numpy as np,json,hashlib
from analyse_hump import run

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OUT=HERE/'results'
OUT.mkdir(exist_ok=True)
raw=HERE/'inputs/pip.csv'
if not raw.exists(): raw=ROOT/'upload/pip.csv'
p=pd.read_csv(raw)
assert p.reporting_level.eq('national').all() and p.survey_coverage.eq('national').all()
assert p.estimation_type.eq('survey').all()
assert p.is_interpolated.eq(False).all()
assert p.gini.between(0,1).all() and p.gini.notna().all()
assert p.welfare_type.isin(['income','consumption']).all()
assert not p.duplicated(['country_code','reporting_year','welfare_type']).any()
assert p.survey_comparability.notna().all() and p.comparable_spell.notna().all()
p=p.rename(columns={'reporting_year':'year'})
p['gini_100']=100*p.gini
p['gini_measure']='Official PIP Gini estimate'
wgipath=HERE/'reference_inputs/wgi_cc_2026.csv'
if not wgipath.exists():wgipath=ROOT/'country_hump/results/wgi_cc_2026.csv'
w=pd.read_csv(wgipath).drop(columns='country_name')
p=p[p.year.ge(1996)].copy()
merged=p.merge(w,on=['country_code','year'],how='left',validate='many_to_one',indicator=True)
merged.to_csv(OUT/'pip_wgi_all_match_status.csv',index=False)
merged[merged._merge.ne('both')|merged.corruption.isna()].to_csv(OUT/'unmatched.csv',index=False)
matched=merged[merged._merge.eq('both')&merged.corruption.notna()].drop(columns='_merge')
assert len(matched)==1975
matched.to_csv(OUT/'official_all_matched_panel.csv',index=False)
matched[matched.distribution_type.eq('imputed')].to_csv(OUT/'flagged_imputed_distributions.csv',index=False)
nonimputed=matched[~matched.distribution_type.eq('imputed')].copy()
nonimputed.to_csv(OUT/'official_nonimputed_panel.csv',index=False)
# Select one observed comparable spell per country and welfare concept, without
# consulting coefficients, outcomes, p-values, or corruption level.
keys=['country_code','welfare_type','survey_comparability']
spells=nonimputed.groupby(keys,dropna=False).agg(n=('year','size'),start=('year','min'),end=('year','max'),
    comparable_spell=('comparable_spell','first'),spell_labels=('comparable_spell','nunique')).reset_index()
assert spells.spell_labels.eq(1).all()
spells.to_csv(OUT/'all_comparable_spells.csv',index=False)
selected=spells[spells.n.ge(2)].sort_values(['country_code','welfare_type','n','end','start','survey_comparability'],
    ascending=[True,True,False,False,False,False]).drop_duplicates(['country_code','welfare_type'])
selected.to_csv(OUT/'selected_comparable_spells.csv',index=False)
comparable=nonimputed.merge(selected[keys],on=keys,validate='many_to_one')
assert comparable.groupby(['country_code','welfare_type']).survey_comparability.nunique().eq(1).all()
comparable.to_csv(OUT/'official_comparable_panel.csv',index=False)
variants={'official_all_matched':matched,'official_nonimputed':nonimputed,'official_comparable':comparable}
coverage=[]
for label,data in variants.items():
    for welfare,a in data.groupby('welfare_type'):
        coverage.append(dict(sample=label,welfare=welfare,observations=len(a),countries=a.country_code.nunique(),
            first_year=a.year.min(),last_year=a.year.max(),micro=int(a.distribution_type.eq('micro').sum()),
            group=int(a.distribution_type.eq('group').sum()),imputed=int(a.distribution_type.eq('imputed').sum())))
pd.DataFrame(coverage).to_csv(OUT/'coverage.csv',index=False)
print(pd.DataFrame(coverage).to_string(index=False),flush=True)
# Same-key comparison with former approximations, without adding bin datasets.
comparisons=[]
for label in ['A_unsuffixed','B_suffix1']:
    group_path=HERE/'reference_inputs'/f'{label}_country_panel.csv'
    if not group_path.exists():group_path=ROOT/'country_hump/results'/f'{label}_country_panel.csv'
    grouped=pd.read_csv(group_path)
    c=matched[['country_code','year','welfare_type','gini_100']].merge(
        grouped[['country_code','year','welfare_type','gini_100']],on=['country_code','year','welfare_type'],
        suffixes=('_official','_grouped'),validate='one_to_one',how='outer',indicator=True)
    assert c._merge.eq('both').all()
    c['difference_official_minus_grouped']=c.gini_100_official-c.gini_100_grouped;c['grouped_variant']=label
    comparisons.append(c)
pd.concat(comparisons).to_csv(OUT/'official_vs_grouped.csv',index=False)
summaries=[]
for label in variants:
    print('START',label,flush=True)
    run(OUT/(label+'_panel.csv'),OUT/label,B=499,seed=20261105)
    s=pd.read_csv(OUT/label/'summary.csv');s.insert(0,'sample',label);summaries.append(s)
pd.concat(summaries,ignore_index=True).to_csv(OUT/'combined_summary.csv',index=False)
manifest={'analysis_date':'2026-11-05','requested_PIP_version':'20260922_2021_01_02_PROD',
    'requested_version_note':'Specified in the download link; response CSV contains PPP conversion factors but no embedded release/version identifier.',
    'sources':[{'file':f.name,'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
               for f in [raw,ROOT/'upload/wgidataset_with_sourcedata-2026.xlsx',wgipath] if f.exists()],
    'main_sample':'official_nonimputed','all_matched_role':'same-key comparison with former grouped-Gini estimates',
    'comparable_rule':'Nonimputed; >=2 matched years in one spell; largest matched observation count, then latest ending year, latest starting year, highest comparability code.',
    'survey_alignment':'PIP reporting_year used for annual WGI matching; fractional survey_year retained without flooring.',
    'inference':'Country CR1; 499 whole-country bootstrap draws; no causal identification; no extra covariates.'}
(OUT/'provenance.json').write_text(json.dumps(manifest,indent=2), encoding='utf-8')
print('COMPLETE',flush=True)
