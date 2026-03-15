/* ═════════════════════════════════════════════════════════════════════════════
   CI Intelligence Engine — Enhanced Frontend v5
   Real-time notifications • SSE • Toast pop-ups • Auto-monitor
   All null-reference crashes fixed • Defensive coding • Proper error handling
   ═════════════════════════════════════════════════════════════════════════════ */

const PLOT_LAYOUT = {
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor: 'rgba(0,0,0,0)',
    font: { family: 'Outfit, sans-serif', color: '#9ca3af', size: 12 },
    margin: { t: 30, r: 20, l: 40, b: 40 },
    xaxis: { gridcolor: 'rgba(255,255,255,0.05)', zerolinecolor: 'rgba(255,255,255,0.1)' },
    yaxis: { gridcolor: 'rgba(255,255,255,0.05)', zerolinecolor: 'rgba(255,255,255,0.1)' }
};

const PLOT_CONFIG = { responsive: true, displayModeBar: false };

let currentProductId = null;
let _mdReport = "";
let dashboardLoadSeq = 0;
let _sseSource = null;
let _notifPanelOpen = false;
let _sseReconnectDelay = 5000; // SSE exponential backoff

// ═════════════════════════════════════════════════════════════════════════════
// UTILITIES
// ═════════════════════════════════════════════════════════════════════════════

function withTimeout(ms) {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), ms);
    return {
        signal: controller.signal,
        clear: () => clearTimeout(timeoutId),
    };
}

async function fetchJsonWithTimeout(url, options = {}, timeoutMs = 15000) {
    const timer = withTimeout(timeoutMs);
    try {
        const res = await fetch(url, { ...options, signal: timer.signal });
        if (!res.ok) throw new Error(`Request failed (${res.status}) for ${url}`);
        return await res.json();
    } catch (err) {
        if (err && err.name === "AbortError") throw new Error(`Request timed out after ${Math.round(timeoutMs / 1000)}s: ${url}`);
        throw err;
    } finally {
        timer.clear();
    }
}

function timeAgo(dateStr) {
    if (!dateStr) return '';
    const now = new Date();
    const d = new Date(dateStr);
    const diff = Math.floor((now - d) / 1000);
    if (diff < 60) return 'just now';
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return `${Math.floor(diff / 86400)}d ago`;
}

/** Convert any color string to an rgba() with given alpha */
function colorToRGBA(color, alpha) {
    if (!color) return `rgba(52, 211, 153, ${alpha})`;
    // Already rgba/rgb
    if (color.startsWith('rgba')) return color;
    if (color.startsWith('rgb(')) {
        return color.replace('rgb(', 'rgba(').replace(')', `, ${alpha})`);
    }
    // Hex color
    if (color.startsWith('#')) {
        let hex = color.slice(1);
        if (hex.length === 3) hex = hex.split('').map(c => c + c).join('');
        const r = parseInt(hex.substring(0, 2), 16);
        const g = parseInt(hex.substring(2, 4), 16);
        const b = parseInt(hex.substring(4, 6), 16);
        return `rgba(${r}, ${g}, ${b}, ${alpha})`;
    }
    return `rgba(128, 128, 128, ${alpha})`;
}

// ═════════════════════════════════════════════════════════════════════════════
// TOAST NOTIFICATION SYSTEM
// ═════════════════════════════════════════════════════════════════════════════

const SEVERITY_ICONS = {
    SUCCESS: 'fa-solid fa-circle-check',
    WARNING: 'fa-solid fa-triangle-exclamation',
    DANGER:  'fa-solid fa-circle-xmark',
    INFO:    'fa-solid fa-circle-info',
};

function showToast(title, message, severity = 'INFO', duration = 6000) {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = `toast ${severity}`;
    toast.innerHTML = `
        <div class="toast-icon ${severity}"><i class="${SEVERITY_ICONS[severity] || SEVERITY_ICONS.INFO}"></i></div>
        <div class="toast-body">
            <div class="toast-title">${title}</div>
            <div class="toast-msg">${message}</div>
        </div>
        <div class="toast-progress"></div>
    `;
    toast.onclick = () => dismissToast(toast);
    container.appendChild(toast);

    // Play notification sound
    playNotifSound(severity);

    // Auto-dismiss
    setTimeout(() => dismissToast(toast), duration);

    // Max 5 toasts
    while (container.children.length > 5) {
        container.removeChild(container.firstChild);
    }
}

function dismissToast(toast) {
    if (!toast || !toast.parentNode) return;
    toast.classList.add('dismissing');
    setTimeout(() => {
        if (toast.parentNode) toast.parentNode.removeChild(toast);
    }, 400);
}

function playNotifSound(severity) {
    try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.connect(gain);
        gain.connect(ctx.destination);
        gain.gain.value = 0.08;

        if (severity === 'DANGER' || severity === 'WARNING') {
            osc.frequency.value = 660;
            osc.type = 'triangle';
        } else {
            osc.frequency.value = 880;
            osc.type = 'sine';
        }
        osc.start();
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.2);
        osc.stop(ctx.currentTime + 0.2);
    } catch (e) { /* Audio not supported */ }
}

// ═════════════════════════════════════════════════════════════════════════════
// SSE (SERVER-SENT EVENTS) CLIENT — with exponential backoff
// ═════════════════════════════════════════════════════════════════════════════

function connectSSE() {
    if (_sseSource) { _sseSource.close(); }
    _sseSource = new EventSource('/api/notifications/stream');

    _sseSource.onopen = () => {
        updateSSEIndicator(true);
        _sseReconnectDelay = 5000; // Reset backoff on successful connect
        console.log('[SSE] Connected');
    };

    _sseSource.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            if (data.type === 'CONNECTED') {
                console.log('[SSE] Server confirmed connection');
                return;
            }
            // Show toast
            showToast(data.title || 'Notification', data.message || '', data.severity || 'INFO');

            // Update notification panel
            loadNotifications();

            // Update health stats
            updateHealth();

            // If a product-related notification, auto-refresh dashboard
            if (data.product_id && data.type === 'SCRAPE_COMPLETE' && data.severity === 'SUCCESS') {
                setTimeout(() => {
                    fetchProducts();
                    if (currentProductId) loadDashboard();
                }, 2000);
            }
        } catch (e) {
            console.warn('[SSE] Parse error:', e);
        }
    };

    _sseSource.onerror = () => {
        updateSSEIndicator(false);
        _sseSource.close();
        _sseSource = null;
        console.warn(`[SSE] Connection lost, reconnecting in ${_sseReconnectDelay / 1000}s...`);
        setTimeout(connectSSE, _sseReconnectDelay);
        // Exponential backoff: 5s → 10s → 20s → 40s → max 60s
        _sseReconnectDelay = Math.min(_sseReconnectDelay * 2, 60000);
    };
}

