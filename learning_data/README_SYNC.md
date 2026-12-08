# CareerPredict learning data — steps 1–5
Run from the project root (parent of learning_data). Install `python -m pip install -r learning_data/requirements.txt`. Set YOUTUBE_API_KEY in the project root .env (UTF-8); never commit it. Live collection requires actual permission and compliance with source terms; --authorized is only confirmation, not permission.

Commands:
- `python -m learning_data.run_sync --source all --live --authorized --pages 1`
- `python -m learning_data.run_sync --source coursera --live --authorized`
- `python -m learning_data.run_sync --source youtube --live --authorized --pages 1`
- `python -m learning_data.run_sync --source coursera --input learning_data/raw/coursera_courses.json`
- `python -m learning_data.run_export` (existing state, no API)
- `python -m unittest discover -s learning_data/tests -v`

The ZIP contains code, not collected datasets. Keep existing state.json if preserving IDs, timestamps and history matters. A fresh start loses these and search results may differ. Existing root learning_resources.csv is obsolete; new CSVs are in resources/, metadata/, management/ under processed/unified/. Legacy scripts are retained for compatibility, not required. The full JSON remains for compatibility. Export-only cannot recover thumbnails missing from old state; refresh YouTube to obtain them. Version 1.2 reprocesses existing records when seen again.

Five fixed CSV schemas: resources (12), Coursera metadata (8), YouTube metadata (6), validation (4), sync (11). JSON arrays are encoded as JSON strings in CSV. Validation and sync include all retained state IDs, even excluded/invalid; resources and metadata only eligible active records. Suspected missing records are excluded from recommendations immediately; inactive after three verified misses. Live Coursera collection does not establish catalog completeness. Only use --complete-catalog with a fresh independently verified complete local snapshot. Reports count records reaching sync, not duplicates already removed by collectors. Files are individually atomic, not a multi-file transaction; rerun export if interrupted. Close CSV files in Excel before exporting on Windows.

YouTube search uses youtube_queries.json by default. Refresh or delete API data within applicable policy deadlines; sync/export purges records older than 30 days, but does not schedule itself. Avoid indefinite backups of API data; offline inputs must be current and authorized. No live API tests in this release. No difficulty inference or roadmap generation added.
