#Scraper script, make sure playwright is installed, if is not, open the terminal and run "pip install playwright"

# ============================================================
# BLOCK 1:
# ============================================================
import csv
from playwright.sync_api import sync_playwright


# ============================================================
# BLOCK 2: SETTINGS  <<< THE ONLY PLACE YOU SHOULD EDIT
# ============================================================
BROWSER_NAME = "chromium"            # use "chromium" or "firefox"
URL = "https://quotes.toscrape.com/" # the page to scrape
OUTPUT_FILE = "quotes.csv"           # the file the results are saved to
MAX_PAGES = 1                        # safety limit
HEADLESS = True                      # False = you can watch the browser window

# <<< CHANGED (new): selector of ONE repeating box (one product, one post, one row...)
ITEM_SELECTOR = "div.quote"

# <<< CHANGED (new): the columns you want -> where each one sits INSIDE that box
# Format: "column name": "css selector"   (add or remove lines freely)
FIELDS = {
    "text": "span.text",
    "author": "small.author",
}


# ============================================================
# BLOCK 3: SCRAPING FUNCTION
# ============================================================
def scrape_items(page):
    results = []
    for item in page.locator(ITEM_SELECTOR).all():
        row = {}
        for column_name, selector in FIELDS.items():
            element = item.locator(selector)
            # if a box lacks this field, leave it empty instead of crashing
            row[column_name] = element.first.inner_text() if element.count() else ""
        results.append(row)
    return results


# ============================================================
# BLOCK 4: SAVING FUNCTION  
# ============================================================
def save_to_csv(rows, filename):
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(FIELDS.keys()))  # <<< CHANGED
        writer.writeheader()
        writer.writerows(rows)


# ============================================================
# BLOCK 5: MAIN PROGRAM  
# ============================================================
def main():
    with sync_playwright() as p:
        browser_type = getattr(p, BROWSER_NAME)
        browser = browser_type.launch(headless=HEADLESS)
        page = browser.new_page()
        page.goto(URL)
        rows = scrape_items(page)                     
        browser.close()

    save_to_csv(rows, OUTPUT_FILE)
    print(f"Done: {len(rows)} rows saved to {OUTPUT_FILE} using {BROWSER_NAME}")  


if __name__ == "__main__":
    main()
