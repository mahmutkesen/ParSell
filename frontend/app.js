const $ = (id) => document.getElementById(id);
const tl = (n) => Math.round(Number(n)).toLocaleString("tr-TR") + " ₺";

let map = null;
let satLayer = null;
let osmLayer = null;
let polyPoints = [];
let polyMarkers = [];
let polygonLayer = null;
let soilOverride = null;
let soilPhotoLabel = null;
let analysisData = null;
let selectedCrop = null;
let currentCat = "Tümü";
let showAllCrops = false;
let universalResults = [];
let eduMeta = null;
let eduSearchTimer = null;

// Hobi Bahçesi durumu
let hobbyMap = null;
let hobbySatLayer = null;
let hobbyOsmLayer = null;
let hobbyMarker = null;
let hobbyLat = null;
let hobbyLon = null;
let hobbyCatalog = [];
let hobbyCategories = [];
let hobbyCatFilter = "Tümü";
let hobbySelected = [];
let hobbyFinalPicks = [];
let hobbySoilPhoto = null;
let hobbyData = null;
let hobbyPlanData = null;
let hobbyRecCat = "En İyiler";

// Hesap, Profil ve Pazar Yeri durumu
let authToken = localStorage.getItem("parsell_token") || "";
let currentUser = null;
let authModalMode = "login";
let pendingAfterAuth = null;
let pendingSaveFarmPayload = null;
let userFarms = [];
let activeFarmId = null;
let activeFarmLive = null;
let marketTypeFilter = "";
let marketCache = [];
let activeOfferListing = null;

// ---------------- Sekme Geçişi ----------------
function switchTab(tabId) {
  document.querySelectorAll(".tab-panel").forEach((el) => el.classList.remove("active"));
  document.querySelectorAll(".nav-btn").forEach((el) => el.classList.remove("active"));
  const panel = $("tab-" + tabId);
  if (panel) panel.classList.add("active");
  document.querySelectorAll(`.nav-btn[data-tab="${tabId}"]`).forEach((b) => b.classList.add("active"));
  window.scrollTo({ top: 0, behavior: "instant" });
  if (window.Scrolly) window.Scrolly.setActive(tabId === "home");

  if (tabId === "uretim") {
    initMapIfNeeded();
    setTimeout(() => map && map.invalidateSize(), 60);
  } else if (tabId === "uyari") {
    const activeLoc = (analysisData && analysisData.lat != null)
      ? analysisData
      : (hobbyData && hobbyData.lat != null ? hobbyData : (hobbyLat != null && hobbyLon != null ? { lat: hobbyLat, lon: hobbyLon, location: null } : null));
    if (activeLoc && activeLoc.lat != null && activeLoc.lon != null) {
      if (activeLoc.location) {
        $("warn-city").value = activeLoc.location.city || "";
        $("warn-district").value = activeLoc.location.district || "";
        $("warn-neighborhood").value = activeLoc.location.neighborhood || "";
      }
      fetchAndRenderWarnings(`/api/warnings?lat=${activeLoc.lat}&lon=${activeLoc.lon}`);
    } else if ($("warn-city").value.trim()) {
      loadWarningsFromInput();
    } else {
      loadFuelBanner();
    }
  } else if (tabId === "satis") {
    loadMarket();
    syncMarketFormIdentity();
  } else if (tabId === "egitim") {
    loadEducation();
  } else if (tabId === "profil") {
    loadProfile();
  }
}

// Üretim sayfası alt sekmeleri: Tarla / Arazi & Hobi Bahçesi
function switchUretimMode(mode) {
  const isTarla = mode === "tarla";
  $("uretim-mode-tarla").classList.toggle("hidden", !isTarla);
  $("uretim-mode-hobi").classList.toggle("hidden", isTarla);
  $("mode-btn-tarla").classList.toggle("active", isTarla);
  $("mode-btn-hobi").classList.toggle("active", !isTarla);

  // Tarla sonuç bölümlerini yalnızca Tarla modunda ve veri varsa göster
  $("analysis-summary").classList.toggle("hidden", !isTarla || !analysisData);
  $("crops-section").classList.toggle("hidden", !isTarla || !analysisData || (analysisData && analysisData.blocked));
  $("crop-detail-section").classList.toggle("hidden", !isTarla || !selectedCrop);

  if (isTarla) {
    initMapIfNeeded();
    setTimeout(() => map && map.invalidateSize(), 60);
  } else {
    initHobbyMapIfNeeded();
    loadHobbyCatalogIfNeeded();
    setTimeout(() => hobbyMap && hobbyMap.invalidateSize(), 80);
  }
}

async function api(url, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (authToken) headers["Authorization"] = `Bearer ${authToken}`;
  const res = await fetch(url, { ...opts, headers });
  if (!res.ok) {
    let msg = await res.text();
    try {
      const parsed = JSON.parse(msg);
      if (parsed && parsed.detail) msg = parsed.detail;
    } catch (_) {}
    throw new Error(msg || `İstek başarısız (${res.status})`);
  }
  return res.json();
}

// Minimalist 1.5px çizgili SVG hava durumu ikonları (sıfır emoji)
function weatherSvg(key, small = false) {
  const cls = small ? "w-svg w-svg-sm" : "w-svg";
  const k = String(key || "partly").toLowerCase();
  if (k === "sun") {
    return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2.5M12 19.5V22M4.93 4.93l1.77 1.77M17.3 17.3l1.77 1.77M2 12h2.5M19.5 12H22M4.93 19.07l1.77-1.77M17.3 6.7l1.77-1.77"/></svg>`;
  }
  if (k === "cloud") {
    return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 19h11a4.5 4.5 0 0 0 .9-8.91A6 6 0 0 0 6.78 8.3 4 4 0 0 0 6.5 19Z"/></svg>`;
  }
  if (k === "fog") {
    return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 10h16M3 14h18M6 18h12"/></svg>`;
  }
  if (k === "drizzle" || k === "rain") {
    return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 15h11a4 4 0 0 0 .8-7.92A5.5 5.5 0 0 0 7.1 5.8 3.6 3.6 0 0 0 6.5 15Z"/><path d="M8 18l-1 3M12 18l-1 3M16 18l-1 3"/></svg>`;
  }
  if (k === "storm") {
    return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 14.5h11a4 4 0 0 0 .8-7.92A5.5 5.5 0 0 0 7.1 5.3 3.6 3.6 0 0 0 6.5 14.5Z"/><path d="M13 14.5l-2.5 4.5h3L11.5 22"/></svg>`;
  }
  if (k === "snow") {
    return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v18M4.5 7.5l15 9M19.5 7.5l-15 9"/></svg>`;
  }
  // partly (default)
  return `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="8.5" r="3"/><path d="M9 3v1.5M4.5 8.5H3M5.8 5.3 4.8 4.3M12.2 5.3l1-1"/><path d="M8 19h9.5a3.5 3.5 0 0 0 .6-6.95A4.8 4.8 0 0 0 8.8 11a3.2 3.2 0 0 0-.8 8Z"/></svg>`;
}

// ---------------- Akaryakıt Kartı (Erken Uyarı Sekmesinde, Ülkeye Duyarlı) ----------------
function renderFuelCard(f) {
  if (!f || !$("home-diesel-avg")) return;
  const titleEl = $("fuel-card-title");
  if (titleEl) {
    titleEl.textContent = f.is_turkey
      ? "Türkiye Canlı Akaryakıt Ortalaması"
      : `${f.country || "Yurtdışı"} Referans Akaryakıt Ortalaması`;
  }
  if (!f.is_turkey && f.local_diesel && f.local_gasoline) {
    const sym = f.currency_symbol || "";
    $("home-diesel-avg").textContent = `${f.local_diesel.avg} ${sym}/L (~${f.diesel.avg} ₺)`;
    $("home-diesel-range").textContent = `Aralık: ${f.diesel.low} – ${f.diesel.high} ₺/L`;
    $("home-gas-avg").textContent = `${f.local_gasoline.avg} ${sym}/L (~${f.gasoline.avg} ₺)`;
    $("home-gas-range").textContent = `Aralık: ${f.gasoline.low} – ${f.gasoline.high} ₺/L`;
    $("home-fuel-badge").textContent = `${f.country || "REFERANS"}`;
    $("home-fuel-badge").className = "badge-muted";
  } else {
    $("home-diesel-avg").textContent = `${f.diesel.avg} ₺/L`;
    $("home-diesel-range").textContent = `Aralık: ${f.diesel.low} – ${f.diesel.high} ₺/L`;
    $("home-gas-avg").textContent = `${f.gasoline.avg} ₺/L`;
    $("home-gas-range").textContent = `Aralık: ${f.gasoline.low} – ${f.gasoline.high} ₺/L`;
    $("home-fuel-badge").textContent = f.live ? "CANLI" : "ÖNBELLEK";
    $("home-fuel-badge").className = f.live ? "badge-live" : "badge-muted";
  }
  $("home-fuel-src").textContent = `${f.source} · Güncelleme: ${f.updated_at || ""}`;
}

async function loadFuelBanner() {
  try {
    const f = await api("/api/fuel");
    renderFuelCard(f);
  } catch (e) {
    if ($("home-fuel-badge")) $("home-fuel-badge").textContent = "HATA";
  }
}

async function loadMlMetrics() {
  try {
    const m = await api("/api/ml-metrics");
    const c = m.crop_model || {};
    const n = m.news_nlp_model || {};
    const s = m.soil_model || {};
    const fi = Object.entries(c.feature_importances || {}).slice(0, 3);
    const benchTxt = c.benchmark && c.benchmark.available
      ? ` · Açık Crop Benchmark %${c.benchmark.accuracy}` : "";

    $("home-ml-grid").innerHTML = `
      <div class="ed-tel-col">
        <span class="ed-tel-kicker">01 · UYDU SEGMENTASYONU</span>
        <div class="ed-tel-num">10<em>m</em></div>
        <h4>Sentinel-2 + Open-Meteo Eğim</h4>
        <p>Poligon içi tüm 10m×10m pikselleri tarayarak bina, su ve dik kayalık alanları net ekilebilir alandan ayırır.</p>
      </div>
      <div class="ed-tel-col">
        <span class="ed-tel-kicker">02 · ÜRÜN ÖNERİ ML</span>
        <div class="ed-tel-num">%${c.top5_accuracy || "69"}</div>
        <h4>Random Forest + 1.676 EcoCrop</h4>
        <p>Top-5 bölge uyumu (${c.classes_count || 42} ana ürün + 1.676 tür${benchTxt}). Başlıca etkenler: ${fi.map(([k, v]) => `${k} (%${v})`).join(", ")}.</p>
      </div>
      <div class="ed-tel-col">
        <span class="ed-tel-kicker">03 · HİBRİT TOPRAK ML</span>
        <div class="ed-tel-num">%${s.accuracy || "95.6"}</div>
        <h4>${(s.classes || []).length || 10} Sınıflı Toprak &amp; SoilGrids</h4>
        <p>8 görsel renk-doku özniteliğini ISRIC SoilGrids pH ve USDA doku üçgeniyle birleştirir (Macro F1: %${s.f1_macro || "95.6"}).</p>
      </div>
      <div class="ed-tel-col">
        <span class="ed-tel-kicker">04 · TÜRKÇE RİSK NLP</span>
        <div class="ed-tel-num">%${n.accuracy || "82.2"}</div>
        <h4>TF-IDF + Eş-Sesli Korumalı Filtre</h4>
        <p>Don, dolu, kuraklık, çekirge ve zararlı haberlerini ayırır; adli ve tarım dışı haberleri otomatik eler (F1: %${n.f1_macro || "82.1"}).</p>
      </div>
    `;
  } catch (e) {
    if ($("home-ml-grid")) $("home-ml-grid").innerHTML = `<div class="ed-tel-col"><small class="muted">ML metrikleri alınamadı.</small></div>`;
  }
}

// ---------------- Harita & Poligon Çizimi ----------------
function initMapIfNeeded() {
  if (map) return;
  map = L.map("map").setView([37.76, 30.55], 12);
  satLayer = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    { attribution: "© Esri World Imagery" }
  ).addTo(map);
  osmLayer = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "© OpenStreetMap",
  });
  map.on("click", (e) => {
    addVertex(e.latlng.lat, e.latlng.lng);
  });
}

function setMapLayer(type) {
  if (!map) return;
  if (type === "sat") {
    if (map.hasLayer(osmLayer)) map.removeLayer(osmLayer);
    if (!map.hasLayer(satLayer)) satLayer.addTo(map);
    $("btn-layer-sat").classList.add("active");
    $("btn-layer-osm").classList.remove("active");
  } else {
    if (map.hasLayer(satLayer)) map.removeLayer(satLayer);
    if (!map.hasLayer(osmLayer)) osmLayer.addTo(map);
    $("btn-layer-osm").classList.add("active");
    $("btn-layer-sat").classList.remove("active");
  }
}

function addVertex(lat, lng) {
  const idx = polyPoints.length;
  polyPoints.push([lat, lng]);
  const mk = L.marker([lat, lng], { draggable: true }).addTo(map);
  mk.on("drag", (ev) => {
    const p = ev.target.getLatLng();
    polyPoints[idx] = [p.lat, p.lng];
    redrawPolygon();
  });
  polyMarkers.push(mk);
  redrawPolygon();
}

function undoPoint() {
  if (!polyPoints.length) return;
  polyPoints.pop();
  const mk = polyMarkers.pop();
  if (mk) map.removeLayer(mk);
  redrawPolygon();
}

function clearPolygon() {
  polyPoints = [];
  polyMarkers.forEach((m) => map.removeLayer(m));
  polyMarkers = [];
  if (polygonLayer) {
    map.removeLayer(polygonLayer);
    polygonLayer = null;
  }
  updateAreaBadge();
}

function geodesicAreaM2(pts) {
  if (pts.length < 3) return 0;
  const R = 6378137.0;
  const rad = (d) => (d * Math.PI) / 180.0;
  const ring = [...pts, pts[0]];
  let acc = 0;
  for (let i = 0; i < ring.length - 1; i++) {
    const lat1 = rad(ring[i][0]), lon1 = rad(ring[i][1]);
    const lat2 = rad(ring[i + 1][0]), lon2 = rad(ring[i + 1][1]);
    acc += (lon2 - lon1) * (2 + Math.sin(lat1) + Math.sin(lat2));
  }
  return Math.abs((acc * R * R) / 2.0);
}

function redrawPolygon() {
  if (polygonLayer) {
    map.removeLayer(polygonLayer);
    polygonLayer = null;
  }
  if (polyPoints.length >= 3) {
    polygonLayer = L.polygon(polyPoints, { color: "#34d399", fillColor: "#10b981", fillOpacity: 0.3, weight: 2.5 }).addTo(map);
  } else if (polyPoints.length === 2) {
    polygonLayer = L.polyline(polyPoints, { color: "#34d399", dashArray: "6,6" }).addTo(map);
  }
  updateAreaBadge();
}

function updateAreaBadge() {
  if (polyPoints.length < 3) {
    $("area-badge").textContent = `Haritadan en az 3 köşe işaretleyin (${polyPoints.length}/3)`;
    $("coord-info").textContent = polyPoints.length ? `${polyPoints.length} nokta seçildi; parsel oluşması için en az 3 nokta gerekli.` : "Henüz parsel çizilmedi.";
    return;
  }
  const m2 = geodesicAreaM2(polyPoints);
  const da = (m2 / 1000).toFixed(2);
  const cLat = (polyPoints.reduce((s, p) => s + p[0], 0) / polyPoints.length).toFixed(5);
  const cLon = (polyPoints.reduce((s, p) => s + p[1], 0) / polyPoints.length).toFixed(5);
  $("area-badge").textContent = `Seçilen Alan: ${da} Dekar (${Math.round(m2).toLocaleString("tr-TR")} m²)`;
  $("coord-info").textContent = `Parsel Merkezi: ${cLat}, ${cLon} · Köşe sayısı: ${polyPoints.length}`;
}

