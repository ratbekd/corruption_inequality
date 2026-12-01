"""Compare saved estimates, treating serialized spline knots as numeric values."""
from pathlib import Path
import json
import os
import sys
import numpy as np
import pandas as pd

os.environ['PYTHONUTF8'] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, 'reconfigure'):
        stream.reconfigure(encoding='utf-8', errors='backslashreplace')

P = Path(__file__).resolve().parent
RTOL = 1e-7
ATOL = 1e-8
REGION_CI_ATOL = 1e-4


def compare_frames(actual, expected, region_ci_atol=None):
    """Compare saved results, parsing knots and allowing CI-only numeric drift."""
    pd.testing.assert_index_equal(actual.columns, expected.columns)
    pd.testing.assert_index_equal(actual.index, expected.index)
    if 'knots' in expected.columns:
        for position, (left, right) in enumerate(zip(actual['knots'], expected['knots'])):
            arrays = []
            for value in (left, right):
                try:
                    parsed = json.loads(value) if isinstance(value, str) else value
                    array = np.asarray(parsed, dtype=float)
                except (ValueError, TypeError) as exc:
                    raise AssertionError(f'Invalid knots at row {position}: {value!r}') from exc
                if array.ndim != 1 or not array.size or not np.isfinite(array).all():
                    raise AssertionError(f'Invalid knots at row {position}: {value!r}')
                arrays.append(array)
            if arrays[0].shape != arrays[1].shape:
                raise AssertionError(f'Knot count differs at row {position}')
            np.testing.assert_allclose(
                arrays[0], arrays[1], rtol=RTOL, atol=ATOL,
                equal_nan=False, err_msg=f'Numeric knots differ at row {position}'
            )
        actual = actual.drop(columns='knots')
        expected = expected.drop(columns='knots')
    if region_ci_atol is not None:
        ci_columns = [column for column in ('region_lower', 'region_upper')
                      if column in expected.columns]
        for column in ci_columns:
            np.testing.assert_allclose(
                actual[column], expected[column], rtol=RTOL, atol=region_ci_atol,
                equal_nan=True, err_msg=f'Confidence interval differs: {column}'
            )
        actual = actual.drop(columns=ci_columns)
        expected = expected.drop(columns=ci_columns)
    pd.testing.assert_frame_equal(
        actual, expected, check_dtype=False, check_exact=False, rtol=RTOL, atol=ATOL
    )


def main():
    rows = json.loads((P/'validation_expected/map.json').read_text(encoding='utf-8'))
    output = P/'validation_logs/saved_estimate_comparison.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({'passed': False, 'status': 'running'}), encoding='utf-8')
    checked = []
    for row in rows:
        try:
            actual = pd.read_csv(P/row['actual'], encoding='utf-8')
            expected = pd.read_csv(P/row['expected'], encoding='utf-8')
            ci_atol = (REGION_CI_ATOL
                       if row['actual'] ==
                       'modules/Firm_panel_followup_package/results/dispersion_slopes.csv'
                       else None)
            compare_frames(actual, expected, region_ci_atol=ci_atol)
        except Exception as exc:
            output.write_text(json.dumps({
                'passed': False, 'failed_file': row['actual'],
                'error': str(exc), 'completed': checked
            }, indent=2), encoding='utf-8')
            raise
        checked.append(row)
        print('PASS', row['actual'])
    output.write_text(json.dumps({
        'passed': True, 'comparisons': checked, 'rtol': RTOL, 'atol': ATOL,
        'dispersion_region_ci_atol': REGION_CI_ATOL,
        'knots_comparison': 'Parsed numeric arrays; same tolerances as scalar estimates'
    }, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
