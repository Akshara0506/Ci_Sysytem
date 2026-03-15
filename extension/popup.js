/**
 * Popup Logic – fetches data from the service worker and renders the UI.
 */

document.addEventListener("DOMContentLoaded", init);

async function init() {
  // Tab switching
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`panel-${btn.dataset.tab}`).classList.add("active");
    });
  });

  // Buttons
  document.getElementById("btnTrack").addEventListener("click", onTrack);
  document.getElementById("btnDashboard").addEventListener("click", () => {
    chrome.tabs.create({ url: "http://localhost:8000" });
  });

  // Fetch data from service worker
  chrome.runtime.sendMessage({ type: "GET_DATA" }, (data) => {
    if (!data || !data.product) {
      showNoProduct();
      return;
    }
    renderProduct(data);
  });
}

function showNoProduct() {
  document.getElementById("loading").classList.add("hidden");
  document.getElementById("noProduct").classList.remove("hidden");
}

function renderProduct(data) {
  const p = data.product;
  const a = data.analysis;
  const bd = data.backendData; // Cached backend data

  // Hide loading, show product
  document.getElementById("loading").classList.add("hidden");
  document.getElementById("productPanel").classList.remove("hidden");

  // Source badge
  document.getElementById("sourceLabel").textContent = p.source || "detected";

  // Product card
  const imgEl = document.getElementById("prodImage");
  if (p.image) {
    imgEl.src = p.image;
    imgEl.alt = p.title;
  } else {
    imgEl.style.display = "none";
  }
  document.getElementById("prodTitle").textContent = p.title;
  const currSymbol = p.currency === "INR" ? "₹" : "$";
  document.getElementById("prodPrice").textContent = p.price ? `${currSymbol}${p.price.toFixed(2)}` : "N/A";
  document.getElementById("prodRating").textContent = p.rating ? `⭐ ${p.rating}` : "—";
  document.getElementById("prodBrand").textContent = p.brand || "";

  // KPIs
  document.getElementById("kpiReviews").textContent = data.reviewCount || 0;

  if (a && a.sentimentDist) {
    const total = a.sentimentDist.POSITIVE + a.sentimentDist.NEGATIVE + a.sentimentDist.NEUTRAL || 1;
    document.getElementById("kpiPos").textContent = `${Math.round(a.sentimentDist.POSITIVE / total * 100)}%`;
    document.getElementById("kpiNeg").textContent = `${Math.round(a.sentimentDist.NEGATIVE / total * 100)}%`;
  }

  // Advanced Intelligence check
  if (bd && bd.overall_opportunity_score !== undefined) {
    document.getElementById("oppScorePanel").style.display = "flex";
    document.getElementById("popupOppScore").textContent = bd.overall_opportunity_score;
    const s = bd.overall_opportunity_score;
    let txt = "";
    if (s > 70) txt = "High opportunity to out-compete.";
    else if (s > 40) txt = "Moderate opportunity detected.";
    else txt = "Strong competitor. Low opportunity.";
    document.getElementById("popupOppText").textContent = txt;

    // Show report button
    const btnRep = document.getElementById("btnReport");
    btnRep.style.display = "inline-block";
    btnRep.onclick = async () => {
      chrome.tabs.create({ url: `http://localhost:8000/api/report/${bd.product_id}` });
    };
  }

  // Insights
  const insightsEl = document.getElementById("insightsList");
  if (bd && bd.weaknesses && bd.weaknesses.length > 0) {
    insightsEl.innerHTML = bd.weaknesses.map(w => `
      <div class="insight-card warning">
        <div class="type warning">Weakness</div>
        <div>${w.signal}</div>
        <div class="action">→ ${w.strategy}</div>
      </div>
    `).join("");
  } else if (a?.insights?.length) {
    insightsEl.innerHTML = a.insights.map((i) => {
      const cls = i.type === "WARNING" ? "warning" : i.type === "OPPORTUNITY" ? "opportunity" : "";
      return `
        <div class="insight-card ${cls}">
          <div class="type ${i.type.toLowerCase()}">${i.type}</div>
          <div>${i.text}</div>
          <div class="action">→ ${i.action}</div>
        </div>`;
    }).join("");
  } else {
    insightsEl.innerHTML = '<div class="insight-card"><div class="type">INFO</div>No reviews found on this page. Click "Track & Analyze" to gather deep AI analysis.</div>';
  }

  // Complaints
  const compEl = document.getElementById("complaintsList");
  if (a?.complaints?.length) {
    const maxCount = a.complaints[0].count;
    compEl.innerHTML = a.complaints.map((c) => {
      const pct = Math.round(c.count / maxCount * 100);
      return `
        <div class="bar-item">
          <span class="bar-label">${c.topic}</span>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
          <span class="bar-count">${c.count}</span>
        </div>`;
    }).join("");
  } else {
    compEl.innerHTML = '<p style="color:var(--muted);text-align:center;padding:20px">No complaints detected.</p>';
  }

  // Personas
  const persEl = document.getElementById("personasList");
  if (a?.personas?.length) {
    const maxP = a.personas[0].count;
    persEl.innerHTML = a.personas.map((p) => {
      const pct = Math.round(p.count / maxP * 100);
      return `
        <div class="bar-item">
          <span class="bar-label">${p.persona}</span>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:var(--accent2)"></div></div>
          <span class="bar-count">${p.count}</span>
        </div>`;
    }).join("");
  } else {
    persEl.innerHTML = '<p style="color:var(--muted);text-align:center;padding:20px">No persona patterns found.</p>';
  }
}

