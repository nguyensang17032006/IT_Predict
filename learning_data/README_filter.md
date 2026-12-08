# Filter refactor
Back up or commit existing files first. Move the old filters directory out of learning_data before extracting this ZIP into IT_Predict. After verification, archive filters_v2, run_filter_v2.py, validate_filter.py and README_filter_v2.md outside learning_data. Preserve processed and raw data.
Run: python -m learning_data.run_filter
Output: learning_data/processed/filtered/ (separate from historical V1/V2 results).
No new dependencies.
