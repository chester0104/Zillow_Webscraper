"""Scrape a Zillow agent's profile and the properties they sold as the seller."""

import csv
import datetime
import logging
import os
import random
import re
import sys
import time

import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# Allow importing sibling modules whether launched from the package root or from src/.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from anti_bot_bypass import HumanBehaviorSimulator, ZillowAntiBot
    ADVANCED_ANTIBOT_AVAILABLE = True
except ImportError:
    ADVANCED_ANTIBOT_AVAILABLE = False

logger = logging.getLogger(__name__)

MAX_PAGES = 20
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

_STANDARD_STEALTH_JS = [
    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})",
    "Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})",
    "Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']})",
    "window.chrome = { runtime: {} }",
    "Object.defineProperty(navigator, 'permissions', "
    "{get: () => ({query: x => Promise.resolve({state: 'granted'})})})",
]


def setup_driver(use_advanced_antibot=True, use_profile=True, proxy=None):
    """Create the Chrome driver, preferring the advanced anti-bot module."""
    if use_advanced_antibot and ADVANCED_ANTIBOT_AVAILABLE:
        try:
            antibot = ZillowAntiBot(use_profile=use_profile, proxy=proxy)
            driver = antibot.setup_driver()
            driver.antibot = antibot
            driver.use_advanced = True
            logger.info("Advanced anti-bot system active")
            return driver
        except Exception as exc:
            logger.warning("Advanced anti-bot setup failed (%s); using standard driver", exc)

    try:
        options = uc.ChromeOptions()
        for arg in (
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--disable-features=VizDisplayCompositor",
            "--window-size=1920,1080",
            "--no-first-run",
            "--disable-default-apps",
        ):
            options.add_argument(arg)

        driver = uc.Chrome(options=options, version_main=None, keep_alive=True)
        driver.execute_cdp_cmd(
            "Network.setUserAgentOverride", {"userAgent": DEFAULT_USER_AGENT}
        )
        driver.use_advanced = False
        return driver

    except Exception as exc:
        logger.warning("Undetected Chrome setup failed (%s); using standard Chrome", exc)
        from selenium.webdriver.chrome.options import Options

        chrome_options = Options()
        for arg in (
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-blink-features=AutomationControlled",
            "--disable-extensions",
            "--disable-plugins-discovery",
            "--disable-web-security",
            "--allow-running-insecure-content",
            "--no-first-run",
            "--no-service-autorun",
            "--password-store=basic",
            "--disable-features=VizDisplayCompositor",
            "--disable-ipc-flooding-protection",
            f"--user-agent={DEFAULT_USER_AGENT}",
            "--window-size=1920,1080",
            "--start-maximized",
        ):
            chrome_options.add_argument(arg)
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        driver = webdriver.Chrome(options=chrome_options)
        for script in _STANDARD_STEALTH_JS:
            driver.execute_script(script)
        driver.use_advanced = False
        return driver


def simulate_human_behavior(driver):
    """Scroll and move the cursor to resemble a human browsing session."""
    if getattr(driver, "use_advanced", False) and ADVANCED_ANTIBOT_AVAILABLE:
        try:
            simulator = HumanBehaviorSimulator()
            simulator.human_like_scrolling(driver)
            simulator.random_actions(driver)
            return
        except Exception as exc:
            logger.debug("Advanced simulation failed (%s); using standard method", exc)

    try:
        for position in (200, 400, 600, 800, 600, 400, 200, 0):
            driver.execute_script(f"window.scrollTo({{top: {position}, behavior: 'smooth'}});")
            time.sleep(random.uniform(0.1, 0.2))

        actions = ActionChains(driver)
        size = driver.get_window_size()
        for _ in range(2):
            x = random.randint(100, size["width"] - 100)
            y = random.randint(100, size["height"] - 100)
            actions.move_by_offset(x, y)
            actions.perform()
            time.sleep(random.uniform(0.05, 0.1))
            actions.reset_actions()
    except Exception as exc:
        logger.debug("Behaviour simulation error: %s", exc)


def get_page_soup(driver):
    """Return a BeautifulSoup tree for the current page."""
    return BeautifulSoup(driver.page_source, "html.parser")


