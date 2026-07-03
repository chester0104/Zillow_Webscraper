"""Scrape sold-property data for a town from Zillow's sold-listings pages."""

import csv
import logging
import os
import random
import re
import sys
import time

import pandas as pd
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import NoSuchElementException, TimeoutException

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
CSV_FIELDS = ["address", "house_type", "sold_price", "listing_price", "percent_change", "url"]

# JavaScript patches applied to the standard driver when the advanced module is unavailable.
_STANDARD_STEALTH_JS = [
    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})",
    "Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})",
    "Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']})",
    "window.chrome = { runtime: {} }",
    "Object.defineProperty(navigator, 'permissions', "
    "{get: () => ({query: x => Promise.resolve({state: 'granted'})})})",
]


def _apply_standard_stealth(driver):
    """Apply the lightweight navigator patches used by the non-advanced driver."""
    for script in _STANDARD_STEALTH_JS:
        driver.execute_script(script)


class ZillowScraper:
    """Scrapes sold-listing details for every property across a town's result pages."""

    def __init__(self, base_url, use_advanced_antibot=True, use_profile=True, proxy=None):
        self.base_url = base_url
        self.driver = None
        self.house_links = []
        self.scraped_data = []
        self.town_name = ""
        self.scraping_interrupted = False
        self.use_advanced_antibot = use_advanced_antibot
        self.use_profile = use_profile
        self.proxy = proxy
        self.antibot = None

    def setup_driver(self):
        """Create the Chrome driver, preferring the advanced anti-bot module."""
        if self.use_advanced_antibot and ADVANCED_ANTIBOT_AVAILABLE:
            try:
                self.antibot = ZillowAntiBot(use_profile=self.use_profile, proxy=self.proxy)
                self.driver = self.antibot.setup_driver()
                self.driver.use_advanced = True
                logger.info("Advanced anti-bot system active")
                return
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
                "--disable-blink-features=AutomationControlled",
                "--disable-extensions",
                "--disable-plugins-discovery",
                "--disable-web-security",
                "--allow-running-insecure-content",
                "--no-service-autorun",
                "--password-store=basic",
                "--disable-ipc-flooding-protection",
                "--start-maximized",
            ):
                options.add_argument(arg)

            self.driver = uc.Chrome(options=options, version_main=None, keep_alive=True)
            self.driver.execute_script("document.body.style.zoom='0.25'")
            self.driver.execute_cdp_cmd(
                "Network.setUserAgentOverride", {"userAgent": DEFAULT_USER_AGENT}
            )
            _apply_standard_stealth(self.driver)
            self.driver.implicitly_wait(10)
            self.driver.use_advanced = False

        except Exception as exc:
            logger.warning("Undetected Chrome setup failed (%s); using standard Chrome", exc)
            from selenium import webdriver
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

            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.execute_script("document.body.style.zoom='0.25'")
            _apply_standard_stealth(self.driver)
            self.driver.implicitly_wait(10)
            self.driver.use_advanced = False

    def get_town_name(self):
        """Derive a filesystem-safe town name from the page title, falling back to the URL."""
        self.driver.get(self.base_url)
        time.sleep(random.uniform(2, 4))

        try:
            title_element = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "search-title"))
            )
            # Title reads like "Belmont MA Recently Sold Homes".
            match = re.search(
                r"^(.+?)\s+(?:Recently\s+Sold|Sold)", title_element.text, re.IGNORECASE
            )
            if match:
                self.town_name = re.sub(r"[^\w\s-]", "", match.group(1)).strip().replace(" ", "_")
            else:
                self.town_name = self._town_name_from_url()
        except (TimeoutException, NoSuchElementException):
            self.town_name = self._town_name_from_url()

        if not self.town_name:
            self.town_name = "zillow_data"

    def _town_name_from_url(self):
        for part in self.base_url.split("/"):
            if part and part not in ("www.zillow.com", "sold", "https:", ""):
                return part.replace("-", "_")
        return ""

    def simulate_human_behavior(self):
        """Scroll and move the cursor to resemble a human browsing session."""
        if getattr(self.driver, "use_advanced", False) and ADVANCED_ANTIBOT_AVAILABLE:
            try:
                simulator = HumanBehaviorSimulator()
                simulator.human_like_scrolling(self.driver)
                simulator.random_actions(self.driver)
                return
            except Exception as exc:
                logger.debug("Advanced simulation failed (%s); using standard method", exc)

        try:
            for position in (200, 400, 600, 800, 600, 400, 200, 0):
                self.driver.execute_script(
                    f"window.scrollTo({{top: {position}, behavior: 'smooth'}});"
                )
                time.sleep(random.uniform(0.1, 0.2))

            from selenium.webdriver.common.action_chains import ActionChains

            actions = ActionChains(self.driver)
            size = self.driver.get_window_size()
            for _ in range(2):
                x = random.randint(100, size["width"] - 100)
                y = random.randint(100, size["height"] - 100)
                actions.move_by_offset(x, y)
                actions.perform()
                time.sleep(random.uniform(0.05, 0.1))
                actions.reset_actions()
        except Exception as exc:
            logger.debug("Behaviour simulation error: %s", exc)

    def check_access_denied(self):
        """Wait out any access-denied screen until the page clears or a timeout is hit."""
        if self.antibot and getattr(self.driver, "use_advanced", False):
            if self.antibot.needs_verification():
                return self.antibot.captcha_handler.wait_for_manual_verification(self.driver)
            return True

        verification_timeout = 300
        check_interval = 2
        start_time = time.time()

        while True:
            try:
                current_title = self.driver.title
                if "Access to this page has been denied" in current_title:
                    elapsed = time.time() - start_time
                    if elapsed >= verification_timeout:
                        logger.warning("Verification timed out after %ss", verification_timeout)
                        return False
                    logger.info("Waiting for verification (%.0fs elapsed)", elapsed)
                    time.sleep(check_interval)
                    continue
                break
            except Exception as exc:
                logger.debug("Error checking page title: %s", exc)
                time.sleep(2)
                break

        logger.debug("Current URL: %s", self.driver.current_url)
        return True

    def scrape_house_links_from_page(self):
        """Collect homedetails links from the current results page."""
        link_selectors = [
            'a[data-test="property-card-link"]',
            'a[href*="/homedetails/"]',
            ".property-card-link",
            ".list-card-link",
            'a[class*="property"]',
            'a[class*="card-link"]',
        ]

        link_elements = []
        for selector in link_selectors:
            try:
                WebDriverWait(self.driver, 8).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                )
                link_elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if link_elements:
                    logger.debug("Found property links using selector %s", selector)
                    break
            except (TimeoutException, NoSuchElementException):
                continue

        if not link_elements:
            logger.info("No property links found on this page")
            return

        page_links = []
        for element in link_elements:
            try:
                href = element.get_attribute("href")
                if href and "/homedetails/" in href:
                    full_url = href if href.startswith("http") else f"https://www.zillow.com{href}"
                    if full_url not in self.house_links:
                        page_links.append(full_url)
            except Exception as exc:
                logger.debug("Error extracting href: %s", exc)

        self.house_links.extend(page_links)
        logger.info("Found %d new house links on this page", len(page_links))

    def scrape_individual_house(self, house_url):
        """Extract address, prices, and price change for a single listing."""
        house_data = {field: "" for field in CSV_FIELDS}
        house_data["url"] = house_url

        try:
            logger.info("Scraping %s", house_url)
            self.driver.get(house_url)
            time.sleep(random.uniform(0.5, 1.2))

            self._extract_address(house_data)
            self._extract_sold_price(house_data)
            self._extract_house_type(house_data)
            self._extract_price_history(house_data)

            self.scraped_data.append(house_data)
            logger.info(
                "Scraped %s | type=%s sold=%s listing=%s change=%s",
                house_data["address"],
                house_data["house_type"],
                house_data["sold_price"],
                house_data["listing_price"],
                house_data["percent_change"],
            )
        except Exception as exc:
            logger.error("Error scraping %s: %s", house_url, exc)
            self.scraped_data.append(house_data)

    def _extract_address(self, house_data):
        try:
            address_element = WebDriverWait(self.driver, 5).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "h1"))
            )
            house_data["address"] = address_element.text.strip()
        except (TimeoutException, NoSuchElementException):
            logger.debug("Address not found")

    def _extract_sold_price(self, house_data):
        selectors = [
            'span[data-testid="price"]',
            'span[class*="Text-c11n"]',
            'h3[data-testid="price"]',
            ".notranslate",
        ]
        for selector in selectors:
            try:
                element = self.driver.find_element(By.CSS_SELECTOR, selector)
                price_text = element.text.strip()
                if "$" in price_text and any(ch.isdigit() for ch in price_text):
                    house_data["sold_price"] = price_text
                    return
            except NoSuchElementException:
                continue
            except Exception as exc:
                logger.debug("Error reading sold price with %s: %s", selector, exc)

    def _extract_house_type(self, house_data):
        keywords = [
            "single family", "condo", "townhouse", "apartment", "coop", "co-op",
            "duplex", "triplex", "multi-family", "manufactured", "mobile", "land", "lot",
        ]
        standalone = {"coop", "co-op", "condo", "townhouse", "apartment", "duplex", "triplex"}
        selectors = [
            'span[class*="Text-c11n"][class*="sc-bTUVah"]',
            'span[class*="Text-c11n"]',
            "span",
        ]
        for selector in selectors:
            try:
                for element in self.driver.find_elements(By.CSS_SELECTOR, selector):
                    text = element.text.strip()
                    lowered = text.lower()
                    if any(keyword in lowered for keyword in keywords) or lowered in standalone:
                        house_data["house_type"] = text
                        return
            except Exception:
                continue

    def _extract_price_history(self, house_data):
        try:
            price_history_tab = WebDriverWait(self.driver, 8).until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(text(), 'Price history')]")
                )
            )
            self.driver.execute_script("arguments[0].click();", price_history_tab)
            time.sleep(random.uniform(1.0, 2.0))
            self.driver.execute_script(
                "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});",
                price_history_tab,
            )
            time.sleep(1.0)
            self.driver.execute_script("window.scrollBy(0, 300);")
            time.sleep(1.0)

            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, 'div[class*="StyledDataModule"]')
                )
            )
            container = self.driver.find_element(
                By.CSS_SELECTOR, 'div[class*="StyledDataModule"]'
            )
            self.driver.execute_script(
                "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", container
            )
            time.sleep(1.0)

            self._extract_percent_change(house_data, container)
            self._extract_listing_price(house_data, container)
        except Exception as exc:
            logger.debug("Error reading price history: %s", exc)

    def _extract_percent_change(self, house_data, container):
        for attempt in range(2):
            try:
                percent_element = container.find_element(
                    By.CSS_SELECTOR, 'span[data-testid="percent-display"]'
                )
                house_data["percent_change"] = percent_element.text.strip()
                return
            except NoSuchElementException:
                if attempt == 0:
                    self.driver.execute_script("window.scrollBy(0, 200);")
                    time.sleep(0.5)
        logger.debug("Percent change not found")

    def _extract_listing_price(self, house_data, container):
        price_selectors = [
            'span[class*="StyledPriceText"]',
            'span[class*="StyledLabelText"][class*="StyledPriceText"]',
        ]
        price_elements = []
        for selector in price_selectors:
            elements = container.find_elements(By.CSS_SELECTOR, selector)
            if elements:
                price_elements = elements
                break

        if len(price_elements) >= 2:
            house_data["listing_price"] = price_elements[1].text.strip()
            return

        # Fall back to scanning every money-formatted span and taking the second one.
        candidates = []
        for span in container.find_elements(By.CSS_SELECTOR, "span"):
            text = span.text.strip()
            if "$" in text and any(ch.isdigit() for ch in text) and len(text) > 5:
                if text not in candidates:
                    candidates.append(text)
        if len(candidates) >= 2:
            house_data["listing_price"] = candidates[1]

    def navigate_to_next_page(self, target_page):
        """Load a specific results page using Zillow's `<n>_p/` pagination URL scheme."""
        if target_page > MAX_PAGES:
            logger.info("Maximum page is %d", MAX_PAGES)
            return False

        try:
            base_clean = self.base_url.rstrip("/")
            if target_page == 1:
                target_url = base_clean
            elif base_clean.endswith("/sold"):
                target_url = f"{base_clean}/{target_page}_p/"
            elif "/sold/" in base_clean:
                prefix = base_clean.split("/sold/")[0]
                target_url = f"{prefix}/sold/{target_page}_p/"
            else:
                target_url = f"{base_clean}/{target_page}_p/"

            logger.info("Navigating to page %d: %s", target_page, target_url)
            self.driver.get(target_url)
            time.sleep(random.uniform(1.0, 2.0))

            try:
                WebDriverWait(self.driver, 3).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
            except TimeoutException:
                pass
            self.driver.execute_script("document.body.style.zoom='0.25'")

            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, '[data-test="property-card-link"]')
                    )
                )
                return True
            except TimeoutException:
                logger.info("Page %d has no property cards", target_page)
                return False
        except Exception as exc:
            logger.error("Error navigating to page %d: %s", target_page, exc)
            return False

    def scrape_all_pages(self, max_pages=MAX_PAGES):
        """Iterate through result pages, scraping each new listing until pages run out."""
        max_pages = min(max_pages, MAX_PAGES)
        consecutive_failures = 0
        max_consecutive_failures = 3

        try:
            for page_num in range(1, max_pages + 1):
                if self.scraping_interrupted:
                    break

                logger.info("--- Page %d ---", page_num)

                if not self.navigate_to_next_page(page_num):
                    consecutive_failures += 1
                    if consecutive_failures >= max_consecutive_failures:
                        logger.info("Stopping after %d consecutive failures", consecutive_failures)
                        break
                    continue
                consecutive_failures = 0
                time.sleep(2)

                if not self._page_has_property_cards(page_num):
                    consecutive_failures += 1
                    if consecutive_failures >= max_consecutive_failures:
                        logger.info("Stopping after %d consecutive empty pages", consecutive_failures)
                        break
                    continue
                consecutive_failures = 0

                initial_count = len(self.house_links)
                self.scrape_house_links_from_page()
                new_links_found = len(self.house_links) - initial_count

                if new_links_found == 0:
                    consecutive_failures += 1
                    if consecutive_failures >= max_consecutive_failures:
                        logger.info("Stopping: no new links on %d pages", consecutive_failures)
                        break
                    continue
                consecutive_failures = 0

                if not self._scrape_new_links(new_links_found, page_num):
                    break
        except KeyboardInterrupt:
            logger.info("Interrupted during page scraping")
            self.scraping_interrupted = True

        if self.scraping_interrupted:
            logger.info("Interrupted after scraping %d properties", len(self.scraped_data))
            self.save_partial_data()
        else:
            logger.info("Completed. Total houses scraped: %d", len(self.scraped_data))

    def _page_has_property_cards(self, page_num):
        try:
            cards = self.driver.find_elements(
                By.CSS_SELECTOR, '[data-test="property-card-link"]'
            )
            if not cards:
                cards = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/homedetails/"]')
            if cards:
                logger.info("Found %d property cards on page %d", len(cards), page_num)
                return True
            logger.info("No property cards on page %d", page_num)
            return False
        except Exception as exc:
            logger.debug("Error checking property cards on page %d: %s", page_num, exc)
            return False

    def _scrape_new_links(self, new_links_found, page_num):
        """Scrape each newly found link. Returns False if the run should stop."""
        new_links = self.house_links[-new_links_found:]
        for i, link in enumerate(new_links):
            if self.scraping_interrupted:
                return False
            try:
                logger.info("Property %d/%d on page %d", i + 1, len(new_links), page_num)
                self.scrape_individual_house(link)
                time.sleep(random.uniform(0.3, 0.8))
            except KeyboardInterrupt:
                self.scraping_interrupted = True
                return False
            except Exception as exc:
                logger.error("Error scraping property %d on page %d: %s", i + 1, page_num, exc)
        return True

    def save_to_csv(self):
        """Write all scraped rows to `<town>_data.csv`."""
        self._write_csv(f"{self.town_name}_data.csv", "Data")

    def save_partial_data(self):
        """Write rows scraped before an interruption to `<town>_partial_data.csv`."""
        self._write_csv(f"{self.town_name}_partial_data.csv", "Partial data")

    def _write_csv(self, filename, label):
        if not self.scraped_data:
            logger.info("No data to save")
            return

        try:
            df = pd.DataFrame(self.scraped_data)
            df.to_csv(filename, index=False, encoding="utf-8")
            logger.info("%s saved to %s (%d records)", label, filename, len(self.scraped_data))
            for field in CSV_FIELDS[:-1]:
                logger.info("  with %s: %d", field, df[field].astype(bool).sum())
        except Exception as exc:
            logger.warning("Error saving with pandas (%s); using csv module", exc)
            try:
                with open(filename, "w", newline="", encoding="utf-8") as csvfile:
                    writer = csv.DictWriter(csvfile, fieldnames=CSV_FIELDS)
                    writer.writeheader()
                    writer.writerows(self.scraped_data)
                logger.info("%s saved to %s", label, filename)
            except Exception as exc2:
                logger.error("Failed to save data: %s", exc2)

    def cleanup(self):
        """Close the driver and clear collected state."""
        if self.driver:
            self.driver.quit()
        self.house_links.clear()
        self.scraped_data.clear()

    def run_scraper(self, max_pages=MAX_PAGES, keep_open=True):
        """Run the full scrape.

        When ``keep_open`` is True the call blocks after finishing so the browser
        stays available for review until interrupted. Callers embedding the scraper
        (such as the GUI) should pass ``keep_open=False``.
        """
        try:
            logger.info("Setting up Chrome driver")
            self.setup_driver()

            logger.info("Navigating to %s", self.base_url)
            if self.antibot and getattr(self.driver, "use_advanced", False):
                if not self.antibot.get_with_retry(self.base_url, max_retries=3):
                    self.driver.get(self.base_url)
            else:
                self.driver.get(self.base_url)

            if not self.check_access_denied():
                logger.warning("Access denied; cannot proceed")
                return

            self.simulate_human_behavior()
            try:
                WebDriverWait(self.driver, 3).until(
                    EC.presence_of_element_located((By.TAG_NAME, "h1"))
                )
            except TimeoutException:
                pass

            self.get_town_name()
            logger.info("Town name: %s", self.town_name)

            logger.info("Scraping up to %d pages", min(max_pages, MAX_PAGES))
            self.scrape_all_pages(max_pages)

            if not self.scraping_interrupted:
                self.save_to_csv()
            logger.info("Scraping complete")

            if keep_open:
                self._wait_until_browser_closed()
        except Exception as exc:
            logger.exception("Unexpected error: %s", exc)

    def _wait_until_browser_closed(self):
        logger.info("Browser session active. Press Ctrl+C to exit.")
        try:
            while True:
                time.sleep(1)
                try:
                    _ = self.driver.current_url
                except Exception:
                    logger.info("Browser session closed")
                    break
        except KeyboardInterrupt:
            logger.info("Exiting")


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    url = input(
        "Enter the Zillow sold-listings URL "
        "(e.g. https://www.zillow.com/belmont-ma/sold/): "
    ).strip()
    if not url:
        url = "https://www.zillow.com/belmont-ma/sold/"
        logger.info("Using default URL: %s", url)

    if not url.startswith("http") or "zillow.com" not in url:
        logger.error("Invalid URL. Please provide a valid Zillow URL.")
        return

    max_pages_input = input(f"Maximum pages to scrape (default {MAX_PAGES}): ").strip()
    try:
        max_pages = min(int(max_pages_input), MAX_PAGES) if max_pages_input else MAX_PAGES
    except ValueError:
        max_pages = MAX_PAGES

    use_advanced = input("Use advanced anti-bot bypass? (Y/n): ").strip().lower() != "n"
    use_profile = input("Use persistent browser profile? (Y/n): ").strip().lower() != "n"
    proxy = input("Proxy address (optional): ").strip() or None

    scraper = ZillowScraper(
        url,
        use_advanced_antibot=use_advanced,
        use_profile=use_profile,
        proxy=proxy,
    )
    scraper.run_scraper(max_pages)


if __name__ == "__main__":
    main()