async function geocodeMap() {
  const q = $("map-search").value.trim();
  if (!q) return;
  try {
    const r = await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=1&q=${encodeURIComponent(q)}`).then((x) => x.json());
    if (!r.length) return alert("Konum bulunamadı. Farklı bir şehir, ilçe veya ülke adı deneyin.");
    map.setView([+r[0].lat, +r[0].lon], 14);
  } catch (e) {
    alert("Konum arama servisine ulaşılamadı.");
  }
}

// ---------------- 10 Sınıflı Hibrit Toprak Fotoğrafı (Tarla & Hobi Ortak) ----------------
function clearSoilPhoto(target) {
  if (target === "tarla") {
    soilOverride = null;
    soilPhotoLabel = null;
    if ($("tarla-soil-photo-input")) $("tarla-soil-photo-input").value = "";
    if ($("tarla-soil-photo-result")) $("tarla-soil-photo-result").innerHTML = "";
    if ($("btn-clear-tarla-photo")) $("btn-clear-tarla-photo").classList.add("hidden");
  } else {
    hobbySoilPhoto = null;
    if ($("soil-photo-input")) $("soil-photo-input").value = "";
    if ($("soil-photo-result")) $("soil-photo-result").innerHTML = "";
    if ($("btn-clear-hobby-photo")) $("btn-clear-hobby-photo").classList.add("hidden");
  }
}

function handleSoilPhoto(input, target = "hobi") {
  const file = input.files && input.files[0];
  if (!file) return;
  const outId = target === "tarla" ? "tarla-soil-photo-result" : "soil-photo-result";
  const clearBtnId = target === "tarla" ? "btn-clear-tarla-photo" : "btn-clear-hobby-photo";
  $(outId).innerHTML = `<div class="alert-box info">Toprak fotoğrafı 10 sınıflı ML modeli ve SoilGrids ile analiz ediliyor…</div>`;

  const img = new Image();
  const url = URL.createObjectURL(file);
  img.onload = async () => {
    const canvas = document.createElement("canvas");
    canvas.width = 256;
    canvas.height = 256;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(img, 0, 0, 256, 256);
    const { data } = ctx.getImageData(0, 0, 256, 256);

    const gray = new Float32Array(256 * 256);
    let rSum = 0, gSum = 0, bSum = 0, brightSum = 0, satSum = 0;
    let darkCnt = 0, lightCnt = 0, greenCnt = 0, blueCnt = 0;
    const n = 256 * 256;
    for (let i = 0; i < n; i++) {
      const r = data[i * 4], g = data[i * 4 + 1], b = data[i * 4 + 2];
      rSum += r; gSum += g; bSum += b;
      const gr = (r + g + b) / 3;
      gray[i] = gr;
      brightSum += gr;
      const mxp = Math.max(r, g, b), mnp = Math.min(r, g, b);
      satSum += mxp > 0 ? (mxp - mnp) / mxp : 0;
      if (gr < 65) darkCnt++;
      if (gr > 185) lightCnt++;
      if (g > r * 1.14 && g > b * 1.12 && g > 55) greenCnt++;
      if (b > r * 1.18 && b > g * 1.08 && b > 65) blueCnt++;
    }
    const rMean = rSum / n, gMean = gSum / n, bMean = bSum / n;
    const bright = brightSum / n;
    const sat = satSum / n;
    const dark_ratio = +(darkCnt / n).toFixed(3);
    const light_ratio = +(lightCnt / n).toFixed(3);
    const green_ratio = +(greenCnt / n).toFixed(3);
    const blue_ratio = +(blueCnt / n).toFixed(3);

    let lapSum = 0, lapSq = 0, cnt = 0;
    for (let y = 1; y < 255; y++) {
      for (let x = 1; x < 255; x++) {
        const idx = y * 256 + x;
        const val = 4 * gray[idx] - gray[idx - 1] - gray[idx + 1] - gray[idx - 256] - gray[idx + 256];
        lapSum += val;
        lapSq += val * val;
        cnt++;
      }
    }
    const lapMean = lapSum / cnt;
    const tex = lapSq / cnt - lapMean * lapMean;

    const rawHeat = [];
    let maxStd = 1;
    for (let by = 0; by < 8; by++) {
      const row = [];
      for (let bx = 0; bx < 8; bx++) {
        let s = 0, s2 = 0;
        for (let dy = 0; dy < 32; dy++) {
          for (let dx = 0; dx < 32; dx++) {
            const v = gray[(by * 32 + dy) * 256 + (bx * 32 + dx)];
            s += v; s2 += v * v;
          }
        }
        const m = s / 1024;
        const std = Math.sqrt(Math.max(0, s2 / 1024 - m * m));
        if (std > maxStd) maxStd = std;
        row.push(std);
      }
      rawHeat.push(row);
    }
    const heatmap = rawHeat.map((row) => row.map((v) => +(v / maxStd).toFixed(2)));

    // Konum biliniyorsa hibrit SoilGrids füzyonu için lat/lon da gönder
    let lat = null, lon = null, areaM2 = 20;
    if (target === "tarla" && polyPoints.length >= 3) {
      lat = polyPoints.reduce((s, p) => s + p[0], 0) / polyPoints.length;
      lon = polyPoints.reduce((s, p) => s + p[1], 0) / polyPoints.length;
      areaM2 = Math.max(20, Math.round(geodesicAreaM2(polyPoints)));
    } else if (target === "hobi") {
      if (hobbyLat != null && hobbyLon != null) { lat = hobbyLat; lon = hobbyLon; }
      areaM2 = Math.max(1, Number($("hobby-area") && $("hobby-area").value) || 20);
    }

    try {
      const payload = { bright, sat, tex, r: rMean, g: gMean, b: bMean, dark_ratio, light_ratio, green_ratio, blue_ratio, heatmap, area_m2: areaM2 };
      if (lat != null && lon != null) { payload.lat = lat; payload.lon = lon; }
      const res = await api("/api/soil-features", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (res.error) {
        $(outId).innerHTML = `<div class="alert-box high">${res.error}</div>`;
        return;
      }
      if (target === "tarla") {
        soilOverride = res.base_texture || "tinli";
        soilPhotoLabel = res.label;
      } else {
        hobbySoilPhoto = res;
      }
      if ($(clearBtnId)) $(clearBtnId).classList.remove("hidden");

      let cells = "";
      res.heatmap.flat().forEach((v) => {
        cells += `<div style="background:rgb(${Math.round(255 * v)},${Math.round(70 * (1 - v))},${Math.round(230 * (1 - v))})"></div>`;
      });
      const lvlCls = res.suitability_level === "good" ? "v-yes" : (res.suitability_level === "hard" ? "v-no" : "v-conditional");
      const top3Html = (res.top3 || []).map((t) => `<span class="soil-top3-pill">${t.name}: <b>%${t.prob}</b></span>`).join("");
      const hybridBox = res.hybrid && res.hybrid.enabled
        ? `<div class="alert-box info" style="margin-top:8px"><b>Hibrit SoilGrids Doğrulaması (${res.hybrid.agreement}):</b> ${res.hybrid.fusion_note}</div>`
        : `<small class="muted" style="display:block;margin-top:6px">İpucu: Haritadan konum seçip fotoğraf yüklerseniz SoilGrids pH ve kil-kum verisiyle otomatik hibrit doğrulama yapılır.</small>`;
      const cues = res.visual_cues || {};

      $(outId).innerHTML = `
        <div class="alert-box info" style="margin-top:10px">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
            <b>Tespit Edilen Toprak: ${res.label} (Güven ~%${Math.round(res.confidence * 100)})</b>
            <span class="verdict-pill ${lvlCls}">${res.suitability_status}</span>
          </div>
          <p style="margin:6px 0 4px;font-size:13px">${res.summary}</p>
          <div class="soil-top3-row">${top3Html}</div>
          <small>Drenaj: <b>${res.drainage}</b> · Su Tutma: <b>${res.water_retention}</b> · ${res.typical_ph}<br>
          Görsel İpuçları — Humus: <b>${cues.humus || "-"}</b> · Doku: <b>${cues.stone || "-"}</b> · Nem: <b>${cues.moisture || "-"}</b></small>
        </div>
        ${hybridBox}
        <div class="heat-wrap" style="margin-top:10px">
          <img class="photo-thumb" src="${url}" alt="Toprak önizleme" />
          <div style="flex:1">
            <small class="muted">8×8 Yerel Doku Isı Haritası (kırmızı = iri tane/taş):</small>
            <div class="heat-grid">${cells}</div>
            <p style="font-size:12.5px;margin:8px 0 0;color:var(--muted)"><b>İyi Yetişenler:</b> ${(res.good_for || []).join(", ")}<br>
            <b>Islah Olmadan Zorlananlar:</b> ${(res.avoid_without_fix || []).join(", ")}</p>
          </div>
        </div>
        <ul style="margin:8px 0 4px;padding-left:18px;font-size:12.5px;color:var(--muted)">
          ${(res.fixes || []).map((f) => `<li>${f}</li>`).join("")}
        </ul>
        <small class="muted">${res.method} · ${res.warning}</small>
      `;
    } catch (e) {
      $(outId).innerHTML = `<div class="alert-box high">Analiz hatası: ${e.message}</div>`;
    }
  };
  img.src = url;
}

// ---------------- Hobi Bahçesi Haritası, Çoklu Bitki Seçici & Analiz ----------------
function initHobbyMapIfNeeded() {
  if (hobbyMap) return;
  hobbyMap = L.map("hobby-map").setView([37.76, 30.55], 12);
  hobbySatLayer = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    { attribution: "© Esri World Imagery" }
  ).addTo(hobbyMap);
  hobbyOsmLayer = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "© OpenStreetMap",
  });
  hobbyMap.on("click", (e) => {
    setHobbyPoint(e.latlng.lat, e.latlng.lng);
  });
}

function setHobbyMapLayer(type) {
  if (!hobbyMap) return;
  if (type === "sat") {
    if (hobbyMap.hasLayer(hobbyOsmLayer)) hobbyMap.removeLayer(hobbyOsmLayer);
    if (!hobbyMap.hasLayer(hobbySatLayer)) hobbySatLayer.addTo(hobbyMap);
    $("btn-hlayer-sat").classList.add("active");
    $("btn-hlayer-osm").classList.remove("active");
  } else {
    if (hobbyMap.hasLayer(hobbySatLayer)) hobbyMap.removeLayer(hobbySatLayer);
    if (!hobbyMap.hasLayer(hobbyOsmLayer)) hobbyOsmLayer.addTo(hobbyMap);
    $("btn-hlayer-osm").classList.add("active");
    $("btn-hlayer-sat").classList.remove("active");
  }
}

function setHobbyPoint(lat, lon) {
  hobbyLat = +Number(lat).toFixed(5);
  hobbyLon = +Number(lon).toFixed(5);
  if (hobbyMarker) hobbyMap.removeLayer(hobbyMarker);
  hobbyMarker = L.marker([hobbyLat, hobbyLon], { draggable: true }).addTo(hobbyMap);
  hobbyMarker.on("dragend", (ev) => {
    const p = ev.target.getLatLng();
    hobbyLat = +p.lat.toFixed(5);
    hobbyLon = +p.lng.toFixed(5);
    $("hobby-coord-badge").textContent = `Seçili Bahçe Noktası: ${hobbyLat}, ${hobbyLon}`;
  });
  $("hobby-coord-badge").textContent = `Seçili Bahçe Noktası: ${hobbyLat}, ${hobbyLon}`;
}

async function geocodeHobbyMap() {
  const q = $("hobby-search").value.trim();
  if (!q) return;
  try {
    const r = await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=1&q=${encodeURIComponent(q)}`).then((x) => x.json());
    if (!r.length) return alert("Konum bulunamadı. Farklı bir şehir veya ilçe adı deneyin.");
    const lat = +r[0].lat, lon = +r[0].lon;
    hobbyMap.setView([lat, lon], 15);
    setHobbyPoint(lat, lon);
  } catch (e) {
    alert("Konum arama servisine ulaşılamadı.");
  }
}

async function loadHobbyCatalogIfNeeded() {
  if (hobbyCatalog.length) return;
  try {
    const res = await api("/api/hobby-catalog");
    hobbyCatalog = res.items || [];
    hobbyCategories = ["Tümü", ...(res.categories || [])];
  } catch (e) {
    console.error("Hobi kataloğu yüklenemedi:", e);
  }
}

let hobbySearchTimer = null;
let hobbyLastSearchHits = [];