function updateSSEIndicator(connected) {
    const el = document.getElementById('sseIndicator');
    if (!el) return;
    if (connected) {
        el.className = 'sse-indicator';
        el.innerHTML = '<span class="dot green pulse"></span> Live Connected';
    } else {
        el.className = 'sse-indicator disconnected';
        el.innerHTML = '<span class="dot red pulse"></span> Reconnecting…';
    }
}

// ═════════════════════════════════════════════════════════════════════════════
// NOTIFICATION PANEL
// ═════════════════════════════════════════════════════════════════════════════

function toggleNotifPanel() {
    _notifPanelOpen = !_notifPanelOpen;
    const panel = document.getElementById('notifPanel');
    if (!panel) return;
    panel.classList.toggle('hidden', !_notifPanelOpen);
    if (_notifPanelOpen) loadNotifications();
}

async function loadNotifications() {
    try {
        const data = await fetchJsonWithTimeout('/api/notifications/?limit=30&t=' + Date.now(), {}, 5000);
        renderNotifList(data.notifications || []);
        updateNotifBadge(data.unread_count || 0);
    } catch (e) { /* silently ignore */ }
}

function renderNotifList(notifs) {
    const list = document.getElementById('notifList');
    if (!list) return;
    if (!notifs.length) {
        list.innerHTML = '<p class="text-muted" style="padding:12px;text-align:center;">No notifications yet.</p>';
        return;
    }
    list.innerHTML = notifs.slice(0, 20).map(n => {
        const icon = SEVERITY_ICONS[n.severity] || SEVERITY_ICONS.INFO;
        return `
            <div class="notif-item ${n.is_read ? '' : 'unread'}" onclick="dismissNotif(${n.id}, this)">
                <div class="notif-icon ${n.severity}"><i class="${icon}"></i></div>
                <div class="notif-body">
                    <div class="notif-title">${n.title || ''}</div>
                    <div class="notif-msg">${n.message || ''}</div>
                    <div class="notif-time">${timeAgo(n.created_at)}</div>
                </div>
            </div>
        `;
    }).join('');
}

function updateNotifBadge(count) {
    const badge = document.getElementById('notifBadge');
    if (!badge) return;
    if (count > 0) {
        badge.textContent = count > 99 ? '99+' : count;
        badge.classList.remove('hidden');
    } else {
        badge.classList.add('hidden');
    }
}

async function dismissNotif(id, el) {
    if (el) el.classList.remove('unread');
    try {
        await fetch(`/api/notifications/${id}/dismiss`, { method: 'POST' });
        loadNotifications();
    } catch (e) { /* ignore */ }
}

async function dismissAllNotifs() {
    try {
        await fetch('/api/notifications/dismiss-all', { method: 'POST' });
        loadNotifications();
    } catch (e) { /* ignore */ }
}

// ═════════════════════════════════════════════════════════════════════════════
// AUTO-MONITOR CONTROLS
// ═════════════════════════════════════════════════════════════════════════════

async function toggleMonitor(start) {
    const msgEl = document.getElementById('monitorStatus');
    const startBtn = document.getElementById('btnMonitorStart');
    const stopBtn = document.getElementById('btnMonitorStop');

    if (start) {
        const interval = document.getElementById('monitorInterval').value;
        msgEl.textContent = 'Starting monitor...';
        msgEl.className = 'status-msg info';
        try {
            const data = await fetchJsonWithTimeout(`/api/monitor/start?interval=${interval}`, { method: 'POST' });
            msgEl.textContent = data.message;
            msgEl.className = 'status-msg ok';
            startBtn.disabled = true;
            stopBtn.disabled = false;
        } catch (e) {
            msgEl.textContent = 'Failed to start monitor';
            msgEl.className = 'status-msg err';
        }
    } else {
        msgEl.textContent = 'Stopping monitor...';
        msgEl.className = 'status-msg info';
        try {
            const data = await fetchJsonWithTimeout('/api/monitor/stop', { method: 'POST' });
            msgEl.textContent = data.message;
            msgEl.className = 'status-msg ok';
            startBtn.disabled = false;
            stopBtn.disabled = true;
        } catch (e) {
            msgEl.textContent = 'Failed to stop monitor';
            msgEl.className = 'status-msg err';
        }
    }
    updateHealth();
}

async function checkMonitorStatus() {
    try {
        const data = await fetchJsonWithTimeout('/api/monitor/status', {}, 3000);
        const startBtn = document.getElementById('btnMonitorStart');
        const stopBtn = document.getElementById('btnMonitorStop');
        if (data.active) {
            startBtn.disabled = true;
            stopBtn.disabled = false;
        } else {
            startBtn.disabled = false;
            stopBtn.disabled = true;
        }
    } catch (e) { /* ignore */ }
}

// ═════════════════════════════════════════════════════════════════════════════
// HERO PARTICLES
// ═════════════════════════════════════════════════════════════════════════════

function createParticles() {
    const container = document.getElementById('heroParticles');
    if (!container) return;
    for (let i = 0; i < 20; i++) {
        const p = document.createElement('div');
        p.className = 'particle';
        p.style.left = Math.random() * 100 + '%';
        p.style.top = Math.random() * 100 + '%';
        p.style.animationDelay = (Math.random() * 8) + 's';
        p.style.animationDuration = (6 + Math.random() * 6) + 's';
        p.style.width = (2 + Math.random() * 3) + 'px';
        p.style.height = p.style.width;
        const colors = ['#818cf8', '#a855f7', '#ec4899', '#22d3ee', '#34d399'];
        p.style.background = colors[Math.floor(Math.random() * colors.length)];
        container.appendChild(p);
    }
}

// ═════════════════════════════════════════════════════════════════════════════
// INIT
// ═════════════════════════════════════════════════════════════════════════════

document.addEventListener("DOMContentLoaded", async () => {
    createParticles();
    showWelcomeState();
    await fetchProducts();
    updateHealth();
    loadNotifications();
    checkMonitorStatus();
    connectSSE();
    setInterval(updateHealth, 5000);
    setInterval(loadNotifications, 15000);
});