def clean_text(text):
    """Strip encoding artefacts and collapse whitespace."""
    if not text:
        return text
    text = str(text)
    replacements = {
        "Â": "",   # stray Â from mis-decoded UTF-8
        " ": " ",  # non-breaking space
        "​": "",   # zero-width space
        " ": " ",  # thin space
        " ": " ",  # narrow no-break space
        "­": "",   # soft hyphen
    }
    for artefact, replacement in replacements.items():
        text = text.replace(artefact, replacement)
    return " ".join(text.split())


def clean_csv_text(text):
    """Clean text and strip characters that would disrupt CSV structure."""
    if not text:
        return text
    text = clean_text(str(text))
    for char in ("\n", "\r", "\t"):
        text = text.replace(char, " ")
    text = text.replace('"', "'")
    return " ".join(text.split())


def extract_agent_info(soup):
    """Extract the agent's name, rating, and review count from the profile page."""
    agent_data = {"name": "", "rating": "", "review_count": ""}

    field_selectors = {
        "name": [
            "h1.Text-c11n-8-107-0__sc-aiai24-0.StyledHeading-c11n-8-107-0__sc-s7fcif-0.gmdEgd",
            "h1[class*='StyledHeading']",
            "h1",
            "[data-testid='agent-name']",
        ],
        "rating": [
            "span.Text-c11n-8-107-0__sc-aiai24-0.gaCWqj",
            "[class*='rating']",
            "[data-testid='agent-rating']",
            "span[class*='rating']",
        ],
        "review_count": [
            "a[href='#reviews'].StyledTextButton-c11n-8-107-0__sc-1nwmfqo-0.ezHcPX",
            "a[href*='reviews']",
            "[data-testid='review-count']",
            "a[href*='#reviews']",
        ],
    }

    for field, selectors in field_selectors.items():
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                agent_data[field] = clean_text(element.get_text(strip=True))
                logger.debug("Agent %s: %s", field, agent_data[field])
                break

    return agent_data


def _collect_house_links(row):
    """Return absolute homedetails/homes URLs found within a table row element."""
    links = []
    for link in row.find_all("a", href=True):
        href = link.get("href", "")
        if href and ("/homedetails/" in href or "/homes/" in href):
            if not href.startswith("http"):
                href = "https://www.zillow.com" + href
            links.append(href)
    return links


def find_agent_sold_houses(driver, agent_name):
    """Return URLs for listings where the agent acted as seller (or buyer and seller)."""
    logger.debug("Searching for seller listings (agent: %s)", agent_name)

    try:
        driver.execute_script("document.getElementById('pastSales')?.scrollIntoView();")
        time.sleep(0.3)
    except Exception:
        logger.debug("Past-sales section not found")

    seller_labels = {"Seller", "Buyer and Seller"}
    soup = BeautifulSoup(driver.page_source, "html.parser")
    urls = []

    # Primary: iterate rows and match a seller cell, then collect that row's links.
    for row in soup.find_all("tr"):
        cells = row.find_all("td")
        if any(cell.get_text(strip=True) in seller_labels for cell in cells):
            urls.extend(_collect_house_links(row))

    # Fallback: find seller cells directly and walk up to their rows.
    if not urls:
        seen_rows = []
        for td in soup.find_all("td"):
            if td.get_text(strip=True) in seller_labels:
                parent_row = td.find_parent("tr")
                if parent_row is not None and parent_row not in seen_rows:
                    seen_rows.append(parent_row)
        for row in seen_rows:
            urls.extend(_collect_house_links(row))

    logger.debug("Found %d seller listings", len(urls))
    return urls


def _parse_price(text):
    """Return a float parsed from a price string, or the cleaned string if it cannot parse."""
    cleaned = clean_text(text)
    if "$" not in cleaned:
        return None
    try:
        return float(cleaned.replace("$", "").replace(",", "").strip())
    except ValueError:
        return cleaned


