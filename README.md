# OLX Car Cover Scraper

This repository contains a simple Python scraper that fetches search results for *car cover* on OLX India (example URL: `https://www.olx.in/items/q-car-cover`) and saves them to a CSV or JSON file.

> **Important:** This project provides example code for educational purposes. OLX may change site structure or block automated requests. Respect `robots.txt` and OLX terms of service. For JavaScript-rendered pages, consider using Selenium or Playwright.

## Files
- `scraper.py` - the main script (requests + BeautifulSoup).
- `requirements.txt` - Python dependencies.
- `README.md` - this file.
- `.gitignore` - common ignores.

## Usage

1. Create a virtual environment (recommended)
```bash
python -m venv venv
source venv/bin/activate   # macOS / Linux
venv\\Scripts\\activate    # Windows (PowerShell)
```

2. Install dependencies
```bash
pip install -r requirements.txt
```

3. Run the scraper
```bash
python scraper.py --url "https://www.olx.in/items/q-car-cover" --output results.csv
```

4. Open `results.csv` to see scraped listings.

## Notes & Troubleshooting
- If the page is rendered by JavaScript (listings not present in initial HTML), replace requests with Selenium or Playwright. The script intentionally uses simple requests + BeautifulSoup for lightweight use-cases.
- If some fields are empty, OLX's markup likely changed. Update selectors inside `parse_listings` function.
- Add polite delays (the script supports `--delay`) and avoid high-frequency requests.

## To publish on GitHub (quick steps)
```bash
git init
git add .
git commit -m "Initial OLX car cover scraper"
# create a repo on GitHub via web or gh CLI and then
git remote add origin https://github.com/<your-username>/olx-car-cover-scraper.git
git branch -M main
git push -u origin main
```

## License
MIT
