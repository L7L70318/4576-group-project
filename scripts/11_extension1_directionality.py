"""Revised Extension 1: contemporaneous, forward and reverse predictive tests."""
import argparse
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
if __name__=='__main__':
    from project.extension1_directionality import run_directionality
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'results/extension/extension1_directionality_20261102')
    args=parser.parse_args()
    print(run_directionality(args.output_dir))
