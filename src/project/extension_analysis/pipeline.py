"""Ordered entry point for the complete model-stability extension."""

from . import (
    concentration,
    decomposition,
    portfolio_audit,
    positioning_factor,
    robust_framework,
    size_calibration,
    stability,
    table_robustness,
    vix_states,
)


def run_extension():
    """Rebuild all reported extension tables and figures in dependency order."""
    stages = [
        ("1/9 rolling stability and break tests", stability.main),
        ("2/9 P1/P2 source decomposition", decomposition.main),
        ("3/9 P1/P2 construction audit", portfolio_audit.main),
        ("4/9 concentration mechanism", concentration.main),
        ("5/9 finite-sample size calibration", size_calibration.main),
        ("6/9 robust testing framework", robust_framework.main),
        ("7/9 paper-table robustness", table_robustness.main),
        ("8/9 VIX-state robustness", vix_states.main),
        ("9/9 trader-positioning factor", positioning_factor.main),
    ]
    for label, stage in stages:
        print(f"\n[extension] {label}")
        stage()
