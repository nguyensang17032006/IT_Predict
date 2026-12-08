# Extraction 2.1
Back up V1/V2 code and output before replacing. Extract into project root.
Run `python -m unittest discover -s learning_data/tests -p test_extraction.py`.
Run `python -m learning_data.run_extraction` (input processed/cleaned/courses_clean.json; output processed/enriched).
Use --output to test separately. No external dependencies. Rule-based labels are candidates, not verified ground truth. Unknown prerequisite is not absence of prerequisites. Inspect requirement_groups, especially needs_review and OR groups. Confidence refers to teaching evidence, not prerequisite certainty. Topics are skill labels. No changes to salary model or job taxonomy.
