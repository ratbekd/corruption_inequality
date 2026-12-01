"""Export the paper's analytical inputs to Stata 14+ files without changing CSVs."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,re,hashlib
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent
patterns=[
 'expanded_analysis/firm_panel_expansion/cache/analytical_interviews.csv',
 'expanded_analysis/firm_panel_expansion/cache/adjacent_growth_pairs.csv',
 'expanded_analysis/firm_panel_expansion/cache/dispersion_levels.csv',
 'expanded_analysis/firm_panel_expansion/cache/dispersion_changes.csv',
 'modules/public_empirical/raw/afro_selected/afro_round9_selected.csv',
 'modules/public_empirical/results/wbes/selected_indicator_records.csv',
 'modules/normalized_wgi_results/normalized_wgi/inputs/*_panel.csv',
 'modules/normalized_wgi_results/normalized_wgi/results/*_panel.csv',
 'modules/official_pip_results/official_pip/inputs/pip.csv',
 'modules/official_pip_results/official_pip/reference_inputs/*.csv',
 'modules/pooled_swiid/sources/*.csv',
 'modules/Firm_panel_followup_package/sources/*.csv',
 'modules/Differential_firm_growth_analysis/earnings_growth/*input.csv',
 'modules/Firm_mechanism_analysis/firm_mechanisms/clean_firm_panel.csv',
 'sources/*.csv']
files=sorted({f for pattern in patterns for f in P.glob(pattern)})
if not files:
    raise SystemExit(
        f"No analytical CSV files found under {P}. Extract the entire replication ZIP, "
        "preserving its subfolders, then run this script inside whole_paper_replication. "
        "Creating data_stata alone will not restore the missing input data."
    )
(P/'data_stata').mkdir(parents=True, exist_ok=True)
index=[]
for f in files:
    d=pd.read_csv(f,low_memory=False,dtype={'firm':str})
    names={};used=set()
    for c in d.columns:
        base=re.sub(r'[^A-Za-z0-9_]','_',c)
        if not base or base[0].isdigit():base='v_'+base
        name=base[:32];j=1
        while name in used or name in {'if','in','using','_all','_n','_N','double','float','long','int','byte'}:
            suffix='_'+str(j);name=base[:32-len(suffix)]+suffix;j+=1
        used.add(name);names[c]=name
    d=d.rename(columns=names)
    for c in d:
        if pd.api.types.is_bool_dtype(d[c]):d[c]=d[c].astype('int8')
        elif pd.api.types.is_object_dtype(d[c]) or pd.api.types.is_string_dtype(d[c]):
            d[c]=d[c].fillna('').astype(str)
    numeric=d.select_dtypes('number')
    assert not np.isinf(numeric.to_numpy()).any(),str(f)
    dest=P/'data_stata'/f.relative_to(P).with_suffix('.dta')
    dest.parent.mkdir(parents=True,exist_ok=True)
    d.to_stata(dest,write_index=False,version=118)
    back=pd.read_stata(dest,convert_categoricals=False)
    assert list(back)==list(d) and len(back)==len(d)
    for c in d:
        if pd.api.types.is_numeric_dtype(d[c]):
            np.testing.assert_allclose(d[c],back[c],rtol=0,atol=0,equal_nan=True)
        else:assert d[c].tolist()==back[c].tolist(),(f,c)
    index.append(dict(source_csv=str(f.relative_to(P)),stata_file=str(dest.relative_to(P)),rows=len(d),columns=len(d.columns),column_map=names,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),exact_roundtrip=True))
(P/'data_stata/INDEX.json').write_text(json.dumps(index,indent=2)+'\n', encoding='utf-8')
pd.DataFrame([{k:v for k,v in row.items() if k!='column_map'} for row in index]).to_csv(P/'data_stata/INDEX.csv',index=False)
print(f'Exported and exactly round-trip checked {len(index)} Stata datasets.')