function _renderHobbyDropdownList(q, hits) {
  const dd = $("hobby-search-dropdown");
  if (!dd) return;
  hobbyLastSearchHits = hits || [];

  let html = (hits || []).map((it) => {
    const added = hobbySelected.includes(it.name);
    const safe = it.name.replace(/'/g, "\\'");
    const sci = it.scientific ? ` <i>(${it.scientific})</i>` : "";
    const srcTag = it.source === "FAO EcoCrop" ? " · EcoCrop" : " · Hobi Rehberi";
    return `<button type="button" class="h-dd-item" onclick="pickFromHobbyDropdown('${safe}')">
      <div><b>${it.name}</b>${sci}<br><small>${it.category} · ${it.sun_label || ""}${srcTag}</small></div>
      <span class="h-dd-add ${added ? "added" : ""}">${added ? "Eklendi" : "+ Ekle"}</span>
    </button>`;
  }).join("");

  if (!hits || !hits.length) {
    const safeQ = q.replace(/'/g, "\\'");
    html = `<button type="button" class="h-dd-item" onclick="pickFromHobbyDropdown('${safeQ}')">
      <div><b>"${q}"</b><br><small>Katalogda birebir eşleşme bulunamadı — yine de özel tür olarak ekle</small></div>
      <span class="h-dd-add">+ Ekle</span>
    </button>`;
  }
  dd.innerHTML = html;
  dd.classList.remove("hidden");
}

function renderHobbySearchDropdown() {
  const inp = $("hobby-plant-search");
  const dd = $("hobby-search-dropdown");
  if (!inp || !dd) return;
  const q = inp.value.trim();
  if (!q) {
    dd.classList.add("hidden");
    dd.innerHTML = "";
    hobbyLastSearchHits = [];
    return;
  }

  // Anlık gecikmesiz yerel ön-eşleşme + 120ms sonra 1.740+ türlük canlı backend araması
  const ql = q.replace(/İ/g, "i").replace(/I/g, "ı").toLowerCase();
  const localHits = hobbyCatalog.filter((it) => {
    const nl = it.name.replace(/İ/g, "i").replace(/I/g, "ı").toLowerCase();
    const cl = it.category.replace(/İ/g, "i").replace(/I/g, "ı").toLowerCase();
    return nl.includes(ql) || cl.includes(ql);
  }).slice(0, 8);
  if (localHits.length) _renderHobbyDropdownList(q, localHits);

  clearTimeout(hobbySearchTimer);
  hobbySearchTimer = setTimeout(async () => {
    try {
      const res = await api(`/api/hobby-search?q=${encodeURIComponent(q)}&limit=18`);
      if (($("hobby-plant-search") && $("hobby-plant-search").value.trim()) === q) {
        _renderHobbyDropdownList(q, res.results || []);
      }
    } catch (e) {
      if (!localHits.length) _renderHobbyDropdownList(q, []);
    }
  }, 120);
}

function pickFromHobbyDropdown(name) {
  if (!hobbySelected.includes(name)) hobbySelected.push(name);
  const inp = $("hobby-plant-search");
  const dd = $("hobby-search-dropdown");
  if (inp) inp.value = "";
  if (dd) { dd.classList.add("hidden"); dd.innerHTML = ""; }
  hobbyLastSearchHits = [];
  renderSelectedHobbyChips();
}

function addFirstOrCustomHobbyPlant() {
  const inp = $("hobby-plant-search");
  const q = (inp && inp.value || "").trim();
  if (!q) return;
  if (hobbyLastSearchHits.length) {
    pickFromHobbyDropdown(hobbyLastSearchHits[0].name);
    return;
  }
  const ql = q.replace(/İ/g, "i").replace(/I/g, "ı").toLowerCase();
  const first = hobbyCatalog.find((it) => it.name.replace(/İ/g, "i").replace(/I/g, "ı").toLowerCase().includes(ql));
  pickFromHobbyDropdown(first ? first.name : q);
}

function toggleHobbyPlant(name) {
  const i = hobbySelected.indexOf(name);
  if (i >= 0) hobbySelected.splice(i, 1);
  else hobbySelected.push(name);
  renderSelectedHobbyChips();
}

function clearHobbySelections() {
  hobbySelected = [];
  renderSelectedHobbyChips();
}

function renderSelectedHobbyChips() {
  const box = $("hobby-selected-chips");
  const clr = $("btn-clear-hobby-picks");
  if (!hobbySelected.length) {
    box.innerHTML = `<span class="muted" style="font-size:12.5px">Henüz bitki eklenmedi — yukarıdan arayıp ekleyebilir veya boş bırakıp doğrudan PARSELL önerilerini görebilirsiniz.</span>`;
    if (clr) clr.classList.add("hidden");
    return;
  }
  if (clr) clr.classList.remove("hidden");
  box.innerHTML = hobbySelected.map((n) => {
    const safe = n.replace(/'/g, "\\'");
    return `<span class="sel-chip">${n} <button type="button" onclick="toggleHobbyPlant('${safe}')" title="Kaldır">×</button></span>`;
  }).join("");
}

document.addEventListener("click", (ev) => {
  const wrap = document.querySelector(".hobby-search-wrap");
  const dd = $("hobby-search-dropdown");
  if (dd && wrap && !wrap.contains(ev.target)) dd.classList.add("hidden");
});

async function analyzeHobbyGarden() {
  if (hobbyLat == null || hobbyLon == null) {
    return alert("Lütfen önce haritada bahçenizin/balkonunuzun bulunduğu noktaya tek kez tıklayın veya yukarıdan konum arayın.");
  }
  const areaM2 = Math.max(0.5, Number($("hobby-area").value) || 20);
  const sun = $("hobby-sun").value;
  const medium = $("hobby-medium").value;
  const btn = $("btn-hobby-analyze");
  btn.disabled = true;
  btn.textContent = "Bahçe Analiz Ediliyor…";
  const out = $("hobby-results");
  out.classList.remove("hidden");
  out.innerHTML = `<div class="card">Konumunuzun toprağı, iklimi, güneş açısı ve seçtiğiniz koşullara göre en uygun bitkiler analiz ediliyor…</div>`;
  if ($("hobby-plan-section")) {
    $("hobby-plan-section").classList.add("hidden");
    $("hobby-plan-section").innerHTML = "";
  }
  hobbyPlanData = null;

  try {
    hobbyData = await api("/api/hobby-analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        lat: hobbyLat,
        lon: hobbyLon,
        area_m2: areaM2,
        sun_exposure: sun,
        growing_medium: medium,
        selected_plants: hobbySelected,
        soil_photo: hobbySoilPhoto,
      }),
    });
    // Kullanıcının seçtiklerinden uygun/koşullu olanları başlangıç önerisi olarak hazır bırakma — tamamen kendi seçsin (hızlı seç butonu da var)
    hobbyFinalPicks = [];
    hobbyRecCat = "En İyiler";
    renderHobbyResults();
    out.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (e) {
    out.innerHTML = `<div class="card bad">Hobi bahçesi analizi başarısız: ${e.message}</div>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "1. Aşama: Bahçemi Analiz Et →";
  }
}

function toggleFinalHobbyPlant(name) {
  const i = hobbyFinalPicks.indexOf(name);
  if (i >= 0) hobbyFinalPicks.splice(i, 1);
  else hobbyFinalPicks.push(name);
  refreshHobbyPickButtons();
  renderHobbyCommitBar();
}

function quickPickSuitableHobbyPlants() {
  if (!hobbyData) return;
  const picked = new Set(hobbyFinalPicks);
  (hobbyData.user_picks || []).forEach((p) => {
    if (p.verdict_code !== "no") picked.add(p.name);
  });
  if (picked.size < 3) {
    (hobbyData.recommended_top || []).slice(0, 4).forEach((p) => picked.add(p.name));
  }
  hobbyFinalPicks = Array.from(picked);
  refreshHobbyPickButtons();
  renderHobbyCommitBar();
}

function clearFinalHobbyPlants() {
  hobbyFinalPicks = [];
  refreshHobbyPickButtons();
  renderHobbyCommitBar();
}

function refreshHobbyPickButtons() {
  document.querySelectorAll(".pick-plan-btn[data-plant]").forEach((btn) => {
    const nm = btn.getAttribute("data-plant");
    const chosen = hobbyFinalPicks.includes(nm);
    btn.classList.toggle("chosen", chosen);
    btn.textContent = chosen ? "Ekilecekler Listemde Seçili (Kaldır)" : "+ Ekilecekler Listeme Ekle";
  });
}

function renderHobbyCommitBar() {
  const tray = $("hobby-final-chips");
  const cntEl = $("hobby-final-count");
  const btn = $("btn-build-hobby-plan");
  if (!tray) return;
  if (cntEl) cntEl.textContent = hobbyFinalPicks.length;
  if (!hobbyFinalPicks.length) {
    tray.innerHTML = `<span class="muted" style="font-size:12.5px">Henüz ekilecek ürün seçilmedi. Yukarıdaki kendi listenizden veya PARSELL önerilerinden <b>"+ Ekilecekler Listeme Ekle"</b> butonlarıyla istediğiniz bitkileri işaretleyin.</span>`;
    if (btn) btn.disabled = true;
    return;
  }
  if (btn) btn.disabled = false;
  tray.innerHTML = hobbyFinalPicks.map((n) => {
    const safe = n.replace(/'/g, "\\'");
    return `<span class="sel-chip">${n} <button type="button" onclick="toggleFinalHobbyPlant('${safe}')" title="Listeden çıkar">×</button></span>`;
  }).join("");
}

function _renderHobbyPlantCard(p) {
  const vCls = p.verdict_code === "yes" ? "v-yes" : (p.verdict_code === "conditional" ? "v-conditional" : "v-no");
  const chosen = hobbyFinalPicks.includes(p.name);
  const safe = p.name.replace(/'/g, "\\'");
  const safeAttr = p.name.replace(/"/g, "&quot;");
  const g = p.guide || {};

  return `
    <div class="h-plant-card ${vCls}">
      <div class="h-plant-head">
        <div>
          <strong style="font-size:15.5px">${p.name}</strong>
          <div class="muted" style="font-size:12px">${p.category} · ${p.sun_pref.split(" (")[0]} · Su: ${p.water_need} · ${p.pot_ok ? `Saksı ≥${p.pot_cm} cm` : "Bahçe toprağı"}</div>
        </div>
        <span class="verdict-pill ${vCls}">${p.verdict} · %${p.score}</span>
      </div>
      ${(p.reasons_neg || []).map((r) => `<div class="conflict-card high" style="margin:2px 0;padding:8px 10px;font-size:12.5px">${r}</div>`).join("")}
      ${(p.conditions || []).map((c) => `<div class="conflict-card mid" style="margin:2px 0;padding:8px 10px;font-size:12.5px">${c}</div>`).join("")}
      ${(p.reasons_pos || []).map((ok) => `<div style="font-size:12.5px;color:#bbf7d0">— ${ok}</div>`).join("")}

      <button type="button" class="pick-plan-btn ${chosen ? "chosen" : ""}" data-plant="${safeAttr}" onclick="toggleFinalHobbyPlant('${safe}')">
        ${chosen ? "Ekilecekler Listemde Seçili (Kaldır)" : "+ Ekilecekler Listeme Ekle"}
      </button>

      <details class="h-guide-details">
        <summary>8 Aşamalı Özet Yetiştirme Rehberi</summary>
        <div class="h-guide-8">
          <div class="g-box"><b>1. Güneş, Gölge &amp; Konum</b>${g.gunes_konum || "-"}</div>
          <div class="g-box"><b>2. Toprak &amp; Saksı Karışımı</b>${g.toprak_saksi || "-"}</div>
          <div class="g-box"><b>3. Ekim / Dikim &amp; Aralık</b>${g.ekim_dikim || "-"}</div>
          <div class="g-box"><b>4. Sulama Programı</b>${g.sulama || "-"}</div>
          <div class="g-box"><b>5. Gübreleme &amp; Besleme</b>${g.gubreleme || "-"}</div>
          <div class="g-box"><b>6. Budama, Destek &amp; Bakım</b>${g.budama_bakim || "-"}</div>
          <div class="g-box"><b>7. Doğal Hastalık / Zararlı Mücadelesi</b>${g.hastalik_zararli || "-"}</div>
          <div class="g-box"><b>8. Hasat / Çiçeklenme Takvimi</b>${g.hasat_ciceklenme || "-"}</div>
        </div>
      </details>
    </div>
  `;
}

function onHobbySunChange() {
  const sun = $("hobby-sun") && $("hobby-sun").value;
  const medEl = $("hobby-medium");
  if (!medEl) return;
  if (sun === "dark" && medEl.value !== "indoor") {
    medEl.value = "indoor";
  } else if (sun !== "dark" && medEl.value === "indoor") {
    medEl.value = "pot";
  }
}

function onHobbyMediumChange() {
  const med = $("hobby-medium") && $("hobby-medium").value;
  const sunEl = $("hobby-sun");
  if (!sunEl) return;
  if (med === "indoor" && sunEl.value !== "dark") {
    sunEl.value = "dark";
  } else if (med !== "indoor" && sunEl.value === "dark") {
    sunEl.value = "full";
  }
}

function setHobbyRecTab(cat) {
  hobbyRecCat = cat;
  renderHobbyRecSection();
}

function renderHobbyRecSection() {
  if (!hobbyData || !$("hobby-rec-grid")) return;
  const byCat = hobbyData.recommended_by_category || {};
  const cats = ["En İyiler", ...Object.keys(byCat)];
  $("hobby-rec-pills").innerHTML = cats
    .map((c) => `<button type="button" class="pill-btn ${c === hobbyRecCat ? "active" : ""}" onclick="setHobbyRecTab('${c.replace(/'/g, "\\'")}')">${c}</button>`)
    .join("");
  const list = hobbyRecCat === "En İyiler" ? (hobbyData.recommended_top || []) : (byCat[hobbyRecCat] || []);
  $("hobby-rec-grid").innerHTML = list.length
    ? list.map((p) => _renderHobbyPlantCard(p)).join("")
    : `<p class="muted">Bu kategori için mevcut koşullarda uygun tür bulunamadı.</p>`;
}

function renderHobbyResults() {
  const h = hobbyData;
  if (!h) return;
  const loc = h.location || {};
  const locStr = [loc.city, loc.district, loc.neighborhood].filter(Boolean).join(" / ") || `${h.lat}, ${h.lon}`;
  const s = h.soil;
  const c = h.climate;
  const sol = h.solar;

  const soilLvl = s.suitability_level === "good" ? "v-yes" : (s.suitability_level === "hard" ? "v-no" : "v-conditional");
  const recipeRows = (s.amendment_recipe || []).map((r) => `<tr><td><b>${r.material}</b></td><td>${r.amount}</td><td><small class="muted">${r.why}</small></td></tr>`).join("");
  const hasPicks = (h.user_picks || []).length > 0;
  const todayIso = new Date().toISOString().slice(0, 10);

  $("hobby-results").innerHTML = `
    <div class="hobby-top-grid">
      <!-- 1. Konum, İklim & Hibrit Toprak -->
      <div class="card" style="margin-bottom:0">
        <div class="card-head-row" style="margin-bottom:8px">
          <div>
            <span class="eyebrow">KONUM · İKLİM · ${s.photo_used ? "HİBRİT TOPRAK (FOTO + SOILGRIDS)" : "BÖLGE TOPRAĞI (SOILGRIDS 250M)"}</span>
            <h3>${locStr} (${h.area_m2} m²)</h3>
          </div>
          <span class="verdict-pill ${soilLvl}">${s.suitability_status}</span>
        </div>
        <p style="font-size:13px;margin:4px 0 8px">
          <b>Toprak / Ortam:</b> ${s.name}${s.ph != null ? ` · <b>pH ${s.ph}</b> · Kil %${s.clay} · Kum %${s.sand}` : ""}<br>
          <b>İklim &amp; Rakım:</b> ${h.elevation_m} m · Kış ${c.winter_t}°C / Yaz ${c.summer_t}°C · Yıllık Yağış ${c.annual_rain} mm
        </p>
        <p class="muted" style="font-size:12.5px;margin:0 0 8px">${s.summary}<br><small>Veri Kaynağı: ${s.source}</small></p>
        ${recipeRows ? `
          <h4 style="margin:10px 0 6px;font-size:13.5px;color:var(--gold)">${s.recipe_title || `${h.area_m2} m² İçin Toprak İyileştirme Reçetesi`}</h4>
          <table><tr><th>Malzeme</th><th>Miktar</th><th>Faydası</th></tr>${recipeRows}</table>
        ` : ""}
      </div>

      <!-- 2. Güneş Geliş Açısı veya Kapalı Ortam İklim Hedefleri -->
      <div class="card" style="margin-bottom:0">
        <span class="eyebrow">${sol.is_indoor_mode ? "KAPALI ORTAM SICAKLIK · NEM · HAVALANDIRMA" : "GÜNEŞ AÇISI · MİNİ SERA · YERLEŞİM"}</span>
        <h3>${sol.sun_label}</h3>
        <small class="muted">Ortam: ${sol.medium_label}</small>
        <div class="solar-angles-row">
          ${sol.is_indoor_mode
            ? (sol.indoor_cards || []).map((ic) => `<div class="solar-chip"><b>${ic.value}</b><span>${ic.label}</span></div>`).join("")
            : `<div class="solar-chip"><b>${sol.summer_angle_deg}°</b><span>Yaz Öğle Açısı</span></div>
               <div class="solar-chip"><b>${sol.equinox_angle_deg}°</b><span>Bahar / Güz</span></div>
               <div class="solar-chip"><b>${sol.winter_angle_deg}°</b><span>Kış Öğle Açısı</span></div>`
          }
        </div>
        <ul style="margin:8px 0;padding-left:18px;font-size:13px;line-height:1.5">
          ${(sol.placement_tips || []).map((t) => `<li>${t}</li>`).join("")}
          ${(sol.structure_tips || []).map((t) => `<li><b>${sol.is_indoor_mode ? "Ekipman / Hijyen:" : "Sera / Yapı Tavsiyesi:"}</b> ${t}</li>`).join("")}
        </ul>
      </div>
    </div>

    ${hasPicks ? `
      <!-- 3. Kullanıcının Yazdığı Bitkilerin Olur / Olmaz Analizi -->
      <div class="card">
        <span class="eyebrow">SEÇTİĞİNİZ BİTKİLERİN OLUR / OLMAZ ANALİZİ</span>
        <h3>Aklınızdaki ${h.user_picks.length} Bitki Bahçenizde Yetişir mi?</h3>
        <small class="muted">Uygun çıkanlardan ekmek istediklerinizi <b>"+ Ekilecekler Listeme Ekle"</b> butonuyla aşağıya ekleyin.</small>
        <div class="hobby-verdict-grid">
          ${h.user_picks.map((p) => _renderHobbyPlantCard(p)).join("")}
        </div>
      </div>
    ` : ""}

    <!-- 4. PARSELL'in Kendi Önerileri -->
    <div class="card">
      <div class="card-head-row">
        <div>
          <span class="eyebrow">PARSELL YAPAY ZEKA ÖNERİLERİ</span>
          <h3>Bahçenize En Uygun Sebze, Meyve, Çiçek &amp; Otlar</h3>
          <small class="muted">Kategoriler arasında gezinin ve ekmek istediklerinizi <b>"+ Ekilecekler Listeme Ekle"</b> ile seçin.</small>
        </div>
        <div id="hobby-rec-pills" class="pill-filters"></div>
      </div>
      <div id="hobby-rec-grid" class="hobby-verdict-grid"></div>
    </div>

    <!-- 5. AŞAMA 2 KÖPRÜSÜ: Ekilecekler Listem -> Kişisel Ekim, Eşleştirme & Hava Analizli Bakım Planı -->
    <div class="card hobby-commit-bar" id="hobby-commit-bar">
      <div class="card-head-row" style="margin-bottom:10px">
        <div>
          <span class="step-label">2. AŞAMA · EKİLECEKLERİ KESİNLEŞTİR</span>
          <h3>Ekilecekler Listem (<span id="hobby-final-count">0</span> Bitki Seçili)</h3>
          <small class="muted">Hem kendi listenizden hem PARSELL önerilerinden kesin ekmek istediğiniz ürünleri seçin; ardından hava analizli ekim zamanı, yan yana sulama eşleştirmesi ve tarihli bakım/budama takvimini oluşturalım.</small>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button type="button" class="btn btn-sm btn-outline" onclick="quickPickSuitableHobbyPlants()">Uygun Olanları Hızlı Seç</button>
          <button type="button" class="btn btn-sm btn-outline" onclick="clearFinalHobbyPlants()">Listeyi Temizle</button>
        </div>
      </div>

      <div id="hobby-final-chips" class="selected-chips-tray"></div>

      <div class="hobby-cta-row" style="margin-top:12px;padding-top:12px">
        <label style="font-size:13px;color:var(--muted);display:flex;align-items:center;gap:8px;flex-wrap:wrap">
          Planlama Tarihi:
          <input type="date" id="hobby-plan-start" value="${todayIso}" />
        </label>
        <button type="button" class="btn btn-gold btn-lg" id="btn-build-hobby-plan" disabled onclick="buildHobbyFinalPlan()">
          Seçtiklerim İçin Ekim, Sulama Eşleştirme &amp; Bakım Planı Oluştur →
        </button>
      </div>
    </div>
  `;
  renderHobbyRecSection();
  renderHobbyCommitBar();
}

async function buildHobbyFinalPlan() {
  if (!hobbyData || !hobbyFinalPicks.length) {
    return alert("Lütfen önce yukarıdaki kartlardan ekilecek en az bir bitki seçin.");
  }
  const btn = $("btn-build-hobby-plan");
  btn.disabled = true;
  btn.textContent = "Kişisel Ekim & Bakım Planı Oluşturuluyor…";
  const sec = $("hobby-plan-section");
  sec.classList.remove("hidden");
  sec.innerHTML = `<div class="card">Seçtiğiniz ${hobbyFinalPicks.length} bitki için 16 günlük hava analizi, yan yana sulama bölgesi eşleştirmesi, ideal ekim ayları ve tarihli budama/bakım takvimi hazırlanıyor…</div>`;

  try {
    hobbyPlanData = await api("/api/hobby-plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        lat: hobbyData.lat,
        lon: hobbyData.lon,
        area_m2: hobbyData.area_m2,
        sun_exposure: hobbyData.sun_exposure,
        growing_medium: hobbyData.growing_medium,
        final_plants: hobbyFinalPicks,
        soil_photo: hobbySoilPhoto,
        start_date: ($("hobby-plan-start") && $("hobby-plan-start").value) || undefined,
      }),
    });
    renderHobbyFinalPlan();
    sec.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (e) {
    sec.innerHTML = `<div class="card bad">Ekim ve bakım planı oluşturulamadı: ${e.message}</div>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "Seçtiklerim İçin Ekim, Sulama Eşleştirme & Bakım Planı Oluştur →";
  }
}

function _pwDecClass(dec) {
  if (dec.includes("İPTAL")) return "iptal";
  if (dec.includes("DON")) return "don";
  if (dec.includes("DİNLENDİR") || dec.includes("KONTROL")) return "dinlen";
  return "sula";
}

function renderHobbyFinalPlan() {
  const pl = hobbyPlanData;
  if (!pl) return;
  const sp = pl.space_audit;
  const cmp = pl.companion_audit;
  const zones = pl.zone_groups || [];
  const plans = pl.plant_plans || [];
  const spaceBarW = Math.min(100, sp.utilization_pct || 0);
  const spaceBarCls = sp.status === "over" ? "over" : (sp.status === "tight" ? "tight" : "ok");

  const conflictsHtml = (cmp.conflicts || []).map((cf) => `
    <div class="conflict-card ${cf.severity === "yüksek" ? "high" : "mid"}">
      <b>Zararlı Komşuluk / Ortam Çatışması (${cf.pair}):</b><br>${cf.message}
    </div>`).join("");
  const synergiesHtml = (cmp.synergies || []).map((sy) => `
    <div class="conflict-card synergy">
      <b>Faydalı Kardeş Bitkiler (${sy.pair}):</b><br>${sy.message}
    </div>`).join("");

  $("hobby-plan-section").innerHTML = `
    <!-- A. Kesin Alan Bütçesi -->
    <div class="card">
      <div class="card-head-row" style="margin-bottom:6px">
        <div>
          <span class="step-label">KESİN EKİM PLANI · ALAN BÜTÇESİ (${pl.area_m2} m²)</span>
          <h3 style="margin-top:4px">${sp.headline}</h3>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button type="button" class="btn btn-primary" onclick="openSaveFarmModal('hobi')">Bahçemi Profilime Kaydet</button>
          <button type="button" class="btn btn-gold" onclick="openHobbyPrintReport()">Tek Sayfa PDF Raporu</button>
        </div>
      </div>
      <div class="space-bar-wrap"><div class="space-bar-fill ${spaceBarCls}" style="width:${spaceBarW}%"></div></div>
      <small class="muted">Toplam Alan: ${sp.total_area_m2} m² · Net Ekim Alanı: ${sp.usable_m2} m² · Seçtiğiniz ${plans.length} Bitkinin Minimum İhtiyacı: ${sp.needed_min_m2} m² (%${sp.utilization_pct})</small>
      ${(sp.tips || []).map((t) => `<p style="font-size:13px;margin:6px 0 0;color:var(--muted)">— ${t}</p>`).join("")}
    </div>

    <!-- B. Yan Yana Sulama / Güneş Eşleştirmesi & Kardeş/Zararlı Komşuluk -->
    <div class="card">
      <span class="eyebrow">YAN YANA YERLEŞİM &amp; SULAMA GRUBU EŞLEŞTİRMESİ</span>
      <h3>Hangi Bitkileri Yan Yana Koymalı, Hangilerini Ayırmalısınız?</h3>
      <small class="muted">Aynı miktarda su ve güneş isteyen bitkiler tek sulama hattı / ortak yatak olacak şekilde otomatik gruplandı.</small>
      <div class="zone-grid">
        ${zones.map((z) => `
          <div class="zone-card">
            <h4>${z.title}</h4>
            <div class="zone-pills">${z.plants.map((nm) => `<span class="zone-pill">${nm}</span>`).join("")}</div>
            <small class="muted">${z.why}</small>
          </div>`).join("")}
      </div>
      ${conflictsHtml || synergiesHtml ? `<div style="margin-top:14px">${conflictsHtml}${synergiesHtml}</div>` : `<div class="alert-box info" style="margin-top:12px">Seçtiğiniz kesin listede bilinen zararlı yan yana komşuluk çatışması bulunmuyor.</div>`}
    </div>

    <!-- C. Seçilen Ürünlere Özel 7 Günlük Hava Erken Uyarıları -->
    ${(pl.weather_alerts || []).length ? `
      <div class="card">
        <span class="eyebrow">SEÇİLEN BİTKİLER İÇİN 7 GÜNLÜK HAVA ERKEN UYARISI</span>
        <h3>Önümüzdeki 7 Günde Dikkat Etmeniz Gereken Hava Olayları</h3>
        <div style="margin-top:10px">
          ${pl.weather_alerts.map((a) => `<div class="alert-box ${a.severity === "yüksek" ? "high" : (a.severity === "bilgi" ? "info" : "")}"><b>${a.type} (${a.date}):</b> ${a.text}</div>`).join("")}
        </div>
      </div>
    ` : ""}

    <!-- D. Her Seçilen Ürün İçin Kişisel Ekim Zamanı, Hava Analizli Sulama & Tarihli Bakım/Budama Süreci -->
    <div class="card">
      <span class="eyebrow">ÜRÜN BAZLI EKİM, SULAMA &amp; BUDAMA TAKVİMİ</span>
      <h3>Seçtiğiniz ${plans.length} Bitki İçin Baştan Sona Kişisel Bakım Süreci</h3>
      <small class="muted">Her bitki için 16 günlük gerçek hava analizine göre ne zaman ekileceği, önümüzdeki 7 gün hangi gün sulanıp hangi gün yağış/don nedeniyle atlanacağı ve hafta hafta budama/bağlama/hasat tarihleri çıkarıldı.</small>

      ${plans.map((pp) => {
        const bCls = pp.sow_badge === "yes" ? "v-yes" : (pp.sow_badge === "no" ? "v-no" : "v-conditional");
        const allocLine = pp.allocation
          ? `Önerilen Yerleşim: <b>${pp.allocation.recommended_count} fide/saksı</b> (~${pp.allocation.recommended_m2} m²)`
          : "";
        const g = pp.guide || {};
        return `
          <div class="plan-plant-card">
            <div class="h-plant-head" style="margin-bottom:8px">
              <div>
                <h3 style="margin:0;font-size:18px">${pp.name} <small class="muted" style="font-size:13px;font-weight:500">(${pp.category} · %${pp.score} uyum)</small></h3>
                <small class="muted">Sulama Grubu: <b>${pp.water_group}</b> · İdeal Mevsim: <b>${pp.season_label}</b> ${allocLine ? " · " + allocLine : ""}</small>
              </div>
              <span class="verdict-pill ${bCls}">${pp.sow_status}</span>
            </div>

            <div class="alert-box ${pp.sow_badge === "no" ? "high" : "info"}" style="margin:8px 0">
              <b>Ekim / Dikim Zamanı Kararı:</b> ${pp.sow_advice}
            </div>

            ${pp.weather_strip_note ? `<div class="alert-box ${pp.verdict_code === "no" ? "high" : ""}" style="margin:8px 0;font-size:12.5px">${pp.weather_strip_note}</div>` : ""}

            ${(pp.daily_weather_care || []).length ? `
              <h4 style="margin:12px 0 6px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:var(--gold-light)">Önümüzdeki 7 Gün Hava Analizli Sulama &amp; Koruma Kararı (${pp.name})</h4>
              <div class="plan-weather-strip">
                ${(pp.daily_weather_care || []).map((d) => `
                  <div class="pw-day">
                    <div><b>${d.date.slice(5)}</b> ${weatherSvg(d.icon, true)}</div>
                    <div>${d.tmin}°/${d.tmax}°C</div>
                    <div class="muted">Yağış: ${d.rain_mm} mm</div>
                    <span class="pw-dec ${_pwDecClass(d.decision)}">${d.decision}</span>
                    <div style="font-size:10.5px;color:var(--muted);line-height:1.3">${d.note}</div>
                  </div>`).join("")}
              </div>
            ` : ""}

            ${(pp.care_tasks || []).length ? `
              <h4 style="margin:14px 0 6px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:var(--gold-light)">Tarihli Bakım, Budama, Bağlama &amp; Hasat Süreci</h4>
              <table>
                <tr><th>Tahmini Tarih</th><th>Aşama</th><th>İşlem</th><th>Yapılacak Uygulama</th></tr>
                ${(pp.care_tasks || []).map((t) => `
                  <tr>
                    <td style="white-space:nowrap"><b>${t.date}</b></td>
                    <td style="white-space:nowrap">${t.week}</td>
                    <td><b>${t.kind}</b></td>
                    <td>${t.action}</td>
                  </tr>`).join("")}
              </table>
            ` : ""}

            <details class="h-guide-details" style="margin-top:10px">
              <summary>${pp.name} — 8 Aşamalı Tam Yetiştirme &amp; Doğal Mücadele Rehberi</summary>
              <div class="h-guide-8">
                <div class="g-box"><b>1. Güneş, Gölge &amp; Konum</b>${g.gunes_konum || "-"}</div>
                <div class="g-box"><b>2. Toprak &amp; Saksı Karışımı</b>${g.toprak_saksi || "-"}</div>
                <div class="g-box"><b>3. Ekim / Dikim &amp; Aralık</b>${g.ekim_dikim || "-"}</div>
                <div class="g-box"><b>4. Sulama Programı</b>${g.sulama || "-"}</div>
                <div class="g-box"><b>5. Gübreleme &amp; Besleme</b>${g.gubreleme || "-"}</div>
                <div class="g-box"><b>6. Budama, Destek &amp; Bakım</b>${g.budama_bakim || "-"}</div>
                <div class="g-box"><b>7. Doğal Hastalık / Zararlı Mücadelesi</b>${g.hastalik_zararli || "-"}</div>
                <div class="g-box"><b>8. Hasat / Çiçeklenme Takvimi</b>${g.hasat_ciceklenme || "-"}</div>
              </div>
            </details>
          </div>
        `;
      }).join("")}
    </div>
  `;
}

function openHobbyPrintReport() {
  if (!hobbyData || !hobbyPlanData) return;
  const h = hobbyData;
  const pl = hobbyPlanData;
  const loc = h.location || {};
  const locStr = [loc.city, loc.district, loc.neighborhood].filter(Boolean).join(" / ") || `${h.lat}, ${h.lon}`;
  const zones = pl.zone_groups || [];
  const plans = pl.plant_plans || [];
  const conflicts = (pl.companion_audit && pl.companion_audit.conflicts) || [];
  const synergies = (pl.companion_audit && pl.companion_audit.synergies) || [];

  $("print-content").innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid #166534;padding-bottom:8px;margin-bottom:10px">
      <div><h2 style="margin:0;color:#166534">PARSELL — Hobi Bahçesi Özet Ekim &amp; Bakım Raporu</h2>
      <small>${locStr} · ${h.area_m2} m² · ${h.solar.sun_label} · ${h.solar.medium_label}</small></div>
      <div style="text-align:right;font-size:12px"><b>Tarih:</b> ${new Date().toISOString().slice(0, 10)}<br><b>Toprak/Ortam:</b> ${h.soil.name}</div>
    </div>

    <div style="margin-bottom:10px;font-size:12px">
      <b>Alan Bütçesi:</b> ${pl.space_audit.headline}<br>
      <b>Yan Yana Sulama Bölgeleri:</b> ${zones.map((z) => `${z.title.replace(/^[^\wÇĞİÖŞÜçğıöşü]+/, "")}: <b>${z.plants.join(", ")}</b>`).join(" | ")}
      ${conflicts.length ? `<br><b style="color:#b91c1c">Komşuluk Uyarıları:</b> ${conflicts.map((c) => c.pair).join(" · ")}` : ""}
      ${synergies.length ? `<br><b style="color:#166534">Faydalı Kardeşler:</b> ${synergies.map((s) => s.pair).join(" · ")}` : ""}
    </div>

    <table>
      <tr><th>Bitki</th><th>Durum / Ekim Zamanı</th><th>Önerilen Adet</th><th>Sulama Grubu</th><th>İlk 3 Bakım &amp; Budama Adımı</th></tr>
      ${plans.map((pp) => `
        <tr>
          <td><b>${pp.name}</b><br><small>%${pp.score}</small></td>
          <td><b>${pp.sow_status}</b><br><small>${pp.season_label}</small></td>
          <td>${pp.allocation ? `${pp.allocation.recommended_count} adet (~${pp.allocation.recommended_m2} m²)` : "-"}</td>
          <td><small>${pp.water_group}</small></td>
          <td><small>${(pp.care_tasks || []).slice(0, 3).map((t) => `${t.date} (${t.kind})`).join(" · ") || "-"}</small></td>
        </tr>`).join("")}
    </table>
    <p style="font-size:11px;color:#64748b;margin-top:10px">PARSELL Tarımsal Karar Destek Platformu — Hobi Bahçesi çıktısıdır.</p>
  `;
  $("print-modal").classList.remove("hidden");
}

