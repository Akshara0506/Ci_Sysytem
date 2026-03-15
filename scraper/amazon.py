from bs4 import BeautifulSoup
from .base import BaseScraper
import re
import json
from datetime import datetime

class AmazonScraper(BaseScraper):
    def __init__(self, use_selenium=False):
        super().__init__(use_selenium=use_selenium)
        self.platform = "Amazon"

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
        if "€" in price_text:
            return "EUR"
        if "£" in price_text:
            return "GBP"
        return "USD"

    def _extract_price(self, soup: BeautifulSoup):
        # Prefer explicit rendered price first.
        selectors = [
            "span.a-price.aok-align-center .a-offscreen",
            "span.a-price .a-offscreen",
            "#corePriceDisplay_desktop_feature_div .a-offscreen",
            "#tp_price_block_total_price_ww .a-offscreen",
            "#price_inside_buybox",
            "#priceblock_ourprice",
            "#priceblock_dealprice",
        ]
        for selector in selectors:
            node = soup.select_one(selector)
            if node:
                raw = node.get_text(" ", strip=True)
                value = self._to_price(raw)
                if value > 0:
                    return value, self._detect_currency(raw)

        # Fallback to meta tags.
        meta_price = soup.select_one('meta[property="product:price:amount"]')
        meta_currency = soup.select_one('meta[property="product:price:currency"]')
        if meta_price and meta_price.get("content"):
            value = self._to_price(meta_price.get("content", ""))
            currency = (meta_currency.get("content") if meta_currency else "") or "USD"
            if value > 0:
                return value, currency.upper()

        # Fallback to JSON-LD offer price data.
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
                    currency = str(offer.get("priceCurrency", "USD")).upper()
                    if price > 0:
                        return price, currency

        return 0.0, "USD"
        
    def parse_product_page(self, html, url):
        soup = BeautifulSoup(html, 'html.parser')
        
        # Title
        title_tag = soup.find(id="productTitle")
        title = title_tag.get_text(strip=True) if title_tag else "Unknown Title"
        
        # Price (multiple layout and metadata fallbacks)
        price_num, currency = self._extract_price(soup)

        # Rating
        rating_tag = soup.find('span', class_='a-icon-alt')
        rating_str = rating_tag.get_text(strip=True) if rating_tag else "0"
        rating_match = re.search(r'([\d.]+)\s*out of', rating_str)
        rating_num = float(rating_match.group(1)) if rating_match else 0.0
        
        # Review Count
        review_count_tag = soup.find(id='acrCustomerReviewText')
        review_count_str = review_count_tag.get_text(strip=True) if review_count_tag else "0"
        review_count = int(re.sub(r'[^\d]', '', review_count_str)) if review_count_str != "0" else 0

        # Image
        image_tag = soup.find('img', id='landingImage')
        image_url = image_tag.get('src') if image_tag else None
        
        return {
            "platform": self.platform,
            "product_url": url,
            "title": title,
            "price": price_num,
            "currency": currency,
            "rating": rating_num,
            "review_count": review_count,
            "image_url": image_url,
            "last_updated": datetime.utcnow()
        }

    def parse_reviews(self, html):
        soup = BeautifulSoup(html, 'html.parser')
        reviews = []
        
        review_blocks = soup.find_all('div', {'data-hook': 'review'})
        for block in review_blocks:
            # Rating
            rating_tag = block.find('i', {'data-hook': 'review-star-rating'})
            rating_str = rating_tag.get_text(strip=True) if rating_tag else "0"
            rating_match = re.search(r'([\d.]+)\s*out of', rating_str)
            rating = float(rating_match.group(1)) if rating_match else 0.0
            
            # Review Text
            body_tag = block.find('span', {'data-hook': 'review-body'})
            text = body_tag.get_text(strip=True) if body_tag else ""
            
            # Date
            date_tag = block.find('span', {'data-hook': 'review-date'})
            date_str = date_tag.get_text(strip=True) if date_tag else ""
            
            if text:
                reviews.append({
                    "review_text": text,
                    "rating": rating,
                    "date_str": date_str
                })
        
        return reviews

    def scrape_product(self, url):
        """High level function to scrape product and top reviews"""
        html = self.fetch_html_requests(url) if not self.use_selenium else self.fetch_html_selenium(url)
        if not html:
            return None, []
        
        product_data = self.parse_product_page(html, url)
        reviews_data = self.parse_reviews(html)
        
        return product_data, reviews_data
    
    def search(self, product_name: str) -> list:
        """
        🔍 Search for products on Amazon and return results
        
        Args:
            product_name: Product name/query to search for
            
        Returns:
            List of product results with price, rating, url, etc.
        """
        try:
            # Build Amazon search URL
            search_url = f"https://www.amazon.in/s?k={product_name.replace(' ', '+')}"
            
            html = self.fetch_html_requests(search_url)
            if not html:
                return []
            
            soup = BeautifulSoup(html, 'html.parser')
            products = []
            
            # Find all product containers
            product_containers = soup.find_all('div', {'data-component-type': 's-search-result'})
            
            for container in product_containers[:5]:  # Top 5 results
                try:
                    # Title
                    title_elem = container.find('span', class_='a-size-base-plus')
                    title = title_elem.get_text(strip=True) if title_elem else "N/A"
                    
                    # Price
                    price_elem = container.find('span', class_='a-price-whole')
                    price_text = price_elem.get_text(strip=True) if price_elem else "0"
                    price = self._to_price(price_text)
                    
                    # URL
                    link_elem = container.find('h2', class_='s-size-mini').find('a') if container.find('h2', class_='s-size-mini') else None
                    url = link_elem.get('href') if link_elem else ""
                    url = "https://www.amazon.in" + url if url and not url.startswith('http') else url
                    
                    # Rating
                    rating_elem = container.find('span', class_='a-icon-star-small')
                    rating_text = rating_elem.get_text(strip=True) if rating_elem else "0"
                    rating_match = re.search(r'([\d.]+)', rating_text)
                    rating = float(rating_match.group(1)) if rating_match else 0.0
                    
                    # Availability
                    availability_elem = container.find('span', class_='a-size-base')
                    availability = availability_elem.get_text(strip=True) if availability_elem else "Unknown"
                    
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
            logger_db.error(f"Amazon search error: {str(e)}")
            return []
