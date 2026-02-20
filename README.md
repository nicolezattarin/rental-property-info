# Airbnb Property Info

Scrape Airbnb listing data for a target city and generate an analysis package focused on laundry-related investment opportunity.

## Project scope

This repository includes:

- A Selenium scraper (`scrape.py`) that discovers listing URLs and extracts listing-level details.
- A notebook analysis pipeline (`analysis.ipynb`) that produces a presentation-ready report.
- Exported assets (CSV, HTML, PDF, and PNG charts) for sharing results.

## Current outputs

- Structured data: `output/airbnb_complete_Reggio-Calabria_RC.csv`
- Interactive report: `output/laundry_investment_report.html`
- Static report: `airbnb_listings_analysis.pdf`
- Charts: `imgs/ratios.png`, `imgs/rating_beds.png`, `imgs/bed_bath.png`

## Preview

![Laundry Ratios](imgs/ratios.png)
![Rating and Beds](imgs/rating_beds.png)
![Beds and Baths](imgs/bed_bath.png)

## Data collected per listing

- `location`
- `URL`
- `property type`
- `number of bedrooms`
- `max guests`
- `number of beds`
- `cleaning fee`
- `cleaning service`
- `number of baths`
- `has_washer`
- `has_dryer`
- `rating`

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install selenium webdriver-manager beautifulsoup4 pandas numpy jupyter plotly matplotlib seaborn
```

## Usage

### 1) Configure scraper

Open `scrape.py` and adjust:

- `CITY`: Airbnb location slug, e.g. `Reggio-Calabria--RC`
- `START_FROM` and `START_FROM_SEARCH_NUMBER`: optional resume controls
- `SKIP_EXTRA_PASSES`: skip additional coverage passes
- `PERFORM_ONLY_EXTRA_PASSES`: if `True`, skips the main room-type/price loop
- `max_urls_to_scrape`: optional testing limit

### 2) Run scraper

```bash
python scrape.py
```

### 3) Run analysis notebook

```bash
jupyter notebook analysis.ipynb
```

Run all notebook cells to regenerate the HTML/PDF style outputs.

## Checkpoints and progress

- `checkpoints/airbnb_checkpoint_<CITY>.json`: discovered URL checkpoint
- `progress/airbnb_scrape_progress_<CITY>.json`: detail-scrape progress tracker
- `backup/`: archived artifacts from prior runs

## Repository layout

- `scrape.py`: end-to-end scraping pipeline
- `utils.py`: Selenium helpers (driver setup, pagination, URL collection, checkpoint save)
- `analysis.ipynb`: analytics + report generation
- `pipeline_example.ipynb`: alternate notebook pipeline example
- `output/`: generated data and report files
- `imgs/`: exported static charts for publication

## Troubleshooting

### ChromeDriver connection error

If `webdriver_manager` cached an incompatible driver:

```bash
rm -rf ~/.wdm/drivers/chromedriver/
python scrape.py
```

## Responsible use

Use this project in compliance with Airbnb Terms of Service, local laws, and privacy rules. This repository is for research/education and is not affiliated with Airbnb.
