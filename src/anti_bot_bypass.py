"""Anti-bot measures for scraping Zillow.

Provides a stealth-configured Chrome driver, human-behaviour simulation, and
helpers for handling manual verification challenges.
"""

import logging
import random
import time
from pathlib import Path
from typing import Optional

import undetected_chromedriver as uc
from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

logger = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

# JavaScript executed on every new document to hide automation fingerprints.
STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', {get: () => undefined});

Object.defineProperty(navigator, 'plugins', {
    get: () => [
        {
            0: {type: "application/x-google-chrome-pdf", suffixes: "pdf"},
            description: "Portable Document Format",
            filename: "internal-pdf-viewer",
            length: 1,
            name: "Chrome PDF Plugin"
        },
        {
            0: {type: "application/pdf", suffixes: "pdf"},
            description: "Portable Document Format",
            filename: "mhjfbmdgcfjbbpaeojofohoefgiehjai",
            length: 1,
            name: "Chrome PDF Viewer"
        },
        {
            0: {type: "application/x-nacl", suffixes: ""},
            1: {type: "application/x-pnacl", suffixes: ""},
            description: "Native Client Executable",
            filename: "internal-nacl-plugin",
            length: 2,
            name: "Native Client"
        }
    ]
});

Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});

const originalQuery = window.navigator.permissions.query;
window.navigator.permissions.query = (parameters) => (
    parameters.name === 'notifications' ?
        Promise.resolve({ state: Notification.permission }) :
        originalQuery(parameters)
);

window.chrome = {
    app: {
        isInstalled: false,
        getDetails: () => null,
        getIsInstalled: () => false,
        installState: () => 'not_installed',
        runningState: () => 'cannot_run'
    },
    runtime: {
        id: undefined,
        connect: () => {},
        sendMessage: () => {}
    }
};

const getParameter = WebGLRenderingContext.prototype.getParameter;
WebGLRenderingContext.prototype.getParameter = function(parameter) {
    if (parameter === 37445) { return 'Intel Inc.'; }
    if (parameter === 37446) { return 'Intel Iris OpenGL Engine'; }
    return getParameter(parameter);
};

const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
HTMLCanvasElement.prototype.toDataURL = function() {
    const context = this.getContext('2d');
    const imageData = context.getImageData(0, 0, this.width, this.height);
    for (let i = 0; i < imageData.data.length; i += 4) {
        imageData.data[i] = imageData.data[i] ^ 1;
        imageData.data[i+1] = imageData.data[i+1] ^ 1;
        imageData.data[i+2] = imageData.data[i+2] ^ 1;
    }
    context.putImageData(imageData, 0, 0);
    return originalToDataURL.apply(this, arguments);
};

