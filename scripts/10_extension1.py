"""Offline Proposal Extension 1; cached WRDS/CFTC inputs are required."""
import argparse
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))

if __name__=='__main__':
    from project.extension1 import run_extension1
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'results/extension/extension1_20261102')
    args=parser.parse_args()
    print(run_extension1(args.output_dir))
