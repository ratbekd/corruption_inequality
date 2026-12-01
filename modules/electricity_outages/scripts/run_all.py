"""Run every electricity analysis, then verify the results.

Usage:
  python run_all.py [--raw PATH_TO_New_Comprehensive_October_26_2026.dta]

The standardized Enterprise Surveys file is not shipped with the package (see ../README.md).
The script looks for it, in order, at --raw, at the WBES_STANDARDIZED_DTA environment variable,
and at ../input/New_Comprehensive_October_26_2026.dta. If none exists it exits with code 3,
which reproduce_all.py reports as "skipped: external input missing".

Runtime: about 4-5 minutes in total on one core, including the first read of the 1.5 GB file;
later runs reuse a cached column subset in ../work/.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C  # noqa: E402

STEPS = ['s1_outage_gradients.py', 's2_supply_lost_and_reliance.py',
         's3_location_corruption.py', 's4_national_corruption.py', 'verify.py']


def main():
    raw = C.raw_path()                      # exits with code 3 if the input is missing
    env = dict(os.environ, WBES_STANDARDIZED_DTA=str(raw))
    C.load_subset(raw)                      # read once; later steps use the cache
    for step in STEPS:
        print(f'\n=== {step} ===', flush=True)
        rc = subprocess.run([sys.executable, str(HERE / step)], cwd=HERE, env=env).returncode
        if rc != 0:
            sys.exit(f'{step} failed with exit code {rc}')
    print('\nAll electricity analyses ran and passed verification.')


if __name__ == '__main__':
    main()