def extract_house_details(soup):
    """Extract address, prices, price change, price/sqft, and sale date for a listing."""
    house_data = {}

    address_selectors = [
        "h1.Text-c11n-8-99-3__sc-aiai24-0.dFxMdJ",
        "h1[data-testid='address']",
        "h1.notranslate",
        ".zp-address h1",
        "h1[class*='address']",
    ]
    for selector in address_selectors:
        element = soup.select_one(selector)
        if element:
            house_data["address"] = clean_text(element.get_text(strip=True))
            break

    price_class = (
        "span.styles__StyledLabelText-fshdp-8-106-0__sc-4xkf4q-1"
        ".styles__StyledPriceText-fshdp-8-106-0__sc-4xkf4q-5.cpygJg.eTqYTK"
    )
    closing_selectors = [
        price_class,
        "[data-testid='price']",
        ".notranslate[data-testid='price']",
        "[class*='price']",
    ]
    for selector in closing_selectors:
        element = soup.select_one(selector)
        if element:
            price = _parse_price(element.get_text(strip=True))
            if price is not None:
                house_data["closing_price"] = price
                break

    price_elements = soup.select(price_class)
    if len(price_elements) >= 2:
        listing_price = _parse_price(price_elements[1].get_text(strip=True))
        if listing_price is not None:
            house_data["listing_price"] = listing_price

    percent_selectors = [
        "span[data-testid='percent-display']",
        "span.formatters__StyledPercentDisplay-fshdp-8-106-0__sc-1idecpa-0.gnFQtn",
        "[class*='percent']",
        "[data-testid*='percent']",
    ]
    for selector in percent_selectors:
        element = soup.select_one(selector)
        if element:
            percent_text = clean_text(element.get_text(strip=True))
            if "%" in percent_text:
                house_data["price_change"] = percent_text
                break

    sqft_selectors = [
        "span.styles__StyledLabelText-fshdp-8-106-0__sc-4xkf4q-1"
        ".styles__StyledSqftLine-fshdp-8-106-0__sc-4xkf4q-7.hHCeaa.cVtKAH",
        "[class*='sqft']",
        "[data-testid*='sqft']",
    ]
    for selector in sqft_selectors:
        element = soup.select_one(selector)
        if element:
            sqft_text = clean_text(element.get_text(strip=True))
            if sqft_text and sqft_text != "…":
                house_data["price_per_sqft"] = sqft_text
                break

    page_text = clean_text(soup.get_text())

    if "price_per_sqft" not in house_data:
        for pattern in (r"\$(\d+)/sqft", r"\$(\d+) per sqft", r"(\d+)/sqft"):
            match = re.search(pattern, page_text, re.IGNORECASE)
            if match:
                house_data["price_per_sqft"] = f"${match.group(1)}/sqft"
                break

    for pattern in (
        r"Sold[:\s]+(\d{1,2}/\d{1,2}/\d{4})",
        r"Sale date[:\s]+(\d{1,2}/\d{1,2}/\d{4})",
        r"(\d{1,2}/\d{1,2}/\d{4})",
    ):
        match = re.search(pattern, page_text, re.IGNORECASE)
        if match:
            house_data["sold_date"] = match.group(1)
            break

    return house_data


def scrape_individual_house(driver, house_url):
    """Load a listing and return its extracted details, retrying on transient errors."""
    max_retries = 3
    for attempt in range(1, max_retries + 1):
        try:
            logger.info("Property %s (attempt %d)", house_url, attempt)
            driver.get(house_url)
            return extract_house_details(get_page_soup(driver))
        except Exception as exc:
            logger.warning("Error scraping property (attempt %d): %s", attempt, exc)
            if attempt < max_retries:
                time.sleep(0.5)
    logger.error("Property scraping failed after %d attempts", max_retries)
    return {}


def click_next_page(driver, target_page_number):
    """Navigate to a page inside the profile's past-sales pager, loading pages as needed."""
    if target_page_number is None:
        return False

    logger.debug("Looking for page %d in past sales", target_page_number)
    max_jump_attempts = 10

    for jump_attempt in range(1, max_jump_attempts + 1):
        try:
            driver.execute_script(
                "document.getElementById('pastSales')?.scrollIntoView({block: 'center'});"
            )
            time.sleep(0.3)

            past_sales_section = driver.find_element(By.ID, "pastSales")
            page_buttons = past_sales_section.find_elements(
                By.CSS_SELECTOR, 'button[title^="Page "]'
            )
            if not page_buttons:
                logger.debug("No pagination buttons found")
                return False

            target_button, available_pages = _find_target_page(page_buttons, target_page_number)

            if target_button is not None:
                return _click_page_button(driver, target_button, target_page_number)

            if not available_pages:
                return False

            highest_page_num, highest_button = available_pages[-1]
            if highest_page_num >= target_page_number:
                # Target should have been present but was not; give up.
                return False

            logger.debug(
                "Page %d not loaded yet; jumping to page %d",
                target_page_number,
                highest_page_num,
            )
            if not _click_page_button(driver, highest_button, highest_page_num):
                return False
            # Loop again to look for the target now that more pages have loaded.
        except Exception as exc:
            logger.debug("Error on jump attempt %d: %s", jump_attempt, exc)
            time.sleep(0.5)

    logger.debug("Could not reach page %d", target_page_number)
    return False


