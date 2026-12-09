.PHONY: setup data run test notebook clean
setup:      ## create virtual environment and install packages
	python3 -m venv .venv && . .venv/bin/activate && pip install --upgrade pip && pip install -r requirements.txt
data:       ## regenerate the synthetic raw data
	python -m src.generate_synthetic_data
run:        ## clean data, run all analyses, write figures/tables/GIS/brief
	python -m src.run_pipeline
test:       ## unit tests
	python -m pytest -q
notebook:   ## open the narrated notebook
	jupyter notebook notebooks/01_donor_reporting_eda.ipynb
clean:      ## remove generated outputs (raw data kept)
	rm -rf data/interim data/processed/* reports/figures/* reports/tables/* reports/maps/* gis/*.csv gis/*.geojson reports/*.csv reports/*.md
