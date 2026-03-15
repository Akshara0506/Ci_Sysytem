from bs4 import BeautifulSoup
from .base import BaseScraper
import re
import json
from datetime import datetime


class FlipkartScraper(BaseScraper):
    """Live scraper for Flipkart product pages."""

    def __init__(self, use_selenium=False):
        super().__init__(use_selenium=use_selenium)
        self.platform = "Flipkart"

    @staticmethod
    def _to_price(price_text: str) -> float:
        if not price_text:
            return 0.0
        cleaned = re.sub(r"[^\d.,]", "", price_text).replace(",", "")
        try:
            return float(cleaned) if cleaned else 0.0
        except ValueError:
            return 0.0

    @staticmethod
    def _detect_currency(price_text: str) -> str:
        if "₹" in price_text:
            return "INR"
        if "$" in price_text:
            return "USD"
        return "INR"

    def _extract_price(self, soup: BeautifulSoup):
        selectors = [
            "div.Nx9bqj.CxhGGd",
            "div._30jeq3._16Jk6d",
            "div._30jeq3",
            "div.Nx9bqj",
            "span._30jeq3",
        ]

        for selector in selectors:
            node = soup.select_one(selector)
            if node:
                raw = node.get_text(" ", strip=True)
                value = self._to_price(raw)
                if value > 0:
                    return value, self._detect_currency(raw)

        meta_price = soup.select_one('meta[property="product:price:amount"]')
        meta_currency = soup.select_one('meta[property="product:price:currency"]')
        if meta_price and meta_price.get("content"):
            value = self._to_price(meta_price.get("content", ""))
            currency = (meta_currency.get("content") if meta_currency else "") or "INR"
            if value > 0:
                return value, currency.upper()

        for script in soup.select('script[type="application/ld+json"]'):
            raw = (script.string or script.get_text() or "").strip()
            if not raw:
                continue
            try:
                payload = json.loads(raw)
            except Exception:
                continue
            nodes = payload if isinstance(payload, list) else [payload]
            for node in nodes:
                offers = node.get("offers") if isinstance(node, dict) else None
                if not offers:
                    continue
                offers_list = offers if isinstance(offers, list) else [offers]
                for offer in offers_list:
                    if not isinstance(offer, dict):
                        continue
                    price = self._to_price(str(offer.get("price", "")))
                    currency = str(offer.get("priceCurrency", "INR")).upper()
                    if price > 0:
                        return price, currency

        return 0.0, "INR"

    def parse_product_page(self, html, url):
        soup = BeautifulSoup(html, "html.parser")

        # Title – Flipkart uses various class names; try common ones
        title_tag = soup.find("span", class_="VU-ZEz") or soup.find("span", class_="B_NuCI")
        title = title_tag.get_text(strip=True) if title_tag else "Unknown Title"

        # Price (multiple layout and metadata fallbacks)
        price_num, currency = self._extract_price(soup)

        # Rating
        rating_tag = soup.find("div", class_="XQDdHH") or soup.find("div", class_="_3LWZlK")
        rating_str = rating_tag.get_text(strip=True) if rating_tag else "0"
        rating_match = re.search(r"([\d.]+)", rating_str)
        rating_num = float(rating_match.group(1)) if rating_match else 0.0

        # Review count
        rating_review_tag = soup.find("span", class_="Wphh3N")
        review_count = 0
        if rating_review_tag:
            nums = re.findall(r"[\d,]+", rating_review_tag.get_text())
            if len(nums) >= 2:
                review_count = int(nums[1].replace(",", ""))
            elif nums:
                review_count = int(nums[0].replace(",", ""))

        # Image
        image_tag = soup.find("img", class_="DByuf4 IZexXJ jLEJ7H") or soup.find("img", class_="_396cs4")
        image_url = image_tag.get("src") if image_tag else None

        return {
            "platform": self.platform,
            "product_url": url,
            "title": title,
            "price": price_num,
            "currency": currency,
            "rating": rating_num,
            "review_count": review_count,
            "image_url": image_url,
            "last_updated": datetime.utcnow(),
        }

    def parse_reviews(self, html):
        soup = BeautifulSoup(html, "html.parser")
        reviews = []

        review_blocks = soup.find_all("div", class_="ZmyHeo") or soup.find_all("div", class_="t-ZTKy")
        for block in review_blocks:
            # Rating
            rating_tag = block.find("div", class_="XQDdHH") or block.find("div", class_="_3LWZlK")
            rating_str = rating_tag.get_text(strip=True) if rating_tag else "0"
            rating_match = re.search(r"([\d.]+)", rating_str)
            rating = float(rating_match.group(1)) if rating_match else 0.0

            # Review text
            body_tag = block.find("div", class_="")  # Flipkart review body varies
            if not body_tag:
                body_tag = block.find("p", class_="_2-N8zT")
            text = body_tag.get_text(strip=True) if body_tag else ""

            if text and len(text) > 20:
                reviews.append({
                    "review_text": text,
                    "rating": rating,
                    "date_str": "",
                })

        return reviews

    def scrape_product(self, url):
        html = self.fetch_html_requests(url) if not self.use_selenium else self.fetch_html_selenium(url)
        if not html:
            return None, []
        product_data = self.parse_product_page(html, url)
        reviews_data = self.parse_reviews(html)
        return product_data, reviews_data
    
    def search(self, product_name: str) -> list:
        """
        🔍 Search for products on Flipkart and return results
        
        Args:
            product_name: Product name/query to search for
            
        Returns:
            List of product results with price, rating, url, etc.
        """
        try:
            # Build Flipkart search URL
            search_url = f"https://www.flipkart.com/search?q={product_name.replace(' ', '+')}"
            
            html = self.fetch_html_requests(search_url)
            if not html:
                return []
            
            soup = BeautifulSoup(html, 'html.parser')
            products = []
            
            # Find all product containers
            product_containers = soup.find_all('div', class_='_1AtVbE')
            
            for container in product_containers[:5]:  # Top 5 results
                try:
                    # Title
                    title_elem = container.find('a', class_='s1Q9rs')
                    title = title_elem.get_text(strip=True) if title_elem else "N/A"
                    
                    # Price
                    price_elem = container.find('div', class_='_30jeq3')
                    price_text = price_elem.get_text(strip=True) if price_elem else "0"
                    price = self._to_price(price_text)
                    
                    # URL
                    url_elem = container.find('a', class_='s1Q9rs')
                    url = url_elem.get('href') if url_elem else ""
                    url = "https://www.flipkart.com" + url if url and not url.startswith('http') else url
                    
                    # Rating
                    rating_elem = container.find('div', class_='_3LWZlK')
                    rating_text = rating_elem.get_text(strip=True) if rating_elem else "0"
                    rating_match = re.search(r'([\d.]+)', rating_text)
                    rating = float(rating_match.group(1)) if rating_match else 0.0
                    
                    # Availability
                    availability = "In Stock"
                    
                    if title and price > 0:
                        products.append({
                            "title": title,
                            "price": price,
                            "currency": "INR",
                            "rating": rating,
                            "url": url,
                            "availability": availability,
                        })
                
                except Exception as e:
                    pass  # Skip problematic items
            
            return products
        
        except Exception as e:
            from core.logging_config import logger_db
            logger_db.error(f"Flipkart search error: {str(e)}")
            return []
