# Running the notebooks in order

01_futures_preparation → 02_auxiliary_preparation → 03_data_checks → 04_overlap_validation.

From the project root, install with `python -m pip install -e ".[dev]"` and select the same Python kernel. The notebooks read cached inputs by default. Notebooks 01 and 02 have download switches. Notebooks 03 and 04 include test assertions and explicitly skip comparisons if the optional author benchmark is unavailable. The implementation is in src/project. Run the full pipeline with `python run_all.py`, adding `--offline` to use the raw cache.

The primary specification follows the conventions in Table Internet-I. See the project README for output paths and the methodology report for limitations of the business-day calendar and estimated dates.

The submitted notebooks omit execution outputs to protect WRDS data. Local exploratory checks regenerate files in the Git-ignored processing_exploration directory.