/** Show a friendly welcome state instead of a spinner when no product is selected */
function showWelcomeState() {
    const loader = document.getElementById("mainLoader");
    if (!loader) return;
    loader.innerHTML = `
        <div class="welcome-state">
            <div class="welcome-icon">
                <i class="fa-solid fa-chart-line"></i>
            </div>
            <h2>Welcome to CI Engine</h2>
            <p>Select a product from the dropdown above to start analyzing competitive intelligence data.</p>
            <div class="welcome-features">
                <div class="welcome-feature">
                    <i class="fa-solid fa-brain"></i>
                    <span>AI-Powered Insights</span>
                </div>
                <div class="welcome-feature">
                    <i class="fa-solid fa-chart-bar"></i>
                    <span>Predictive Analytics</span>
                </div>
                <div class="welcome-feature">
                    <i class="fa-solid fa-shield-halved"></i>
                    <span>Competitor Monitoring</span>
                </div>
            </div>
        </div>
    `;
}

async function fetchProducts() {
    try {
        const res = await fetch("/api/products/?t=" + Date.now());
        if (!res.ok) throw new Error(`API returned ${res.status}`);
        const data = await res.json();
        const products = Array.isArray(data.items) ? data.items : (Array.isArray(data) ? data : []);
        // log to debug if data is malformed
        if (products.length === 0) console.warn("No products found or malformed data:", data);
        const sel = document.getElementById("productSelect");
        const compSel = document.getElementById("compareTarget");

        let html = '<option value="">Select a product to analyze...</option>';
        let compHtml = '<option value="">Select a competitor...</option>';
        
        products.forEach(p => {
            const opt = `<option value="${p.id}">${p.title} (${p.platform})</option>`;
            html += opt;
            compHtml += opt;
        });
        
        sel.innerHTML = html;
        if (compSel) compSel.innerHTML = compHtml;

        if (products.length > 0 && !currentProductId) {
            sel.value = products[0].id;
            loadDashboard();
        } else if (currentProductId) {
            sel.value = currentProductId;
        }
    } catch (e) {
        console.error("Fetch Products Error:", e);
        const loader = document.getElementById("mainLoader");
        if (loader) {
            loader.innerHTML = `
                <div class="error-state">
                    <i class="fa-solid fa-server"></i>
                    <h3>API Connection Error</h3>
                    <p>The dashboard failed to connect to the backend server.</p>
                    <p class="error-detail">${e.message || e}</p>
                    <button onclick="location.reload()" class="btn-primary" style="margin-top: 16px; width: auto; padding: 12px 24px;">
                        <i class="fa-solid fa-rotate-right"></i> Reload Dashboard
                    </button>
                </div>
            `;
        }
    }
}

async function updateHealth() {
    try {
        const res = await fetch("/api/health");
        if (!res.ok) return;
        const data = await res.json();
        const el = (id) => document.getElementById(id);
        if (el("h-products")) el("h-products").innerText = data.products_tracked || 0;
        if (el("h-reviews")) el("h-reviews").innerText = data.reviews_analyzed || 0;
        if (el("h-insights")) el("h-insights").innerText = data.insights_generated || 0;
        if (el("h-alerts")) el("h-alerts").innerText = data.alerts_active || 0;
        const monitorEl = el("h-monitor");
        if (monitorEl) {
            monitorEl.innerText = data.monitor_active ? "ON" : "OFF";
            monitorEl.style.color = data.monitor_active ? "#34d399" : "#f87171";
        }
    } catch (e) {}
}

function switchTab(tabId) {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
    const tabBtn = document.querySelector(`[onclick="switchTab('${tabId}')"]`);
    if (tabBtn) tabBtn.classList.add("active");
    const tabEl = document.getElementById(tabId);
    if (tabEl) tabEl.classList.add("active");
    window.dispatchEvent(new Event('resize'));
}

// ═════════════════════════════════════════════════════════════════════════════
// LOADING DATA
// ═════════════════════════════════════════════════════════════════════════════

async function loadDashboard() {
    const pid = document.getElementById("productSelect").value;
    if (!pid) {
        showWelcomeState();
        return;
    }
    currentProductId = pid;
    const requestSeq = ++dashboardLoadSeq;

    const loader = document.getElementById("mainLoader");
    const body = document.getElementById("dashboardBody");
    loader.classList.remove("hidden");
    body.classList.add("hidden");
    loader.innerHTML = `
        <div class="loading-state">
            <div class="spinner"></div>
            <p>Analyzing intelligence data...</p>
            <p class="loading-sub">Running AI models and gathering insights</p>
        </div>
    `;

    try {
        const [intel, preds] = await Promise.all([
            fetchJsonWithTimeout(`/api/intelligence/${pid}?t=` + Date.now(), {}, 20000),
            fetchJsonWithTimeout(`/api/predict/${pid}?t=` + Date.now(), {}, 20000),
        ]);

        if (requestSeq !== dashboardLoadSeq) return;

        // Wrap each render in try-catch so one failure doesn't kill the whole dashboard
        try { renderKPIs(intel, preds); } catch (e) { console.error("renderKPIs error:", e); }
        try { renderIntelligenceTab(intel); } catch (e) { console.error("renderIntelligenceTab error:", e); }
        try { renderFeatureTab(intel); } catch (e) { console.error("renderFeatureTab error:", e); }
        try { renderVoiceTab(intel); } catch (e) { console.error("renderVoiceTab error:", e); }
        try { renderPredictionsTab(preds); } catch (e) { console.error("renderPredictionsTab error:", e); }

        loader.classList.add("hidden");
        body.classList.remove("hidden");
    } catch (e) {
        if (requestSeq !== dashboardLoadSeq) return;
        console.error("Dashboard Load Error:", e);
        loader.innerHTML = `
            <div class="error-state">
                <i class="fa-solid fa-triangle-exclamation"></i>
                <h3>Dashboard Error</h3>
                <p class="error-detail">${e.message || e}</p>
                <button onclick="loadDashboard()" class="btn-primary" style="margin-top: 16px; width: auto; padding: 12px 24px;">
                    <i class="fa-solid fa-rotate-right"></i> Try Again
                </button>
            </div>
        `;
    }
}

// ═════════════════════════════════════════════════════════════════════════════
// RENDERING TABS — All null-safe
// ═════════════════════════════════════════════════════════════════════════════