async function onCompare() {
  const statusEl = document.getElementById("actionStatus");
  statusEl.className = "action-status info";
  statusEl.textContent = "⏳ Scraping base product & finding competitors...";

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.url) {
    statusEl.className = "action-status err";
    statusEl.textContent = "Cannot detect page URL.";
    return;
  }

  // 1. First, deep-analyze the current base product to ensure it's in the DB
  chrome.runtime.sendMessage({ type: "DEEP_ANALYSIS", url: tab.url }, async (res) => {
    if (res?.status !== "started") {
      statusEl.className = "action-status err";
      statusEl.textContent = `❌ Base scrape failed. Ensure you are on Amazon/Flipkart.`;
      return;
    }

    statusEl.textContent = "✅ Base product scraped! Synthesizing cross-platform rival...";
    
    // We need the product ID. The easiest way is to ask the backend for the latest product
    // by this URL. Give the backend 2 seconds to finish the DB upsert.
    setTimeout(async () => {
      try {
        const pRes = await fetch("http://localhost:8000/api/products/");
        const products = await pRes.json();
        // The URL from the tab might have extra query params, so we match loosely
        const baseProduct = products.find(p => tab.url.includes(p.product_url) || p.product_url.includes(tab.url.split('?')[0]));
        
        if (!baseProduct) {
          statusEl.className = "action-status err";
          statusEl.textContent = `❌ Could not find base product ID for comparison.`;
          return;
        }

        const compRes = await fetch("http://localhost:8000/api/analyze-competitor/", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ product_id: baseProduct.id })
        });
        
        const compData = await compRes.json();
        if (compRes.ok) {
          statusEl.className = "action-status ok";
          statusEl.textContent = "✅ Rival synthesized! Open dashboard to compare.";
        } else {
          statusEl.className = "action-status err";
          statusEl.textContent = `❌ ${compData.detail || "Competitor analysis failed"}`;
        }
      } catch (err) {
        statusEl.className = "action-status err";
        statusEl.textContent = `❌ Backend unreachable.`;
      }
    }, 2000);
  });
}

async function onTrack() {
  const statusEl = document.getElementById("actionStatus");
  statusEl.className = "action-status info";
  statusEl.textContent = "⏳ Scraping & analyzing in background...";

  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.url) {
    statusEl.className = "action-status err";
    statusEl.textContent = "Cannot detect page URL.";
    return;
  }

  chrome.runtime.sendMessage({ type: "DEEP_ANALYSIS", url: tab.url }, (res) => {
    if (res?.status === "started") {
      statusEl.className = "action-status ok";
      statusEl.textContent = "✅ Real-time data sent! Check the dashboard in ~10s.";
    } else {
      statusEl.className = "action-status err";
      statusEl.textContent = `❌ ${res?.error || "Failed. Ensure you are on Amazon/Flipkart."}`;
    }
  });
}
