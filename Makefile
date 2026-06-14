install:
	pip install -r requirements.txt
run:
	python backend/run.py
test:
	python -m pytest tests/ -v
eval:
	python evaluate.py
datasets:
	python finetune/create_fundamental_dataset.py
	python finetune/create_report_dataset.py
check:
	python check_env.py
sync-skills:
	python scripts/sync_skills.py