function renderKPIs(intel, preds) {
    // Price — prefer prediction current_price, fallback to intel product data
    const p = (preds && preds.price) || {};
    const currentPrice = Number(p.current_price || (intel && intel.product_price) || 0);
    const currency = (intel && intel.product_currency) || 'USD';
    const currencySymbol = currency === 'INR' ? '₹' : currency === 'EUR' ? '€' : currency === 'GBP' ? '£' : '$';
    const kpiPrice = document.getElementById("kpi-price");
    if (kpiPrice) kpiPrice.textContent = currentPrice > 0 ? `${currencySymbol}${currentPrice.toFixed(2)}` : 'N/A';

    // Rating — prefer prediction weighted avg, fallback to intel product rating
    const r = (preds && preds.rating) || {};
    const ratingVal = r.current_weighted_avg != null ? r.current_weighted_avg : (intel && intel.product_rating);
    const kpiRating = document.getElementById("kpi-rating");
    if (kpiRating) kpiRating.textContent = (ratingVal != null && ratingVal > 0) ? ratingVal.toFixed(1) : '—';

    const kpiReviews = document.getElementById("kpi-reviews");
    if (kpiReviews) kpiReviews.textContent = (intel && intel.total_reviews) || 0;

    const kpiWeaknesses = document.getElementById("kpi-weaknesses");
    if (kpiWeaknesses) kpiWeaknesses.textContent = ((intel && intel.weaknesses) || []).length;

    const kpiOpps = document.getElementById("kpi-opps");
    if (kpiOpps) kpiOpps.textContent = ((intel && intel.opportunities) || []).length;

    // Opportunity Score Banner
    const score = (intel && intel.overall_opportunity_score) || 0;
    const oppScoreVal = document.getElementById("oppScoreVal");
    if (oppScoreVal) oppScoreVal.textContent = score;
    const oppRing = document.getElementById("oppScoreRing");
    if (oppRing) oppRing.style.setProperty('--p', `${score}%`);

    let sumTxt = "";
    if (score > 70) sumTxt = "Prime market opportunity. Competitor is highly vulnerable due to critical weaknesses and unmet gaps.";
    else if (score > 40) sumTxt = "Moderate opportunity. Competitor has exploitable gaps, but core product functions adequately.";
    else sumTxt = "Low opportunity. Competitor position is strong with high customer satisfaction.";
    const oppSummary = document.getElementById("oppSummary");
    if (oppSummary) oppSummary.textContent = sumTxt;
}

function renderIntelligenceTab(intel) {
    const weaknesses = (intel && intel.weaknesses) || [];
    const opportunities = (intel && intel.opportunities) || [];
    const strategies = (intel && intel.strategies) || [];
    const feature_gaps = (intel && intel.feature_gaps) || [];

    // Weaknesses
    const wl = document.getElementById("weaknessList");
    if (wl) {
        wl.innerHTML = weaknesses.map(w => `
            <div class="insight-card ${(w.severity || '').toLowerCase()}">
                <h4>${(w.type || '').replace('_',' ')}</h4>
                <p><strong>Signal:</strong> ${w.signal || ''}</p>
                <p>${w.why_it_matters || ''}</p>
                <p class="strategy">→ ${w.strategy || ''}</p>
            </div>
        `).join("") || "<p class='text-muted'>No critical weaknesses detected.</p>";
    }

    // Opportunities
    const ol = document.getElementById("oppList");
    if (ol) {
        ol.innerHTML = opportunities.map(o => `
            <div class="insight-card opp">
                <h4>${o.title || ''} (Score: ${o.score || 0})</h4>
                <p>${o.description || ''}</p>
                <p class="strategy">→ ${o.strategy || ''}</p>
            </div>
        `).join("") || "<p class='text-muted'>No clear opportunities detected.</p>";
    }

    // Strategies Tab
    const sl = document.getElementById("strategyList");
    if (sl) {
        sl.innerHTML = strategies.map(s => `
            <div class="strategy-card">
                <h3>${s.category || ''}</h3>
                <h4>${s.recommendation || ''}</h4>
                <p>${s.rationale || ''}</p>
                <p style="font-size:12px"><em>Why: ${s.why_it_matters || ''}</em></p>
                <span class="conf ${s.confidence || ''}">${s.confidence ? `Confidence: ${s.confidence}` : ''}</span>
            </div>
        `).join("") || "<p>Gathering more data for strategies...</p>";
    }

    // Feature Gaps Bar Chart
    if (feature_gaps.length > 0) {
        const gaps = [...feature_gaps].sort((a,b) => (b.gap_score || 0) - (a.gap_score || 0));
        const chartEl = document.getElementById("chart-gaps");
        if (chartEl) {
            Plotly.newPlot(chartEl, [{
                x: gaps.map(g => g.feature || ''),
                y: gaps.map(g => g.gap_score || 0),
                type: 'bar',
                marker: { color: gaps.map(g => (g.gap_score || 0) > 60 ? '#ec4899' : '#a855f7'), cornerradius: 4 }
            }], { ...PLOT_LAYOUT, title: 'Unmet Expectations (Gap Score)' }, PLOT_CONFIG);
        }
    }
}

function renderFeatureTab(intel) {
    const fs = intel && intel.feature_sentiment;
    if (!fs || typeof fs !== 'object' || Object.keys(fs).length === 0) return;

    const features = Object.keys(fs);

    // 1. Heatmap
    const scores = features.map(f => fs[f].score || 0);
    const heatmapEl = document.getElementById("chart-feature-heatmap");
    if (heatmapEl) {
        Plotly.newPlot(heatmapEl, [{
            x: features, y: ['Sentiment Score'], z: [scores],
            type: 'heatmap', colorscale: 'RdYlGn', zmin: -1, zmax: 1
        }], { ...PLOT_LAYOUT, height: 200, margin: { t: 20, l: 100, b: 60 } }, PLOT_CONFIG);
    }

    // 2. Radar
    const radarEl = document.getElementById("chart-feature-radar");
    if (radarEl) {
        Plotly.newPlot(radarEl, [{
            type: 'scatterpolar',
            r: features.map(f => ((fs[f].score || 0) + 1) * 50),
            theta: features,
            fill: 'toself',
            marker: { color: '#6366f1' }, line: { color: '#818cf8' }
        }], {
            polar: {
                radialaxis: { visible: true, range: [0, 100], color: '#4b5563' },
                angularaxis: { color: '#9ca3af' },
                bgcolor: 'rgba(0,0,0,0)'
            },
            paper_bgcolor: 'rgba(0,0,0,0)',
            font: { color: '#9ca3af' },
            margin: { t: 20, b: 20 }
        }, PLOT_CONFIG);
    }

    // 3. Donut
    let totPos=0, totNeg=0, totNeu=0;
    features.forEach(f => {
        totPos += (fs[f].positive || 0);
        totNeg += (fs[f].negative || 0);
        totNeu += (fs[f].neutral || 0);
    });
    const donutEl = document.getElementById("chart-sentiment-donut");
    if (donutEl) {
        Plotly.newPlot(donutEl, [{
            values: [totPos, totNeg, totNeu],
            labels: ['Positive', 'Negative', 'Neutral'],
            type: 'pie', hole: 0.6,
            marker: { colors: ['#34d399', '#f87171', '#9ca3af'] }
        }], { ...PLOT_LAYOUT, margin: { t: 20, b: 20 } }, PLOT_CONFIG);
    }
}