delete window.cdc_adoQpoasnfa76pfcZLmcfl_Array;
delete window.cdc_adoQpoasnfa76pfcZLmcfl_Promise;
delete window.cdc_adoQpoasnfa76pfcZLmcfl_Symbol;
"""

VERIFICATION_INDICATORS = [
    "access to this page has been denied",
    "please verify you are a human",
    "security check",
    "blocked",
    "captcha",
    "challenge",
]


class StealthBrowser:
    """Builds a Chrome driver configured to minimise bot detection."""

    def __init__(self, use_profile: bool = True, proxy: Optional[str] = None):
        self.use_profile = use_profile
        self.proxy = proxy
        self.driver = None
        self.profile_path = None

    def create_persistent_profile(self) -> str:
        """Return the path to a reusable Chrome profile in the user's home directory."""
        profile_dir = Path.home() / ".zillow_scraper_profile" / "chrome_profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Using persistent Chrome profile at %s", profile_dir)
        return str(profile_dir)

    def setup_advanced_driver(self) -> webdriver.Chrome:
        """Create an undetected Chrome driver, falling back to standard Chrome on failure."""
        try:
            options = uc.ChromeOptions()

            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option("useAutomationExtension", False)

            if self.use_profile:
                self.profile_path = self.create_persistent_profile()
                options.add_argument(f"--user-data-dir={self.profile_path}")
                options.add_argument("--profile-directory=Default")

            for arg in (
                "--window-size=1920,1080",
                "--start-maximized",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-features=VizDisplayCompositor",
                "--disable-features=UserAgentClientHint",
                "--disable-web-security",
                "--allow-running-insecure-content",
                "--disable-logging",
                "--disable-permissions-api",
                "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding",
                "--disable-features=TranslateUI",
                "--disable-ipc-flooding-protection",
                "--lang=en-US",
            ):
                options.add_argument(arg)

            if self.proxy:
                options.add_argument(f"--proxy-server={self.proxy}")
                logger.info("Using proxy %s", self.proxy)

            prefs = {
                "credentials_enable_service": False,
                "profile.password_manager_enabled": False,
                "profile.default_content_setting_values.notifications": 2,
                "profile.default_content_settings.popups": 0,
                "profile.managed_default_content_settings.popups": 0,
                "webrtc.ip_handling_policy": "disable_non_proxied_udp",
                "webrtc.multiple_routes_enabled": False,
                "webrtc.nonproxied_udp_enabled": False,
                "safebrowsing.enabled": False,
                "safebrowsing.disable_download_protection": True,
                "safebrowsing.disable_extension_blacklist": True,
            }
            options.add_experimental_option("prefs", prefs)

            logger.info("Starting undetected Chrome driver")
            driver = uc.Chrome(options=options, version_main=None, use_subprocess=True)

            self.apply_stealth_patches(driver)
            driver.implicitly_wait(10)
            self.driver = driver
            return driver

        except Exception as exc:
            logger.warning("Undetected Chrome setup failed (%s); using fallback driver", exc)
            return self.setup_fallback_driver()

    def setup_fallback_driver(self) -> webdriver.Chrome:
        """Set up a standard Selenium Chrome driver with stealth patches applied."""
        from selenium.webdriver.chrome.options import Options

        options = Options()
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        if self.use_profile:
            self.profile_path = self.create_persistent_profile()
            options.add_argument(f"--user-data-dir={self.profile_path}")

        options.add_argument("--window-size=1920,1080")
        options.add_argument("--start-maximized")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument(f"--user-agent={self.get_random_user_agent()}")

        driver = webdriver.Chrome(options=options)
        self.apply_stealth_patches(driver)
        self.driver = driver
        return driver

    def apply_stealth_patches(self, driver: webdriver.Chrome) -> None:
        """Inject the stealth JavaScript so it runs on every page load."""
        try:
            driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument", {"source": STEALTH_JS}
            )
        except Exception:
            driver.execute_script(STEALTH_JS)

    def get_random_user_agent(self) -> str:
        """Return a random desktop Chrome user-agent string."""
        return random.choice(USER_AGENTS)