// ---------------- Parsel Analizi ----------------
async function analyzeParcel() {
  if (polyPoints.length < 3) {
    return alert("Lütfen harita üzerinden tarlanızın köşelerine tıklayarak en az 3 noktalı bir parsel çizin.");
  }
  const btn = $("btn-analyze");
  btn.disabled = true;
  btn.textContent = "Analiz Ediliyor…";
  $("analysis-summary").classList.remove("hidden");
  $("analysis-summary").innerHTML = `<div class="card">Uydu, eğim/rakım, toprak, iklim ve yerel akaryakıt verileri analiz ediliyor…</div>`;
  $("crops-section").classList.add("hidden");
  $("crop-detail-section").classList.add("hidden");
  clearUniversalSearch(true);

  const prodMode = ($("tarla-prod-mode") && $("tarla-prod-mode").value) || "acik_tarla";
  try {
    analysisData = await api("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ polygon: polyPoints, soil_override: soilOverride, soil_photo_label: soilPhotoLabel, production_mode: prodMode }),
    });
    renderAnalysis();
  } catch (e) {
    $("analysis-summary").innerHTML = `<div class="card bad">Analiz sırasında hata oluştu: ${e.message}</div>`;
  } finally {
    btn.disabled = false;
    btn.textContent = "Parseli Analiz Et →";
  }
}

function renderAnalysis() {
  const a = analysisData;
  const locParts = [a.country && a.country_code !== "tr" ? a.country : "", a.location.city, a.location.district, a.location.neighborhood].filter(Boolean);
  const locStr = locParts.join(" / ");
  const terr = a.terrain || {};

  if (a.blocked) {
    $("analysis-summary").innerHTML = `
      <div class="sum-card blocked">
        <div class="sum-title">Arazi Doğrulama Engellendi</div>
        <div class="sum-main bad">${a.land.reason}</div>
        <small class="muted">Konum: ${locStr} · Alan: ${a.area_da} dekar · Rakım: ${terr.elevation_m ?? "-"} m · Eğim: %${terr.slope_pct ?? "-"}<br>Kaynak: ${a.land.source}</small>
      </div>`;
    return;
  }

  const s = a.soil;
  const d = a.diesel_range;
  const g = a.gasoline_range;
  const f = a.fuel || {};
  const isIntl = !f.is_turkey;
  const fuelLine = isIntl && f.local_diesel
    ? `Motorin: ${f.local_diesel.avg} ${f.currency_symbol}/L (~${d.avg} ₺/L)`
    : `Motorin: ${d.avg} ₺/L <small class="muted">(${d.low}–${d.high} ₺)</small>`;
  const gasLine = isIntl && f.local_gasoline
    ? `Benzin: ${f.local_gasoline.avg} ${f.currency_symbol}/L (~${g.avg} ₺/L)`
    : `Benzin: ${g.avg} ₺/L (${g.low}–${g.high} ₺)`;

  const partialWarn = a.land && a.land.has_partial_building
    ? `<div class="alert-box high" style="margin-top:8px"><b>Parsel İçinde Yapı / Bina Tespit Edildi:</b> ${a.land.partial_warning || ""}<br><small>Brüt Çizilen Alan: <b>${a.gross_area_da || a.area_da} dekar</b> · Yapı/Bina Alanı: <b>${a.built_area_da || 0} dekar (%${a.land.built_ratio_pct})</b> · Hesaplanan Net Ekilebilir Alan: <b>${a.area_da} dekar</b></small></div>` : "";
  const slopeWarn = terr.terrain_mode === "orchard_only"
    ? `<div class="alert-box" style="margin-top:8px"><b>Eğimli Yamaç Uyarısı:</b> ${a.land.reason}</div>` : "";

  const fallbackNotes = [];
  if (s && s.is_fallback) fallbackNotes.push("Toprak (SoilGrids erişilemedi — bölgesel ortalama kullanıldı)");
  if (a.climate && a.climate.is_fallback) fallbackNotes.push("İklim (NASA POWER erişilemedi — enlem tahmini kullanıldı)");
  if (terr && terr.live === false) fallbackNotes.push("Rakım/Eğim (Open-Meteo erişilemedi — 500 m varsayıldı)");
  const fallbackWarn = fallbackNotes.length
    ? `<div class="alert-box" style="margin-top:8px"><b>Veri Güveni Uyarısı (Tahmini Yedek Veri):</b> ${fallbackNotes.join(" · ")}. Kesin sonuç için kısa süre sonra tekrar analiz etmeniz veya laboratuvar toprak testiyle doğrulamanız önerilir.</div>` : "";

  const modeBanner = a.production_mode_info
    ? `<div class="alert-box info" style="margin-top:8px"><b>Üretim Yöntemi: ${a.production_mode_info.label}</b> — ${a.production_mode_info.summary}</div>` : "";
  const areaLine = a.land && a.land.has_partial_building
    ? `Net Ekilebilir: <b>${a.area_da} da</b> (Brüt ${a.gross_area_da} da · −${a.built_area_da} da yapı)`
    : `Alan: <b>${a.area_da} dekar</b> (${Math.round(a.area_m2).toLocaleString("tr-TR")} m²)`;

  $("analysis-summary").innerHTML = `
    <div class="summary-grid">
      <div class="sum-card">
        <div class="sum-title">${a.land.has_partial_building ? "Kısmi Yapı Tespiti + Uydu" : "Arazi, Uydu &amp; Eğim Doğrulama"}</div>
        <div class="sum-main ${a.land.has_partial_building ? "" : "good"}">${locStr || a.region}</div>
        <small class="muted">${areaLine} · Sınıf: <b>${a.land.landcover_class || "-"}</b><br>Eğim: <b>%${terr.slope_pct ?? 0}</b> (${terr.terrain_class || "-"})</small>
      </div>
      <div class="sum-card">
        <div class="sum-title">Toprak Analizi ${s.soil_unavailable ? '<span class="badge-muted">Erişilemedi</span>' : (s.is_fallback ? '<span class="badge-muted">Tahmini</span>' : '')}</div>
        <div class="sum-main">${s.soil_unavailable ? "SoilGrids Verisi Alınamadı" : `${s.detailed_class || (s.texture.toUpperCase() + " Toprak")} · pH ${s.ph}`}</div>
        <small class="muted">${s.soil_unavailable ? "Ezber tahmin üretilmedi — yukarıdan toprak fotoğrafı yükleyebilir veya tekrar deneyebilirsiniz." : `Kil: %${s.clay} · Kum: %${s.sand} · Organik: ${s.organic} g/kg<br>${s.source}`}</small>
      </div>
      <div class="sum-card">
        <div class="sum-title">${isIntl ? (f.country || "Ülke") + " Akaryakıt Referansı" : "Canlı Türkiye Akaryakıt"}</div>
        <div class="sum-main">${fuelLine}</div>
        <small class="muted">${gasLine}<br>${f.source || ""}</small>
      </div>
      <div class="sum-card">
        <div class="sum-title">İklim &amp; Rakım Özeti ${a.climate.is_fallback ? '<span class="badge-muted">Tahmini</span>' : ''}</div>
        <div class="sum-main">Rakım: ${a.climate.elevation} m · Kış: ${a.climate.winter_t}°C / Yaz: ${a.climate.summer_t}°C</div>
        <small class="muted">Yıllık Yağış: <b>${a.climate.annual_rain} mm</b> · Ort. Nem: <b>%${a.climate.mean_rh}</b><br>${a.climate.source || ""}</small>
      </div>
    </div>
    ${modeBanner}
    ${partialWarn}
    ${slopeWarn}
    ${fallbackWarn}
  `;

  if (a.fuel) renderFuelCard(a.fuel);
  if (a.location) {
    $("warn-city").value = a.location.city || "";
    $("warn-district").value = a.location.district || "";
    $("warn-neighborhood").value = a.location.neighborhood || "";
  }

  const subEl = $("crops-subtitle");
  if (subEl) {
    subEl.textContent = isIntl
      ? `Yurtdışı parsel tespit edildi (${a.country}). Türkiye'ye özgü coğrafi ürünler hariç tutuldu; maliyetler referans kur & yakıtla tahmini olarak hesaplanır.`
      : `Bir ürüne tıklayarak seçtiğiniz parsele özel şeffaf maliyet/kâr formülünü, hava analizli sulama takvimini ve 7 aşamalı detaylı rehberi açın.`;
  }

  const cats = ["Tümü", ...new Set(a.crops.map((c) => c.category))];
  currentCat = "Tümü";
  showAllCrops = false;
  if ($("btn-toggle-all-crops")) $("btn-toggle-all-crops").textContent = "Uygun Olmayan Ürünleri de Göster";
  $("crop-cat-filters").innerHTML = cats
    .map((c) => `<button class="pill-btn ${c === "Tümü" ? "active" : ""}" onclick="setCropCat('${c}')">${c}</button>`)
    .join("");

  $("crops-section").classList.remove("hidden");
  renderCropsGrid();
  renderEcocrop();
  if (a.crops.length) selectCropObj(a.crops[0]);
}

function toggleAllCrops() {
  showAllCrops = !showAllCrops;
  $("btn-toggle-all-crops").textContent = showAllCrops ? "Sadece Uygun Ürünleri Göster" : "Uygun Olmayan Ürünleri de Göster";
  renderCropsGrid();
}

function setCropCat(cat) {
  currentCat = cat;
  document.querySelectorAll("#crop-cat-filters .pill-btn").forEach((b) => {
    b.classList.toggle("active", b.textContent === cat);
  });
  renderCropsGrid();
}

function _cropCardHtml(c, isUni = false) {
  const sel = selectedCrop && selectedCrop.crop === c.crop ? "selected" : "";
  const noteCls = c.recommended ? "muted" : "bad";
  const onclickExpr = isUni ? `selectUniversalCrop(${universalResults.indexOf(c)})` : `selectCrop('${c.crop.replace(/'/g, "\\'")}')`;
  const chips = c.eco_breakdown
    ? `<div class="eco-chips">${Object.entries(c.eco_breakdown).slice(0, 4).map(([k, v]) => `<span class="eco-chip">${k}: %${v}</span>`).join("")}</div>` : "";
  const legalTag = c.legal_blocked ? `<div class="bad" style="font-size:11px;margin-top:4px">${c.legal_warning || "Yasal/Havza kısıtlaması"}</div>` : "";
  const waterTag = (!c.legal_blocked && c.water_warning) ? `<div style="font-size:11px;margin-top:4px;color:var(--warn)">${c.water_warning}</div>` : "";
  return `
    <div class="crop-card ${sel}" onclick="${onclickExpr}" style="${c.recommended ? "" : "opacity:0.8;border-style:dashed"}">
      <div>
        <div class="crop-card-top">
          <span class="crop-name">${c.crop}</span>
          <span class="crop-cat">${c.category}${c.is_flagship === false ? " · EcoCrop" : ""}</span>
        </div>
        <div class="pct-row">
          <div class="bar"><i style="width:${c.success}%;background:${c.recommended ? "var(--primary)" : "#ef4444"}"></i></div>
          <span>%${c.success}</span>
        </div>
        <div class="${noteCls}" style="font-size:11.5px;margin-top:4px">${c.suitability_note || ""}</div>
        ${legalTag}
        ${waterTag}
        ${chips}
      </div>
      <div class="crop-meta">
        <span>Süre: ${c.grow_days_label}</span>
        <span>${c.yield_per_da_kg.toLocaleString("tr-TR")} kg/da</span>
      </div>
      ${c.planting_season ? `<div style="font-size:11.5px;color:#e8c772;margin-top:2px">Ekim/Dikim: <b>${c.planting_season}</b></div>` : ""}
      <div class="crop-meta">
        <span>Net Kâr (${analysisData.area_da} da):</span>
        <b class="${c.avg_profit >= 0 ? "good" : "bad"}">${tl(c.avg_profit)}</b>
      </div>
      <button class="btn btn-sm btn-outline" type="button">Detaylı Maliyet &amp; Rehber →</button>
    </div>
  `;
}

function renderCropsGrid() {
  let pool = analysisData.crops;
  if (!showAllCrops) {
    const recs = pool.filter((c) => c.recommended);
    pool = recs.length ? recs : pool.slice(0, 6);
  }
  const filtered = pool.filter((c) => currentCat === "Tümü" || c.category === currentCat);
  // Hobi Bahçesi'ndeki gibi her sekmede en uygun 10 ürün göster (Uygun Olmayanları da Göster aktifse tümü görünür)
  const list = showAllCrops ? filtered : filtered.slice(0, 10);
  $("crops-grid").innerHTML = list.length
    ? list.map((c) => _cropCardHtml(c, false)).join("")
    : `<p class="muted" style="grid-column:1/-1">Seçilen üretim yöntemi ve kategoride uygun ürün bulunamadı; yukarıdaki arama çubuğundan 1.718 tür içinde dilediğinizi sorgulayabilirsiniz.</p>`;
}

// ---------------- Evrensel Ürün Arama (1.700+ Tür) ----------------
async function evaluateUniversalCrop() {
  if (!analysisData || analysisData.blocked) {
    return alert("Önce uygun bir tarım parseli çizip analiz edin.");
  }
  const q = ($("crop-universal-search").value || "").trim();
  if (!q) return clearUniversalSearch();
  const box = $("universal-search-results");
  box.classList.remove("hidden");
  $("btn-clear-uni").classList.remove("hidden");
  box.innerHTML = `<p class="muted">"${q}" için 1.700+ ürün veritabanında uygunluk ve maliyet analizi yapılıyor…</p>`;
  try {
    const res = await api("/api/evaluate-crop", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: q,
        soil: analysisData.soil,
        climate: analysisData.climate,
        area_da: analysisData.area_da,
        country_code: analysisData.country_code,
        country: analysisData.country,
        city: (analysisData.location && analysisData.location.city) || analysisData.region || "",
        terrain: analysisData.terrain,
        production_mode: analysisData.production_mode || "acik_tarla",
      }),
    });
    universalResults = res.results || [];
    if (!universalResults.length) {
      box.innerHTML = `<div class="alert-box"><b>"${q}"</b> ile eşleşen ürün bulunamadı. Türkçe veya bilimsel adla tekrar deneyin (ör. Avokado, Enginar, Safran, Kinoa).</div>`;
      return;
    }
    box.innerHTML = `
      <div style="margin-bottom:16px">
        <div style="font-size:13px;color:var(--gold-light);margin-bottom:10px"><b>"${q}"</b> için ${universalResults.length} eşleşen sonuç bulundu (karta tıklayarak tam rehber &amp; maliyet formülünü açın):</div>
        <div class="crops-grid">${universalResults.map((c) => _cropCardHtml(c, true)).join("")}</div>
      </div>
      <hr style="border:0;border-top:1px solid var(--border);margin:14px 0" />
    `;
  } catch (e) {
    box.innerHTML = `<div class="alert-box high">Arama hatası: ${e.message}</div>`;
  }
}

function selectUniversalCrop(idx) {
  if (universalResults[idx]) {
    selectCropObj(universalResults[idx], true);
  }
}

function clearUniversalSearch(silent = false) {
  if (!silent && $("crop-universal-search")) $("crop-universal-search").value = "";
  if ($("btn-clear-uni")) $("btn-clear-uni").classList.add("hidden");
  if ($("universal-search-results")) {
    $("universal-search-results").classList.add("hidden");
    $("universal-search-results").innerHTML = "";
  }
  universalResults = [];
}

function renderEcocrop() {
  const p = analysisData.plants || [];
  if (!p.length) return;
  const sumEl = $("eco-summary-title");
  if (sumEl) {
    sumEl.textContent = `Geniş Bitki Kataloğu (FAO EcoCrop — ${analysisData.eco_total_count || p.length} Türden En Uygun ${p.length})`;
  }
  const cats = [...new Set(p.map((x) => x.category))].sort();
  $("eco-cat").innerHTML = `<option value="">Tüm Kategoriler (${p.length} tür)</option>` + cats.map((c) => `<option>${c}</option>`).join("");
  filterEcocrop();
}

