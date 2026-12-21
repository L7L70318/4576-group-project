"""Ordered, single-pass final research pipeline."""
from importlib import import_module

import yaml

from project.paths import ROOT


def run_extension(study=None):
    with (ROOT / "configs/final_studies.yaml").open(encoding="utf-8") as stream:
        groups = yaml.safe_load(stream)["stages"]
    if study is not None:
        groups = {study: groups[study]}
    completed = set()
    for group, stages in groups.items():
        for stage in stages:
            if stage in completed:
                raise ValueError(f"Duplicate research stage: {stage}")
            module, entry = stage.rsplit(".", 1)
            print(f"[{group}] {module}", flush=True)
            function = getattr(import_module("project." + module), entry)
            if module.startswith("positioning_studies.extension1_"):
                function([])
            else:
                function()
            completed.add(stage)