class HumanBehaviorSimulator:
    """Emulates human interaction patterns to reduce automated-traffic signals."""

    @staticmethod
    def random_delay(min_seconds: float = 0.5, max_seconds: float = 2.0) -> None:
        time.sleep(random.uniform(min_seconds, max_seconds))

    @staticmethod
    def human_like_mouse_movement(driver: webdriver.Chrome, element=None) -> None:
        actions = ActionChains(driver)
        size = driver.get_window_size()
        width, height = size["width"], size["height"]

        if element:
            for _ in range(random.randint(2, 4)):
                x = random.randint(100, width - 100)
                y = random.randint(100, height - 100)
                actions.move_by_offset(x - width // 2, y - height // 2)
                actions.pause(random.uniform(0.1, 0.3))
            actions.move_to_element(element)
        else:
            for _ in range(random.randint(3, 6)):
                actions.move_by_offset(random.randint(-100, 100), random.randint(-100, 100))
                actions.pause(random.uniform(0.1, 0.3))

        try:
            actions.perform()
        except Exception:
            pass

    @staticmethod
    def human_like_scrolling(driver: webdriver.Chrome) -> None:
        page_height = driver.execute_script("return document.body.scrollHeight")
        position = 0

        while position < page_height * 0.8:
            step = random.randint(200, 500)
            driver.execute_script(f"window.scrollBy(0, {step});")
            position += step
            time.sleep(random.uniform(0.3, 0.8))

            if random.random() < 0.2:
                up = random.randint(50, 150)
                driver.execute_script(f"window.scrollBy(0, -{up});")
                position -= up
                time.sleep(random.uniform(0.2, 0.5))

        while position > 0:
            step = random.randint(300, 600)
            driver.execute_script(f"window.scrollBy(0, -{step});")
            position -= step
            time.sleep(random.uniform(0.2, 0.5))

    @staticmethod
    def random_actions(driver: webdriver.Chrome) -> None:
        actions = [
            lambda: driver.execute_script("window.scrollBy(0, 100);"),
            lambda: driver.execute_script("window.scrollBy(0, -100);"),
            lambda: HumanBehaviorSimulator.human_like_mouse_movement(driver),
            lambda: time.sleep(random.uniform(0.5, 1.5)),
            lambda: driver.execute_script("document.elementFromPoint(100, 100);"),
        ]
        for _ in range(random.randint(2, 4)):
            try:
                random.choice(actions)()
            except Exception:
                pass
            time.sleep(random.uniform(0.2, 0.5))


class CaptchaHandler:
    """Detects and waits out verification challenges."""

    @staticmethod
    def wait_for_manual_verification(driver: webdriver.Chrome, timeout: int = 300) -> bool:
        """Block until the page clears a verification challenge or the timeout elapses."""
        logger.info(
            "Verification required. Complete any CAPTCHA in the browser; "
            "scraping resumes automatically once it clears."
        )

        start_time = time.time()
        check_interval = 2
        last_url = driver.current_url
        last_title = ""

        while time.time() - start_time < timeout:
            try:
                current_url = driver.current_url
                current_title = driver.title

                is_verification_page = any(
                    indicator in current_title.lower() for indicator in VERIFICATION_INDICATORS
                )

                try:
                    zillow_elements = driver.find_elements(
                        By.CSS_SELECTOR,
                        '[data-test="property-card"], .search-title, h1[class*="Text-c11n"]',
                    )
                    has_zillow_content = len(zillow_elements) > 0
                except Exception:
                    has_zillow_content = False

                if current_title != last_title:
                    logger.debug("Page title: %s", current_title)
                    last_title = current_title
                if current_url != last_url:
                    logger.debug("URL changed to %s", current_url)
                    last_url = current_url

                if (not is_verification_page and has_zillow_content) or (
                    "/homedetails/" in current_url or "/profile/" in current_url
                ):
                    logger.info("Verification complete")
                    return True

                time.sleep(check_interval)

            except Exception as exc:
                logger.debug("Error checking verification status: %s", exc)
                time.sleep(check_interval)

        logger.warning("Verification not completed within %s seconds; continuing", timeout)
        return False

    @staticmethod
    def handle_cloudflare(driver: webdriver.Chrome) -> bool:
        """Wait briefly if a Cloudflare interstitial is detected."""
        try:
            source = driver.page_source
            if "Checking your browser" in source or "cf-browser-verification" in source:
                logger.info("Cloudflare challenge detected; waiting")
                time.sleep(8)
                return True
        except Exception:
            pass
        return False


class ZillowAntiBot:
    """Combines the stealth browser, behaviour simulation, and verification handling."""

    def __init__(self, use_profile: bool = True, proxy: Optional[str] = None):
        self.stealth_browser = StealthBrowser(use_profile=use_profile, proxy=proxy)
        self.behavior_simulator = HumanBehaviorSimulator()
        self.captcha_handler = CaptchaHandler()
        self.driver = None

    def setup_driver(self) -> webdriver.Chrome:
        self.driver = self.stealth_browser.setup_advanced_driver()
        return self.driver

    def navigate_with_stealth(self, url: str) -> bool:
        """Load a URL and run the behaviour/verification routine."""
        if not self.driver:
            raise ValueError("Driver not initialised. Call setup_driver() first.")

        try:
            logger.info("Navigating to %s", url)
            self.driver.get(url)

            self.captcha_handler.handle_cloudflare(self.driver)
            self.behavior_simulator.random_delay(2, 4)
            self.behavior_simulator.random_actions(self.driver)

            if self.needs_verification():
                if self.captcha_handler.wait_for_manual_verification(self.driver):
                    self.behavior_simulator.human_like_scrolling(self.driver)

            return True

        except Exception as exc:
            logger.error("Navigation error: %s", exc)
            return False

    def needs_verification(self) -> bool:
        """Return True if the current page shows a verification or block screen."""
        try:
            title = self.driver.title.lower()
            source = self.driver.page_source.lower()
            return any(
                indicator in title or indicator in source
                for indicator in VERIFICATION_INDICATORS
            )
        except Exception:
            return False

    def safe_click(self, element) -> bool:
        """Click an element with a short human-like delay."""
        try:
            self.behavior_simulator.human_like_mouse_movement(self.driver, element)
            self.behavior_simulator.random_delay(0.3, 0.8)
            self.driver.execute_script("arguments[0].click();", element)
            self.behavior_simulator.random_delay(0.5, 1.5)
            return True
        except Exception as exc:
            logger.warning("Click failed: %s", exc)
            return False

    def get_with_retry(self, url: str, max_retries: int = 3) -> bool:
        """Navigate to a URL, retrying with backoff until the page loads cleanly."""
        for attempt in range(max_retries):
            logger.info("Navigation attempt %d/%d", attempt + 1, max_retries)

            if self.navigate_with_stealth(url):
                try:
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.TAG_NAME, "body"))
                    )
                    if not self.needs_verification():
                        logger.info("Page loaded successfully")
                        return True
                except Exception:
                    pass

            if attempt < max_retries - 1:
                delay = 5 * (attempt + 1)
                logger.info("Retrying in %d seconds", delay)
                time.sleep(delay)

        return False


__all__ = ["ZillowAntiBot", "StealthBrowser", "HumanBehaviorSimulator", "CaptchaHandler"]
