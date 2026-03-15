"""
🌐 Base Web Scraper with Error Handling, Retries, and Rate Limiting
"""

import random
import time
from bs4 import BeautifulSoup
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
from typing import Tuple, Optional, Dict, Any
from core.logging_config import logger_db
from core.config import settings


class ScraperException(Exception):
    """Base exception for scraper errors"""
    pass


class ScraperTimeoutException(ScraperException):
    """Raised when scraper times out"""
    pass


class ScraperBlockedException(ScraperException):
    """Raised when scraper is blocked"""
    pass


class BaseScraper:
    """
    Base web scraper with Selenium and Requests support.
    Features: Retry logic, rate limiting, error handling, bot detection bypass
    """
    
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:90.0) Gecko/20100101 Firefox/90.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:90.0) Gecko/20100101 Firefox/90.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.131 Safari/537.36 Edg/92.0.902.67",
    ]
    
    def __init__(self, use_selenium: bool = False):
        """
        Initialize scraper with optional Selenium support.
        
        Args:
            use_selenium: Whether to use Selenium for JavaScript rendering
        """
        self.use_selenium = use_selenium
        self.driver = None
        self._session = None
        
        # Initialize requests session with retry strategy
        self._init_requests_session()
        
        # Initialize Selenium if required
        if self.use_selenium:
            self._init_selenium()
    
    def _init_requests_session(self):
        """Initialize requests session with automatic retries"""
        self._session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=settings.SCRAPER_MAX_RETRIES,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self._session.mount("http://", adapter)
        self._session.mount("https://", adapter)
    
    def _init_selenium(self):
        """Initialize Selenium WebDriver with stealth configuration"""
        try:
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument(f"user-agent={self._get_random_user_agent()}")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            self.driver = webdriver.Chrome(options=chrome_options)
            
            # Bypass bot detection
            self.driver.execute_script(
                "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
            )
            
            logger_db.info("✅ Selenium WebDriver initialized")
        except Exception as e:
            logger_db.warning(f"⚠️ Selenium initialization failed: {e}. Falling back to requests-only mode.")
            self.use_selenium = False
            self.driver = None
    
    def _get_random_user_agent(self) -> str:
        """Get a random user agent string"""
        return random.choice(self.USER_AGENTS)
    
    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers with random user agent"""
        return {
            "User-Agent": self._get_random_user_agent(),
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }
    
    def _rate_limit(self):
        """Apply rate limiting between requests"""
        delay = random.uniform(
            settings.SCRAPER_RATE_LIMIT_MIN,
            settings.SCRAPER_RATE_LIMIT_MAX
        )
        time.sleep(delay)
    
    def fetch_html_requests(self, url: str, timeout: Optional[int] = None) -> Optional[str]:
        """
        Fetch HTML using requests library with retry logic.
        
        Args:
            url: URL to fetch
            timeout: Request timeout in seconds
            
        Returns:
            HTML content or None if failed
        """
        timeout = timeout or settings.SCRAPER_TIMEOUT
        
        try:
            self._rate_limit()
            
            response = self._session.get(
                url,
                headers=self._get_headers(),
                timeout=timeout
            )
            
            response.raise_for_status()
            
            # Check for bot protection
            if "captcha" in response.text.lower() or "robot" in response.text.lower():
                raise ScraperBlockedException("Bot protection detected by server")
            
            logger_db.info(f"✅ Fetched {url} ({response.status_code})")
            return response.text
            
        except requests.exceptions.Timeout:
            logger_db.error(f"❌ Timeout fetching {url}")
            raise ScraperTimeoutException(f"Request timeout after {timeout}s")
        except requests.exceptions.RequestException as e:
            logger_db.error(f"❌ Request error for {url}: {e}")
            raise ScraperException(f"Failed to fetch {url}: {str(e)}")
    
    def fetch_html_selenium(self, url: str, wait_for_element: Optional[str] = None) -> Optional[str]:
        """
        Fetch HTML using Selenium for JavaScript-heavy sites.
        
        Args:
            url: URL to fetch
            wait_for_element: CSS selector to wait for before returning
            
        Returns:
            HTML content or None if failed
            
        Raises:
            ScraperTimeoutException: If page load times out
            ScraperException: For other errors
        """
        if not self.driver:
            raise ScraperException("Selenium driver not initialized")
        
        try:
            self._rate_limit()
            
            self.driver.get(url)
            
            # Wait for element if specified
            if wait_for_element:
                WebDriverWait(self.driver, settings.SCRAPER_TIMEOUT).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, wait_for_element))
                )
            else:
                time.sleep(random.uniform(2, 4))
            
            # Scroll to trigger lazy loading
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/4);")
            time.sleep(1)
            
            logger_db.info(f"✅ Loaded {url} with Selenium")
            return self.driver.page_source
            
        except TimeoutException:
            logger_db.error(f"❌ Selenium timeout loading {url}")
            raise ScraperTimeoutException(f"Selenium page load timeout for {url}")
        except WebDriverException as e:
            logger_db.error(f"❌ WebDriver error for {url}: {e}")
            raise ScraperException(f"WebDriver error: {str(e)}")
        except Exception as e:
            logger_db.error(f"❌ Unexpected error with Selenium: {e}")
            raise ScraperException(f"Selenium error: {str(e)}")
    
    def fetch_html(self, url: str, wait_for_element: Optional[str] = None) -> Optional[str]:
        """
        Fetch HTML with automatic fallback (Selenium → Requests).
        
        Args:
            url: URL to fetch
            wait_for_element: CSS selector for Selenium
            
        Returns:
            HTML content
        """
        if self.use_selenium and self.driver:
            try:
                return self.fetch_html_selenium(url, wait_for_element)
            except ScraperException as e:
                logger_db.warning(f"Selenium failed, falling back to requests: {e}")
                return self.fetch_html_requests(url)
        else:
            return self.fetch_html_requests(url)
    
    def parse_html(self, html: str) -> Optional[BeautifulSoup]:
        """
        Parse HTML content to BeautifulSoup object.
        
        Args:
            html: HTML content
            
        Returns:
            BeautifulSoup object or None
        """
        try:
            return BeautifulSoup(html, 'html.parser')
        except Exception as e:
            logger_db.error(f"❌ Failed to parse HTML: {e}")
            return None
    
    def close(self):
        """Close Selenium driver and cleanup resources"""
        if self.driver:
            try:
                self.driver.quit()
                logger_db.info("✅ Selenium driver closed")
            except Exception as e:
                logger_db.warning(f"⚠️ Error closing driver: {e}")
        
        if self._session:
            try:
                self._session.close()
                logger_db.info("✅ Requests session closed")
            except Exception as e:
                logger_db.warning(f"⚠️ Error closing session: {e}")
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
    
    def __del__(self):
        """Destructor - ensure cleanup"""
        self.close()
