/**
 * Service Worker (Manifest V3) – AI Orchestration Layer
 * Receives product data from content scripts, coordinates analysis,
 * caches results, communicates with the FastAPI backend for heavy tasks,
 * and updates the extension badge.
 */

const API_BASE = "http://localhost:8000";

// ── Message Handling ─────────────────────────────────────────────────────

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === "PRODUCT_DETECTED") {
    handleProductDetected(msg, sender.tab);
  } else if (msg.type === "NO_PRODUCT") {
    clearBadge(sender.tab?.id);
  } else if (msg.type === "GET_DATA") {
    getStoredData(sendResponse);
    return true; // keep channel open for async
  } else if (msg.type === "DEEP_ANALYSIS") {
    runDeepAnalysis(msg.url, sendResponse);
    return true;
  } else if (msg.type === "TRACK_PRODUCT") {
    trackProduct(msg.url, sendResponse);
    return true;
  }
});

// ── Product Detected ─────────────────────────────────────────────────────

async function handleProductDetected(msg, tab) {
  const { product, analysis, reviewCount } = msg;

  // Update badge
  if (tab?.id) {
    const badgeText = reviewCount > 0 ? String(reviewCount) : "✓";
    chrome.action.setBadgeText({ text: badgeText, tabId: tab.id });
    chrome.action.setBadgeBackgroundColor({ color: "#6366f1", tabId: tab.id });
  }

  // Store data for popup
  const data = {
    product,
    analysis,
    reviewCount,
    timestamp: Date.now(),
    tabId: tab?.id,
  };

  await chrome.storage.local.set({ currentProduct: data });

  // Also check if we have cached backend data for this URL
  const cacheKey = `cache_${hashUrl(product.pageUrl)}`;
  const cached = await chrome.storage.local.get(cacheKey);
  if (cached[cacheKey]) {
    data.backendData = cached[cacheKey];
    await chrome.storage.local.set({ currentProduct: data });
  }
}

// ── Get Stored Data (for popup) ──────────────────────────────────────────

async function getStoredData(sendResponse) {
  const result = await chrome.storage.local.get("currentProduct");
  sendResponse(result.currentProduct || null);
}

// ── Deep Analysis (calls FastAPI backend) ────────────────────────────────

async function runDeepAnalysis(url, sendResponse) {
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab) {
      sendResponse({ error: "Cannot find active tab" });
      return;
    }
    
    // Command the content script to scrape the DOM right now
    chrome.tabs.sendMessage(tab.id, { type: "SCRAPE_NOW" }, async (res) => {
      if (!res || res.status !== "success") {
        sendResponse({ error: "Please open an Amazon or Flipkart product page." });
        return;
      }

      // We have the live data! Send it to /api/ingest/
      try {
        const ingestRes = await fetch(`${API_BASE}/api/ingest/`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(res.data)
        });

        if (!ingestRes.ok) {
          sendResponse({ error: "Ingestion failed at backend" });
          return;
        }

        sendResponse({ status: "started", message: "Live data sent to AI pipeline!" });
      } catch(e) {
        sendResponse({ error: "Backend unreachable. Is FastAPI running?" });
      }
    });

  } catch (e) {
    sendResponse({ error: "Extension error during processing." });
  }
}

// ── Track Product (save to backend) ──────────────────────────────────────

async function trackProduct(url, sendResponse) {
  // Alias for Deep Analysis in the new pipeline, since Ingest does it all
  return runDeepAnalysis(url, sendResponse);
}

// ── Fetch Backend Data for URL ───────────────────────────────────────────

async function fetchBackendData(productUrl) {
  try {
    const productsRes = await fetch(`${API_BASE}/api/products/`);
    if (!productsRes.ok) return null;
    const products = await productsRes.json();
    const match = products.find((p) => p.product_url === productUrl);
    if (!match) return null;

    const dashRes = await fetch(`${API_BASE}/api/dashboard/${match.id}`);
    if (!dashRes.ok) return null;
    const dashData = await dashRes.json();

    // Cache it
    const cacheKey = `cache_${hashUrl(productUrl)}`;
    await chrome.storage.local.set({ [cacheKey]: dashData });

    return dashData;
  } catch (e) {
    return null;
  }
}

// ── Utilities ────────────────────────────────────────────────────────────

function clearBadge(tabId) {
  if (tabId) {
    chrome.action.setBadgeText({ text: "", tabId });
  }
}

function hashUrl(url) {
  let hash = 0;
  for (let i = 0; i < url.length; i++) {
    hash = ((hash << 5) - hash + url.charCodeAt(i)) | 0;
  }
  return Math.abs(hash).toString(36);
}