function filterEcocrop() {
  const c = $("eco-cat").value;
  const q = ($("eco-q").value || "").toLowerCase();
  const rows = (analysisData.plants || [])
    .filter((x) => (!c || x.category === c) && (!q || x.name.toLowerCase().includes(q) || x.scientific.toLowerCase().includes(q)))
    .slice(0, 60);
  $("eco-list").innerHTML = `<table><tr><th>Bitki / Çiçek</th><th>Kategori</th><th>Uygunluk</th><th>Not</th><th></th></tr>
    ${rows
      .map(
        (x) => `<tr style="cursor:pointer" onclick="openEcoSpecies('${x.name.replace(/'/g, "\\'")}')">
      <td><b>${x.name}</b>${x.name !== x.scientific ? ` <small class="muted">(${x.scientific})</small>` : ""}</td>
      <td>${x.category}</td><td><b>%${x.success}</b></td>
      <td><small class="muted">${x.perennial ? "Çok yıllık" : "Ekim ayı: " + x.best_start_month}${x.needs_irrigation ? " · Sulama gerekir" : ""}</small></td>
      <td><button type="button" class="btn btn-sm btn-outline">Analiz Et →</button></td>
    </tr>`
      )
      .join("")}
  </table>`;
}

async function openEcoSpecies(name) {
  if (!analysisData) return;
  const existing = (analysisData.crops || []).find((c) => c.crop.toLowerCase() === name.toLowerCase());
  if (existing) {
    selectCropObj(existing);
    $("crop-detail-section").scrollIntoView({ behavior: "smooth" });
    return;
  }
  try {
    const res = await api("/api/evaluate-crop", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: name,
        soil: analysisData.soil,
        climate: analysisData.climate,
        area_da: analysisData.area_da,
        country_code: analysisData.country_code,
        country: analysisData.country,
        city: (analysisData.location && analysisData.location.city) || analysisData.region || "",
        terrain: analysisData.terrain,
        production_mode: analysisData.production_mode || "acik_tarla",
      }),
    });
    if (res.results && res.results.length) {
      selectCropObj(res.results[0]);
      $("crop-detail-section").scrollIntoView({ behavior: "smooth" });
    }
  } catch (e) {
    alert("Ürün detayı alınamadı: " + e.message);
  }
}

// ---------------- Seçilen Ürün Detay Paneli ----------------
function selectCrop(cropName) {
  const found = analysisData.crops.find((c) => c.crop === cropName);
  if (found) selectCropObj(found, true);
}