def _find_target_page(page_buttons, target_page_number):
    """Return (target_button, sorted available (page_num, button) list) from the pager."""
    target_button = None
    available_pages = []
    for button in page_buttons:
        title = button.get_attribute("title")
        if not title or not title.startswith("Page "):
            continue
        try:
            page_num = int(title.replace("Page ", "").strip())
        except (ValueError, TypeError):
            continue

        disabled = button.get_attribute("disabled")
        aria_disabled = button.get_attribute("aria-disabled")
        if not disabled and aria_disabled != "true" and button.is_displayed():
            available_pages.append((page_num, button))
            if page_num == target_page_number:
                target_button = button

    available_pages.sort(key=lambda item: item[0])
    return target_button, available_pages


def _click_page_button(driver, button, page_num):
    """Click a pager button via JavaScript, falling back to a native click."""
    try:
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
        time.sleep(0.3)
        driver.execute_script("arguments[0].click();", button)
        time.sleep(1)
        logger.debug("Navigated to page %d", page_num)
        return True
    except Exception as exc:
        logger.debug("JavaScript click failed (%s); trying native click", exc)
        try:
            button.click()
            time.sleep(1)
            return True
        except Exception as exc2:
            logger.debug("Native click failed: %s", exc2)
            return False


def scrape_all_pages(driver, agent_name, original_url):
    """Walk every past-sales page and return the details of each seller listing."""
    all_sold_houses = []
    current_page = 1
    consecutive_empty_pages = 0
    max_consecutive_empty_pages = 5
    requires_url_return = False

    logger.info("Scanning pages 1 through %d", MAX_PAGES)

    while current_page <= MAX_PAGES:
        logger.info("Processing page %d", current_page)

        try:
            if current_page > 1:
                if requires_url_return:
                    driver.get(original_url)
                    time.sleep(1)
                    try:
                        driver.execute_script(
                            "document.getElementById('pastSales')?.scrollIntoView();"
                        )
                        time.sleep(0.5)
                    except Exception:
                        logger.debug("Past-sales navigation failed")
                    requires_url_return = False

                if not _navigate_to_page(driver, current_page):
                    logger.info("Page %d unreachable; ending scrape", current_page)
                    break
            else:
                try:
                    driver.execute_script(
                        "document.getElementById('pastSales')?.scrollIntoView();"
                    )
                    time.sleep(0.5)
                except Exception:
                    logger.debug("Past-sales section not found on page 1")

            try:
                if "404" in driver.title or "error" in driver.title.lower():
                    logger.info("Error page detected: %s", driver.title)
                    break
            except Exception:
                pass

            house_urls = find_agent_sold_houses(driver, agent_name)

            if not house_urls:
                consecutive_empty_pages += 1
                logger.info("No seller listings on page %d", current_page)
                if consecutive_empty_pages >= max_consecutive_empty_pages:
                    logger.info("Ending after %d empty pages", consecutive_empty_pages)
                    break
                current_page += 1
                continue

            consecutive_empty_pages = 0
            logger.info("Found %d seller listings on page %d", len(house_urls), current_page)

            for i, house_url in enumerate(house_urls):
                try:
                    logger.info("Scraping %d/%d on page %d", i + 1, len(house_urls), current_page)
                    house_data = scrape_individual_house(driver, house_url)
                    if house_data:
                        all_sold_houses.append(house_data)
                    time.sleep(0.2)
                except Exception as exc:
                    logger.error("Error scraping property %d: %s", i + 1, exc)

            requires_url_return = True
            logger.info("Running total: %d properties", len(all_sold_houses))

            if current_page >= MAX_PAGES:
                break
            current_page += 1
        except Exception as exc:
            logger.error("Error on page %d: %s", current_page, exc)
            current_page += 1
            requires_url_return = True

    logger.info("Scraping complete. Total properties: %d", len(all_sold_houses))
    return all_sold_houses