function renderVoiceTab(intel) {
    const cv = intel && intel.customer_voice;
    if (!cv) return;

    if (cv.emotions && Array.isArray(cv.emotions) && cv.emotions.length > 0) {
        const emotionsEl = document.getElementById("chart-emotions");
        if (emotionsEl) {
            Plotly.newPlot(emotionsEl, [{
                x: cv.emotions.map(e => e.pct || 0),
                y: cv.emotions.map(e => e.emotion || ''),
                type: 'bar', orientation: 'h',
                marker: { color: '#a855f7', cornerradius: 4 }
            }], { ...PLOT_LAYOUT, margin: { l: 120 } }, PLOT_CONFIG);
        }

        const voiceInsights = document.getElementById("voiceInsights");
        if (voiceInsights) {
            voiceInsights.innerHTML = cv.emotions.slice(0,3).map(e => `
                <div class="insight-card">
                    <h4>${e.emotion || ''} (${e.pct || 0}%)</h4>
                    <p>${e.why_it_matters || ''}</p>
                    <div style="font-style:italic; font-size:11px; color:#9ca3af; margin-top:8px">
                        "${(e.quotes && e.quotes.length > 0) ? e.quotes[0] : '...'}"
                    </div>
                </div>
            `).join("");
        }
    }

    if (cv.motivations && Array.isArray(cv.motivations) && cv.motivations.length > 0) {
        const motivationsEl = document.getElementById("chart-motivations");
        if (motivationsEl) {
            Plotly.newPlot(motivationsEl, [{
                values: cv.motivations.map(m => m.count || 0),
                labels: cv.motivations.map(m => m.motivation || ''),
                type: 'pie', hole: 0.5,
                marker: { colors: ['#6366f1', '#a855f7', '#ec4899', '#3b82f6', '#f59e0b'] }
            }], { ...PLOT_LAYOUT, margin: { t: 20, b: 20 } }, PLOT_CONFIG);
        }
    }
}

function renderPredictionsTab(preds) {
    if (!preds) return;

    // Rating
    if (preds.rating && preds.rating.forecast && preds.rating.forecast.length > 0) {
        const tr = preds.rating;
        const x = tr.forecast.map(f => `Week +${f.week_offset}`);
        const y = tr.forecast.map(f => f.predicted_rating);
        let color = tr.trend==='IMPROVING' ? '#34d399' : tr.trend==='DECLINING' ? '#f87171' : '#9ca3af';

        const ratingEl = document.getElementById("chart-pred-rating");
        if (ratingEl) {
            Plotly.newPlot(ratingEl, [{
                x, y, type: 'scatter', mode: 'lines+markers',
                line: { color: color, width: 3, shape: 'spline' },
                fill: 'tozeroy', fillcolor: colorToRGBA(color, 0.1)
            }], { ...PLOT_LAYOUT, yaxis: { range: [1, 5] } }, PLOT_CONFIG);
        }
    } else {
        const ratingEl = document.getElementById('chart-pred-rating');
        if (ratingEl) ratingEl.innerHTML = '<p class="text-muted" style="text-align:center;padding:40px;">Insufficient data for rating forecast. Add more reviews to enable predictions.</p>';
    }

    // Sentiment
    if (preds.sentiment && preds.sentiment.forecast && preds.sentiment.forecast.length > 0) {
        const ts = preds.sentiment;
        const sentimentEl = document.getElementById("chart-pred-sentiment");
        if (sentimentEl) {
            Plotly.newPlot(sentimentEl, [{
                x: ts.forecast.map(f => `W+${f.week_offset}`),
                y: ts.forecast.map(f => f.predicted_sentiment),
                type: 'bar',
                marker: { color: ts.forecast.map(f => f.predicted_sentiment > 0 ? '#34d399' : '#f87171'), cornerradius: 4 }
            }], { ...PLOT_LAYOUT, yaxis: { range: [-1, 1] } }, PLOT_CONFIG);
        }
    } else {
        const sentimentEl = document.getElementById('chart-pred-sentiment');
        if (sentimentEl) sentimentEl.innerHTML = '<p class="text-muted" style="text-align:center;padding:40px;">Insufficient data for sentiment forecast.</p>';
    }

    // Price
    if (preds.price && preds.price.forecast && preds.price.forecast.length > 0) {
        const tp = preds.price;
        const priceEl = document.getElementById("chart-pred-price");
        if (priceEl) {
            Plotly.newPlot(priceEl, [{
                x: tp.forecast.map(f => `W+${f.week_offset}`),
                y: tp.forecast.map(f => f.predicted_price),
                type: 'scatter', mode: 'lines+markers',
                line: { color: '#fbbf24', width: 2, shape: 'spline' }
            }], { ...PLOT_LAYOUT }, PLOT_CONFIG);
        }
    } else {
        const priceEl = document.getElementById('chart-pred-price');
        if (priceEl) priceEl.innerHTML = '<p class="text-muted" style="text-align:center;padding:40px;">Insufficient data for price forecast.</p>';
    }
}

// ═════════════════════════════════════════════════════════════════════════════
// ACTIONS — with proper error handling
// ═════════════════════════════════════════════════════════════════════════════

