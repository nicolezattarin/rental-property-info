<p align="center">
  <img src="assets/cover.png" alt="Cover: a seaside town with map pins and a washing machine" width="100%" />
</p>

# Rental Property Info

This project collects Airbnb listings for a city and studies them to answer one question: is there room for a laundry business? The example covers Reggio Calabria, Italy.

It has two parts:

1. **A scraper** (`scrape.py`), based on Selenium, that finds the listings and saves their details.
2. **An analysis** (`analysis.ipynb`) that turns the data into charts and a report.

## Results

- [Report in PDF](airbnb_listings_analysis.pdf)
- [Interactive report](output/laundry_investment_report.html), to download and open in a browser

![Laundry ratios](imgs/ratios.png)

![Rating and number of beds](imgs/rating_beds.png)

![Beds and bathrooms](imgs/bed_bath.png)

## Installation

You need Python 3 and Google Chrome.

```bash
git clone https://github.com/nicolezattarin/rental-property-info.git
cd rental-property-info
python3 -m venv .venv
source .venv/bin/activate
pip install selenium webdriver-manager beautifulsoup4 pandas numpy jupyter plotly matplotlib seaborn
```

## Usage

### 1. Configure the scraper

Edit these variables in `scrape.py`:

| Variable | Meaning |
| --- | --- |
| `CITY` | Airbnb location, for example `Reggio-Calabria--RC` |
| `START_FROM`, `START_FROM_SEARCH_NUMBER` | Where to resume an interrupted run |
| `SKIP_EXTRA_PASSES` | Skips the additional searches that improve coverage |
| `PERFORM_ONLY_EXTRA_PASSES` | Runs only the additional searches. It is `True` by default, so set it to `False` for a first run |
| `max_urls_to_scrape` | Limits the number of listings, useful for a test |

### 2. Run it

```bash
python scrape.py
```

The listings are saved in `output/airbnb_complete_<CITY>.csv`. CSV files are not included in the repository, so you need to run the scraper before the analysis.

Progress is saved along the way: the listings found go to `checkpoints/`, and the listings already processed go to `progress/`.

### 3. Analyse the data

```bash
jupyter notebook analysis.ipynb
```

Set `path` at the top of the notebook to your CSV file, then run all cells.

## Repository structure

| Path | Content |
| --- | --- |
| `scrape.py` | Complete scraping pipeline |
| `utils.py` | Selenium helpers: driver setup, pagination, checkpoints |
| `analysis.ipynb` | Charts and report |
| `pipeline_example.ipynb` | Alternative version of the pipeline |
| `output/`, `imgs/` | Reports and charts |
| `backup/` | Files from earlier runs |

## Troubleshooting

If Selenium cannot connect to ChromeDriver, the cached driver may not match your version of Chrome. Delete it and run the scraper again:

```bash
rm -rf ~/.wdm/drivers/chromedriver/
python scrape.py
```

## Responsible use

This repository is for research and education, and is not affiliated with Airbnb. Follow the Airbnb Terms of Service, local laws and privacy rules when you use it.

## License

Released under the [Apache License 2.0](LICENSE).
