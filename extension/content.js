/**
 * Content Script - Data Extractor
 * Reads the live DOM of Amazon/Flipkart to bypass bot protection.
 */

(function () {
  "use strict";

  function extractPrice(text) {
    if (!text) return 0.0;
    const cleaned = text.replace(/[^\d.,]/g, "").replace(/,/g, "");
    const val = parseFloat(cleaned);
    return isNaN(val) ? 0.0 : val;
  }

  function extractAmazonData() {
    const titleNode = document.querySelector("#productTitle");
    if (!titleNode) return null; // Not a product page

    const title = titleNode.innerText.trim();

    // Price
    let price = 0.0;
    let currency = "USD";
    const priceSelectors = [
      ".a-price.aok-align-center .a-offscreen",
      ".a-price .a-offscreen",
      "#corePriceDisplay_desktop_feature_div .a-offscreen",
      "#priceblock_ourprice"
    ];
    for (const sel of priceSelectors) {
      const node = document.querySelector(sel);
      if (node) {
        price = extractPrice(node.innerText);
        if (node.innerText.includes("₹")) currency = "INR";
        if (node.innerText.includes("€")) currency = "EUR";
        if (node.innerText.includes("£")) currency = "GBP";
        if (price > 0) break;
      }
    }

    // Rating
    let rating = 0.0;
    const ratingNode = document.querySelector("#acrPopover");
    if (ratingNode) {
      const match = ratingNode.title.match(/([\d.]+)\s*out of/);
      if (match) rating = parseFloat(match[1]);
    }

    // Review Count
    let reviewCount = 0;
    const countNode = document.querySelector("#acrCustomerReviewText");
    if (countNode) {
      reviewCount = parseInt(countNode.innerText.replace(/[^\d]/g, ""), 10);
    }

    // Image
    const imgNode = document.querySelector("#landingImage");
    const imageUrl = imgNode ? imgNode.src : null;

    // Reviews (Extract visible reviews from the page)
    const reviews = [];
    const reviewBlocks = document.querySelectorAll('div[data-hook="review"]');
    
    reviewBlocks.forEach(block => {
      const textNode = block.querySelector('span[data-hook="review-body"]');
      const ratingNode = block.querySelector('i[data-hook="review-star-rating"]');
      const dateNode = block.querySelector('span[data-hook="review-date"]');
      
      if (textNode) {
        let revRating = 0.0;
        if (ratingNode) {
          const m = ratingNode.innerText.match(/([\d.]+)\s*out of/);
          if (m) revRating = parseFloat(m[1]);
        }
        
        let revDate = "";
        if (dateNode) {
          // AWS uses format: "Reviewed in the United States on January 1, 2023"
          // We just take the string, python dateutil fuzzy parser is good at this
          revDate = dateNode.innerText.trim();
        }

        reviews.push({
          text: textNode.innerText.trim(),
          rating: revRating,
          date_str: revDate
        });
      }
    });

    return {
      platform: "Amazon",
      url: window.location.href,
      title,
      price,
      currency,
      rating,
      review_count: reviewCount || reviews.length,
      image_url: imageUrl,
      reviews
    };
  }

  function extractFlipkartData() {
    const titleNode = document.querySelector(".B_NuCI") || document.querySelector("span.VU-ZEz");
    if (!titleNode) return null;

    const title = titleNode.innerText.trim();

    // Price
    let price = 0.0;
    const priceNode = document.querySelector(".Nx9bqj.CxhGGd") || document.querySelector("div._30jeq3._16Jk6d");
    if (priceNode) {
      price = extractPrice(priceNode.innerText);
    }

    // Rating
    let rating = 0.0;
    const ratingNode = document.querySelector("div._3LWZlK") || document.querySelector("div.XQDdHH");
    if (ratingNode) {
      rating = parseFloat(ratingNode.innerText);
    }

    // Review Count
    let reviewCount = 0;
    const countNode = document.querySelector("span._2_R_DZ span") || document.querySelector("span.Wphh3N");
    if (countNode) {
      const match = countNode.innerText.match(/([\d,]+)\s+Reviews/i);
      if (match) reviewCount = parseInt(match[1].replace(/,/g, ""), 10);
    }

    // Image
    const imgNode = document.querySelector("img._396cs4") || document.querySelector("img.DByuf4");
    const imageUrl = imgNode ? imgNode.src : null;

    // Reviews
    const reviews = [];
    const reviewBlocks = document.querySelectorAll("div._1AtVbE div.col._2wzgFH") || document.querySelectorAll("div.RcXBOT"); // Depends on layout version
    
    reviewBlocks.forEach(block => {
      const textNode = block.querySelector("div.t-ZTKy div div") || block.querySelector("div.ZmyHeo div div");
      const ratingBoxNode = block.querySelector("div._3LWZlK") || block.querySelector("div.XQDdHH");
      const dateNode = block.querySelector("p._2sc7ZR") || block.querySelector("p._2NsDsF");
      
      if (textNode) {
        let revRating = 0.0;
        if (ratingBoxNode) revRating = parseFloat(ratingBoxNode.innerText);
        
        reviews.push({
          text: textNode.innerText.trim(),
          rating: revRating,
          date_str: dateNode ? dateNode.innerText.trim() : ""
        });
      }
    });

    return {
      platform: "Flipkart",
      url: window.location.href,
      title,
      price,
      currency: "INR",
      rating,
      review_count: reviewCount || reviews.length,
      image_url: imageUrl,
      reviews
    };
  }

  // -------------------------------------------------------------
  // COMMUNICATION WITH BACKGROUND SCRIPT
  // -------------------------------------------------------------
  chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
    if (msg.type === "SCRAPE_NOW") {
      let data = null;
      if (window.location.hostname.includes("amazon")) {
        data = extractAmazonData();
      } else if (window.location.hostname.includes("flipkart")) {
        data = extractFlipkartData();
      }

      if (data && data.title) {
        sendResponse({ status: "success", data });
      } else {
        sendResponse({ status: "error", message: "Not a valid product page" });
      }
    }
  });

})();