def _navigate_to_page(driver, page_number):
    """Attempt to reach a page within the past-sales pager, with a few retries."""
    for attempt in range(1, 6):
        if click_next_page(driver, page_number):
            time.sleep(1)
            return True
        logger.debug("Navigation attempt %d for page %d failed", attempt, page_number)
        time.sleep(0.5)
    return False


def calculate_averages(sold_houses):
    """Return average price change, price per sqft, and sale value across listings."""
    totals = {"price_change": [0.0, 0], "price_per_sqft": [0.0, 0], "house_value": [0.0, 0]}

    def add(key, value):
        totals[key][0] += value
        totals[key][1] += 1

    for house in sold_houses:
        change = house.get("price_change")
        if change:
            try:
                text = (
                    str(change)
                    .replace("%", "")
                    .replace("+", "")
                    .replace("−", "-")
                    .replace("–", "-")
                    .strip()
                )
                if text:
                    add("price_change", float(text))
            except (ValueError, TypeError):
                logger.debug("Could not parse price change %r", change)

        sqft = house.get("price_per_sqft")
        if sqft:
            try:
                text = str(sqft).replace("/sqft", "").replace("$", "").replace(",", "").strip()
                if text:
                    add("price_per_sqft", float(text))
            except (ValueError, TypeError):
                logger.debug("Could not parse price per sqft %r", sqft)

        closing = house.get("closing_price")
        if closing:
            try:
                if isinstance(closing, (int, float)):
                    add("house_value", float(closing))
                else:
                    add("house_value", float(str(closing).replace("$", "").replace(",", "").strip()))
            except (ValueError, TypeError):
                logger.debug("Could not parse closing price %r", closing)

    def average(key):
        total, count = totals[key]
        return round(total / count, 2) if count else 0

    return {
        "avg_price_change": average("price_change"),
        "avg_price_per_sqft": average("price_per_sqft"),
        "avg_house_value": average("house_value"),
    }


