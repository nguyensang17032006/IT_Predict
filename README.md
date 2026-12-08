# CareerPredict — Demand-driven article collection (cách 2)

## Local Windows
From project root install existing backend, crawler_pipeline and learning_data requirements. Run `python crawler_pipeline/service.py` for admin job pipeline, `cd backend; python app.py` for API, and `cd frontend; npm ci; npm run dev` for UI in separate terminals. Preserve existing .env and datasets. Do not run multiple article writers concurrently.

## Data pipeline
`python -m learning_data.run_sync --build-registry` builds the strict intersection of active jobs_clean skills and locally available roadmap.sh curriculum. `--initial --limit 0` collects tutorial lessons only. `--sync-registry` rebuilds registry and collects new/pending skills, revisits known tutorial hubs after seven days, discovers new lessons and verifies due existing records. The admin all/preprocessing pipeline invokes this after successful preprocessing. Individual source-only crawls do not update jobs_clean; run preprocessing afterward. Removed skills leave the registry but article history is retained. Retry pending skills on subsequent sync. `--refresh --limit 0` checks existing articles. Manual input remains optional (`--input learning_data/article_links.csv`).

Automated collection requires permission from the relevant source; environment flags do not grant permission. Only enable GFG_SEARCH_AUTHORIZED=1 and GFG_COLLECTION_ENABLED=1 if authorized. Set GFG_BROWSER_BINARY to your local browser path if needed. Without authorization the automatic step rebuilds registry only. Stop on access denial. No article bodies stored. No bulk topic gap searches during dataset crawl.

## Roadmap
Generate endpoint reads curriculum and persisted mapping, validates current active article/version, falls back to local metadata matching, and searches only missing requested topics (24h retry cooldown). Writes newly verified articles and mapping, then retrieves updated metadata and builds the sequential schedule. Unmapped topics remain visible. Optional LLM enrichment uses retrieved topic/chapter/article title and time constraints to suggest practice, not to invent links or change the schedule. Configure ROADMAP_LLM_API_KEY and ROADMAP_LLM_MODEL in existing environment. Without LLM configuration or on failure deterministic schedule remains. Metadata matching is not proof of article content. Optional legacy pgvector index is not used by this endpoint; current retrieval is structured local retrieval, not semantic vector RAG.

## Limits
Synchronous Selenium can make first roadmap slow. No live GfG, LLM, browser UI or Docker integration test performed. Seven-day refresh is a default policy, not a separate background scheduler. Existing Docker config unchanged; this integration targets local execution. If a process is forcibly killed, verify no writer remains before removing stale sync.lock. Keep backups of local data before replacing project.