async function selectCropObj(x, shouldScroll = false) {
  selectedCrop = x;
  if (analysisData) renderCropsGrid();

  const a = analysisData;
  const d = a.diesel_range;
  const chips = x.eco_breakdown
    ? `<div class="eco-chips" style="margin:6px 0 0">${Object.entries(x.eco_breakdown).map(([k, v]) => `<span class="eco-chip">${k}: %${v}</span>`).join("")}</div>` : "";
  const legalBanner = x.legal_warning
    ? `<div class="alert-box ${x.legal_blocked ? "high" : ""}" style="margin-top:10px"><b>Yasal / Havza / Kota Bilgisi:</b> ${x.legal_warning}</div>` : "";
  const waterBanner = x.water_warning
    ? `<div class="alert-box" style="margin-top:8px"><b>Su Altyapısı Notu:</b> ${x.water_warning}</div>` : "";
  const seasonBanner = x.planting_season
    ? `<div class="alert-box ${x.in_planting_window_now ? "info" : ""}" style="margin-top:8px"><b>En Uygun Ekim / Dikim Mevsimi:</b> ${x.planting_season}${x.season_alert ? `<br><small>${x.season_alert}</small>` : " · <small>Şu an ideal ekim/dikim penceresindesiniz.</small>"}</div>` : "";
  const formula = x.profit_formula
    ? `<div class="alert-box info" style="margin-top:10px" id="live-formula-box"><b>Şeffaf Hesap Formülü (Dekar Başı):</b> <span id="live-formula-text">${x.profit_formula}</span><br><small>${x.confidence || ""}</small></div>` : "";

  const sec = $("crop-detail-section");
  sec.classList.remove("hidden");
  sec.innerHTML = `
    <div class="card">
      <div class="card-head-row">
        <div>
          <span class="step-label">ADIM 03 · DETAYLI ANALİZ</span>
          <h2>${x.crop} — Maliyet, Kâr-Zarar ve Yetiştirme Rehberi (${a.area_da} Dekar)</h2>
          <small class="muted">Kategori: ${x.category} · Bölge Uygunluğu: %${x.success} · Birim Referans Fiyat: <b id="hdr-unit-price">${x.unit_price} ₺/kg</b></small>
          ${chips}
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button type="button" class="btn btn-primary" onclick="openSaveFarmModal('tarla')">Tarlamı Profilime Kaydet</button>
          <button type="button" class="btn btn-outline" onclick="jumpToMarketForCrop('${x.crop.replace(/'/g, "\\'")}', '${((a.location && a.location.city) || "").replace(/'/g, "\\'")}')">Pazarda Gör →</button>
          <button class="btn btn-gold" onclick="openPrintReport()">Tek Sayfa PDF Raporu</button>
        </div>
      </div>

      ${legalBanner}
      ${waterBanner}
      ${seasonBanner}
      ${formula}

      <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:flex-end;margin-top:14px;padding:14px 0;border-top:1px solid rgba(255,255,255,.09);border-bottom:1px solid rgba(255,255,255,.09)">
        <label style="font-size:12px;color:var(--muted);display:flex;flex-direction:column;gap:4px">
          Yerel Satış Fiyatın (₺/kg):
          <input type="number" id="edit-unit-price" step="0.5" min="0.5" value="${x.unit_price}" style="width:140px" oninput="recalcCustomEconomics()" />
        </label>
        <label style="font-size:12px;color:var(--muted);display:flex;flex-direction:column;gap:4px">
          Beklenen Verim (kg/dekar):
          <input type="number" id="edit-yield-da" step="10" min="10" value="${x.yield_per_da_kg}" style="width:150px" oninput="recalcCustomEconomics()" />
        </label>
        <small class="muted" style="flex:1;min-width:200px">Bölgendeki güncel hal/tüccar fiyatını veya kendi verim beklentini yazarsan tüm kâr-zarar tablosu ve PDF raporu anında güncellenir.</small>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Tahmini Toplam Ürün</div>
          <div class="kpi-val" id="kpi-total-kg">${x.total_yield_kg.toLocaleString("tr-TR")} kg</div>
          <div class="kpi-sub" id="kpi-total-ton">${x.total_yield_ton} ton (${x.yield_per_da_kg.toLocaleString("tr-TR")} kg/dekar)</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Büyüme / Hasat Süresi</div>
          <div class="kpi-val">${x.grow_days_label}</div>
          <div class="kpi-sub">Haftalık sulama: ${x.water_week ? x.water_week + " kez" : "Yağmura dayalı"}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Toplam Mazot (−3 / +3 ₺)</div>
          <div class="kpi-val">${x.fuel_liters_total} L</div>
          <div class="kpi-sub">${tl(x.fuel_cost.low)} – <b>${tl(x.fuel_cost.avg)}</b> – ${tl(x.fuel_cost.high)}<br>(${d.low} / ${d.avg} / ${d.high} ₺/L)</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">İlaçlama Gereksinimi</div>
          <div class="kpi-val">${x.spray_count} Uygulama</div>
          <div class="kpi-sub">Toplam maliyet: ${tl(x.pesticide_cost_total)}<br>${x.spray_details}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Tahmini Net Kâr / Zarar</div>
          <div class="kpi-val ${x.avg_profit >= 0 ? "good" : "bad"}" id="kpi-net-profit">${tl(x.avg_profit)}</div>
          <div class="kpi-sub" id="kpi-net-range">Aralık (±3₺ mazot): ${tl(x.min_profit)} … ${tl(x.max_profit)}</div>
        </div>
      </div>

      <div class="detail-split">
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px">
            <h3 style="margin:0">Maliyet &amp; Gelir Dağılımı (${a.area_da} Dekar)</h3>
            <div style="display:flex;gap:6px;flex-wrap:wrap">
              <button type="button" class="btn btn-sm btn-outline" onclick="applyCostPreset('family')">Aile İşçiliği (0 ₺)</button>
              <button type="button" class="btn btn-sm btn-outline" onclick="applyCostPreset('own_water')">Kendi Kuyum (%50)</button>
            </div>
          </div>
          <small class="muted" style="display:block;margin-bottom:6px">Tüm dekar başı gider kalemleri kendi işletmene göre düzenlenebilir — değiştirdiğin anda toplam maliyet ve net kâr güncellenir.</small>
          <table>
            <tr><th>Kalem</th><th>Dekar Başı (Düzenlenebilir)</th><th>Toplam (${a.area_da} da)</th></tr>
            <tr><td>Tohum / Fide</td><td><input type="number" id="c-seed" min="0" step="100" value="${x.cost_per_da.tohum_fide}" style="width:105px" oninput="recalcCustomEconomics()" /> ₺</td><td id="t-seed">${tl(x.cost_per_da.tohum_fide * a.area_da)}</td></tr>
            <tr><td>Gübre / Besin</td><td><input type="number" id="c-fert" min="0" step="100" value="${x.cost_per_da.gübre}" style="width:105px" oninput="recalcCustomEconomics()" /> ₺</td><td id="t-fert">${tl(x.cost_per_da.gübre * a.area_da)}</td></tr>
            <tr><td>Sulama / Enerji</td><td><input type="number" id="c-irrig" min="0" step="100" value="${x.cost_per_da.sulama}" style="width:105px" oninput="recalcCustomEconomics()" /> ₺</td><td id="t-irrig">${tl(x.cost_per_da.sulama * a.area_da)}</td></tr>
            <tr><td>İlaçlama (${x.spray_count}x)</td><td><input type="number" id="c-pest" min="0" step="100" value="${x.cost_per_da.ilaçlama}" style="width:105px" oninput="recalcCustomEconomics()" /> ₺</td><td id="t-pest">${tl(x.pesticide_cost_total)}</td></tr>
            <tr><td>İşçilik</td><td><input type="number" id="c-labor" min="0" step="100" value="${x.cost_per_da.işçilik}" style="width:105px" oninput="recalcCustomEconomics()" /> ₺</td><td id="t-labor">${tl(x.cost_per_da.işçilik * a.area_da)}</td></tr>
            <tr><td>Mazot (<input type="number" id="c-fuel-l" min="0" step="0.5" value="${x.fuel_liters_per_da}" style="width:62px" oninput="recalcCustomEconomics()" /> L/da)</td><td id="t-fuel-da">${tl(x.cost_per_da.mazot)}</td><td id="t-fuel-tot">${tl(x.fuel_cost.avg)} <small class="muted">(${tl(x.fuel_cost.low)}–${tl(x.fuel_cost.high)})</small></td></tr>
            <tr><td>Diğer / Sera / Amortisman</td><td><input type="number" id="c-other" min="0" step="100" value="${x.cost_per_da.diğer}" style="width:105px" oninput="recalcCustomEconomics()" /> ₺</td><td id="t-other">${tl(x.cost_per_da.diğer * a.area_da)}</td></tr>
            <tr><th>Toplam Maliyet</th><th id="tbl-cost-da">${tl(x.cost_per_da.toplam)}</th><th id="tbl-cost-tot">${tl(x.total_cost.avg)}</th></tr>
            <tr><th>Tahmini Brüt Gelir</th><th id="tbl-inc-da">${tl(x.income / a.area_da)}</th><th id="tbl-inc-tot">${tl(x.income)}</th></tr>
            <tr><th>Tahmini Net Kâr</th><th id="tbl-net-da">${tl(x.avg_profit / a.area_da)}</th><th id="tbl-net-tot" class="${x.avg_profit >= 0 ? "good" : "bad"}">${tl(x.avg_profit)}</th></tr>
          </table>

          <div style="margin-top:12px;background:var(--surface-alt);border:1px solid var(--border);padding:12px;border-radius:12px">
            <label style="font-size:13px;font-weight:600">Ölçek Simülatörü: <b id="sim-da">${a.area_da}</b> dekar için net kâr</label>
            <input type="range" min="1" max="200" step="1" value="${Math.max(1, Math.round(a.area_da))}" style="width:100%" oninput="runScaleSim(this.value)" />
            <div id="sim-out" style="font-size:13px;margin-top:4px"></div>
          </div>
        </div>

        <div>
          <h3>Baştan Sona ${x.crop} Yetiştirme Rehberi</h3>
          <div class="guide-grid">
            <div class="guide-step"><b>01 · Toprak Hazırlığı</b>${x.guide.toprak_hazirligi}</div>
            <div class="guide-step"><b>02 · Ekim / Dikim</b>${x.guide.ekim_dikim}</div>
            <div class="guide-step"><b>03 · Sulama Programı</b>${x.guide.sulama_programi}</div>
            <div class="guide-step"><b>04 · Gübreleme</b>${x.guide.gubreleme}</div>
            <div class="guide-step"><b>05 · Budama &amp; Bağlama</b>${x.guide.budama_baglama}</div>
            <div class="guide-step"><b>06 · İlaçlama Programı</b>${x.guide.ilaclama_programi}</div>
            <div class="guide-step"><b>07 · Hasat Zamanı</b>${x.guide.hasat}</div>
          </div>
        </div>
      </div>

      <div style="border-top:1px solid var(--border);padding-top:18px;margin-top:6px">
        <div class="card-head-row">
          <h3>Canlı Hava Analizli Sulama ve Tarihli Bakım Takvimi</h3>
          <div class="row-inline">
            <label style="font-size:13px">Ekim/Başlangıç: <input type="date" id="cal-start" value="${x.recommended_start_date || new Date().toISOString().slice(0, 10)}" /></label>
            <button class="btn btn-sm btn-primary" onclick="loadCareCalendar()">Takvimi Güncelle</button>
          </div>
        </div>
        <div id="crop-calendar-box">Takvim yükleniyor…</div>
      </div>
    </div>
  `;
  runScaleSim(a.area_da);
  loadCareCalendar();
  if (shouldScroll) {
    sec.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

function applyCostPreset(kind) {
  if (kind === "family" && $("c-labor")) $("c-labor").value = 0;
  if (kind === "own_water" && $("c-irrig")) $("c-irrig").value = Math.round((Number($("c-irrig").value) || 0) * 0.5);
  recalcCustomEconomics();
}

function recalcCustomEconomics() {
  if (!selectedCrop || !analysisData) return;
  const price = Math.max(0.1, Number($("edit-unit-price").value) || 0);
  const yDa = Math.max(1, Number($("edit-yield-da").value) || 0);
  const da = analysisData.area_da;
  const d = analysisData.diesel_range;
  const x = selectedCrop;

  const seed = Math.max(0, Number($("c-seed") ? $("c-seed").value : x.cost_per_da.tohum_fide) || 0);
  const fert = Math.max(0, Number($("c-fert") ? $("c-fert").value : x.cost_per_da.gübre) || 0);
  const irrig = Math.max(0, Number($("c-irrig") ? $("c-irrig").value : x.cost_per_da.sulama) || 0);
  const pest = Math.max(0, Number($("c-pest") ? $("c-pest").value : x.cost_per_da.ilaçlama) || 0);
  const labor = Math.max(0, Number($("c-labor") ? $("c-labor").value : x.cost_per_da.işçilik) || 0);
  const other = Math.max(0, Number($("c-other") ? $("c-other").value : x.cost_per_da.diğer) || 0);
  const fuelL = Math.max(0, Number($("c-fuel-l") ? $("c-fuel-l").value : x.fuel_liters_per_da) || 0);

  const fuelDaAvg = Math.round(fuelL * d.avg);
  const fuelDaLow = Math.round(fuelL * d.low);
  const fuelDaHigh = Math.round(fuelL * d.high);
  const nonFuelDa = seed + fert + irrig + pest + labor + other;
  const costDaAvg = nonFuelDa + fuelDaAvg;
  const costDaLow = nonFuelDa + fuelDaLow;
  const costDaHigh = nonFuelDa + fuelDaHigh;

  x.fuel_liters_per_da = fuelL;
  x.fuel_liters_total = +(fuelL * da).toFixed(1);
  x.fuel_cost = { low: Math.round(fuelDaLow * da), avg: Math.round(fuelDaAvg * da), high: Math.round(fuelDaHigh * da) };
  x.pesticide_cost_total = Math.round(pest * da);
  x.cost_per_da = { tohum_fide: seed, gübre: fert, sulama: irrig, ilaçlama: pest, işçilik: labor, mazot: fuelDaAvg, diğer: other, toplam: Math.round(costDaAvg) };
  x.total_cost = { low: Math.round(costDaLow * da), avg: Math.round(costDaAvg * da), high: Math.round(costDaHigh * da) };

  x.unit_price = price;
  x.yield_per_da_kg = Math.round(yDa);
  x.total_yield_kg = Math.round(yDa * da);
  x.total_yield_ton = +(x.total_yield_kg / 1000).toFixed(2);

  const incDa = Math.round(yDa * price);
  x.income = Math.round(incDa * da);
  x.avg_profit = Math.round(x.income - x.total_cost.avg);
  x.min_profit = Math.round(x.income - x.total_cost.high);
  x.max_profit = Math.round(x.income - x.total_cost.low);
  x.profit = x.avg_profit;
  x.profit_formula = `(${x.yield_per_da_kg.toLocaleString("tr-TR")} kg/da × ${price} ₺/kg) − ${Math.round(costDaAvg).toLocaleString("tr-TR")} ₺/da maliyet = ${(incDa - Math.round(costDaAvg)).toLocaleString("tr-TR")} ₺/da`;

  if ($("t-seed")) $("t-seed").textContent = tl(seed * da);
  if ($("t-fert")) $("t-fert").textContent = tl(fert * da);
  if ($("t-irrig")) $("t-irrig").textContent = tl(irrig * da);
  if ($("t-pest")) $("t-pest").textContent = tl(pest * da);
  if ($("t-labor")) $("t-labor").textContent = tl(labor * da);
  if ($("t-other")) $("t-other").textContent = tl(other * da);
  if ($("t-fuel-da")) $("t-fuel-da").textContent = tl(fuelDaAvg);
  if ($("t-fuel-tot")) $("t-fuel-tot").innerHTML = `${tl(x.fuel_cost.avg)} <small class="muted">(${tl(x.fuel_cost.low)}–${tl(x.fuel_cost.high)})</small>`;
  if ($("tbl-cost-da")) $("tbl-cost-da").textContent = tl(costDaAvg);
  if ($("tbl-cost-tot")) $("tbl-cost-tot").textContent = tl(x.total_cost.avg);

  if ($("hdr-unit-price")) $("hdr-unit-price").textContent = `${price} ₺/kg`;
  if ($("live-formula-text")) $("live-formula-text").textContent = x.profit_formula;
  if ($("kpi-total-kg")) $("kpi-total-kg").textContent = `${x.total_yield_kg.toLocaleString("tr-TR")} kg`;
  if ($("kpi-total-ton")) $("kpi-total-ton").textContent = `${x.total_yield_ton} ton (${x.yield_per_da_kg.toLocaleString("tr-TR")} kg/dekar)`;
  if ($("kpi-net-profit")) {
    $("kpi-net-profit").textContent = tl(x.avg_profit);
    $("kpi-net-profit").className = `kpi-val ${x.avg_profit >= 0 ? "good" : "bad"}`;
  }
  if ($("kpi-net-range")) $("kpi-net-range").textContent = `Aralık (±3₺ mazot): ${tl(x.min_profit)} … ${tl(x.max_profit)}`;
  if ($("tbl-inc-da")) $("tbl-inc-da").textContent = tl(incDa);
  if ($("tbl-inc-tot")) $("tbl-inc-tot").textContent = tl(x.income);
  if ($("tbl-net-da")) $("tbl-net-da").textContent = tl(x.avg_profit / da);
  if ($("tbl-net-tot")) {
    $("tbl-net-tot").textContent = tl(x.avg_profit);
    $("tbl-net-tot").className = x.avg_profit >= 0 ? "good" : "bad";
  }
  runScaleSim($("sim-da") ? Number($("sim-da").textContent) : da);
}

function runScaleSim(da) {
  const v = Number(da);
  $("sim-da").textContent = v;
  const x = selectedCrop;
  const perDaCost = x.total_cost.avg / analysisData.area_da;
  const perDaInc = x.income / analysisData.area_da;
  const net = (perDaInc - perDaCost) * v;
  const fuelL = (x.fuel_liters_per_da * v).toFixed(0);
  $("sim-out").innerHTML = `Maliyet: <b>${tl(perDaCost * v)}</b> · Gelir: <b>${tl(perDaInc * v)}</b> · Net: <b class="${net >= 0 ? "good" : "bad"}">${tl(net)}</b> · Mazot: <b>${fuelL} L</b>`;
}

function _decisionBadge(dec) {
  if (dec === "İPTAL") return `<span class="dec-badge dec-cancel">İPTAL</span>`;
  if (dec === "ARTIR") return `<span class="dec-badge dec-boost">ARTIR</span>`;
  if (dec === "DİKKAT") return `<span class="dec-badge dec-warn">DİKKAT</span>`;
  if (dec === "YAĞMURA DAYALI" || dec === "OTOMASYON") return `<span class="dec-badge dec-rain">${dec}</span>`;
  return `<span class="dec-badge dec-ok">UYGUN</span>`;
}

async function loadCareCalendar() {
  if (!selectedCrop || !analysisData) return;
  const start = $("cal-start").value || new Date().toISOString().slice(0, 10);
  const pmode = analysisData.production_mode || "acik_tarla";
  try {
    const cal = await api(`/api/calendar?crop=${encodeURIComponent(selectedCrop.crop)}&lat=${analysisData.lat}&lon=${analysisData.lon}&start=${start}&production_mode=${encodeURIComponent(pmode)}`);
    const dw = cal.daily_weather_irrigation || [];
    $("crop-calendar-box").innerHTML = `
      <div class="alert-box info"><b>Canlı Hava Özeti:</b> ${cal.weather_summary || cal.note}</div>
      <div class="detail-split" style="margin-top:12px">
        <div>
          <h4>Fenolojik Bakım Takvimi</h4>
          <table><tr><th>Tarih</th><th>Tür</th><th>İşlem</th></tr>
            ${cal.tasks.map((t) => `<tr><td>${t.date}</td><td><b>${t.kind}</b></td><td>${t.task}</td></tr>`).join("")}
          </table>
        </div>
        <div>
          <h4>7 Günlük Gerçek Hava Analizli Sulama Kararı</h4>
          <table><tr><th>Gün</th><th>Hava / Yağış / ET0</th><th>Karar</th><th>Gerekçe</th></tr>
            ${dw.map((d) => `<tr>
              <td style="white-space:nowrap"><b>${d.date.slice(5)}</b></td>
              <td>${weatherSvg(d.icon, true)} ${d.tmin}°/${d.tmax}°C<br><small class="muted">Yağış: ${d.rain_mm}mm (%${d.rain_prob}) · ET0: ${d.et0_mm}mm · ${d.wind_kmh}km/s</small></td>
              <td>${_decisionBadge(d.decision)}</td>
              <td><small>${d.reason}</small></td>
            </tr>`).join("") || "<tr><td colspan='4'>Canlı hava verisi alınamadı.</td></tr>"}
          </table>
        </div>
      </div>
    `;
  } catch (e) {
    $("crop-calendar-box").innerHTML = `<span class="bad">Takvim alınamadı: ${e.message}</span>`;
  }
}

// ---------------- Sekme 3: Erken Uyarı & İklim Analizi ----------------
async function loadWarningsFromInput() {
  const city = $("warn-city").value.trim();
  if (!city) return alert("Lütfen en az bir şehir veya bölge adı yazın (örn. Isparta, Tuscany).");
  const dist = $("warn-district").value.trim();
  const nb = $("warn-neighborhood").value.trim();
  const params = new URLSearchParams({ city });
  if (dist) params.set("district", dist);
  if (nb) params.set("neighborhood", nb);
  await fetchAndRenderWarnings(`/api/warnings?${params.toString()}`);
}

async function fetchAndRenderWarnings(url) {
  $("weather-grid").innerHTML = "7 günlük hava durumu analizi yükleniyor…";
  $("news-list").innerHTML = "Bölgesel tarım haberleri filtrelenerek taranıyor…";
  if ($("outlook-30d-box")) $("outlook-30d-box").innerHTML = "30 günlük görünüm hesaplanıyor…";
  if ($("historical-climate-box")) $("historical-climate-box").innerHTML = "Çok yıllık iklim analizi yükleniyor…";
  try {
    const w = await api(url);
    $("warn-location-banner").innerHTML = `Analiz edilen bölge: <b>${w.location_label}</b> (${Number(w.lat).toFixed(3)}, ${Number(w.lon).toFixed(3)})`;
    if (w.fuel) renderFuelCard(w.fuel);

    const days = (w.forecast && w.forecast.days) || [];
    $("weather-grid").innerHTML = days.length
      ? days
          .map(
            (d) => `
          <div class="w-card">
            <div><b>${d.date.slice(5)}</b></div>
            <div class="w-icon">${weatherSvg(d.icon)}</div>
            <div style="font-size:12px;color:rgba(226,236,229,.84)">${d.desc}</div>
            <div class="w-temp">${d.tmin}° / ${d.tmax}°C</div>
            <small class="muted">Yağış: ${d.rain_mm} mm (%${d.rain_prob})<br>Rüzgâr: ${d.wind_kmh} km/sa<br>${d.irrig_advice}</small>
          </div>`
          )
          .join("")
      : `<p class="muted">Canlı hava tahmini alınamadı.</p>`;

    const wAlerts = w.weather_alerts || [];
    $("weather-alerts-list").innerHTML = wAlerts.length
      ? wAlerts.map((a) => `<div class="alert-box ${a.severity === "yüksek" ? "high" : ""}"><b>${a.type}:</b> ${a.text}</div>`).join("")
      : `<div class="alert-box info">Önümüzdeki 7 günde aşırı don, sel veya fırtına riski tespit edilmedi.</div>`;

    // 30 günlük görünüm
    const o30 = w.outlook_30d || {};
    if ($("outlook-30d-box")) {
      $("outlook-30d-box").innerHTML = `
        <p style="font-size:13.5px;margin-top:0">${o30.summary || "Veri bulunamadı."}</p>
        <div class="outlook-kpi-row">
          <div class="outlook-kpi"><b>${o30.mean_temp_16 ?? "-"}°C</b><span>16 Gün Ort.</span></div>
          <div class="outlook-kpi"><b>${o30.rain_total_16 ?? 0} mm</b><span>16 Gün Yağış</span></div>
          <div class="outlook-kpi"><b>${o30.frost_days ?? 0} gün</b><span>Don Riski (≤2°C)</span></div>
          <div class="outlook-kpi"><b>${o30.rainy_days ?? 0} gün</b><span>Yağışlı Gün</span></div>
        </div>
        <small class="muted">Ay normali: ${o30.month_normal_temp ?? "-"}°C · Aylık ort. yağış: ${o30.month_normal_rain ?? "-"} mm</small>
      `;
    }

    // Çok yıllık geçmiş iklim (10 yıllık günlük arşiv + 4 mevsim + ekstrem olaylar + saf iklim 5 ürün)
    const hc = w.historical_climate || {};
    const ext = hc.extremes || {};
    if ($("hist-period-badge")) {
      $("hist-period-badge").textContent = hc.period_label || "10 Yıllık İklim Arşivi";
      $("hist-period-badge").className = hc.archive_live ? "badge-live" : "badge-muted";
    }
    if ($("historical-climate-box")) {
      const fStr = (hc.frost_months && hc.frost_months.length) ? hc.frost_months.join(", ") : "Belirgin don ayı yok";
      const dStr = (hc.dry_months && hc.dry_months.length) ? hc.dry_months.join(", ") : "Belirgin kurak ay yok";
      const driest = ext.driest_year ? `${ext.driest_year.year} (${ext.driest_year.rain_mm} mm)` : "-";
      const wettest = ext.wettest_year ? `${ext.wettest_year.year} (${ext.wettest_year.rain_mm} mm)` : "-";
      const seasonsHtml = (hc.seasons || []).map((s) => `
        <div class="season-col">
          <div class="season-col-head"><b>${s.season}</b><small>${s.months}</small></div>
          <div class="season-temp-big">${s.avg_t}°C</div>
          <div class="season-metrics">
            Yağış Ort.: <b>${s.avg_rain} mm</b><br>
            10 Yıl Uçlar: <b>${s.min_record}°C</b> / <b>${s.max_record}°C</b><br>
            ${s.season === "Yaz" ? `≥35°C Sıcak Gün: <b>${s.hot_days_yr} gün/yıl</b>` : `≤0°C Don Günü: <b>${s.frost_days_yr} gün/yıl</b>`}
          </div>
          <p class="season-note">${s.note}</p>
        </div>`).join("");

      const groupsHtml = (hc.climate_crop_groups || []).map((g) => `
        <span class="clim-group-chip">${g.category} · %${g.score}</span>
      `).join("");

      const top5Html = (hc.climate_only_crops || []).map((c) => `
        <div class="clim-top5-card">
          <div class="clim-top5-top">
            <span class="crop-cat">${c.category}</span>
            <span class="clim-top5-score">%${c.climate_score}</span>
          </div>
          <h4>${c.crop}</h4>
          <small style="color:rgba(226,236,229,.84)">${c.climate_reason}</small>
          <small>Süre: ${c.grow_days}</small>
        </div>`).join("");

      const narHtml = (hc.narrative || []).map((line) => `<li>${line}</li>`).join("");

      $("historical-climate-box").innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
          <div>
            <span class="badge-live">${hc.climate_class || "İklim Özeti"}</span>
            ${hc.elevation_m != null ? `<span class="badge-muted" style="margin-left:6px">Rakım: ${hc.elevation_m} m</span>` : ""}
          </div>
          <small class="muted">Don ayları: <b>${fStr}</b> · Kurak aylar (&lt;25 mm): <b>${dStr}</b></small>
        </div>

        <div class="hist-kpi-strip">
          <div class="hist-kpi">
            <span class="hk-lbl">Yıllık Ort.</span>
            <span class="hk-val">${hc.mean_t ?? "-"}°C</span>
            <span class="hk-sub">Kış ${hc.winter_t}° / Yaz ${hc.summer_t}°</span>
          </div>
          <div class="hist-kpi">
            <span class="hk-lbl">10 Yıl En Soğuk</span>
            <span class="hk-val">${ext.record_min_t ?? "-"}°C</span>
            <span class="hk-sub">${ext.record_min_date || "-"}</span>
          </div>
          <div class="hist-kpi">
            <span class="hk-lbl">10 Yıl En Sıcak</span>
            <span class="hk-val">${ext.record_max_t ?? "-"}°C</span>
            <span class="hk-sub">${ext.record_max_date || "-"}</span>
          </div>
          <div class="hist-kpi">
            <span class="hk-lbl">Yıllık Yağış</span>
            <span class="hk-val">${hc.annual_rain ?? "-"} mm</span>
            <span class="hk-sub">Kurak: ${driest}</span>
          </div>
          <div class="hist-kpi">
            <span class="hk-lbl">Geç Bahar Donu</span>
            <span class="hk-val">${ext.late_frost_years ?? 0} / ${ext.years_analyzed || 10} Yıl</span>
            <span class="hk-sub">Nis–May ≤0°C (${ext.late_frost_days_total ?? 0} gün)</span>
          </div>
          <div class="hist-kpi">
            <span class="hk-lbl">Sıcak &amp; Sağanak</span>
            <span class="hk-val">${ext.heat_days_per_year ?? 0} gün</span>
            <span class="hk-sub">≥35°C/yıl · Max yağış: ${ext.max_daily_rain_mm ?? 0} mm</span>
          </div>
        </div>

        <div class="alert-box info" style="margin-bottom:16px">
          <b>5 Yıllık İklim Değişimi ve Uç Yıllar:</b> ${ext.trend_summary || "-"}
          ${ext.driest_year && ext.wettest_year ? `<br><small>Son 10 yılda en kurak yıl: <b>${driest}</b> · En yağışlı yıl: <b>${wettest}</b> · Şiddetli yağış günü (≥25 mm/gün): <b>${ext.heavy_rain_days_10y ?? 0} gün</b></small>` : ""}
        </div>

        <span class="step-label">4 MEVSİM DETAYLI İKLİM REJİMİ</span>
        <div class="season-grid">${seasonsHtml}</div>

        ${narHtml ? `
          <span class="step-label">BÖLGESEL İKLİM DEĞERLENDİRMESİ VE KRİTİK UYARILAR</span>
          <ul class="brief-list" style="margin-bottom:6px">${narHtml}</ul>
        ` : ""}

        <div class="clim-crops-section">
          <div class="card-head-row" style="margin-bottom:8px">
            <div>
              <span class="step-label">YALNIZCA İKLİM VE HAVA VERİSİNE GÖRE (TOPRAK BAĞIMSIZ)</span>
              <h4 style="margin:2px 0 4px;font-size:17px;color:#fff">Bu İklime En Uyumlu Ürün Grupları ve Öne Çıkan 5 Ürün</h4>
            </div>
            <button type="button" class="btn btn-sm btn-outline" onclick="switchTab('uretim')">Toprakla Birlikte Hibrit Analiz Yap →</button>
          </div>
          <div class="clim-groups-row">${groupsHtml}</div>
          <div class="clim-top5-grid">${top5Html}</div>
          <p class="muted" style="font-size:12px;margin:12px 0 4px">${hc.climate_only_disclaimer || ""}</p>
          <small class="muted">Veri Kaynağı: ${hc.source || ""}</small>
        </div>
      `;
    }

    $("news-source-badge").textContent = w.news_live ? "CANLI · YÜKSEK ETKİLİ" : "ÇEVRİMDIŞI YEDEK";
    $("news-source-badge").className = w.news_live ? "badge-live" : "badge-muted";

    window._warnNewsChannels = w.news_channels || {
      regional_events: w.news || [],
      market_news: [],
      support_news: [],
    };
    switchNewsChannel(window._activeNewsChannel || "regional_events");
  } catch (e) {
    $("news-list").innerHTML = `<div class="alert-box high">Uyarılar alınamadı: ${e.message}</div>`;
  }
}

function switchNewsChannel(channelKey) {
  window._activeNewsChannel = channelKey || "regional_events";
  if ($("ntab-regional")) $("ntab-regional").classList.toggle("active", window._activeNewsChannel === "regional_events");
  if ($("ntab-market")) $("ntab-market").classList.toggle("active", window._activeNewsChannel === "market_news");
  if ($("ntab-support")) $("ntab-support").classList.toggle("active", window._activeNewsChannel === "support_news");

  const channels = window._warnNewsChannels || {};
  const list = channels[window._activeNewsChannel] || [];
  const emptyNotes = {
    regional_events: "Bu bölge için son yıllara ait yüksek etkili zirai don, tarla yangını, dolu veya zararlı afeti kaydı tespit edilmedi.",
    market_news: "Seçili bölge ve ulusal gündemde öne çıkan fiyat/pazar krizi haberi şu an bulunamadı.",
    support_news: "Güncel tarımsal destekleme veya hibe duyurusu şu an çekilemedi.",
  };

  $("news-list").innerHTML = list.length
    ? list
        .map((n) => {
          const cls = n.severity === "yüksek" ? "risk-high" : (n.severity === "orta" ? "risk-med" : "risk-info");
          const titleEl = n.link
            ? `<a class="news-title" href="${n.link}" target="_blank" rel="noopener">${n.title}</a>`
            : `<span class="news-title">${n.title}</span>`;
          const scopeEl = n.scope ? `<span class="news-scope-tag">${n.scope}</span>` : "";
          return `
            <div class="news-item">
              <div>
                ${scopeEl}${titleEl}
                <div><small class="muted">Kaynak: <b>${n.publisher}</b> ${n.pub_date ? "· " + n.pub_date : ""}</small></div>
              </div>
              <span class="risk-tag ${cls}">${n.risk_type}</span>
            </div>`;
        })
        .join("")
    : `<div class="alert-box info">${emptyNotes[window._activeNewsChannel] || "Kayıt bulunamadı."}</div>`;
}

// ---------------- Sekme 4: Pazar Yeri (Alım & Satılık + Teklif/Mesaj) ----------------
function setMarketTypeFilter(t) {
  marketTypeFilter = t || "";
  if ($("mfilter-all")) $("mfilter-all").classList.toggle("active", marketTypeFilter === "");
  if ($("mfilter-alim")) $("mfilter-alim").classList.toggle("active", marketTypeFilter === "alim");
  if ($("mfilter-satis")) $("mfilter-satis").classList.toggle("active", marketTypeFilter === "satis");
  loadMarket();
}

function onMarketTypeSelect() {
  const tp = ($("m-type") && $("m-type").value) || "alim";
  if ($("m-kind")) {
    $("m-kind").value = tp === "satis" ? "üretici" : "hal";
  }
}

function syncMarketFormIdentity() {
  const note = $("market-form-auth-note");
  if (currentUser) {
    if (note) note.innerHTML = `Giriş yapıldı: <b>${currentUser.name}</b> (${currentUser.phone}) — dilediğiniz alım veya satılık ilanı hemen yayınlayabilirsiniz.`;
    if ($("m-buyer") && !$("m-buyer").value.trim()) $("m-buyer").value = currentUser.name;
    if ($("m-contact") && !$("m-contact").value.trim()) $("m-contact").value = currentUser.phone;
  } else if (note) {
    note.textContent = "İlan yayınlamak için hesabınızla giriş yapmanız yeterlidir (Ad Soyad, Telefon, Şifre).";
  }
}

function jumpToMarketForCrop(cropName, cityName, prefillSell = false, qtyKg = 0) {
  switchTab("satis");
  if ($("market-filter-crop")) $("market-filter-crop").value = cropName || "";
  if ($("market-filter-city")) $("market-filter-city").value = "";
  setMarketTypeFilter(prefillSell ? "alim" : "");
  if (prefillSell) {
    if ($("m-type")) $("m-type").value = "satis";
    onMarketTypeSelect();
    if ($("m-crop")) $("m-crop").value = cropName || "";
    if ($("m-city") && cityName) $("m-city").value = cityName;
    if ($("m-qty") && qtyKg > 0) $("m-qty").value = Math.round(qtyKg);
  }
}

async function loadMarket() {
  const crop = $("market-filter-crop") ? $("market-filter-crop").value.trim() : "";
  const city = $("market-filter-city") ? $("market-filter-city").value.trim() : "";
  const p = new URLSearchParams();
  if (crop) p.set("crop", crop);
  if (city) p.set("city", city);
  if (marketTypeFilter) p.set("listing_type", marketTypeFilter);
  try {
    const rows = await api("/api/market?" + p.toString());
    marketCache = rows || [];
    $("market-list").innerHTML = marketCache.length
      ? marketCache
          .map((r) => {
            const isSatis = r.listing_type === "satis";
            const tagCls = isSatis ? "ltype-satis" : "ltype-alim";
            const tagTxt = isSatis ? "SATILIK HASAT" : "ALIM TALEBİ";
            const actionBtn = r.is_mine
              ? `<button type="button" class="btn btn-sm btn-outline" onclick="removeMyListing(${r.id})">İlanı Kaldır</button>`
              : `<button type="button" class="btn btn-sm btn-gold" onclick="openOfferModal(${r.id})">Teklif / Mesaj Gönder</button>`;
            return `
              <div class="market-card-item">
                <div style="flex:1;min-width:240px">
                  <div style="margin-bottom:5px">
                    <span class="ltype-tag ${tagCls}">${tagTxt}</span>
                    <b style="font-size:16px;color:#fff">${r.crop}</b>
                    <span class="muted" style="font-size:12.5px"> · ${Number(r.qty_kg).toLocaleString("tr-TR")} kg · ${r.city}</span>
                  </div>
                  <div style="font-size:13px;color:rgba(226,236,229,.84)">
                    <b>${r.buyer}</b> <span class="muted">(${r.kind}${r.demo ? " · örnek ilan" : ""}) · İletişim: ${r.contact}</span>
                  </div>
                  ${r.description ? `<p class="muted" style="font-size:12.5px;margin:5px 0 0">${r.description}</p>` : ""}
                </div>
                <div style="text-align:right;display:flex;flex-direction:column;align-items:flex-end;gap:6px">
                  <div style="font-family:'Instrument Serif',Georgia,serif;font-size:28px;line-height:1;color:var(--gold-light)">${r.price} ₺<span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:12px;color:var(--muted)">/kg</span></div>
                  <div style="display:flex;gap:8px;align-items:center">
                    ${r.offer_count > 0 ? `<small class="muted">${r.offer_count} teklif</small>` : ""}
                    ${actionBtn}
                  </div>
                </div>
              </div>`;
          })
          .join("")
      : `<p class="muted">Seçilen filtrelere uygun aktif ilan bulunamadı.</p>`;
  } catch (e) {
    $("market-list").innerHTML = `<span class="bad">${e.message}</span>`;
  }
}

async function publishListing() {
  if (!currentUser) {
    openAuthModal("register", () => publishListing());
    return;
  }
  const body = {
    listing_type: ($("m-type") && $("m-type").value) || "alim",
    buyer: $("m-buyer").value.trim() || currentUser.name,
    kind: $("m-kind").value,
    crop: $("m-crop").value.trim(),
    qty_kg: $("m-qty").value,
    price: $("m-price").value,
    city: $("m-city").value.trim(),
    contact: $("m-contact").value.trim() || currentUser.phone,
    description: ($("m-desc") && $("m-desc").value.trim()) || "",
  };
  if (!body.crop || !body.qty_kg || !body.price || !body.city) {
    return alert("Lütfen ürün, miktar, fiyat ve şehir alanlarını doldurun.");
  }
  try {
    await api("/api/market", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    ["m-crop", "m-qty", "m-price", "m-city", "m-desc"].forEach((id) => {
      if ($(id)) $(id).value = "";
    });
    loadMarket();
  } catch (e) {
    alert("İlan yayınlanamadı: " + e.message);
  }
}

async function removeMyListing(id) {
  if (!confirm("Bu ilanı yayından kaldırmak istiyor musunuz?")) return;
  try {
    await api(`/api/market/${id}`, { method: "DELETE" });
    loadMarket();
  } catch (e) {
    alert(e.message);
  }
}

function openOfferModal(listingId) {
  const row = marketCache.find((r) => r.id === listingId);
  if (!row) return;
  if (!currentUser) {
    openAuthModal("login", () => openOfferModal(listingId));
    return;
  }
  activeOfferListing = row;
  $("offer-listing-summary").innerHTML = `
    <b>${row.listing_type === "satis" ? "Satılık Hasat" : "Alım Talebi"}: ${row.crop}</b> (${row.city})<br>
    <small>İlan Sahibi: ${row.buyer} · Miktar: ${Number(row.qty_kg).toLocaleString("tr-TR")} kg · Referans Fiyat: ${row.price} ₺/kg</small>
  `;
  // Kullanıcının kayıtlı tarlasında eşleşen ürün varsa tahmini hasat kg'sini öner
  const matchFarm = (userFarms || []).find((f) => (f.crops || []).some((c) => c.toLowerCase() === (row.crop || "").toLowerCase()));
  $("of-qty").value = matchFarm && matchFarm.expected_yield_kg > 0 ? Math.round(matchFarm.expected_yield_kg) : Math.round(row.qty_kg);
  $("of-price").value = row.price;
  $("of-msg").value = "";
  $("offer-modal").classList.remove("hidden");
}

function closeOfferModal() {
  $("offer-modal").classList.add("hidden");
  activeOfferListing = null;
}

async function submitOffer() {
  if (!activeOfferListing) return;
  const qty = Number($("of-qty").value);
  const price = Number($("of-price").value);
  const msg = $("of-msg").value.trim();
  if (!qty || qty <= 0 || !price || price <= 0) {
    return alert("Lütfen geçerli miktar ve teklif fiyatı girin.");
  }
  const btn = $("btn-send-offer");
  btn.disabled = true;
  btn.textContent = "Gönderiliyor…";
  try {
    await api(`/api/market/${activeOfferListing.id}/offers`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ qty_kg: qty, offer_price: price, message: msg }),
    });
    closeOfferModal();
    loadMarket();
    alert("Teklifiniz ve mesajınız iletildi. Görüşmeyi Profilim → Teklifler & Mesajlar bölümünden takip edebilirsiniz.");
  } catch (e) {
    alert(e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Teklifi Gönder";
  }
}

// ---------------- Sekme 5: Eğitim (6 Detaylı Modül + 1.700+ Ürün Ansiklopedisi) ----------------
async function loadEducation() {
  if (!eduMeta) {
    eduMeta = await api("/api/education?limit=48&offset=0");
    if ($("edu-guide-title")) {
      $("edu-guide-title").textContent = `${eduMeta.total_species.toLocaleString("tr-TR")} Ürün İçin Kapsamlı Yetiştirme Ansiklopedisi`;
    }
    if ($("edu-guide-sub")) {
      $("edu-guide-sub").textContent = `${eduMeta.flagship_count} Türkiye ana ürünü + ${eduMeta.eco_total.toLocaleString("tr-TR")} FAO EcoCrop türü. Aramak istediğiniz ürünü yazın veya kategori seçin.`;
    }
    $("edu-modules").innerHTML = eduMeta.modules
      .map(
        (m) => `
      <div class="edu-card">
        <span class="pill">${m.badge}</span>
        <h3>${m.title}</h3>
        <p class="muted" style="font-size:13px">${m.summary}</p>
        <ul>${m.points.map((pt) => `<li>${pt}</li>`).join("")}</ul>
      </div>`
      )
      .join("");
    if ($("edu-cat")) {
      $("edu-cat").innerHTML = `<option value="">Tüm Kategoriler (${eduMeta.total_species})</option>`
        + (eduMeta.categories || []).map((c) => `<option value="${c}">${c}</option>`).join("");
    }
    renderEduGuides(eduMeta.crop_guides, eduMeta.matched_count);
  }
}

function debouncedEduSearch() {
  if (eduSearchTimer) clearTimeout(eduSearchTimer);
  eduSearchTimer = setTimeout(() => searchEducation(0), 260);
}

async function searchEducation(offset = 0) {
  const q = ($("edu-search") && $("edu-search").value.trim()) || "";
  const cat = ($("edu-cat") && $("edu-cat").value) || "";
  $("edu-guides").innerHTML = `<p class="muted">Ansiklopedi taranıyor…</p>`;
  try {
    const params = new URLSearchParams({ limit: "48", offset: String(offset) });
    if (q) params.set("q", q);
    if (cat) params.set("cat", cat);
    const res = await api("/api/education?" + params.toString());
    renderEduGuides(res.crop_guides, res.matched_count);
  } catch (e) {
    $("edu-guides").innerHTML = `<div class="alert-box high">Ansiklopedi yüklenemedi: ${e.message}</div>`;
  }
}

function renderEduGuides(list, matchedCount) {
  const hdr = `<p class="muted" style="font-size:12.5px;margin:0 0 10px">Toplam <b>${(matchedCount || list.length).toLocaleString("tr-TR")}</b> eşleşen ürün bulundu (ilk ${list.length} detaylı kayıt gösteriliyor).</p>`;
  $("edu-guides").innerHTML = hdr + list
    .map(
      (g) => `
    <details class="edu-details">
      <summary>${g.crop} <small class="muted">(${g.category} · ${g.grow_days} · ${g.spray_count} kontrol/ilaçlama · ${g.source || ""})</small></summary>
      <div class="guide-grid">
        <div class="guide-step"><b>1. Toprak Hazırlığı</b>${g.guide.toprak_hazirligi}</div>
        <div class="guide-step"><b>2. Ekim / Dikim</b>${g.guide.ekim_dikim}</div>
        <div class="guide-step"><b>3. Sulama Programı</b>${g.guide.sulama_programi}</div>
        <div class="guide-step"><b>4. Gübreleme</b>${g.guide.gubreleme}</div>
        <div class="guide-step"><b>5. Budama &amp; Bakım</b>${g.guide.budama_baglama}</div>
        <div class="guide-step"><b>6. İlaçlama Programı</b>${g.guide.ilaclama_programi}</div>
        <div class="guide-step"><b>7. Hasat &amp; Depolama</b>${g.guide.hasat}</div>
      </div>
    </details>`
    )
    .join("");
}

// ---------------- Tek Sayfalık PDF Rapor Modalı ----------------
function openPrintReport() {
  if (!analysisData || !selectedCrop) return;
  const a = analysisData;
  const x = selectedCrop;
  const locStr = [a.country && a.country_code !== "tr" ? a.country : "", a.location.city, a.location.district, a.location.neighborhood].filter(Boolean).join(" / ");
  const soilPdfLine = a.soil.soil_unavailable
    ? "ISRIC SoilGrids erişilemedi (ezber tahmin üretilmedi)"
    : `${a.soil.detailed_class || (a.soil.texture.toUpperCase() + " Toprak")} · pH ${a.soil.ph} · Kil %${a.soil.clay} · Kum %${a.soil.sand} · Öneri: ${a.soil_fix[0] || "-"}`;
  const modePdfLine = (a.production_mode_info && a.production_mode_info.label) || "Açık Tarla (Sulu / Standart)";
  $("print-content").innerHTML = `
    <h2>PARSELL — Tek Sayfalık Çiftçi Özet Raporu</h2>
    <p class="muted">${new Date().toLocaleDateString("tr-TR")} · Konum: <b>${locStr}</b> (${a.lat}, ${a.lon}) · Çizilen Alan: <b>${a.area_da} dekar</b> · Rakım: <b>${a.climate.elevation} m</b> · Yöntem: <b>${modePdfLine}</b></p>
    <hr />
    <p><b>Arazi Doğrulama:</b> ${a.land.reason}</p>
    <p><b>Toprak Yapısı:</b> ${soilPdfLine}</p>
    <p><b>Seçilen Ürün:</b> <b>${x.crop}</b> (${x.category}) · Bölge Başarı Oranı: <b>%${x.success}</b> · Büyüme Süresi: <b>${x.grow_days_label}</b> · En Uygun Ekim/Dikim: <b>${x.planting_season || "-"}</b> · Tahmini Hasat: <b>${x.total_yield_kg.toLocaleString("tr-TR")} kg (${x.total_yield_ton} ton)</b></p>
    <table>
      <tr><th>Maliyet Kalemi</th><th>Dekar Başı</th><th>Toplam (${a.area_da} Dekar)</th></tr>
      <tr><td>Tohum / Fide</td><td>${tl(x.cost_per_da.tohum_fide)}</td><td>${tl(x.cost_per_da.tohum_fide * a.area_da)}</td></tr>
      <tr><td>Gübre</td><td>${tl(x.cost_per_da.gübre)}</td><td>${tl(x.cost_per_da.gübre * a.area_da)}</td></tr>
      <tr><td>Sulama</td><td>${tl(x.cost_per_da.sulama)}</td><td>${tl(x.cost_per_da.sulama * a.area_da)}</td></tr>
      <tr><td>İlaçlama (${x.spray_count} uygulama)</td><td>${tl(x.cost_per_da.ilaçlama)}</td><td>${tl(x.pesticide_cost_total)}</td></tr>
      <tr><td>İşçilik + Diğer</td><td>${tl(x.cost_per_da.işçilik + x.cost_per_da.diğer)}</td><td>${tl((x.cost_per_da.işçilik + x.cost_per_da.diğer) * a.area_da)}</td></tr>
      <tr><td>Mazot (${x.fuel_liters_total} L · ort. ${a.diesel_range.avg} ₺/L [±3 ₺])</td><td>${tl(x.cost_per_da.mazot)}</td><td>${tl(x.fuel_cost.avg)} (${tl(x.fuel_cost.low)} – ${tl(x.fuel_cost.high)})</td></tr>
      <tr><th>Toplam Maliyet / Gelir / Net Kâr</th><th>—</th><th>Maliyet: ${tl(x.total_cost.avg)} · Gelir: ${tl(x.income)} · Net: ${tl(x.avg_profit)}</th></tr>
    </table>
    <p style="margin-top:8px"><b>Formül (Dekar Başı):</b> ${x.profit_formula || ""}</p>
    <p style="margin-top:8px"><b>Detaylı Bakım Özeti:</b><br>
      • <i>Ekim/Dikim:</i> ${x.guide.ekim_dikim}<br>
      • <i>Sulama:</i> ${x.guide.sulama_programi}<br>
      • <i>Budama/Bağlama:</i> ${x.guide.budama_baglama}<br>
      • <i>İlaçlama:</i> ${x.guide.ilaclama_programi}<br>
      • <i>Hasat:</i> ${x.guide.hasat}
    </p>
    <p class="muted"><small>Not: ${x.confidence || "Maliyet ve kâr rakamları piyasa ortalamalarına dayalı öngörüdür."} Akaryakıt kaynağı: ${a.fuel.source}</small></p>
  `;
  $("print-modal").classList.remove("hidden");
}

function closePrintReport() {
  $("print-modal").classList.add("hidden");
}

// ===================== HESAP YÖNETİMİ (AD SOYAD · TELEFON · ŞİFRE) =====================
async function initAuth() {
  if (!authToken) {
    updateAuthNavbar();
    return;
  }
  try {
    const res = await api("/api/auth/me");
    currentUser = res.user || null;
    if (!currentUser) {
      authToken = "";
      localStorage.removeItem("parsell_token");
    }
  } catch (_) {
    currentUser = null;
    authToken = "";
    localStorage.removeItem("parsell_token");
  }
  updateAuthNavbar();
  syncMarketFormIdentity();
}

function updateAuthNavbar() {
  const btn = $("nav-auth-btn");
  if (!btn) return;
  if (currentUser) {
    const first = (currentUser.name || "Profilim").split(" ")[0];
    btn.textContent = first.length > 14 ? "Profilim" : first;
    btn.classList.add("logged-in");
    btn.title = `${currentUser.name} (${currentUser.phone}) — Profilim & Canlı Tarım Asistanı`;
  } else {
    btn.textContent = "Giriş Yap";
    btn.classList.remove("logged-in");
    btn.title = "Giriş Yap veya Kayıt Ol";
  }
}

function onNavAuthClick() {
  if (currentUser) switchTab("profil");
  else openAuthModal("login", () => switchTab("profil"));
}

function openAuthModal(mode = "login", afterCb = null) {
  pendingAfterAuth = typeof afterCb === "function" ? afterCb : null;
  setAuthModalMode(mode);
  $("auth-error").classList.add("hidden");
  $("auth-modal").classList.remove("hidden");
  setTimeout(() => {
    const focusEl = mode === "register" ? $("auth-name") : $("auth-phone");
    if (focusEl) focusEl.focus();
  }, 40);
}

function closeAuthModal() {
  $("auth-modal").classList.add("hidden");
  pendingAfterAuth = null;
}

function setAuthModalMode(mode) {
  authModalMode = mode === "register" ? "register" : "login";
  const isReg = authModalMode === "register";
  $("auth-tab-login").classList.toggle("active", !isReg);
  $("auth-tab-register").classList.toggle("active", isReg);
  $("auth-name-wrap").classList.toggle("hidden", !isReg);
  $("auth-name").required = isReg;
  $("auth-modal-title").textContent = isReg ? "Yeni Hesap Oluştur" : "Hesabınıza Giriş Yapın";
  $("auth-submit-btn").textContent = isReg ? "Kayıt Ol ve Devam Et" : "Giriş Yap";
  $("auth-error").classList.add("hidden");
}

async function submitAuthForm(ev) {
  ev.preventDefault();
  const errBox = $("auth-error");
  errBox.classList.add("hidden");
  const phone = $("auth-phone").value.trim();
  const password = $("auth-password").value;
  const name = $("auth-name").value.trim();
  const btn = $("auth-submit-btn");
  btn.disabled = true;

  try {
    const endpoint = authModalMode === "register" ? "/api/auth/register" : "/api/auth/login";
    const payload = authModalMode === "register" ? { name, phone, password } : { phone, password };
    const res = await api(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    authToken = res.token;
    currentUser = res.user;
    localStorage.setItem("parsell_token", authToken);
    updateAuthNavbar();
    syncMarketFormIdentity();
    $("auth-password").value = "";
    const cb = pendingAfterAuth;
    closeAuthModal();
    if (cb) cb();
  } catch (e) {
    errBox.textContent = e.message;
    errBox.classList.remove("hidden");
  } finally {
    btn.disabled = false;
  }
}

async function logoutAccount() {
  try {
    await api("/api/auth/logout", { method: "POST" });
  } catch (_) {}
  authToken = "";
  currentUser = null;
  userFarms = [];
  activeFarmId = null;
  activeFarmLive = null;
  localStorage.removeItem("parsell_token");
  updateAuthNavbar();
  syncMarketFormIdentity();
  loadProfile();
}

// ===================== TARLA / HOBİ PROFİLE KAYDETME =====================
function openSaveFarmModal(farmType) {
  if (farmType === "tarla") {
    if (!analysisData || !selectedCrop) return alert("Önce bir tarla analiz edip ürün seçin.");
    const a = analysisData;
    const x = selectedCrop;
    const locLabel = [a.location && a.location.city, a.location && a.location.district].filter(Boolean).join(" / ") || a.region || "";
    const growMatch = String(x.grow_days_label || "").match(/(\d+)\s*[–-]\s*(\d+)/);
    pendingSaveFarmPayload = {
      farm_type: "tarla",
      title: `${locLabel ? locLabel + " — " : ""}${x.crop} (${a.area_da} da)`,
      location_label: locLabel,
      city: (a.location && a.location.city) || a.region || "",
      district: (a.location && a.location.district) || "",
      lat: a.lat,
      lon: a.lon,
      area_value: a.area_da,
      production_mode: a.production_mode || "acik_tarla",
      soil_summary: a.soil && !a.soil.soil_unavailable ? `${a.soil.detailed_class || a.soil.texture} · pH ${a.soil.ph}` : "",
      crops: [x.crop],
      start_date: ($("cal-start") && $("cal-start").value) || x.recommended_start_date || new Date().toISOString().slice(0, 10),
      expected_yield_kg: Number(x.total_yield_kg || 0),
      grow_days_min: growMatch ? Number(growMatch[1]) : 90,
      grow_days_max: growMatch ? Number(growMatch[2]) : 130,
    };
  } else {
    if (!hobbyData || !hobbyPlanData || !hobbyFinalPicks.length) return alert("Önce hobi bahçenizde ekilecek bitkileri seçip planı oluşturun.");
    const h = hobbyData;
    const locLabel = [h.location && h.location.city, h.location && h.location.district].filter(Boolean).join(" / ") || "";
    pendingSaveFarmPayload = {
      farm_type: "hobi",
      title: `${locLabel ? locLabel + " " : ""}Hobi Bahçem (${h.area_m2} m²)`,
      location_label: locLabel,
      city: (h.location && h.location.city) || "",
      district: (h.location && h.location.district) || "",
      lat: h.lat,
      lon: h.lon,
      area_value: h.area_m2,
      sun_exposure: h.sun_exposure || "full",
      growing_medium: h.growing_medium || "ground",
      soil_summary: (h.soil && h.soil.name) || "",
      crops: [...hobbyFinalPicks],
      start_date: ($("hobby-plan-start") && $("hobby-plan-start").value) || new Date().toISOString().slice(0, 10),
      expected_yield_kg: 0,
      grow_days_min: 60,
      grow_days_max: 100,
    };
  }

  if (!currentUser) {
    openAuthModal("register", () => _showSaveFarmModalUI());
    return;
  }
  _showSaveFarmModalUI();
}

function _showSaveFarmModalUI() {
  const p = pendingSaveFarmPayload;
  if (!p) return;
  $("save-farm-title-hdr").textContent = p.farm_type === "tarla" ? "Tarlamı Canlı Asistana Kaydet" : "Hobi Bahçemi Canlı Asistana Kaydet";
  $("save-farm-preview").innerHTML = `
    <b>${p.farm_type === "tarla" ? "Tarla / Arazi" : "Hobi Bahçesi"}:</b> ${p.crops.join(", ")}<br>
    <small>Konum: ${p.location_label || `${p.lat.toFixed(3)}, ${p.lon.toFixed(3)}`} · Alan: ${p.area_value} ${p.farm_type === "tarla" ? "dekar" : "m²"}</small>
  `;
  $("sf-title").value = p.title;
  $("sf-start-date").value = p.start_date;
  $("sf-notes").value = "";
  $("save-farm-modal").classList.remove("hidden");
}

function closeSaveFarmModal() {
  $("save-farm-modal").classList.add("hidden");
}

async function confirmSaveFarm() {
  if (!pendingSaveFarmPayload) return;
  const payload = {
    ...pendingSaveFarmPayload,
    title: $("sf-title").value.trim() || pendingSaveFarmPayload.title,
    start_date: $("sf-start-date").value || pendingSaveFarmPayload.start_date,
    notes: $("sf-notes").value.trim(),
  };
  const btn = $("btn-confirm-save-farm");
  btn.disabled = true;
  btn.textContent = "Kaydediliyor…";
  try {
    const res = await api("/api/farms", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    closeSaveFarmModal();
    activeFarmId = res.farm && res.farm.id;
    switchTab("profil");
  } catch (e) {
    alert("Kaydedilemedi: " + e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Profilime Kaydet ve Canlı Takibi Başlat";
  }
}

// ===================== PROFİLİM: CANLI TARIM ASİSTANI & MESAJLAR =====================
function switchProfileSub(sub) {
  const isFarms = sub === "farms";
  $("prof-tab-farms").classList.toggle("active", isFarms);
  $("prof-tab-offers").classList.toggle("active", !isFarms);
  if (!currentUser) return;
  $("profile-sub-farms").classList.toggle("hidden", !isFarms);
  $("profile-sub-offers").classList.toggle("hidden", isFarms);
  if (!isFarms) loadProfileOffers();
}

async function loadProfile() {
  const loggedOutBox = $("profile-logged-out");
  const farmsSec = $("profile-sub-farms");
  const offersSec = $("profile-sub-offers");
  const logoutBtn = $("btn-logout");

  if (!currentUser) {
    $("profile-greeting").innerHTML = `Profilim ve <em>Canlı Asistan</em>.`;
    $("profile-sub").textContent = "Kayıtlı tarla ve hobi bahçeleriniz için anlık hava durumuna göre güncellenen bakım asistanı.";
    loggedOutBox.classList.remove("hidden");
    farmsSec.classList.add("hidden");
    offersSec.classList.add("hidden");
    if (logoutBtn) logoutBtn.classList.add("hidden");
    return;
  }

  loggedOutBox.classList.add("hidden");
  if (logoutBtn) logoutBtn.classList.remove("hidden");
  $("profile-greeting").innerHTML = `Hoş geldin, <em>${currentUser.name}</em>.`;
  $("profile-sub").textContent = `Telefon: ${currentUser.phone} · Kayıtlı alanlarınız canlı meteoroloji, gelişim evresi ve bölgesel risklere göre her girişte otomatik güncellenir.`;

  const showOffers = $("prof-tab-offers").classList.contains("active");
  farmsSec.classList.toggle("hidden", showOffers);
  offersSec.classList.toggle("hidden", !showOffers);

  await Promise.all([loadProfileFarms(), loadProfileOffers(true)]);
}

async function loadProfileFarms() {
  const grid = $("profile-farms-grid");
  grid.innerHTML = `<p class="muted">Kayıtlı alanlarınız yükleniyor…</p>`;
  try {
    const res = await api("/api/farms");
    userFarms = res.farms || [];
    if (!userFarms.length) {
      grid.innerHTML = `
        <div style="grid-column:1/-1;padding:12px 0">
          <p class="muted" style="margin:0 0 12px">Henüz profilinize eklenmiş bir tarla veya hobi bahçesi yok. Üretim sekmesinde analiz yapıp <b>"Profilime Kaydet"</b> dediğinizde burada canlı asistan kartınız oluşur.</p>
          <button type="button" class="btn btn-gold btn-sm" onclick="switchTab('uretim')">Üretim Analizine Git →</button>
        </div>`;
      $("profile-live-dashboard").classList.add("hidden");
      return;
    }

    if (!activeFarmId || !userFarms.some((f) => f.id === activeFarmId)) {
      activeFarmId = userFarms[0].id;
    }

    grid.innerHTML = userFarms.map((f) => {
      const p = f.progress || {};
      const unit = f.farm_type === "tarla" ? "da" : "m²";
      const isAct = f.id === activeFarmId;
      return `
        <div class="saved-farm-card ${isAct ? "active" : ""}" data-farm-id="${f.id}" onclick="openFarmLive(${f.id})">
          <div class="sf-head">
            <div>
              <span class="sf-type">${f.farm_type === "tarla" ? "TARLA / ARAZİ" : "HOBİ BAHÇESİ"}</span>
              <h3 style="margin:4px 0 2px;font-size:16.5px">${f.title}</h3>
              <small class="muted">${f.location_label || ""} · ${f.area_value} ${unit}</small>
            </div>
            <span class="badge-live">%${p.progress_pct ?? 0}</span>
          </div>
          <div style="font-size:12.8px;color:rgba(232,240,235,.86)"><b>Ürünler:</b> ${(f.crops || []).join(", ")}</div>
          <div>
            <div class="sf-prog-track"><div class="sf-prog-fill" style="width:${p.progress_pct ?? 0}%"></div></div>
            <div style="display:flex;justify-content:space-between;font-size:11.5px;margin-top:5px" class="muted">
              <span>${p.stage || ""}</span>
              <span>Ekim: ${f.start_date}</span>
            </div>
          </div>
          <div class="sf-actions">
            <small class="muted">${p.days_left > 0 ? `Hasada ~${p.days_left} gün` : "Hasat döneminde"}</small>
            <button type="button" class="btn btn-sm btn-outline" onclick="event.stopPropagation();deleteSavedFarmItem(${f.id})">Sil</button>
          </div>
        </div>`;
    }).join("");

    openFarmLive(activeFarmId);
  } catch (e) {
    grid.innerHTML = `<div class="alert-box high">${e.message}</div>`;
  }
}

async function deleteSavedFarmItem(farmId) {
  if (!confirm("Bu kayıtlı alanı ve görev geçmişini silmek istiyor musunuz?")) return;
  try {
    await api(`/api/farms/${farmId}`, { method: "DELETE" });
    if (activeFarmId === farmId) activeFarmId = null;
    loadProfileFarms();
  } catch (e) {
    alert(e.message);
  }
}

async function openFarmLive(farmId) {
  activeFarmId = farmId;
  document.querySelectorAll(".saved-farm-card").forEach((el) => {
    el.classList.toggle("active", Number(el.getAttribute("data-farm-id")) === Number(farmId));
  });
  const dash = $("profile-live-dashboard");
  dash.classList.remove("hidden");
  dash.innerHTML = `<div class="card">Seçili alan için canlı 7 günlük hava durumu, sulama kararları, yaklaşan gübre/ilaçlama görevleri ve bölgesel erken uyarılar güncelleniyor…</div>`;

  try {
    activeFarmLive = await api(`/api/farms/${farmId}/live`);
    renderFarmLiveDashboard();
  } catch (e) {
    dash.innerHTML = `<div class="card"><div class="alert-box high">Canlı asistan verisi alınamadı: ${e.message}</div></div>`;
  }
}

async function updateActiveFarmStartDate() {
  if (!activeFarmLive) return;
  const newDate = $("live-edit-start").value;
  if (!newDate) return;
  try {
    await api(`/api/farms/${activeFarmLive.farm.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ start_date: newDate }),
    });
    await loadProfileFarms();
  } catch (e) {
    alert(e.message);
  }
}