def write_to_csv(agent_info, sold_houses, averages, filename):
    """Write agent info, per-listing rows, and averages to a CSV file."""
    header = [
        "AGENT NAME", "AGENT RATING", "AGENT REVIEW COUNT",
        "SOLD HOUSE ADDRESS", "SOLD DATE", "LISTING PRICE",
        "CLOSING PRICE", "±% PRICE", "PRICE PER SQUARE FEET",
        "AVG ±% PRICE", "AVG PRICE PER SQUARE FEET", "AVERAGE SOLD HOUSE VALUE",
    ]

    with open(filename, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(header)

        if not sold_houses:
            writer.writerow(
                [
                    clean_csv_text(agent_info.get("name", "")),
                    clean_csv_text(agent_info.get("rating", "")),
                    clean_csv_text(agent_info.get("review_count", "")),
                    "", "", "", "", "", "",
                    0, 0, 0,
                ]
            )
            return

        for i, house in enumerate(sold_houses):
            # Agent info and averages appear once, on the first row only.
            if i == 0:
                agent_cells = [
                    clean_csv_text(agent_info.get("name", "")),
                    clean_csv_text(agent_info.get("rating", "")),
                    clean_csv_text(agent_info.get("review_count", "")),
                ]
                average_cells = [
                    averages["avg_price_change"],
                    averages["avg_price_per_sqft"],
                    averages["avg_house_value"],
                ]
            else:
                agent_cells = ["", "", ""]
                average_cells = ["", "", ""]

            writer.writerow(
                agent_cells
                + [
                    clean_csv_text(house.get("address", "")),
                    clean_csv_text(house.get("sold_date", "")),
                    clean_csv_text(house.get("listing_price", "")),
                    clean_csv_text(house.get("closing_price", "")),
                    clean_csv_text(house.get("price_change", "")),
                    clean_csv_text(house.get("price_per_sqft", "")),
                ]
                + average_cells
            )


def _build_filename(agent_info, url):
    """Choose an output filename from the agent name, profile slug, or a timestamp."""
    name = agent_info.get("name", "").strip()
    if name:
        safe = name.replace(" ", "_").replace("/", "_").replace("\\", "_")
        return f"agent_{safe}_zillow_data.csv"

    parts = url.split("/")
    if "profile" in parts:
        idx = parts.index("profile")
        if len(parts) > idx + 1 and parts[idx + 1]:
            return f"agent_{parts[idx + 1]}_zillow_data.csv"

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"agent_data_{timestamp}.csv"


def _wait_until_browser_closed(driver):
    logger.info("Browser session active. Press Ctrl+C to exit.")
    try:
        while True:
            time.sleep(1)
            try:
                _ = driver.current_url
            except Exception:
                logger.info("Browser session closed")
                break
    except KeyboardInterrupt:
        logger.info("Exiting")


def _wait_for_verification(driver):
    """Handle the access-denied screen, using the advanced handler when available."""
    if getattr(driver, "use_advanced", False) and hasattr(driver, "antibot"):
        if driver.antibot.needs_verification():
            driver.antibot.captcha_handler.wait_for_manual_verification(driver)
        return

    verification_timeout = 300
    check_interval = 2
    start_time = time.time()
    while True:
        try:
            current_title = driver.title
            if "Access to this page has been denied" in current_title:
                if time.time() - start_time >= verification_timeout:
                    logger.warning("Verification timed out; continuing")
                    break
                logger.info("Waiting for verification")
                time.sleep(check_interval)
                continue
            break
        except Exception as exc:
            logger.debug("Error checking page title: %s", exc)
            time.sleep(2)
            break


def url_into_csv(url, use_advanced_antibot=True, use_profile=True, proxy=None, keep_open=True):
    """Scrape an agent profile end to end and write the results to CSV.

    Returns the CSV filename. When ``keep_open`` is True the call blocks after
    writing so the browser stays available for review; callers embedding the
    scraper (such as the GUI) should pass ``keep_open=False``.
    """
    logger.info("Scraping agent profile: %s", url)

    driver = setup_driver(
        use_advanced_antibot=use_advanced_antibot,
        use_profile=use_profile,
        proxy=proxy,
    )

    agent_info = {"name": "", "rating": "", "review_count": ""}
    all_sold_houses = []
    averages = {"avg_price_change": 0, "avg_price_per_sqft": 0, "avg_house_value": 0}

    try:
        if getattr(driver, "use_advanced", False) and hasattr(driver, "antibot"):
            if not driver.antibot.get_with_retry(url, max_retries=3):
                driver.get(url)
        else:
            driver.get(url)

        _wait_for_verification(driver)
        logger.info("Loaded %s", driver.current_url)
        original_url = driver.current_url

        simulate_human_behavior(driver)
        try:
            WebDriverWait(driver, 3).until(
                EC.presence_of_element_located((By.TAG_NAME, "h1"))
            )
        except Exception:
            pass

        extracted = extract_agent_info(get_page_soup(driver))
        if extracted["name"].strip():
            agent_info = extracted
            logger.info("Agent: %s", agent_info["name"])
        else:
            logger.info("Agent name not found; continuing with empty agent info")

        try:
            driver.execute_script("document.getElementById('pastSales')?.scrollIntoView();")
        except Exception:
            logger.debug("Past-sales navigation failed")

        agent_name = agent_info["name"] or "agent"
        all_sold_houses = scrape_all_pages(driver, agent_name, original_url)

        if all_sold_houses:
            logger.info("Found %d properties sold by %s", len(all_sold_houses), agent_name)
        else:
            logger.info("No properties found for %s", agent_name)

        averages = calculate_averages(all_sold_houses)

    except Exception as exc:
        logger.error("Scraping error: %s", exc)

    filename = _build_filename(agent_info, url)
    try:
        write_to_csv(agent_info, all_sold_houses, averages, filename)
        logger.info("Data exported to %s", filename)
    except Exception as exc:
        logger.error("CSV export error: %s", exc)
        filename = "agent_data_backup.csv"
        try:
            write_to_csv(agent_info, all_sold_houses, averages, filename)
            logger.info("Data exported to backup file %s", filename)
        except Exception as exc2:
            logger.error("Backup CSV export failed: %s", exc2)

    if keep_open:
        _wait_until_browser_closed(driver)

    return filename


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    url = input("Enter a Zillow real-estate agent profile URL: ").strip()
    use_advanced = input("Use advanced anti-bot bypass? (Y/n): ").strip().lower() != "n"
    use_profile = input("Use persistent browser profile? (Y/n): ").strip().lower() != "n"
    proxy = input("Proxy address (optional): ").strip() or None

    result = url_into_csv(
        url,
        use_advanced_antibot=use_advanced,
        use_profile=use_profile,
        proxy=proxy,
    )
    logger.info("Done. Output: %s", result)


if __name__ == "__main__":
    main()
