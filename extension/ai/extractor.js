/**
 * Universal Product Extractor
 * Detects product information from ANY website using multiple strategies:
 *   1. JSON-LD structured data (fastest, most accurate)
 *   2. Open Graph meta tags
 *   3. Site-specific selectors (Amazon, Flipkart, eBay, Walmart)
 *   4. Generic heuristics (regex for prices, largest heading)
 */

const ProductExtractor = (() => {

  // ── Strategy 1: JSON-LD ────────────────────────────────────────────────
  function fromJsonLd() {
    const scripts = document.querySelectorAll('script[type="application/ld+json"]');
    for (const script of scripts) {
      try {
        let data = JSON.parse(script.textContent);
        if (Array.isArray(data)) data = data[0];
        // Handle @graph
        if (data["@graph"]) {
          const product = data["@graph"].find(
            (item) => item["@type"] === "Product"
          );
          if (product) data = product;
        }
        if (data["@type"] === "Product" || data["@type"]?.includes?.("Product")) {
          const offers = data.offers || data.Offers || {};
          const offer = Array.isArray(offers) ? offers[0] : offers;
          return {
            title: data.name || "",
            price: parseFloat(offer.price || offer.lowPrice || 0),
            currency: offer.priceCurrency || "USD",
            rating: parseFloat(data.aggregateRating?.ratingValue || 0),
            reviewCount: parseInt(data.aggregateRating?.reviewCount || 0),
            image: data.image?.[0] || data.image || "",
            brand: data.brand?.name || "",
            description: (data.description || "").slice(0, 300),
            source: "json-ld",
          };
        }
      } catch (e) { /* skip malformed JSON-LD */ }
    }
    return null;
  }

  // ── Strategy 2: Open Graph ─────────────────────────────────────────────
  function fromOpenGraph() {
    const get = (prop) => document.querySelector(`meta[property="${prop}"]`)?.content || "";
    const title = get("og:title") || get("twitter:title");
    const priceStr = get("product:price:amount") || get("og:price:amount");
    if (!title) return null;
    return {
      title,
      price: parseFloat(priceStr) || 0,
      currency: get("product:price:currency") || get("og:price:currency") || "USD",
      rating: 0,
      reviewCount: 0,
      image: get("og:image") || "",
      brand: get("product:brand") || "",
      description: (get("og:description") || "").slice(0, 300),
      source: "opengraph",
    };
  }

  // ── Strategy 3: Site-specific selectors ────────────────────────────────
  const SITE_RULES = {
    "amazon": {
      title: "#productTitle",
      price: ".a-price-whole",
      rating: "span.a-icon-alt",
      reviewCount: "#acrCustomerReviewText",
      image: "#landingImage",
    },
    "flipkart": {
      title: "span.VU-ZEz, span.B_NuCI",
      price: "div.Nx9bqj.CxhGGd, div._30jeq3._16Jk6d",
      rating: "div.XQDdHH, div._3LWZlK",
      reviewCount: "span.Wphh3N",
      image: "img.DByuf4, img._396cs4",
    },
    "ebay": {
      title: "h1.x-item-title__mainTitle span",
      price: "div.x-price-primary span.ux-textspans",
      rating: "",
      reviewCount: "",
      image: "img#icImg",
    },
    "walmart": {
      title: "h1[itemprop='name']",
      price: "span[itemprop='price']",
      rating: "",
      reviewCount: "",
      image: "img.hover-zoom-hero-image",
    },
  };

  function fromSiteSelectors() {
    const host = window.location.hostname.toLowerCase();
    let rules = null;
    for (const [site, r] of Object.entries(SITE_RULES)) {
      if (host.includes(site)) { rules = r; break; }
    }
    if (!rules) return null;

    const getText = (sel) => {
      if (!sel) return "";
      const el = document.querySelector(sel);
      return el ? el.textContent.trim() : "";
    };

    const title = getText(rules.title);
    if (!title) return null;

    const priceStr = getText(rules.price).replace(/[^\d.]/g, "");
    const ratingStr = getText(rules.rating);
    const ratingMatch = ratingStr.match(/([\d.]+)/);
    const reviewStr = getText(rules.reviewCount).replace(/[^\d]/g, "");
    const imgEl = rules.image ? document.querySelector(rules.image) : null;

    return {
      title,
      price: parseFloat(priceStr) || 0,
      currency: host.includes("amazon.in") || host.includes("flipkart") ? "INR" : "USD",
      rating: ratingMatch ? parseFloat(ratingMatch[1]) : 0,
      reviewCount: parseInt(reviewStr) || 0,
      image: imgEl?.src || "",
      brand: "",
      description: "",
      source: "dom-selectors",
    };
  }

  // ── Strategy 4: Generic heuristics ─────────────────────────────────────
  function fromHeuristics() {
    // Title: h1 or document title
    const h1 = document.querySelector("h1");
    const title = h1?.textContent?.trim() || document.title || "";
    if (!title || title.length < 5) return null;

    // Price: look for common price patterns
    const allText = document.body.innerText;
    const priceRe = /(?:\$|₹|€|£)\s?([\d,]+(?:\.\d{1,2})?)/;
    const priceMatch = allText.match(priceRe);
    const price = priceMatch ? parseFloat(priceMatch[1].replace(/,/g, "")) : 0;

    // Image: largest product-like image
    let bestImg = "";
    let bestArea = 0;
    document.querySelectorAll("img").forEach((img) => {
      const area = img.naturalWidth * img.naturalHeight;
      if (area > bestArea && area > 10000) {
        bestArea = area;
        bestImg = img.src;
      }
    });

    return {
      title,
      price,
      currency: "USD",
      rating: 0,
      reviewCount: 0,
      image: bestImg,
      brand: "",
      description: "",
      source: "heuristics",
    };
  }

  // ── Public API ─────────────────────────────────────────────────────────
  function extract() {
    return fromJsonLd() || fromOpenGraph() || fromSiteSelectors() || fromHeuristics();
  }

  // Extract visible reviews from the page
  function extractReviews(limit = 30) {
    const reviews = [];
    // Amazon reviews
    document.querySelectorAll('[data-hook="review"]').forEach((block) => {
      const body = block.querySelector('[data-hook="review-body"]');
      const ratingEl = block.querySelector('[data-hook="review-star-rating"] .a-icon-alt');
      if (body) {
        const ratingMatch = ratingEl?.textContent?.match(/([\d.]+)/);
        reviews.push({
          text: body.textContent.trim().slice(0, 500),
          rating: ratingMatch ? parseFloat(ratingMatch[1]) : 0,
        });
      }
    });
    // Flipkart reviews
    if (reviews.length === 0) {
      document.querySelectorAll("div.ZmyHeo, div.t-ZTKy").forEach((block) => {
        const text = block.querySelector("div, p");
        if (text && text.textContent.length > 20) {
          reviews.push({ text: text.textContent.trim().slice(0, 500), rating: 0 });
        }
      });
    }
    // Generic: look for common review containers
    if (reviews.length === 0) {
      document.querySelectorAll('[class*="review"], [data-testid*="review"]').forEach((el) => {
        const txt = el.textContent?.trim();
        if (txt && txt.length > 30 && txt.length < 2000) {
          reviews.push({ text: txt.slice(0, 500), rating: 0 });
        }
      });
    }
    return reviews.slice(0, limit);
  }

  return { extract, extractReviews };
})();

// Make it accessible to content.js
if (typeof window !== "undefined") {
  window.__CI_Extractor = ProductExtractor;
}