function renderMarkdown(md) {
    if (!md) return '<p class="text-muted">No report data available.</p>';
    // Basic markdown → HTML for report display
    let html = md
        .replace(/^### (.+)$/gm, '<h3>$1</h3>')
        .replace(/^## (.+)$/gm, '<h2>$1</h2>')
        .replace(/^# (.+)$/gm, '<h1>$1</h1>')
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/^- (.+)$/gm, '<li>$1</li>')
        .replace(/^---$/gm, '<hr>')
        .replace(/\|(.+)\|/g, (match) => {
            const cells = match.split('|').filter(c => c.trim());
            if (cells.every(c => /^[\s-]+$/.test(c))) return ''; // separator row
            return '<tr>' + cells.map(c => `<td>${c.trim()}</td>`).join('') + '</tr>';
        })
        .replace(/\n/g, '<br>');
    // Wrap consecutive <li> in <ul>
    html = html.replace(/(<li>.*?<\/li>(<br>)?)+/g, (m) => '<ul>' + m.replace(/<br>/g, '') + '</ul>');
    return html;
}

async function generateReport() {
    if (!currentProductId) return;
    const box = document.getElementById("reportContainer");
    if (!box) return;
    box.innerHTML = '<div class="spinner" style="margin:20px auto;"></div><p style="text-align:center;">Generating intelligence report...</p>';

    try {
        const res = await fetch(`/api/report/${currentProductId}`);
        if (!res.ok) throw new Error(`Failed to generate report (${res.status})`);
        const data = await res.json();
        _mdReport = data.markdown || '';
        box.innerHTML = `<div class="rendered-report">${renderMarkdown(_mdReport)}</div>`;
    } catch (e) {
        console.error("Report generation error:", e);
        box.innerHTML = `<p style="color:#f87171; text-align:center;">Failed to generate report: ${e.message || 'Unknown error'}. Please try again.</p>`;
    }
}

function downloadReport() {
    if (!_mdReport) { showToast("No Report", "Please generate the report first.", "WARNING"); return; }
    const blob = new Blob([_mdReport], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `intelligence_report_${currentProductId}.md`;
    a.click();
    URL.revokeObjectURL(url);
}

async function startScrape() {
    const url = document.getElementById("productUrlInput").value;
    const msg = document.getElementById("scrapeStatus");
    if (!url) { msg.textContent = "Please enter a URL."; msg.className="status-msg err"; return; }

    msg.textContent = "Scraping & analyzing... watch for notifications!";
    msg.className = "status-msg info";

    fetch(`/api/scrape/?url=${encodeURIComponent(url)}`, { method: "POST" })
        .then(res => {
            if(res.ok) { msg.textContent="Job submitted! Notifications will appear as data arrives."; msg.className="status-msg ok"; }
            else { msg.textContent="Failed. Check backend logs."; msg.className="status-msg err"; }
        })
        .catch(err => {
            console.error("Scrape error:", err);
            msg.textContent = "Connection failed. Is the backend running?";
            msg.className = "status-msg err";
        });
}

function runAgent() {
    if (!currentProductId) return;
    const msg = document.getElementById("agentStatus");
    msg.textContent = "AI Agent analyzing...";
    msg.className = "status-msg info";

    fetch(`/api/agent/run`, { method: "POST" })
        .then(res => {
            if(res.ok) {
                msg.textContent="Done! Reloading dashboard...";
                msg.className="status-msg ok";
                setTimeout(() => {
                    loadDashboard();
                    updateHealth();
                }, 1000);
            }
            else { msg.textContent="Failed."; msg.className="status-msg err"; }
        })
        .catch(err => {
            console.error("Agent run error:", err);
            msg.textContent = "Connection failed. Is the backend running?";
            msg.className = "status-msg err";
        });
}

// ═════════════════════════════════════════════════════════════════════════════
// COMPARISON ENGINE — with null safety
// ═════════════════════════════════════════════════════════════════════════════

async function generateCompetitor() {
    const baseId = document.getElementById("productSelect").value;
    if (!baseId) { showToast("No Product", "Select a product first.", "WARNING"); return; }

    const loader = document.getElementById("compareLoader");
    loader.classList.remove("hidden");
    loader.innerHTML = '<div class="spinner"></div><p>Generating cross-platform competitor data...</p>';

    try {
        const res = await fetch("/api/analyze-competitor/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ product_id: parseInt(baseId) })
        });
        if (!res.ok) throw new Error(`Server error (${res.status})`);
        const data = await res.json();

        if (data.rival_id) {
            showToast("⚔️ Competitor Ready", data.message || "Competitor data generated.", "SUCCESS");
            // Refresh product list so rival appears in dropdowns
            await fetchProducts();
            // Auto-select rival in comparison dropdown
            const compSel = document.getElementById("compareTarget");
            if (compSel) compSel.value = data.rival_id;
            // Auto-run comparison
            setTimeout(() => runComparison(), 1500);
        } else {
            loader.classList.add("hidden");
            showToast("Error", "Failed to generate competitor", "DANGER");
        }
    } catch (e) {
        console.error("Competitor generation failed:", e);
        loader.classList.add("hidden");
        showToast("Error", e.message || "Unknown error", "DANGER");
    }
}


async function runComparison() {
    const targetId = document.getElementById("compareTarget").value;
    const baseId = document.getElementById("productSelect").value;
    if (!targetId || !baseId) return;

    const loader = document.getElementById("compareLoader");
    const body = document.getElementById("compareBody");
    
    loader.classList.remove("hidden");
    body.classList.add("hidden");

    try {
        const res = await fetch(`/api/compare/${baseId}/${targetId}`);
        if (!res.ok) throw new Error(`Comparison failed (${res.status})`);
        const data = await res.json();
        
        renderComparisonView(data);
        
        loader.classList.add("hidden");
        body.classList.remove("hidden");
    } catch (e) {
        console.error("Comparison failed:", e);
        loader.classList.add("hidden");
        showToast("Comparison Error", e.message || "Failed to compare products", "DANGER");
    }
}

function renderComparisonView(data) {
    if (!data) return;
    const pa = data.product_a || {};
    const pb = data.product_b || {};

    // Safe defaults for sentiment
    const sentA = data.sentiment_a || { POSITIVE: 0, NEGATIVE: 0, NEUTRAL: 0 };
    const sentB = data.sentiment_b || { POSITIVE: 0, NEGATIVE: 0, NEUTRAL: 0 };
    const complaintsA = data.complaints_a || {};
    const complaintsB = data.complaints_b || {};

    const safeRating = (r) => {
        const val = Math.round(r || 0);
        return "★".repeat(Math.max(0, Math.min(5, val))) + "☆".repeat(Math.max(0, 5 - Math.min(5, val)));
    };

    // 1. Hero Cards
    const heroA = document.getElementById("compare-hero-a");
    if (heroA) {
        heroA.innerHTML = `
            <div class="compare-platform">${pa.platform || 'N/A'}</div>
            <img src="${pa.image_url || 'https://via.placeholder.com/150'}" style="width:100%; height:120px; object-fit:contain; margin-bottom:12px; border-radius:8px; background:rgba(255,255,255,0.05); padding:10px;">
            <h3 style="font-size:16px; margin-bottom:8px;">${pa.title || 'Product A'}</h3>
            <div class="price" style="font-size:20px; color:var(--accent1); font-weight:bold;">${pa.currency || ''} ${pa.price || 0}</div>
            <div class="stars">${safeRating(pa.rating)} (${pa.rating || 0})</div>
        `;
    }
    const heroB = document.getElementById("compare-hero-b");
    if (heroB) {
        heroB.innerHTML = `
            <div class="compare-platform competitor">${pb.platform || 'N/A'}</div>
            <img src="${pb.image_url || 'https://via.placeholder.com/150'}" style="width:100%; height:120px; object-fit:contain; margin-bottom:12px; border-radius:8px; background:rgba(255,255,255,0.05); padding:10px;">
            <h3 style="font-size:16px; margin-bottom:8px;">${pb.title || 'Product B'}</h3>
            <div class="price" style="font-size:20px; color:var(--accent2); font-weight:bold;">${pb.currency || ''} ${pb.price || 0}</div>
            <div class="stars">${safeRating(pb.rating)} (${pb.rating || 0})</div>
        `;
    }

    // 2. Sentiment Contrast
    const sentChartEl = document.getElementById("chart-compare-sentiment");
    if (sentChartEl) {
        Plotly.newPlot(sentChartEl, [
            {
                x: ['Positive', 'Negative', 'Neutral'],
                y: [sentA.POSITIVE || 0, sentA.NEGATIVE || 0, sentA.NEUTRAL || 0],
                name: pa.platform || 'Product A',
                type: 'bar',
                marker: { color: '#34d399', cornerradius: 4 }
            },
            {
                x: ['Positive', 'Negative', 'Neutral'],
                y: [sentB.POSITIVE || 0, sentB.NEGATIVE || 0, sentB.NEUTRAL || 0],
                name: pb.platform || 'Product B',
                type: 'bar',
                marker: { color: '#a855f7', cornerradius: 4 }
            }
        ], { ...PLOT_LAYOUT, barmode: 'group' }, PLOT_CONFIG);
    }

    // 3. Price History
    const traces = [];
    if (data.price_history_a && data.price_history_a.length) {
        traces.push({
            x: data.price_history_a.map(h => h.captured_at),
            y: data.price_history_a.map(h => h.price),
            name: `${pa.platform || 'Product A'}`,
            type: 'scatter', mode: 'lines+markers',
            line: { color: '#34d399', shape: 'spline' }
        });
    }
    if (data.price_history_b && data.price_history_b.length) {
        traces.push({
            x: data.price_history_b.map(h => h.captured_at),
            y: data.price_history_b.map(h => h.price),
            name: `${pb.platform || 'Product B'}`,
            type: 'scatter', mode: 'lines+markers',
            line: { color: '#a855f7', shape: 'spline' }
        });
    }
    const priceChartEl = document.getElementById("chart-compare-price");
    if (priceChartEl) {
        Plotly.newPlot(priceChartEl, traces, { ...PLOT_LAYOUT, title: 'Price Battle' }, PLOT_CONFIG);
    }

    // 4. Complaints Gaps
    const renderGaps = (targetId, complaints) => {
        const el = document.getElementById(targetId);
        if (!el) return;
        const sorted = Object.entries(complaints || {}).sort((a,b) => b[1] - a[1]).slice(0, 5);
        el.innerHTML = sorted.map(([c, count]) => `
            <div class="insight-card" style="display:flex; justify-content:space-between; align-items:center; padding:8px 12px; margin-bottom:8px;">
                <span style="font-size:13px;">${c}</span>
                <span class="badge" style="background:rgba(248,113,113,0.1); color:#f87171; border:1px solid rgba(248,113,113,0.2); padding:4px 10px; border-radius:6px; font-size:11px; font-weight:600;">${count} Mentions</span>
            </div>
        `).join("") || "<p class='text-muted'>Excellent performance - no common complaints.</p>";
    };
    renderGaps("gaps-a", complaintsA);
    renderGaps("gaps-b", complaintsB);
}

// ═════════════════════════════════════════════════════════════════════════════
// PRODUCT LAUNCH STRATEGY — Keyword-based recommendations
// ═════════════════════════════════════════════════════════════════════════════

async function launchStrategy() {
    const keywords = document.getElementById("launchKeywords").value.trim();
    const msg = document.getElementById("launchStatus");
    if (!keywords) {
        msg.textContent = "Enter keywords first.";
        msg.className = "status-msg err";
        return;
    }

    msg.textContent = "Generating launch strategy...";
    msg.className = "status-msg info";

    // Switch to the launch tab immediately
    switchTab("tab-launch");

    const loader = document.getElementById("launchLoader");
    const empty = document.getElementById("launchEmpty");
    const results = document.getElementById("launchResults");

    if (empty) empty.classList.add("hidden");
    if (loader) loader.classList.remove("hidden");
    if (results) results.classList.add("hidden");

    try {
        const res = await fetch("/api/launch-strategy/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ keywords: keywords }),
        });
        if (!res.ok) throw new Error(`Server error (${res.status})`);
        const data = await res.json();

        renderLaunchStrategy(data);

        if (loader) loader.classList.add("hidden");
        if (results) results.classList.remove("hidden");
        msg.textContent = `Strategy ready! ${data.competitors_found || 0} competitors analyzed.`;
        msg.className = "status-msg ok";

        showToast("🚀 Launch Strategy Ready", `Generated ${(data.recommendations || []).length} strategic recommendations.`, "SUCCESS");
    } catch (e) {
        console.error("Launch strategy error:", e);
        if (loader) loader.classList.add("hidden");
        if (empty) empty.classList.remove("hidden");
        msg.textContent = "Failed to generate strategy.";
        msg.className = "status-msg err";
        showToast("Error", e.message || "Failed to generate launch strategy", "DANGER");
    }
}

function renderLaunchStrategy(data) {
    if (!data) return;

    // Score banner
    const score = data.launch_readiness_score || 0;
    const scoreVal = document.getElementById("launchScoreVal");
    if (scoreVal) scoreVal.textContent = score;
    const scoreRing = document.getElementById("launchScoreRing");
    if (scoreRing) scoreRing.style.setProperty("--p", `${score}%`);

    let summaryText = "";
    if (score > 75) summaryText = "Excellent launch conditions! Competitor landscape has significant vulnerabilities — act decisively.";
    else if (score > 55) summaryText = "Favorable launch window. Strategic positioning and pricing will be key to capturing market share.";
    else if (score > 35) summaryText = "Moderate opportunity. Careful differentiation and targeted marketing are essential for success.";
    else summaryText = "Challenging market conditions. Consider strengthening your product or gathering more competitor data.";
    const summaryEl = document.getElementById("launchSummary");
    if (summaryEl) summaryEl.textContent = summaryText;

    // Score banner color
    const banner = document.getElementById("launchScoreBanner");
    if (banner) {
        banner.className = "launch-score-banner glass-panel";
        if (score > 70) banner.classList.add("score-high");
        else if (score > 40) banner.classList.add("score-medium");
        else banner.classList.add("score-low");
    }

    // Market snapshot meta bar
    const metaEl = document.getElementById("launchMeta");
    const snapshot = data.market_snapshot || {};
    if (metaEl) {
        const competitors = data.competitors_found || 0;
        const avgPrice = snapshot.avg_price || 0;
        const avgRating = snapshot.avg_rating || 0;
        const negPct = snapshot.negative_review_pct || 0;
        const totalReviews = snapshot.total_reviews_analyzed || 0;

        metaEl.innerHTML = `
            <div class="launch-meta-grid">
                <div class="meta-item"><i class="fa-solid fa-users"></i><span class="meta-val">${competitors}</span><span class="meta-label">Competitors</span></div>
                <div class="meta-item"><i class="fa-solid fa-tag"></i><span class="meta-val">${avgPrice > 0 ? avgPrice.toFixed(2) : '—'}</span><span class="meta-label">Avg Price</span></div>
                <div class="meta-item"><i class="fa-solid fa-star"></i><span class="meta-val">${avgRating > 0 ? avgRating.toFixed(1) + '★' : '—'}</span><span class="meta-label">Avg Rating</span></div>
                <div class="meta-item"><i class="fa-solid fa-thumbs-down"></i><span class="meta-val">${negPct}%</span><span class="meta-label">Negative Reviews</span></div>
                <div class="meta-item"><i class="fa-solid fa-comments"></i><span class="meta-val">${totalReviews}</span><span class="meta-label">Reviews Analyzed</span></div>
            </div>
        `;
    }

    // Recommendation cards
    const grid = document.getElementById("launchGrid");
    if (!grid) return;
    const recs = data.recommendations || [];

    const categoryColors = {
        positioning: { bg: "rgba(99,102,241,0.12)", border: "#6366f1", icon: "fa-bullseye" },
        pricing: { bg: "rgba(234,179,8,0.12)", border: "#eab308", icon: "fa-coins" },
        marketing: { bg: "rgba(236,72,153,0.12)", border: "#ec4899", icon: "fa-bullhorn" },
        differentiation: { bg: "rgba(34,211,153,0.12)", border: "#22d3ee", icon: "fa-puzzle-piece" },
        audience: { bg: "rgba(168,85,247,0.12)", border: "#a855f7", icon: "fa-user-group" },
        timing: { bg: "rgba(251,146,60,0.12)", border: "#fb923c", icon: "fa-clock" },
        data_needed: { bg: "rgba(156,163,175,0.12)", border: "#9ca3af", icon: "fa-database" },
    };

    grid.innerHTML = recs.map((rec, idx) => {
        const key = rec.category_key || "positioning";
        const colors = categoryColors[key] || categoryColors.positioning;
        const actions = (rec.actions || []).map(a => `<li>${a}</li>`).join("");
        const confidenceBadge = rec.confidence
            ? `<span class="launch-conf ${(rec.confidence || '').toLowerCase()}">${rec.confidence}</span>`
            : "";

        let extraInfo = "";

        // Pricing extra: recommended range
        if (key === "pricing" && rec.recommended_range) {
            extraInfo += `<div class="launch-price-range"><span>Recommended:</span> <strong>${rec.recommended_range[0].toFixed(2)} – ${rec.recommended_range[1].toFixed(2)}</strong></div>`;
        }

        // Marketing extra: top complaints
        if (key === "marketing" && rec.top_competitor_complaints && rec.top_competitor_complaints.length > 0) {
            extraInfo += `<div class="launch-complaints"><strong>Top Competitor Complaints:</strong><ul>${rec.top_competitor_complaints.slice(0, 3).map(c => `<li>${c.complaint} (${c.frequency}×)</li>`).join("")}</ul></div>`;
        }

        // Audience extra: segments
        if (key === "audience" && rec.segments && rec.segments.length > 0) {
            extraInfo += `<div class="launch-segments"><strong>Segments:</strong><ul>${rec.segments.slice(0, 4).map(s => `<li><strong>${s.name}</strong> — ${s.description} <em>(${s.size_indicator})</em></li>`).join("")}</ul></div>`;
        }

        // Differentiation extra: priority features
        if (key === "differentiation" && rec.priority_features && rec.priority_features.length > 0) {
            extraInfo += `<div class="launch-features"><strong>Priority Features:</strong> ${rec.priority_features.join(", ")}</div>`;
        }

        // Timing extra
        if (key === "timing" && rec.timing_signal) {
            extraInfo += `<div class="launch-timing-signal"><strong>Signal:</strong> <span class="timing-badge ${(rec.urgency || 'low').toLowerCase()}">${rec.timing_signal}</span></div>`;
        }

        // Positioning extra
        if (key === "positioning" && rec.positioning_type) {
            extraInfo += `<div class="launch-positioning-type"><strong>Approach:</strong> <span class="positioning-badge">${rec.positioning_type}</span></div>`;
        }

        return `
            <div class="launch-card" style="--card-bg: ${colors.bg}; --card-border: ${colors.border}; animation-delay: ${idx * 0.08}s">
                <div class="launch-card-header">
                    <div class="launch-card-icon" style="color: ${colors.border}"><i class="fa-solid ${colors.icon}"></i></div>
                    <h3>${rec.category || ''}</h3>
                    <div class="launch-card-score" style="--score-color: ${colors.border}">${rec.score || 0}</div>
                </div>
                <p class="launch-card-desc">${rec.description || ''}</p>
                ${extraInfo}
                <div class="launch-card-actions">
                    <h4>Action Items</h4>
                    <ul>${actions}</ul>
                </div>
                <div class="launch-card-footer">
                    ${confidenceBadge}
                </div>
            </div>
        `;
    }).join("");
}
