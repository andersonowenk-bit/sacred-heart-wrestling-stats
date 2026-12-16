build:
	python -m stats.build

stats:
	python -m stats.compute

dashboard:
	streamlit run dashboard/app.py

test:
	pytest -q

.PHONY: build stats dashboard test
