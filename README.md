# Airbnb Property Info

Selenium-based workflow for collecting Airbnb listings for a target city and exporting structured property details to CSV.

## What this project does

This repo runs a 2-phase scrape:

1. URL discovery (broad + subdivided searches) to collect listing URLs with checkpointing.
2. Detail scraping for each listing URL with retry and progress tracking.

The main end-to-end workflow currently lives in `test copy.ipynb`, with shared helper functions in `utils.py`.

## Features

- Exhaustive listing discovery strategy using filter subdivision when result sets are too large.
- Automatic checkpointing for discovered URLs.
- Resume support for both collection and detail scraping phases.
- Retry logic for failed listing pages.
- Periodic CSV/progress saves during long runs.
- Automatic backup of old files when schema changes are detected.

## Repository layout

- `test copy.ipynb`: main scraping notebook (phase 1 + phase 2).
- `utils.py`: Selenium helpers for driver setup, paging, scrolling, URL extraction, and checkpoint saves.
- `checkpoints/`: URL collection checkpoints (`airbnb_checkpoint_<CITY>.json`).
- `progress/`: detail-scrape progress trackers (`airbnb_scrape_progress_<CITY>.json`).
- `output/`: final scraped datasets (`airbnb_complete_<CITY>.csv`).
- `backup/`: backup artifacts from previous runs.

## Requirements

- Python 3.9+
- Google Chrome installed locally
- Python packages:
  - `selenium`
  - `webdriver-manager`
  - `pandas`
  - `numpy`
  - `beautifulsoup4`
  - `jupyter`

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install selenium webdriver-manager pandas numpy beautifulsoup4 jupyter
```

## Running the scraper

1. Start Jupyter:

```bash
jupyter notebook
```

2. Open `test copy.ipynb`.
3. In the settings cell, update:
   - `CITY`
   - `START_FROM` or `START_FROM_SEARCH_NUMBER` (for resuming specific search windows)
   - `SKIP_EXTRA_PASSES` (optional)
4. Run the notebook cells in order:
   - imports/setup
   - `comprehensive_search()` (phase 1 URL collection)
   - phase 2 detail scrape loop

## Output files

- URL checkpoint:
  - `checkpoints/airbnb_checkpoint_<CITY>.json`
  - contains `urls`, `timestamp`, and `city`
- Detail progress:
  - `progress/airbnb_scrape_progress_<CITY>.json`
  - contains `scraped_urls`, `timestamp`, `total_collected`, and `total_scraped`
- Final dataset:
  - `output/airbnb_complete_<CITY>.csv`

## CSV schema

Current output columns:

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

## Resume behavior

- If a checkpoint file exists, phase 1 loads previously discovered URLs before continuing.
- If progress/data files exist, phase 2 skips already scraped URLs.
- If an existing CSV has a different schema, the notebook backs up old files to:
  - `*_old_backup.csv`
  - `*_old_backup.json`
  and starts fresh.

## Notes and limitations

- This workflow depends on Airbnb page structure and may require selector updates over time.
- Long scraping sessions can hit browser/session issues; rerunning cells generally resumes from saved progress.
- Respect Airbnb Terms of Service and local legal requirements before collecting data.


## Common issues solutions
#### **Error connecting to chromedriver**: 
Ensure you have Google Chrome installed and that `webdriver_manager` is correctly downloading the compatible chromedriver version for your system. You may need to clean the webdriver cache if connection issues persist.
For instance, if you see an error like:
  ```bash
❌ Error with webdriver_manager: Message: Can not connect to the Service /Users/USER/.wdm/drivers/chromedriver/mac64/144.0.7559.133/chromedriver-mac-arm64/chromedriver
  ```
  To clear the cache:
  ```bash
rm -rf /Users/USER/.wdm/drivers/chromedriver/
  ```
  Then rerun the notebook to let `webdriver_manager` redownload the correct driver.
