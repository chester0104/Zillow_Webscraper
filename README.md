# Zillow Web Scraper

A PyQt5 desktop application for extracting real-estate data from Zillow. It can
scrape sold-listing data for a whole town or analyse an individual agent's sold
properties, and it exports the results to CSV.

## Features

- **Town scraper** — extract sold-property data across a town or neighbourhood.
- **Agent scraper** — analyse an agent's rating, review count, and sold-property history.
- **Desktop GUI** — light/dark themes with a welcome screen and per-scraper views.
- **Anti-bot handling** — an undetected Chrome driver with stealth patches, human-like
  behaviour simulation, and support for completing verification challenges manually.
- **CSV export** — results are written to CSV automatically, including averages for the
  agent scraper.
- **Partial-data recovery** — the town scraper saves progress if interrupted with Ctrl+C.

## Installation

```bash
git clone https://github.com/chester0104/ZillowWebscraper.git
cd ZillowWebscraper
pip install -r requirements.txt
```

### Requirements

- Python 3.8+
- Google Chrome (the driver auto-detects the installed version)
- See `requirements.txt` for Python packages.

## Usage

### GUI application

```bash
python src/main.py
```

The window opens on a welcome screen with two options:

1. **Town scraper** — enter a Zillow town URL, e.g. `https://www.zillow.com/los-angeles-ca/sold/`
2. **Agent scraper** — enter a Zillow agent profile URL, e.g. `https://www.zillow.com/profile/agent-name/`

### Command line

```bash
python src/town_scraper.py     # town scraper
python src/agent_scraper.py    # agent scraper
```

Each command prompts for the URL and a few options.

## Data extracted

### Town scraper
- Property address
- House type (single family, condo, etc.)
- Sold price
- Listing price
- Price-change percentage
- Property URL

### Agent scraper
- Agent name, rating, and review count
- Sold-property addresses and sale dates
- Listing and closing prices
- Price per square foot
- Average metrics across all sales

## Project structure

```
ZillowWebscraper/
├── src/
│   ├── main.py             # Application entry point
│   ├── town_scraper.py     # Town scraping logic
│   ├── agent_scraper.py    # Agent scraping logic
│   ├── anti_bot_bypass.py  # Stealth driver and verification handling
│   └── gui_interface.py    # PyQt5 GUI components
├── images/
│   ├── zillow_icon.png     # Application icon
│   └── zillow_logo.png     # Application logo
├── requirements.txt
└── README.md
```

## Notes

- **Rate limiting** — scrape responsibly to avoid overloading Zillow's servers.
- **Manual verification** — some sessions require completing a CAPTCHA in the browser
  window; scraping resumes automatically once it clears.
- **Browser session** — when run from the command line the browser stays open after a
  scrape so results can be reviewed; press Ctrl+C to exit.

## Troubleshooting

- **Chrome driver issues** — make sure Google Chrome is installed and up to date.
- **Verification required** — complete the CAPTCHA in the browser window when prompted.
- **No data found** — confirm the URL matches Zillow's expected format.

Users are responsible for ensuring their use complies with applicable laws and website
terms of service.
