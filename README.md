# Airbnb Property Info

Collect Airbnb listing data for a target city, then generate an analysis report focused on laundry-related investment opportunity.

## Overview

This project has two parts:

1. Scraping pipeline (`scrape.py`)
   - Discovers listing URLs with recursive filter subdivision.
   - Scrapes listing-level details (beds, baths, guests, fees, washer/dryer, rating).
   - Saves checkpoints and progress so interrupted runs can resume.
2. Analysis/reporting (`analysis.ipynb`)
   - Reads scraped data and exports an investor-style HTML report:
     `output/laundry_investment_report.html`.

## Features

- High-coverage listing discovery strategy (handles Airbnb's per-page limits).
- Two-phase scraper (URL collection + detail extraction).
- Checkpoint/resume support with JSON trackers.
- Retry logic and periodic saves for long scraping sessions.
- CSV output ready for downstream analytics.
- Optional interactive Plotly HTML report.

## Tech stack

- Python 3.9+
- Selenium + ChromeDriver (`webdriver-manager`)
- BeautifulSoup
- Pandas / NumPy
- Plotly / Matplotlib / Seaborn (analysis notebook)

## Quick start

### 1) Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install selenium webdriver-manager beautifulsoup4 pandas numpy jupyter plotly matplotlib seaborn
```

### 2) Configure scraper settings

Edit `scrape.py`:

- `CITY` (required): target Airbnb search location slug (example: `Reggio-Calabria--RC`)
- `START_FROM` / `START_FROM_SEARCH_NUMBER` (optional): resume from a specific search checkpoint
- `SKIP_EXTRA_PASSES` (optional): skip additional search coverage passes
- `PERFORM_ONLY_EXTRA_PASSES` (optional): run only additional passes
- `max_urls_to_scrape` (optional): limit detail scraping for test runs

### 3) Run scraping pipeline

```bash
python scrape.py
```

### 4) Run analysis (optional)

```bash
jupyter notebook analysis.ipynb
```

Run all cells to regenerate:

- `output/laundry_investment_report.html`

## Outputs

- `checkpoints/airbnb_checkpoint_<CITY>.json`
  - discovered listing URLs + timestamp
- `progress/airbnb_scrape_progress_<CITY>.json`
  - detail-scrape progress (`scraped_urls`, totals, timestamp)
- `output/airbnb_complete_<CITY>.csv`
  - final scraped property dataset
- `output/laundry_investment_report.html`
  - optional interactive analysis report

## CSV schema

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

## Repository structure

- `scrape.py`: end-to-end scraping workflow
- `utils.py`: shared scraper utilities (driver setup, pagination, URL collection, checkpoint save)
- `analysis.ipynb`: report generation notebook
- `pipeline_example.ipynb`: notebook-style pipeline variant
- `checkpoints/`, `progress/`, `output/`, `backup/`: run artifacts and backups

## Troubleshooting

### ChromeDriver connection issues

If `webdriver_manager` downloads a broken/incompatible driver, clear cache and rerun:

```bash
rm -rf ~/.wdm/drivers/chromedriver/
```

Then run `python scrape.py` again.

## Responsible use

Use this project in compliance with Airbnb Terms of Service, local law, and applicable data/privacy requirements. This repository is for research and educational use and is not affiliated with Airbnb.