async function toggleFarmTaskDone(farmId, taskKey) {
  try {
    const res = await api(`/api/farms/${farmId}/toggle-task`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task_key: taskKey }),
    });
    if (activeFarmLive && activeFarmLive.farm.id === farmId) {
      const doneSet = new Set(res.completed_tasks || []);
      ["urgent", "upcoming", "past"].forEach((bk) => {
        (activeFarmLive.tasks[bk] || []).forEach((t) => {
          t.done = doneSet.has(t.task_key);
        });
      });
      renderFarmLiveDashboard();
    }
  } catch (e) {
    alert(e.message);
  }
}

function _renderTaskRows(farmId, items) {
  if (!items || !items.length) return `<p class="muted" style="font-size:13px">Bu bölümde kayıtlı görev yok.</p>`;
  return items.map((t) => {
    const safeKey = t.task_key.replace(/'/g, "\\'");
    const rel = t.days_from_today === 0
      ? "Bugün"
      : (t.days_from_today > 0 ? `${t.days_from_today} gün sonra` : `${Math.abs(t.days_from_today)} gün geçti`);
    return `
      <label class="task-row ${t.done ? "is-done" : ""}">
        <input type="checkbox" ${t.done ? "checked" : ""} onchange="toggleFarmTaskDone(${farmId}, '${safeKey}')" />
        <div>
          <div class="task-date">${t.date}</div>
          <small class="muted">${rel}</small>
        </div>
        <div>
          <b>${t.plant ? t.plant + " · " : ""}${t.kind}</b>
          <div class="muted" style="font-size:12.8px">${t.action}</div>
        </div>
      </label>`;
  }).join("");
}

function renderFarmLiveDashboard() {
  const d = activeFarmLive;
  if (!d) return;
  const f = d.farm;
  const p = d.progress || {};
  const o30 = d.outlook_30d || {};
  const primaryCrop = (f.crops && f.crops[0]) || "";
  const unit = f.farm_type === "tarla" ? "dekar" : "m²";
  const dw = d.daily_weather || [];

  $("profile-live-dashboard").innerHTML = `
    <div class="card">
      <div class="card-head-row">
        <div>
          <span class="step-label">CANLI TARIM ASİSTANI · ${f.farm_type === "tarla" ? "TARLA / ARAZİ" : "HOBİ BAHÇESİ"}</span>
          <h2>${f.title}</h2>
          <small class="muted">${f.location_label || ""} · ${f.area_value} ${unit} · Ürünler: <b>${(f.crops || []).join(", ")}</b>${f.soil_summary ? " · " + f.soil_summary : ""}</small>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
          <label style="font-size:12px;color:var(--muted);display:flex;align-items:center;gap:6px">
            Ekim Tarihi:
            <input type="date" id="live-edit-start" value="${f.start_date}" onchange="updateActiveFarmStartDate()" style="padding:6px 10px" />
          </label>
          ${primaryCrop ? `<button type="button" class="btn btn-gold btn-sm" onclick="jumpToMarketForCrop('${primaryCrop.replace(/'/g, "\\'")}', '${(f.city || "").replace(/'/g, "\\'")}', true, ${f.expected_yield_kg || 0})">Hasadı Pazarda İlanla / Alıcı Gör →</button>` : ""}
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Gelişim Aşaması</div>
          <div class="kpi-val" style="font-size:24px">${p.stage || "-"}</div>
          <div class="kpi-sub">İlerleme: %${p.progress_pct ?? 0}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Geçen / Toplam Süre</div>
          <div class="kpi-val">${p.days_elapsed >= 0 ? p.days_elapsed : 0} / ${p.total_days} Gün</div>
          <div class="kpi-sub">Tahmini hasat: ${p.harvest_est_date || "-"}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">16 Günlük Yağış / Ort.</div>
          <div class="kpi-val">${o30.rain_total_16 ?? 0} mm</div>
          <div class="kpi-sub">Ort. ${o30.mean_temp_16 ?? "-"}°C · Don riski: ${o30.frost_days ?? 0} gün</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Bu Hafta Bekleyen Görev</div>
          <div class="kpi-val">${(d.tasks.urgent || []).filter((t) => !t.done).length} İşlem</div>
          <div class="kpi-sub">Toplam ${(d.tasks.upcoming || []).length} yaklaşan görev</div>
        </div>
      </div>

      <div style="margin-top:8px">
        <span class="step-label">BUGÜN VE BU HAFTA NE YAPMALISINIZ?</span>
        <ul class="brief-list">
          ${(d.today_brief || []).length ? d.today_brief.map((b) => `<li>${b}</li>`).join("") : `<li>Bu hafta acil bir tehlike veya gecikmiş bakım bulunmuyor; rutin sulama takvimini izleyebilirsiniz.</li>`}
        </ul>
      </div>
    </div>

    <div class="card">
      <div class="card-head-row" style="margin-bottom:10px">
        <div>
          <span class="step-label">CANLI METEOROLOJİ · 7 GÜNLÜK SULAMA VE KORUMA</span>
          <h3>Hava Durumuna Göre Günlük Kararlar</h3>
          <small class="muted">${d.weather_summary || ""}</small>
        </div>
      </div>
      ${dw.length ? `
        <div class="plan-weather-strip">
          ${dw.map((day) => `
            <div class="pw-day">
              <div><b>${String(day.date || "").slice(5)}</b> ${weatherSvg(day.icon, true)}</div>
              <div style="font-family:'Instrument Serif',Georgia,serif;font-size:19px">${day.tmin}° / ${day.tmax}°C</div>
              <div class="muted">Yağış: ${day.rain_mm} mm</div>
              <span class="pw-dec ${_pwDecClass(day.decision || "")}">${day.decision || "TAKİP"}</span>
              <div style="font-size:10.5px;color:var(--muted);line-height:1.35;margin-top:4px">${day.reason || day.note || ""}</div>
            </div>`).join("")}
        </div>` : `<p class="muted">Canlı 7 günlük hava verisi alınamadı.</p>`}

      ${(d.weather_alerts || []).length ? `
        <div style="margin-top:12px">
          ${d.weather_alerts.map((a) => `<div class="alert-box ${a.severity === "yüksek" ? "high" : ""}"><b>${a.type}:</b> ${a.text}</div>`).join("")}
        </div>` : ""}
    </div>

    <div class="detail-split">
      <div class="card">
        <span class="step-label">BU HAFTA VE YAKLAŞAN BAKIMLAR</span>
        <h3>Gübreleme, Budama, İlaçlama ve Bakım Görevleri</h3>
        <small class="muted">Tamamladığınız işlemlerin yanına işaret koyabilirsiniz; hesabınızda saklanır.</small>
        <h4 style="font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--gold-light);margin:16px 0 4px">Bu Hafta / Acil (±10 Gün)</h4>
        ${_renderTaskRows(f.id, d.tasks.urgent)}
        <h4 style="font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--muted);margin:18px 0 4px">Yaklaşan Planlı İşlemler</h4>
        ${_renderTaskRows(f.id, (d.tasks.upcoming || []).slice(0, 12))}
        ${(d.tasks.past || []).length ? `
          <details style="margin-top:14px">
            <summary style="cursor:pointer;font-size:13px;color:var(--muted)">Tamamlanan / Geçmiş İşlemler (${d.tasks.past.length})</summary>
            ${_renderTaskRows(f.id, d.tasks.past)}
          </details>` : ""}
      </div>

      <div class="card">
        <span class="step-label">BÖLGESEL ERKEN UYARI HABERLERİ</span>
        <h3>${f.city || f.location_label || "Bölgeniz"} İçin Güncel Tarım Riskleri</h3>
        <small class="muted">Kaynak: ${d.news_source || "Filtrelenmiş tarım haberleri"} · 30 günlük görünüm: ${o30.summary || "-"}</small>
        <div style="margin-top:12px">
          ${(d.news || []).length ? d.news.map((n) => {
            const cls = n.severity === "yüksek" ? "risk-high" : (n.severity === "orta" ? "risk-med" : "risk-info");
            const titleEl = n.link ? `<a class="news-title" href="${n.link}" target="_blank" rel="noopener">${n.title}</a>` : `<span class="news-title">${n.title}</span>`;
            return `
              <div class="news-item">
                <div>${titleEl}<div><small class="muted">${n.publisher || ""} ${n.pub_date ? "· " + n.pub_date : ""}</small></div></div>
                <span class="risk-tag ${cls}">${n.risk_type}</span>
              </div>`;
          }).join("") : `<div class="alert-box info">Bu parselin bölgesi için güncel tarımsal risk haberi tespit edilmedi.</div>`}
        </div>
      </div>
    </div>
  `;
}

// ===================== PROFİLİM: TEKLİFLER VE MESAJLAŞMA =====================
async function loadProfileOffers(badgeOnly = false) {
  if (!currentUser) return;
  try {
    const res = await api("/api/offers");
    const inc = res.incoming || [];
    const out = res.outgoing || [];
    const total = inc.length + out.length;
    const badge = $("prof-offers-badge");
    if (badge) {
      badge.textContent = String(total);
      badge.classList.toggle("hidden", total === 0);
    }
    if (badgeOnly && $("profile-sub-offers").classList.contains("hidden")) return;

    $("offers-incoming-list").innerHTML = inc.length
      ? inc.map((o) => _renderOfferThread(o, true)).join("")
      : `<p class="muted" style="font-size:13px">İlanlarınıza henüz gelen teklif yok.</p>`;
    $("offers-outgoing-list").innerHTML = out.length
      ? out.map((o) => _renderOfferThread(o, false)).join("")
      : `<p class="muted" style="font-size:13px">Henüz bir ilana teklif veya mesaj göndermediniz. Satış sekmesinden ilanlara teklif iletebilirsiniz.</p>`;
  } catch (e) {
    if (!badgeOnly) {
      $("offers-incoming-list").innerHTML = `<div class="alert-box high">${e.message}</div>`;
    }
  }
}

function _offerStatusLabel(st) {
  const map = { beklemede: "Beklemede", gorusuluyor: "Görüşülüyor", anlasildi: "Anlaşıldı", reddedildi: "Reddedildi" };
  return map[st] || st;
}

function _renderOfferThread(o, isIncoming) {
  const partner = isIncoming
    ? `${o.from_name} (${o.from_phone})`
    : `${o.to_name || o.listing_owner_label} (${o.to_phone || o.listing_contact || ""})`;
  const stCls = o.status === "anlasildi" ? "badge-live" : (o.status === "reddedildi" ? "risk-tag risk-high" : "badge-muted");
  return `
    <div class="offer-thread">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap">
        <div>
          <b>${o.crop}</b> <span class="muted">(${o.city}) · ${Number(o.qty_kg).toLocaleString("tr-TR")} kg · <b>${o.offer_price} ₺/kg</b></span>
          <div class="muted" style="font-size:12px">Karşı taraf: <b>${partner}</b></div>
        </div>
        <span class="${stCls}">${_offerStatusLabel(o.status)}</span>
      </div>
      <div class="offer-msgs">
        ${(o.messages || []).map((m) => `
          <div class="offer-msg"><b>${m.sender_name}</b><small>${m.created_at}</small><div>${m.body}</div></div>
        `).join("")}
      </div>
      <div class="offer-reply-row">
        <input type="text" id="reply-input-${o.id}" placeholder="Mesaj yaz…" onkeydown="if(event.key==='Enter')sendOfferReply(${o.id})" />
        <button type="button" class="btn btn-sm btn-primary" onclick="sendOfferReply(${o.id})">Gönder</button>
      </div>
      ${isIncoming ? `
        <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px">
          <button type="button" class="btn btn-sm btn-outline" onclick="changeOfferStatus(${o.id}, 'gorusuluyor')">Görüşülüyor</button>
          <button type="button" class="btn btn-sm btn-gold" onclick="changeOfferStatus(${o.id}, 'anlasildi')">Anlaşıldı</button>
          <button type="button" class="btn btn-sm btn-outline" onclick="changeOfferStatus(${o.id}, 'reddedildi')">Reddet</button>
        </div>` : ""}
    </div>`;
}

async function sendOfferReply(offerId) {
  const inp = $(`reply-input-${offerId}`);
  const text = (inp && inp.value.trim()) || "";
  if (!text) return;
  try {
    await api(`/api/offers/${offerId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ body: text }),
    });
    inp.value = "";
    loadProfileOffers();
  } catch (e) {
    alert(e.message);
  }
}

async function changeOfferStatus(offerId, status) {
  try {
    await api(`/api/offers/${offerId}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    });
    loadProfileOffers();
  } catch (e) {
    alert(e.message);
  }
}

// İlk yükleme
initAuth();
loadFuelBanner();
loadMlMetrics();
