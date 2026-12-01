"""Write inputs/paper_economy_waves.csv: the 289 economy-wave surveys of the harmonized payment sample.

The electricity analyses restrict the standardized file to these surveys (283 match in the 11 November 2026 release).
Source: expanded_analysis/firm_panel_expansion/cache/analytical_interviews.csv (bundled).
Run: python make_survey_list.py
"""
import pandas as pd

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


def main():
    src = C.EST_DIR / 'cache' / 'analytical_interviews.csv'
    h = pd.read_csv(src, usecols=['country', 'year'])
    p = h.dropna().drop_duplicates().astype({'year': int}).rename(columns={'country': 'economy', 'year': 'wave'})
    p = p.sort_values(['economy', 'wave'])
    C.INPUTS.mkdir(exist_ok=True)
    p.to_csv(C.SURVEY_LIST, index=False)
    print('wrote', C.SURVEY_LIST, len(p), 'surveys,', p.economy.nunique(), 'economies')


if __name__ == '__main__':
    main()
