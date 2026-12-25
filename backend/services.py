"""Servis katmanı: dış API çağrıları (paralel + önbellek + yedek), jeodezik alan, canlı yakıt, haber ve tarımsal analiz."""
from concurrent.futures import ThreadPoolExecutor
import datetime
import io
import json
import math
import os
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET
import httpx
import numpy as np
from shapely.geometry import Point, Polygon
import ml_engine
from data import (
    CARE,
    CROPS,
    DEFAULT_DIESEL_PRICE,
    DEFAULT_GASOLINE_PRICE,
    FALLBACK_NEWS,
    REGIONS,
)

TIMEOUT = httpx.Timeout(7.0, connect=3.0)
SHORT_TIMEOUT = httpx.Timeout(4.0, connect=2.5)
UA = {"User-Agent": "ParSell/2.0 (Agricultural DSS Student Project)"}
OVERPASS = "https://overpass-api.de/api/interpreter"
VERI_DIR = os.path.join(os.path.dirname(__file__), "..", "veri")
DIESEL_CACHE_FILE = os.path.join(VERI_DIR, "diesel.json")

_FUEL_MEM_CACHE = {"ts": 0.0, "data": None}
FUEL_TTL_SEC = 6 * 3600

WMO_TR = {
    0: ("Açık / Güneşli", "sun"),
    1: ("Az Bulutlu", "partly"),
    2: ("Parçalı Bulutlu", "partly"),
    3: ("Çok Bulutlu", "cloud"),
    45: ("Sisli", "fog"),
    48: ("Kırağılı Sis", "fog"),
    51: ("Hafif Çisenti", "drizzle"),
    53: ("Orta Çisenti", "drizzle"),
    55: ("Yoğun Çisenti", "rain"),
    61: ("Hafif Yağmurlu", "drizzle"),
    63: ("Orta Yağmurlu", "rain"),
    65: ("Şiddetli Yağmurlu", "storm"),
    71: ("Hafif Kar Yağışlı", "snow"),
    73: ("Orta Kar Yağışlı", "snow"),
    75: ("Yoğun Kar Yağışlı", "snow"),
    80: ("Hafif Sağanak", "drizzle"),
    81: ("Orta Sağanak", "rain"),
    82: ("Kuvvetli Sağanak", "storm"),
    95: ("Gök Gürültülü Sağanak", "storm"),
    96: ("Dolu Riskli Fırtına", "storm"),
    99: ("Şiddetli Dolu Fırtınası", "storm"),
}


def _get(url, timeout=TIMEOUT, **kw):
    return httpx.get(url, timeout=timeout, headers=UA, follow_redirects=True, **kw)


def haversine(a, b, c, d):
    R = 6371.0
    p1, p2 = math.radians(a), math.radians(c)
    dp, dl = p2 - p1, math.radians(d - b)
    x = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))


# ---------- Jeodezik Poligon Alanı, Merkez & İç Örneklem ----------
def polygon_area_and_center(coords):
    """coords: [[lat, lon], ...] -> (center_lat, center_lon, area_m2, area_da)."""
    if not coords or len(coords) < 3:
        raise ValueError("Poligon en az 3 köşeden oluşmalıdır.")
    R = 6378137.0
    pts = [(float(p[0]), float(p[1])) for p in coords]
    ring = pts + [pts[0]] if pts[0] != pts[-1] else pts
    acc = 0.0
    for i in range(len(ring) - 1):
        lat1, lon1 = math.radians(ring[i][0]), math.radians(ring[i][1])
        lat2, lon2 = math.radians(ring[i + 1][0]), math.radians(ring[i + 1][1])
        acc += (lon2 - lon1) * (2.0 + math.sin(lat1) + math.sin(lat2))
    area_m2 = abs(acc * R * R / 2.0)
    area_da = round(area_m2 / 1000.0, 2)

    poly = Polygon(pts)
    if not poly.is_valid:
        poly = poly.buffer(0)
    rep = poly.representative_point()
    return round(float(rep.x), 6), round(float(rep.y), 6), round(area_m2, 1), max(0.05, area_da)


def polygon_sample_points(coords, max_pts=5):
    """Poligonun içinde kesin olarak kalan 1-5 örneklem noktası üretir."""
    if not coords or len(coords) < 3:
        return []
    pts = [(float(p[0]), float(p[1])) for p in coords]
    poly = Polygon(pts)
    if not poly.is_valid:
        poly = poly.buffer(0)
    rep = poly.representative_point()
    rx, ry = float(rep.x), float(rep.y)
    samples = [(round(rx, 6), round(ry, 6))]
    step = max(1, len(pts) // max(1, max_pts - 1))
    for vx, vy in pts[::step]:
        mx, my = (rx + vx) / 2.0, (ry + vy) / 2.0
        if poly.contains(Point(mx, my)):
            samples.append((round(mx, 6), round(my, 6)))
        if len(samples) >= max_pts:
            break
    return samples


# 2026 Referans Akaryakıt Fiyatları (Yurtdışı seçildiğinde yerel para birimi + yaklaşık TRY karşılığı)
TRY_PER_CURRENCY = {"EUR": 38.5, "USD": 35.8, "GBP": 45.2, "CAD": 25.8, "AUD": 23.0, "TRY": 1.0}
COUNTRY_FUEL_REF = {
    "it": {"name": "İtalya", "diesel": 1.76, "gas": 1.84, "cur": "EUR", "sym": "€"},
    "de": {"name": "Almanya", "diesel": 1.66, "gas": 1.78, "cur": "EUR", "sym": "€"},
    "fr": {"name": "Fransa", "diesel": 1.70, "gas": 1.80, "cur": "EUR", "sym": "€"},
    "es": {"name": "İspanya", "diesel": 1.48, "gas": 1.56, "cur": "EUR", "sym": "€"},
    "gr": {"name": "Yunanistan", "diesel": 1.62, "gas": 1.86, "cur": "EUR", "sym": "€"},
    "nl": {"name": "Hollanda", "diesel": 1.78, "gas": 2.02, "cur": "EUR", "sym": "€"},
    "be": {"name": "Belçika", "diesel": 1.72, "gas": 1.68, "cur": "EUR", "sym": "€"},
    "at": {"name": "Avusturya", "diesel": 1.58, "gas": 1.56, "cur": "EUR", "sym": "€"},
    "pl": {"name": "Polonya", "diesel": 1.46, "gas": 1.44, "cur": "EUR", "sym": "€"},
    "pt": {"name": "Portekiz", "diesel": 1.60, "gas": 1.72, "cur": "EUR", "sym": "€"},
    "gb": {"name": "Birleşik Krallık", "diesel": 1.46, "gas": 1.38, "cur": "GBP", "sym": "£"},
    "us": {"name": "ABD", "diesel": 0.98, "gas": 0.89, "cur": "USD", "sym": "$"},
    "ca": {"name": "Kanada", "diesel": 1.68, "gas": 1.56, "cur": "CAD", "sym": "CA$"},
    "au": {"name": "Avustralya", "diesel": 1.88, "gas": 1.82, "cur": "AUD", "sym": "A$"},
    "az": {"name": "Azerbaycan", "diesel": 0.59, "gas": 0.65, "cur": "USD", "sym": "$"},
    "ge": {"name": "Gürcistan", "diesel": 1.16, "gas": 1.18, "cur": "USD", "sym": "$"},
    "ru": {"name": "Rusya", "diesel": 0.72, "gas": 0.62, "cur": "USD", "sym": "$"},
    "ua": {"name": "Ukrayna", "diesel": 1.28, "gas": 1.35, "cur": "USD", "sym": "$"},
    "eg": {"name": "Mısır", "diesel": 0.30, "gas": 0.36, "cur": "USD", "sym": "$"},
    "br": {"name": "Brezilya", "diesel": 1.08, "gas": 1.12, "cur": "USD", "sym": "$"},
    "jp": {"name": "Japonya", "diesel": 1.02, "gas": 1.15, "cur": "USD", "sym": "$"},
}


# ---------- Ülkeye Göre Canlı / Referans Akaryakıt Fiyatları ----------
def get_live_fuel_prices(country_code="tr", country_name="Türkiye"):
    """Türkiye için Opet API canlı ortalaması (±3 TL); yurtdışı için ilgili ülkenin referans fiyatı (yerel + TRY)."""
    cc = (country_code or "tr").strip().lower()
    if cc != "tr":
        ref = COUNTRY_FUEL_REF.get(cc)
        if not ref:
            ref = {"name": country_name or "Küresel", "diesel": 1.38, "gas": 1.42, "cur": "USD", "sym": "$"}
        fx = TRY_PER_CURRENCY.get(ref["cur"], 35.8)
        d_try = round(ref["diesel"] * fx, 2)
        g_try = round(ref["gas"] * fx, 2)
        d_spread_local = round(3.0 / fx, 2)
        g_spread_local = round(3.0 / fx, 2)
        return {
            "country_code": cc,
            "country": country_name or ref["name"],
            "is_turkey": False,
            "currency": ref["cur"],
            "currency_symbol": ref["sym"],
            "local_diesel": {
                "avg": ref["diesel"],
                "low": round(max(0.1, ref["diesel"] - d_spread_local), 2),
                "high": round(ref["diesel"] + d_spread_local, 2),
            },
            "local_gasoline": {
                "avg": ref["gas"],
                "low": round(max(0.1, ref["gas"] - g_spread_local), 2),
                "high": round(ref["gas"] + g_spread_local, 2),
            },
            "diesel": {"avg": d_try, "low": round(max(1.0, d_try - 3.0), 2), "high": round(d_try + 3.0, 2)},
            "gasoline": {"avg": g_try, "low": round(max(1.0, g_try - 3.0), 2), "high": round(g_try + 3.0, 2)},
            "source": f"{ref['name']} Referans Akaryakıt Ortalaması ({ref['diesel']} {ref['sym']}/L · ~{d_try} ₺/L)",
            "updated_at": datetime.date.today().isoformat(),
            "live": False,
        }

    now = time.time()
    if _FUEL_MEM_CACHE["data"] and (now - _FUEL_MEM_CACHE["ts"]) < FUEL_TTL_SEC:
        return _FUEL_MEM_CACHE["data"]

    diesels, gasolines = [], []
    live_ok = False
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "application/json"}
        for prov in ("06", "34"):
            url = f"https://api.opet.com.tr/api/fuelprices/prices?ProvinceCode={prov}&IncludeAllProducts=true"
            r = httpx.get(url, timeout=SHORT_TIMEOUT, headers=headers)
            if r.status_code == 200:
                items = r.json()
                for dist in items:
                    for pr in dist.get("prices", []):
                        amt = pr.get("amount")
                        if not amt:
                            continue
                        sname = (pr.get("productShortName") or "").upper()
                        pname = (pr.get("productName") or "").lower()
                        if sname == "KURS" or "benzin" in pname:
                            gasolines.append(float(amt))
                        elif sname.startswith("MT_") or "motorin" in pname:
                            diesels.append(float(amt))
        if diesels and gasolines:
            live_ok = True
    except Exception:
        pass

    if live_ok:
        d_avg = round(sum(diesels) / len(diesels), 2)
        g_avg = round(sum(gasolines) / len(gasolines), 2)
        payload = {
            "country_code": "tr",
            "country": "Türkiye",
            "is_turkey": True,
            "currency": "TRY",
            "currency_symbol": "₺",
            "diesel": {"avg": d_avg, "low": round(d_avg - 3.0, 2), "high": round(d_avg + 3.0, 2)},
            "gasoline": {"avg": g_avg, "low": round(g_avg - 3.0, 2), "high": round(g_avg + 3.0, 2)},
            "source": "Opet Canlı Türkiye Ortalaması (Ankara/İstanbul)",
            "updated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "live": True,
        }
        try:
            os.makedirs(VERI_DIR, exist_ok=True)
            with open(DIESEL_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
        _FUEL_MEM_CACHE["ts"] = now
        _FUEL_MEM_CACHE["data"] = payload
        return payload

    # Disk önbelleğinden dene
    try:
        with open(DIESEL_CACHE_FILE, encoding="utf-8") as f:
            cached = json.load(f)
        if "diesel" in cached and "gasoline" in cached:
            cached["live"] = False
            cached["country_code"] = "tr"
            cached["country"] = "Türkiye"
            cached["is_turkey"] = True
            cached["currency"] = "TRY"
            cached["currency_symbol"] = "₺"
            cached["source"] = f"Önbellek ({cached.get('updated_at', 'son kayıt')})"
            _FUEL_MEM_CACHE["ts"] = now
            _FUEL_MEM_CACHE["data"] = cached
            return cached
        if "price" in cached:
            d_avg = float(cached["price"])
            g_avg = DEFAULT_GASOLINE_PRICE
            return {
                "country_code": "tr",
                "country": "Türkiye",
                "is_turkey": True,
                "currency": "TRY",
                "currency_symbol": "₺",
                "diesel": {"avg": d_avg, "low": round(d_avg - 3.0, 2), "high": round(d_avg + 3.0, 2)},
                "gasoline": {"avg": g_avg, "low": round(g_avg - 3.0, 2), "high": round(g_avg + 3.0, 2)},
                "source": f"Kayıtlı ortalama ({cached.get('date', 'yedek')})",
                "updated_at": cached.get("date", ""),
                "live": False,
            }
    except Exception:
        pass

    return {
        "country_code": "tr",
        "country": "Türkiye",
        "is_turkey": True,
        "currency": "TRY",
        "currency_symbol": "₺",
        "diesel": {"avg": DEFAULT_DIESEL_PRICE, "low": round(DEFAULT_DIESEL_PRICE - 3.0, 2), "high": round(DEFAULT_DIESEL_PRICE + 3.0, 2)},
        "gasoline": {"avg": DEFAULT_GASOLINE_PRICE, "low": round(DEFAULT_GASOLINE_PRICE - 3.0, 2), "high": round(DEFAULT_GASOLINE_PRICE + 3.0, 2)},
        "source": "Varsayılan Türkiye ortalaması (canlı servise ulaşılamadı)",
        "updated_at": datetime.date.today().isoformat(),
        "live": False,
    }


# ---------- Konum Çözümleme (Nominatim Reverse & Search) ----------
def region_of(lat, lon):
    return min(REGIONS, key=lambda k: haversine(lat, lon, *REGIONS[k]))


def reverse_geocode(lat, lon):
    try:
        url = (
            "https://nominatim.openstreetmap.org/reverse"
            f"?format=json&zoom=18&addressdetails=1&extratags=1&accept-language=tr&lat={lat}&lon={lon}"
        )
        j = _get(url, timeout=TIMEOUT).json()
        addr = j.get("address", {})
        country_code = str(addr.get("country_code") or "tr").lower()
        country = str(addr.get("country") or ("Türkiye" if country_code == "tr" else country_code.upper()))
        city = (addr.get("province") or addr.get("state") or addr.get("city") or addr.get("county") or region_of(lat, lon))
        city = city.replace(" İli", "").replace(" Belediyesi", "").strip()
        district = (addr.get("town") or addr.get("county") or addr.get("city_district") or addr.get("municipality") or "")
        district = district.replace(" İlçesi", "").replace(" Belediyesi", "").strip()
        neighborhood = (addr.get("suburb") or addr.get("neighbourhood") or addr.get("village") or addr.get("hamlet") or "")
        return {
            "country": country,
            "country_code": country_code,
            "city": city,
            "district": district,
            "neighborhood": neighborhood,
            "display_name": j.get("display_name", f"{city}"),
            "osm_class": j.get("class", ""),
            "osm_type": j.get("type", ""),
            "addresstype": j.get("addresstype", ""),
            "has_house_number": bool(addr.get("house_number")),
            "has_road": bool(addr.get("road")),
            "has_urban_quarter": bool(addr.get("quarter") or addr.get("suburb") or addr.get("neighbourhood")),
            "has_village": bool(addr.get("village") or addr.get("hamlet")),
            "live": True,
        }
    except Exception:
        in_tr = (35.8 <= lat <= 42.2) and (25.6 <= lon <= 44.9)
        reg = region_of(lat, lon) if in_tr else f"{round(lat, 2)}, {round(lon, 2)}"
        return {
            "country": "Türkiye" if in_tr else "Yurtdışı",
            "country_code": "tr" if in_tr else "intl",
            "city": reg,
            "district": "",
            "neighborhood": "",
            "display_name": f"{reg} bölgesi",
            "osm_class": "",
            "osm_type": "",
            "addresstype": "",
            "has_house_number": False,
            "live": False,
        }


def forward_geocode(query):
    try:
        q = urllib.parse.quote(query)
        url = f"https://nominatim.openstreetmap.org/search?format=json&limit=1&addressdetails=1&accept-language=tr&q={q}"
        r = _get(url, timeout=TIMEOUT).json()
        if r:
            item = r[0]
            addr = item.get("address", {})
            country_code = str(addr.get("country_code") or "tr").lower()
            country = str(addr.get("country") or ("Türkiye" if country_code == "tr" else country_code.upper()))
            city = (addr.get("province") or addr.get("state") or addr.get("city") or query.split()[0]).replace(" İli", "").strip()
            district = (addr.get("town") or addr.get("county") or addr.get("city_district") or "").strip()
            neighborhood = (addr.get("suburb") or addr.get("neighbourhood") or addr.get("village") or "").strip()
            return {
                "lat": float(item["lat"]),
                "lon": float(item["lon"]),
                "country": country,
                "country_code": country_code,
                "city": city,
                "district": district,
                "neighborhood": neighborhood,
                "display_name": item.get("display_name", query),
            }
    except Exception:
        pass
    for k, (rlat, rlon) in REGIONS.items():
        if k.lower() in query.lower():
            return {"lat": rlat, "lon": rlon, "city": k, "district": "", "neighborhood": "", "display_name": k}
    return None


# ---------- Modül 1: Sentinel-2 10m Uydu Arazi Doğrulama ----------
LULC_CLASSES = {
    "5": ("Tarım Arazisi (Crops)", True),
    "11": ("Açık Arazi / Mera (Rangeland)", True),
    "8": ("Çıplak Toprak (Bare Ground)", True),
    "2": ("Ağaçlık / Meyve Bahçesi (Trees)", True),
    "4": ("Sulak Bitki Örtüsü (Flooded Vegetation)", True),
    "7": ("Yerleşim / Bina / Asfalt (Built Area)", False),
    "1": ("Su Kütlesi (Göl / Deniz / Nehir)", False),
    "9": ("Kar / Buz", False),
}


def sentinel2_landcover(lat, lon):
    geom = urllib.parse.quote(json.dumps({"x": lon, "y": lat, "spatialReference": {"wkid": 4326}}))
    url = (
        "https://ic.imagery1.arcgis.com/arcgis/rest/services/Sentinel2_10m_LandCover/ImageServer/identify"
        f"?geometry={geom}&geometryType=esriGeometryPoint&returnGeometry=false&returnCatalogItems=false&f=json"
    )
    r = _get(url, timeout=SHORT_TIMEOUT)
    val = str(r.json().get("value", "")).strip()
    if val in LULC_CLASSES:
        label, ok = LULC_CLASSES[val]
        return {"code": val, "label": label, "suitable": ok}
    return None


def get_terrain_profile(lat, lon, polygon=None):
    """Poligon içi ve köşe noktalarının toplu rakım sorgusuyla ortalama rakım ve eğim (%) hesaplar."""
    pts = []
    if polygon and len(polygon) >= 3:
        pts.extend(polygon_sample_points(polygon, max_pts=5))
        step = max(1, len(polygon) // 4)
        for p in polygon[::step][:4]:
            pts.append((round(float(p[0]), 6), round(float(p[1]), 6)))
    else:
        # Tek nokta verildiyse ~120 m çapında 4 komşu noktayla yerel eğim örnekle
        d = 0.0011
        pts = [(lat, lon), (lat + d, lon), (lat - d, lon), (lat, lon + d), (lat, lon - d)]

    # Tekil tut
    uniq = []
    for p in pts:
        if p not in uniq:
            uniq.append(p)
    pts = uniq[:9]

    lats_s = ",".join(str(p[0]) for p in pts)
    lons_s = ",".join(str(p[1]) for p in pts)
    elevs = []
    for attempt in range(2):
        try:
            r = _get(f"https://api.open-meteo.com/v1/elevation?latitude={lats_s}&longitude={lons_s}", timeout=TIMEOUT)
            raw = r.json().get("elevation") or []
            elevs = [float(v) for v in raw if v is not None]
            if elevs:
                break
        except Exception:
            if attempt == 0:
                time.sleep(0.35)

    if not elevs:
        return {
            "elevation_m": 500, "min_elev": 500, "max_elev": 500,
            "slope_pct": 0.0, "terrain_class": "Doğrulanamadı (Yedek)", "terrain_mode": "normal", "live": False, "is_fallback": True,
        }

    el_avg = round(float(np.mean(elevs)))
    el_min = round(float(min(elevs)))
    el_max = round(float(max(elevs)))
    slope_pct = 0.0
    if len(elevs) == len(pts) and len(pts) >= 2:
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                dist_m = max(15.0, haversine(pts[i][0], pts[i][1], pts[j][0], pts[j][1]) * 1000.0)
                sl = abs(elevs[i] - elevs[j]) / dist_m * 100.0
                if sl > slope_pct:
                    slope_pct = sl
    slope_pct = round(slope_pct, 1)

    if el_avg > 2350 or slope_pct > 60:
        t_class, t_mode = "Dağlık / Taşlık / Aşırı Eğimli", "blocked"
    elif slope_pct > 38:
        t_class, t_mode = "Çok Dik Yamaç (Uydu Kontrolüne Bağlı)", "steep_check"
    elif slope_pct >= 15:
        t_class, t_mode = "Eğimli Yamaç Arazi", "orchard_only"
    elif slope_pct >= 6:
        t_class, t_mode = "Hafif Eğimli Arazi", "normal"
    else:
        t_class, t_mode = "Düz / Hafif Dalgalı Arazi", "normal"

    return {
        "elevation_m": el_avg, "min_elev": el_min, "max_elev": el_max,
        "slope_pct": slope_pct, "terrain_class": t_class, "terrain_mode": t_mode, "live": True, "is_fallback": False,
    }


def sentinel2_polygon_histogram(polygon):
    """Çizilen poligonun içindeki TÜM 10m×10m Sentinel-2 piksellerini tek istekte sayar.
    Dönüş: {class_code_str: pixel_count} veya başarısızsa None."""
    if not polygon or len(polygon) < 3:
        return None
    ring = [[float(p[1]), float(p[0])] for p in polygon]
    if ring[0] != ring[-1]:
        ring.append(ring[0])
    geom = {"rings": [ring], "spatialReference": {"wkid": 4326}}
    url = "https://ic.imagery1.arcgis.com/arcgis/rest/services/Sentinel2_10m_LandCover/ImageServer/computeHistograms"
    try:
        r = httpx.post(
            url,
            data={
                "geometry": json.dumps(geom),
                "geometryType": "esriGeometryPolygon",
                "pixelSize": json.dumps({"x": 0.0001, "y": 0.0001, "spatialReference": {"wkid": 4326}}),
                "f": "json",
            },
            timeout=TIMEOUT,
            headers=UA,
        )
        if r.status_code != 200:
            return None
        hists = r.json().get("histograms") or []
        if not hists:
            return None
        h = hists[0]
        counts = h.get("counts") or []
        min_v = float(h.get("min", -0.5))
        max_v = float(h.get("max", len(counts) - 0.5))
        size = len(counts)
        if not size:
            return None
        step = (max_v - min_v) / size
        out = {}
        for i, cnt in enumerate(counts):
            if cnt and int(cnt) > 0:
                code = str(int(round(min_v + (i + 0.5) * step)))
                if code in LULC_CLASSES:
                    out[code] = out.get(code, 0) + int(cnt)
        return out if out else None
    except Exception:
        return None


def validate_land(lat, lon, polygon=None, geo=None, terrain=None):
    el_m = (terrain or {}).get("elevation_m", 500)
    slope = (terrain or {}).get("slope_pct", 0.0)
    t_mode = (terrain or {}).get("terrain_mode", "normal")

    # 1) Poligon varsa TÜM 10m piksellerini tek seferde tara (ev/ahır/yol asla kaçmaz)
    pixel_counts = sentinel2_polygon_histogram(polygon) if (polygon and len(polygon) >= 3) else None
    scan_mode = "10m tam piksel taraması"

    # 2) Tek nokta veya histogram erişilemezse nokta örneklemine düş
    if not pixel_counts:
        pts = polygon_sample_points(polygon, max_pts=9) if (polygon and len(polygon) >= 3) else [(lat, lon)]
        pixel_counts = {}
        scan_mode = f"{len(pts)} iç nokta taraması"
        try:
            with ThreadPoolExecutor(max_workers=len(pts)) as ex:
                futs = [ex.submit(sentinel2_landcover, la, lo) for la, lo in pts]
                for f in futs:
                    try:
                        res = f.result()
                        if res:
                            pixel_counts[res["code"]] = pixel_counts.get(res["code"], 0) + 1
                    except Exception:
                        pass
        except Exception:
            pass

    if pixel_counts:
        total = sum(pixel_counts.values())
        bad_counts = {k: v for k, v in pixel_counts.items() if not LULC_CLASSES[k][1]}
        good_counts = {k: v for k, v in pixel_counts.items() if LULC_CLASSES[k][1]}
        bad_total = sum(bad_counts.values())
        good_total = sum(good_counts.values())
        bad_ratio = bad_total / max(1, total)
        good_ratio = good_total / max(1, total)
        built_ratio = pixel_counts.get("7", 0) / max(1, total)

        # Ağır yapılaşma / su / kar (%35 ve üzeri) -> KESİN ENGELLE
        if bad_ratio >= 0.35 or not good_counts:
            top_bad_code = max(bad_counts, key=lambda k: bad_counts[k]) if bad_counts else "7"
            top_bad = LULC_CLASSES[top_bad_code][0]
            pct = round(bad_ratio * 100)
            return dict(
                suitable=False,
                landcover_class=top_bad,
                landcover_ratio=pct,
                built_ratio_pct=round(built_ratio * 100, 1),
                plantable_ratio=round(good_ratio, 3),
                has_partial_building=(built_ratio > 0),
                sample_count=total,
                terrain_mode="blocked",
                source="Sentinel-2 10m Deep Learning Land Cover (Tam Piksel Taraması)",
                reason=f"Sentinel-2 10m uydu taramasına göre çizilen alanın %{pct}'i '{top_bad}' sınıfındadır ({bad_total}/{total} piksel). Lütfen bina, yol veya su içermeyen bir tarım parseli seçin.",
            )

        top_code = max(good_counts, key=lambda k: good_counts[k])
        top_good = LULC_CLASSES[top_code][0]
        pct = round(good_ratio * 100)
        bad_pct = round(bad_ratio * 100, 1)
        has_partial = (bad_ratio >= 0.08)

        # Karadeniz vb. yeşil ağaçlık/tarım yamaçları (%38–60 eğim, <=1150 m rakım): teraslı çay/fındık/kivi izni
        steep_green_ok = (38 < slope <= 60) and (el_m <= 1150) and (top_code in ("2", "5"))

        # Dağlık / taşlık / aşırı eğimli arazi engeli
        if el_m > 2350 or slope > 60 or (slope > 38 and not steep_green_ok) or (top_code == "8" and (el_m > 1650 or slope > 22)):
            if terrain is not None:
                terrain["terrain_mode"] = "blocked"
                terrain["terrain_class"] = "Dağlık / Taşlık / Aşırı Eğimli"
            return dict(
                suitable=False,
                landcover_class=f"Dağlık / Taşlık / Aşırı Eğimli ({top_good})",
                landcover_ratio=0,
                built_ratio_pct=round(built_ratio * 100, 1),
                plantable_ratio=0.0,
                has_partial_building=has_partial,
                sample_count=total,
                terrain_mode="blocked",
                source="Sentinel-2 10m + Open-Meteo Rakım/Eğim Analizi",
                reason=f"Bölge tarımsal üretime uygun değildir: rakım {el_m} m, eğim %{slope}, arazi örtüsü '{top_good}'. Yüksek/taşlık veya dik yamaçlarda mekanize tarım yapılamaz.",
            )

        partial_note = ""
        partial_warning = ""
        if has_partial:
            top_bad_code = max(bad_counts, key=lambda k: bad_counts[k])
            top_bad_lbl = LULC_CLASSES[top_bad_code][0]
            partial_warning = (
                f"Çizilen parselin içinde %{bad_pct} oranında '{top_bad_lbl}' ({bad_total}/{total} piksel) tespit edildi. "
                f"Yapı/bina alanı ekilebilir alandan otomatik düşüldü; daha hassas analiz için evi dışarıda bırakarak çizebilirsiniz."
            )
            partial_note = f" · %{bad_pct} yapı/bina tespit edildi (net alandan düşüldü)"

        if steep_green_ok:
            if terrain is not None:
                terrain["terrain_mode"] = "orchard_only"
                terrain["terrain_class"] = "Dik Yeşil Yamaç / Teraslama"
            return dict(
                suitable=True,
                landcover_class=f"Dik Yeşil Yamaç / Teraslama · {top_good}",
                landcover_ratio=pct,
                built_ratio_pct=bad_pct,
                plantable_ratio=round(good_ratio, 3),
                has_partial_building=has_partial,
                partial_warning=partial_warning,
                sample_count=total,
                terrain_mode="orchard_only",
                source="Sentinel-2 10m + Open-Meteo Rakım/Eğim Analizi",
                reason=f"Dik Yeşil Yamaç Arazisi (eğim %{slope}, rakım {el_m} m): Mekanize tarla sürümü yapılamaz; yalnızca teraslı çay, fındık, kivi, zeytin veya çok yıllık meyve bahçesi önerilir.{partial_note}",
            )

        if t_mode == "orchard_only":
            return dict(
                suitable=True,
                landcover_class=f"Eğimli Yamaç · {top_good}",
                landcover_ratio=pct,
                built_ratio_pct=bad_pct,
                plantable_ratio=round(good_ratio, 3),
                has_partial_building=has_partial,
                partial_warning=partial_warning,
                sample_count=total,
                terrain_mode="orchard_only",
                source="Sentinel-2 10m + Open-Meteo Rakım/Eğim Analizi",
                reason=f"Eğimli Yamaç Arazi (eğim %{slope}, rakım {el_m} m): Tarla sürümü erozyon riski taşır; meyve ağaçları, bağcılık, zeytin, çay, fındık, lavanta veya teraslı tarım önerilir.{partial_note}",
            )

        return dict(
            suitable=True,
            landcover_class=(f"{top_good} (+%{bad_pct} Yapı/Bina)" if has_partial else top_good),
            landcover_ratio=pct,
            built_ratio_pct=bad_pct,
            plantable_ratio=round(good_ratio, 3),
            has_partial_building=has_partial,
            partial_warning=partial_warning,
            sample_count=total,
            terrain_mode="normal",
            source=f"Sentinel-2 10m ({scan_mode}) + Open-Meteo Eğim",
            reason=f"Uydu sınıfı: {top_good} (alanın %{pct}'i ekilebilir · {total} piksel tarandı · rakım {el_m} m, eğim %{slope}){partial_note}.",
        )

    # Sentinel-2 erişilemezse rakım/eğim ve bina kontrolü
    if el_m > 2350 or slope > 38:
        return dict(
            suitable=False,
            landcover_class="Dağlık / Aşırı Eğimli Arazi",
            landcover_ratio=0,
            sample_count=len(pts),
            terrain_mode="blocked",
            source="Open-Meteo Rakım/Eğim Analizi",
            reason=f"Rakım ({el_m} m) veya eğim (%{slope}) tarımsal üretim sınırının üzerindedir.",
        )

    if geo and geo.get("live"):
        if geo.get("has_house_number") or geo.get("osm_class") == "building" or geo.get("addresstype") == "building":
            return dict(
                suitable=False,
                landcover_class="Bina (OSM Yedek)",
                landcover_ratio=100,
                sample_count=1,
                terrain_mode="blocked",
                source="OpenStreetMap Nominatim (Sentinel-2 erişilemedi)",
                reason="İşaretlenen noktada doğrudan bina/kapı numarası tespit edildi.",
            )
    return dict(
        suitable=True,
        landcover_class="Doğrulanamadı (Çevrimdışı)",
        landcover_ratio=100,
        sample_count=len(pts),
        terrain_mode=t_mode,
        source="Çevrimdışı yedek doğrulama",
        reason="Uydu arazi örtüsü servisine ulaşılamadı; parsel rakım/eğim sınırları içinde uygun varsayıldı.",
    )


# ---------- Toprak (Saf Koordinat Bazlı ISRIC SoilGrids 250m + USDA Doku Üçgeni — Ezber Yok) ----------
_SOIL_CACHE = {}


def soil_texture(clay, sand):
    if sand >= 55:
        return "kumlu"
    if clay >= 34:
        return "killi"
    return "tinli"


def _query_soilgrids_once(lat, lon, timeout=9.0, retries=2):
    """Belirli (lat, lon) koordinatı için ISRIC SoilGrids 250m gerçek verisini çeker.
    Dönüş: (ph, clay, sand, soc) veya kentsel maske için 'MASKED', ağ hatası için None."""
    props = ["phh2o", "clay", "sand", "soc"]
    qs = "&".join(f"property={p}" for p in props)
    url = f"https://rest.isric.org/soilgrids/v2.0/properties/query?lon={lon:.5f}&lat={lat:.5f}&{qs}&depth=0-5cm&value=mean"
    for attempt in range(retries):
        try:
            r = _get(url, timeout=timeout)
            vals = {}
            for l in r.json().get("properties", {}).get("layers", []):
                vals[l["name"]] = l["depths"][0]["values"].get("mean")
            if vals.get("phh2o") is None or vals.get("clay") is None or vals.get("sand") is None:
                return "MASKED"
            return (
                round(vals["phh2o"] / 10.0, 1),
                round(vals["clay"] / 10.0, 1),
                round(vals["sand"] / 10.0, 1),
                round((vals.get("soc") or 180) / 10.0, 1),
            )
        except Exception:
            if attempt + 1 < retries:
                time.sleep(0.45)
    return None


def get_soil(lat, lon):
    """Koordinatın gerçek ISRIC SoilGrids 250m toprak verisini çeker.
    Şehir/bölge ezberi YAPMAZ: yalnızca o koordinat kentsel beton maskeli ('null') ise
    1.5 km -> 4 km -> 9 km en yakın doğal SoilGrids hücresini bulur; servis tamamen kapalıysa
    uydurma toprak üretmek yerine soil_unavailable=True döner."""
    lat_f, lon_f = float(lat), float(lon)
    ck = (round(lat_f, 3), round(lon_f, 3))
    cached = _SOIL_CACHE.get(ck)
    if cached and (time.time() - cached[0]) < 600:
        return dict(cached[1])

    res = _query_soilgrids_once(lat_f, lon_f, timeout=9.0, retries=2)
    if isinstance(res, tuple):
        ph, clay, sand, soc = res
        silt = round(max(0.0, 100.0 - clay - sand), 1)
        out = dict(
            ph=ph, clay=clay, sand=sand, silt=silt, organic=soc,
            texture=soil_texture(clay, sand),
            source=f"ISRIC SoilGrids 250m (Tam koordinat: {lat_f:.4f}, {lon_f:.4f})",
            is_fallback=False,
            soil_unavailable=False,
        )
        det_code = soilgrids_to_detailed_class(out)
        out["detailed_code"] = det_code
        out["detailed_class"] = SOIL_PROFILES[det_code]["name"]
        _SOIL_CACHE[ck] = (time.time(), out)
        return dict(out)

    # Kentsel/beton maskeli hücre (veya ilk noktada boşluk) -> en yakın gerçek doğal SoilGrids hücresini tara
    if res == "MASKED":
        for delta, km_lbl in ((0.015, "~1.5 km"), (0.04, "~4 km"), (0.085, "~9 km")):
            ring = [
                (lat_f + delta, lon_f),
                (lat_f - delta, lon_f),
                (lat_f, lon_f + delta),
                (lat_f, lon_f - delta),
            ]
            valid = []
            # ISRIC rate-limit tetiklememek için max 2 paralel istek
            with ThreadPoolExecutor(max_workers=2) as ex:
                futs = [ex.submit(_query_soilgrids_once, rla, rlo, 8.0, 1) for rla, rlo in ring]
                for f in futs:
                    v = f.result()
                    if isinstance(v, tuple):
                        valid.append(v)
            if valid:
                ph = round(float(np.median([v[0] for v in valid])), 1)
                clay = round(float(np.median([v[1] for v in valid])), 1)
                sand = round(float(np.median([v[2] for v in valid])), 1)
                silt = round(max(0.0, 100.0 - clay - sand), 1)
                soc = round(float(np.median([v[3] for v in valid])), 1)
                out = dict(
                    ph=ph, clay=clay, sand=sand, silt=silt, organic=soc,
                    texture=soil_texture(clay, sand),
                    source=f"ISRIC SoilGrids 250m (Seçilen nokta yerleşim/beton maskeli — {km_lbl} en yakın {len(valid)} doğal hücrenin medyanı)",
                    is_fallback=False,
                    soil_unavailable=False,
                )
                det_code = soilgrids_to_detailed_class(out)
                out["detailed_code"] = det_code
                out["detailed_class"] = SOIL_PROFILES[det_code]["name"]
                _SOIL_CACHE[ck] = (time.time(), out)
                return dict(out)

    # ISRIC SoilGrids geçici olarak tamamen erişilemiyorsa ezber şehir tahmini UYDURMA; dürüstçe bildir
    return dict(
        ph=7.0, clay=25.0, sand=35.0, silt=40.0, organic=20.0,
        texture="tinli",
        source="ISRIC SoilGrids sunucusuna şu an ulaşılamadı (ezber tahmin üretilmedi — fotoğraf yükleyebilir veya tekrar deneyebilirsiniz)",
        is_fallback=True,
        soil_unavailable=True,
    )


# ---------- İklim (NASA POWER) & Rakım (Open-Meteo) ----------
def get_elevation(lat, lon):
    for attempt in range(2):
        try:
            r = _get(f"https://api.open-meteo.com/v1/elevation?latitude={lat}&longitude={lon}", timeout=TIMEOUT)
            el = r.json().get("elevation")
            if el and len(el) > 0 and el[0] is not None:
                return round(float(el[0]))
        except Exception:
            if attempt == 0:
                time.sleep(0.35)
    return 500


def get_climate(lat, lon):
    try:
        url = (
            "https://power.larc.nasa.gov/api/temporal/climatology/point?parameters=T2M,PRECTOTCORR,RH2M"
            f"&community=AG&longitude={lon}&latitude={lat}&format=JSON"
        )
        j = _get(url).json()
        p = j["properties"]["parameter"]
        coords = (j.get("geometry") or {}).get("coordinates") or []
        nasa_elev = round(float(coords[2]), 1) if len(coords) >= 3 and coords[2] is not None else None
        mons = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
        days = [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        t = [round(float(p["T2M"][m]), 1) for m in mons]
        rain_m = [round(float(p["PRECTOTCORR"][m]) * d, 1) for m, d in zip(mons, days)]
        rh_m = [round(float(p["RH2M"][m]), 1) for m in mons] if "RH2M" in p else [62.0] * 12
        return dict(
            temp=t,
            rain=rain_m,
            rh=rh_m,
            winter_t=round(min(t), 1),
            summer_t=round(max(t), 1),
            mean_t=round(float(np.mean(t)), 1),
            annual_rain=round(float(sum(rain_m)), 1),
            mean_rh=round(float(np.mean(rh_m)), 1),
            elevation=500,
            nasa_grid_elev=nasa_elev,
            lapse_delta_c=0.0,
            source="NASA POWER (Çok Yıllık İklim Arşivi)",
            is_fallback=False,
        )
    except Exception:
        mean = 16.5 - 0.8 * (lat - 37)
        amp = 10.5
        t = [round(mean - amp * math.cos(2 * math.pi * (m + 0.5) / 12), 1) for m in range(12)]
        base = 560 if lon < 33 else 460
        w = [1.6, 1.4, 1.2, 1.0, 0.7, 0.4, 0.2, 0.2, 0.5, 0.9, 1.4, 1.7]
        s = sum(w)
        rain = [round(base * x / s, 1) for x in w]
        return dict(
            temp=t,
            rain=rain,
            rh=[62.0] * 12,
            winter_t=round(min(t), 1),
            summer_t=round(max(t), 1),
            mean_t=round(float(np.mean(t)), 1),
            annual_rain=round(float(sum(rain)), 1),
            mean_rh=62.0,
            elevation=500,
            nasa_grid_elev=None,
            lapse_delta_c=0.0,
            source="Yedek enlem tabanlı iklim tahmini (NASA POWER erişilemedi)",
            is_fallback=True,
        )


def apply_lapse_rate(clim, parcel_elev):
    """NASA POWER 55km kaba ızgara rakımı ile parselin gerçek 30m rakımı arasındaki farkı
    standart çevresel sıcaklık gradyanıyla (0.60°C / 100 m) indirger."""
    clim["elevation"] = parcel_elev
    nasa_elev = clim.get("nasa_grid_elev")
    if nasa_elev is None or clim.get("is_fallback"):
        return clim
    diff_m = float(nasa_elev) - float(parcel_elev)
    if abs(diff_m) < 80.0:
        return clim
    delta = max(-5.5, min(5.5, (diff_m / 100.0) * 0.60))
    t_adj = [round(x + delta, 1) for x in clim["temp"]]
    clim["temp"] = t_adj
    clim["winter_t"] = round(min(t_adj), 1)
    clim["summer_t"] = round(max(t_adj), 1)
    clim["mean_t"] = round(float(np.mean(t_adj)), 1)
    clim["lapse_delta_c"] = round(delta, 1)
    sign = "+" if delta > 0 else ""
    clim["source"] = f"NASA POWER + 30m Rakım İndirgemesi ({round(nasa_elev)}m→{round(parcel_elev)}m, {sign}{round(delta, 1)}°C)"
    return clim


# ---------- Detaylı 7 ve 16 Günlük Hava Durumu Analizi (Open-Meteo) ----------
def get_forecast(lat, lon, days=16):
    try:
        d_req = max(7, min(16, int(days)))
        url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
            "precipitation_probability_max,wind_speed_10m_max,et0_fao_evapotranspiration"
            f"&timezone=auto&forecast_days={d_req}"
        )
        d = _get(url).json()["daily"]
        dates = d["time"]
        codes = d.get("weather_code", [0] * len(dates))
        tmax = d["temperature_2m_max"]
        tmin = d["temperature_2m_min"]
        rain = d["precipitation_sum"]
        prob = d.get("precipitation_probability_max", [0] * len(dates))
        wind = d.get("wind_speed_10m_max", [0] * len(dates))
        et0 = d.get("et0_fao_evapotranspiration", [0] * len(dates))

        days_list = []
        weather_alerts = []
        for i, dt in enumerate(dates):
            wc = int(codes[i] or 0)
            desc, icon = WMO_TR.get(wc, ("Değişken", "partly"))
            rn = round(float(rain[i] or 0), 1)
            pr = int(prob[i] or 0)
            t_hi = round(float(tmax[i] or 0), 1)
            t_lo = round(float(tmin[i] or 0), 1)
            wn = round(float(wind[i] or 0), 1)
            ev = round(float(et0[i] or 0), 1)

            if rn >= 4.0 or pr >= 65:
                irrig_note = "İPTAL — Yağış bekleniyor"
            elif wn >= 30.0:
                irrig_note = "DİKKAT — Rüzgarlı (yağmurlama yapmayın)"
            elif t_hi >= 34.0 or ev >= 6.0:
                irrig_note = "ARTIR — Yüksek sıcaklık/buharlaşma"
            else:
                irrig_note = "UYGUN — Sabah erken damla sulama"

            days_list.append({
                "date": dt, "code": wc, "desc": desc, "icon": icon,
                "tmin": t_lo, "tmax": t_hi, "rain_mm": rn, "rain_prob": pr,
                "wind_kmh": wn, "et0_mm": ev, "irrig_advice": irrig_note,
            })

            if i < 7:
                if t_lo <= 2.0:
                    weather_alerts.append(dict(type="Zirai Don Riski", severity="yüksek", date=dt,
                                               text=f"{dt} tarihinde en düşük sıcaklık {t_lo}°C bekleniyor. Hassas fideleri örtü altına alın."))
                if rn >= 25.0:
                    weather_alerts.append(dict(type="Kuvvetli Yağış / Sel", severity="yüksek", date=dt,
                                               text=f"{dt} tarihinde {rn} mm yağış bekleniyor. Drenaj kanallarını kontrol edin, sulamayı kapatın."))
                if wn >= 45.0:
                    weather_alerts.append(dict(type="Şiddetli Rüzgar / Fırtına", severity="orta", date=dt,
                                               text=f"{dt} tarihinde rüzgar {wn} km/sa hıza çıkabilir. İlaçlama yapmayın, örtü/herekleri sabitleyin."))
                if t_hi >= 36.0:
                    weather_alerts.append(dict(type="Sıcak Stresi", severity="orta", date=dt,
                                               text=f"{dt} tarihinde sıcaklık {t_hi}°C'ye ulaşıyor. Sabah erken damla sulama süresini artırın."))

        return dict(
            dates=dates[:7], rain=rain[:7], tmin=tmin[:7], tmax=tmax[:7],
            days=days_list[:7], days_all=days_list, weather_alerts=weather_alerts,
            source="Open-Meteo (Canlı Meteoroloji Analizi)", live=True,
        )
    except Exception:
        return dict(
            dates=[], rain=[], tmin=[], tmax=[], days=[], days_all=[], weather_alerts=[],
            source="Canlı hava tahmini alınamadı", live=False,
        )


# ---------- Modül 3: Gelişmiş Ürün Önerisi & Maliyet-Kâr Motoru ----------
def _crop_score_value(v, lo, hi, tol):
    """Gerçekçi FAO AEZ benzeri çan/yamuk uygunluk eğrisi:
    - Tam merkez optimum: 0.95
    - Bandın yarısına doğru: ~0.88
    - Bandın sınırında (lo / hi): 0.78
    - Sınır dışında: 0.76'dan 0.05'e yumuşak düşüş
    """
    if lo <= v <= hi:
        mid = (lo + hi) / 2.0
        half = max((hi - lo) / 2.0, 0.1)
        rel = abs(v - mid) / half  # 0 (merkez) -> 1 (sınır)
        return round(0.95 - 0.17 * (rel ** 1.35), 4)
    d = (lo - v) if v < lo else (v - hi)
    return max(0.05, round(0.76 * (1.0 - d / tol), 4))


FLAT_ROW_CROPS = {"Buğday", "Arpa", "Mısır", "Pamuk", "Şeker Pancarı", "Çeltik (Pirinç)", "Domates", "Patates", "Karpuz", "Kavun", "Soğan", "Ayçiçeği"}
HILLSIDE_TREE_CROPS = {"Zeytin", "Badem", "Ceviz", "Üzüm", "Fındık", "Çay", "Kivi", "Kiraz", "İncir", "Antep Fıstığı", "Lavanta", "Elma", "Kayısı", "Nar", "Limon", "Portakal", "Mandalina"}
# Nisan-Eylül arasında yetişen yazlık tek yıllık ürünler (Ocak ayı kış soğuğundan etkilenmezler!)
SUMMER_ANNUAL_CROPS = {
    "Yer Fıstığı", "Soya", "Mısır", "Pamuk", "Ayçiçeği", "Karpuz", "Kavun",
    "Domates", "Biber", "Patlıcan", "Salatalık", "Patates", "Soğan",
    "Fasulye", "Nohut", "Mercimek", "Şeker Pancarı", "Çeltik (Pirinç)",
}


MONTH_FULL_TR = [
    "", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]


def tarla_planting_window(crop_name, c, clim):
    """Ürünün biyolojisi ve parselin gerçek kış/rakım iklimine göre en uygun ekim/dikim mevsimini,
    önerilen başlangıç tarihini ve mevsim dışı uyarısını hesaplar."""
    today = datetime.date.today()
    cur_m = today.month
    win_t = float(clim.get("winter_t", 4.0))
    mild = win_t >= 8.5
    cold = win_t <= 0.5
    cat = c.get("category", "")

    if crop_name in ("Buğday", "Arpa"):
        months = [9, 10] if cold else ([11, 12] if mild else [10, 11])
        label = "Erken Sonbahar (Eylül – Ekim)" if cold else ("Geç Sonbahar (Kasım – Aralık)" if mild else "Sonbahar Ekimi (Ekim – Kasım)")
    elif crop_name in ("Domates", "Biber", "Patlıcan", "Salatalık", "Karpuz", "Kavun", "Pamuk", "Mısır", "Yer Fıstığı", "Soya", "Çeltik (Pirinç)", "Ayçiçeği"):
        months = [3, 4, 5] if mild else ([5, 6] if cold else [4, 5])
        label = "Erken İlkbahar (Mart – Mayıs)" if mild else ("Geç İlkbahar / Don Sonrası (Mayıs – Haziran)" if cold else "İlkbahar Ekimi (Nisan – Mayıs)")
    elif crop_name in ("Şeker Pancarı", "Patates", "Nohut", "Fasulye"):
        months = [2, 3, 4] if mild else ([4, 5] if cold else [3, 4])
        label = "Erken İlkbahar (Şubat – Nisan)" if mild else ("İlkbahar (Nisan – Mayıs)" if cold else "Erken İlkbahar (Mart – Nisan)")
    elif crop_name in ("Mercimek", "Soğan"):
        months = [10, 11, 2, 3] if mild else [3, 4]
        label = "Sonbahar (Ekim–Kasım) veya Erken İlkbahar (Şubat–Mart)" if mild else "Erken İlkbahar Ekimi (Mart – Nisan)"
    elif crop_name == "Çilek":
        months = [3, 4, 8, 9]
        label = "İlkbahar (Mart – Nisan) veya Yaz Dikimi (Ağustos – Eylül)"
    elif c.get("frost_sensitive"):
        months = [3, 4, 5]
        label = "İlkbahar Fidan Dikimi (Mart – Mayıs, don sonrası)"
    elif cat in ("Meyve", "Tıbbi/Aromatik") or crop_name in ("Üzüm", "Zeytin", "Çay", "Fındık", "Lavanta", "Isparta Gülü"):
        months = [3, 4, 11] if cold else [11, 12, 2, 3]
        label = "Geç Sonbahar (Kasım) veya İlkbahar Fidan Dikimi (Mart – Nisan)" if cold else "Sonbahar (Kasım – Aralık) veya Kış Sonu Fidan Dikimi (Şubat – Mart)"
    else:
        s0, s1 = c.get("season", (4, 9))
        months = [s0, min(12, s0 + 1)]
        label = f"{MONTH_FULL_TR[s0]} – {MONTH_FULL_TR[min(12, s0 + 1)]} Ekimi"

    in_now = cur_m in months
    if in_now:
        rec_date = today.isoformat()
        alert = ""
    else:
        next_m = next((m for m in sorted(months) if m > cur_m), sorted(months)[0])
        next_yr = today.year + (1 if next_m < cur_m else 0)
        rec_date = datetime.date(next_yr, next_m, 10).isoformat()
        alert = (
            f"Şu an ({MONTH_FULL_TR[cur_m]}) {crop_name} için açık tarla ekim/dikim dönemi değil. "
            f"En uygun dönem: {label} (sıradaki en yakın ideal başlangıç: {MONTH_FULL_TR[next_m]} {next_yr})."
        )
    return {
        "planting_season": label,
        "sow_months": months,
        "in_planting_window_now": in_now,
        "recommended_start_date": rec_date,
        "season_alert": alert,
    }


PRODUCTION_MODES = {
    "acik_tarla": {
        "label": "Açık Tarla (Sulu / Standart)",
        "summary": "Standart açık arazi üretimi. Toprak yapısı, yağış, rakım ve sulama imkânı birlikte değerlendirilir.",
    },
    "kuru_tarim": {
        "label": "Kuru Tarım (Sulamasız / Yağmura Dayalı)",
        "summary": "Sulama altyapısı olmayan kıraç araziler için yalnızca yağmura dayalı ve kuraklığa dayanıklı ürünler önerilir; sulama maliyeti 0 ₺ alınır.",
    },
    "sera": {
        "label": "Örtü Altı Sera (Plastik / Cam Sera)",
        "summary": "Sera içi iklim korumasıyla (+8.5°C kış koruması) yüksek verimli örtü altı sebze, çilek, muz ve kesme çiçek türleri seçilir; tahıl ve boylu meyve ağaçları elenir.",
    },
    "topraksiz": {
        "label": "Topraksız Tarım (Hidroponik / Kokopit Sera)",
        "summary": "Doğal toprak kusurlarından (taşlı/ağır killi/kireçli) tamamen bağımsızdır; traktör/mazot ihtiyacı neredeyse sıfırdır (~1 L/da), EC/pH besin tankıyla maksimum verim alınır.",
    },
    "alcak_tunel": {
        "label": "Alçak Tünel / Malçlı Erkenci",
        "summary": "İlkbahar/sonbahar dönemini 3–4 hafta erkene çeker (+3.5°C koruma), erkenci pazar fiyatı ve verimde %20–25 artış sağlar.",
    },
}

GREENHOUSE_CROPS = {"Domates", "Salatalık", "Biber", "Patlıcan", "Çilek", "Muz", "Kavun", "Karpuz", "Fasulye", "Isparta Gülü"}
HYDROPONIC_CROPS = {"Domates", "Salatalık", "Biber", "Patlıcan", "Çilek"}
LOW_TUNNEL_CROPS = {"Domates", "Biber", "Patlıcan", "Salatalık", "Karpuz", "Kavun", "Çilek", "Fasulye", "Patates"}


def _adapt_guide_for_mode(guide, mode, crop_name):
    g = dict(guide)
    if mode == "sera":
        g["toprak_hazirligi"] = f"[SERA] {g['toprak_hazirligi']} Sera içi solarizasyon veya iyi yanmış organik kompost + damla sulama hatlarını dikim öncesi tamamlayın."
        g["sulama_programi"] = f"[SERA — YAĞMUR GİRMEZ] Sera içine yağmur girmediği için dış yağışta sulama iptal edilmez; nem yüksekken su miktarı %25 azaltılıp havalandırma açılır. {g['sulama_programi']}"
        g["budama_baglama"] = f"[SERA] Yüksek tel sistemine ip askısı, haftalık koltuk alma, alt yaprak açma ve tozlaşma için bombus arı kovanı kullanın. {g['budama_baglama']}"
        g["ilaclama_programi"] = f"[SERA] Havalandırma pencerelerine 50 mesh böcek tülü çekin; yüksek nemde kurşuni küf (Botrytis) ve Tuta/beyazsineğe karşı sarı-mavi yapışkan tuzak asın. {g['ilaclama_programi']}"
    elif mode == "topraksiz":
        g["toprak_hazirligi"] = f"[TOPRAKSIZ / KOKOPİT] Doğal arazi toprağı kullanılmaz! Zemine beyaz yansıtıcı örtü serip drenaj kanalları üzerine 100 cm kokopit/perlit yetiştirme torbaları yerleştirin (traktör sürümü yoktur)."
        g["sulama_programi"] = f"[HİDROPONİK OTOMASYON] Günde 6–12 kısa darbeli damlatma (fertirigasyon) yapılır; her sulamada %15–25 drenaj çıkışı hedeflenir. Dış yağıştan tamamen bağımsızdır."
        g["gubreleme"] = f"[EC & pH BESİN TANKI] A+B stok tanklarıyla çözelti pH'ı 5.5–6.2, EC değeri {crop_name} için 1.8–3.0 mS/cm bandında günlük takip edilir."
        g["budama_baglama"] = f"[TOPRAKSIZ SERA] Yüksek tel askı sistemi, düzenli koltuk/yaprak temizliği ve bombus arısıyla tozlaşma uygulanır. {g['budama_baglama']}"
    elif mode == "kuru_tarim":
        g["sulama_programi"] = "[KURU TARIM — SULAMASIZ] Doğal yağışla yetişir (yapay sulama yapılmaz). Kış ve bahar yağışını toprakta tutmak için anız malçlama ve zamanında yüzey çapası kritik önemdedir."
    elif mode == "alcak_tunel":
        g["ekim_dikim"] = f"[ALÇAK TÜNEL / ERKENCİ] Siyah malç + 1 m yay demiri ve şeffaf PE örtü ile açık tarladan 3–4 hafta erken dikim yapın. {g['ekim_dikim']}"
        g["budama_bakim"] = f"[TÜNEL HAVALANDIRMA] Gündüz 25°C üstünde tünel eteklerini mutlaka kaldırıp havalandırın; çiçeklenmede tozlaşma için örtüyü açın."
    return g


def recommend(soil, clim, area_da, fuel_info, bad_soil=False, country_code="tr", terrain=None, city="", production_mode="acik_tarla"):
    pmode = production_mode if production_mode in PRODUCTION_MODES else "acik_tarla"
    months = lambda a, b: list(range(a, b + 1)) if a <= b else list(range(a, 13)) + list(range(1, b + 1))
    annual_rain = float(clim.get("annual_rain", sum(clim["rain"])))
    summer_rain = float(sum(clim["rain"][5:8])) if len(clim.get("rain", [])) >= 8 else 60.0
    winter_t = float(clim.get("winter_t", min(clim["temp"])))
    summer_t = float(clim.get("summer_t", max(clim["temp"])))
    elev = float(clim.get("elevation", 500))
    mean_rh = float(clim.get("mean_rh", 62.0))

    # Üretim yöntemine göre etkin iklim (sera/tünel sıcaklık koruması)
    eff_winter_t = winter_t + (8.5 if pmode == "sera" else (10.0 if pmode == "topraksiz" else (3.5 if pmode == "alcak_tunel" else 0.0)))
    eff_elev = max(0.0, elev - (500.0 if pmode in ("sera", "topraksiz") else (200.0 if pmode == "alcak_tunel" else 0.0)))

    cc = (country_code or "tr").strip().lower()
    is_tr = (cc == "tr")
    city_norm = (city or "").replace("İ", "i").replace("I", "ı").lower().strip()
    terrain_mode = (terrain or {}).get("terrain_mode", "normal")
    slope_pct = float((terrain or {}).get("slope_pct", 0.0))

    d_rng = fuel_info["diesel"]
    d_avg, d_low, d_high = d_rng["avg"], d_rng["low"], d_rng["high"]

    ml_probs = ml_engine.predict_crop_probs(soil, clim)
    res = []
    for name, c in CROPS.items():
        # Türkiye'ye özgü coğrafi işaretli ürünleri (örn. Isparta Gülü) yurtdışı parsellerde önerme
        if c.get("tr_regional") and not is_tr:
            continue

        # Üretim yöntemine göre yapısal uygunluk (örn. serada buğday/ceviz olmaz; kuru tarımda çeltik/muz olmaz)
        mode_blocked = False
        mode_block_note = ""
        if pmode == "sera" and name not in GREENHOUSE_CROPS:
            mode_blocked = True
            mode_block_note = f"{name} ticari örtü altı sera ürünü değildir (açık tarla/bahçe ürünüdür)."
        elif pmode == "topraksiz" and name not in HYDROPONIC_CROPS:
            mode_blocked = True
            mode_block_note = f"{name} ticari topraksız (hidroponik/kokopit) sera üretimine uygun değildir."
        elif pmode == "kuru_tarim" and (c["water_week"] >= 2 or c["water_m3"] >= 400) and not c.get("rain_strict"):
            mode_blocked = True
            mode_block_note = f"Kuru tarım (sulamasız) modunda yetişmez: {name} sezonda ~{c['water_m3']} m³/da aktif sulama gerektirir."

        ms = months(*c["season"])
        t = float(np.mean([clim["temp"][m - 1] for m in ms])) + (2.5 if pmode in ("sera", "topraksiz") else (1.0 if pmode == "alcak_tunel" else 0.0))
        is_frost_sens = bool(c.get("frost_sensitive"))
        is_summer_annual = name in SUMMER_ANNUAL_CROPS

        s_win = _crop_score_value(eff_winter_t, *c["winter_t"], tol=2.5 if pmode in ("sera", "topraksiz") else (1.5 if is_frost_sens else 3.5))
        s_season = _crop_score_value(t, *c["t"], tol=4.5)
        s_sum = _crop_score_value(summer_t, *c["summer_t"], tol=5.5 if pmode in ("sera", "topraksiz") else 4.5)
        s_elv = 0.96 if pmode in ("sera", "topraksiz") else _crop_score_value(eff_elev, *c["elev"], tol=120.0 if is_frost_sens else 320.0)
        s_rh = 0.95 if pmode in ("sera", "topraksiz") else _crop_score_value(mean_rh, *c["rh"], tol=16.0)
        s_r_raw = _crop_score_value(annual_rain, *c["rain"], tol=320.0)
        if pmode in ("sera", "topraksiz"):
            s_r = 0.96
        elif pmode == "kuru_tarim":
            s_r = s_r_raw
        else:
            s_r = s_r_raw if c.get("rain_strict") else (max(s_r_raw, 0.72) if c["water_week"] > 0 else s_r_raw)
        # Topraksız tarım doğal toprak pH ve dokusundan tamamen bağımsızdır!
        s_p = 1.0 if pmode == "topraksiz" else _crop_score_value(soil["ph"], *c["ph"], tol=2.0)
        s_s = 1.0 if pmode == "topraksiz" else (1.0 if soil["texture"] in c["soils"] else 0.62)

        # Yasal ruhsat / havza izin kontrolü (örn. 3039 sayılı Çeltik Kanunu) ve maksimum eğim kontrolü
        legal_blocked = False
        legal_warning = c.get("legal_note", "")
        permit_cities = c.get("legal_permit_cities")
        if is_tr and permit_cities and city_norm:
            allowed_low = {p.replace("İ", "i").replace("I", "ı").lower() for p in permit_cities}
            if not any(a in city_norm or city_norm in a for a in allowed_low):
                legal_blocked = True
                legal_warning = f"Yasal / Havza Kısıtı: {city} ili standart Çeltik Komisyonu üretim izin havzaları arasında yer almaz. {c.get('legal_note', '')}"

        max_sl = c.get("max_slope")
        slope_blocked = bool(max_sl is not None and slope_pct > max_sl)
        if slope_blocked and not legal_blocked:
            legal_warning = f"Arazi Eğimi Kısıtı: Bu ürün düz tava (≤%{max_sl} eğim) ister; parsel eğimi %{slope_pct}."

        water_warning = ""
        if pmode == "acik_tarla" and c["water_m3"] >= 600 and summer_rain < 65:
            water_warning = f"Yüksek Sulama İhtiyacı (~{c['water_m3']} m³/da): Yaz yağışı düşük ({round(summer_rain)} mm); düzenli DSİ/kuyu sulama altyapısı şarttır."

        frost_gate = (pmode not in ("sera", "topraksiz")) and is_frost_sens and (eff_winter_t < c["winter_t"][0] - 0.8 or eff_elev > c["elev"][1] + 60)
        temp_gate = False if pmode in ("sera", "topraksiz") else ((s_season < 0.25 or s_sum < 0.25) if is_summer_annual else (s_win < 0.25 or s_sum < 0.25))
        hard_gate = mode_blocked or legal_blocked or slope_blocked or frost_gate or temp_gate or (s_elv < 0.20) or (c.get("rain_strict") and s_r_raw < 0.25)
        ml_p = ml_probs.get(name, 50.0)

        if hard_gate:
            if mode_blocked:
                note = mode_block_note
            elif legal_blocked:
                note = "Bu il/havzada üretim izin listesinde yer almaz (Çeltik Komisyonu ruhsatı gerekli)"
            elif slope_blocked:
                note = f"Parsel eğimi (%{slope_pct}) bu ürünün tava/düzlük sınırı (%{max_sl}) üzerindedir"
            elif frost_gate or (not is_summer_annual and eff_winter_t < c["winter_t"][0] - 0.8):
                note = f"Kış don riski (en soğuk ay {winter_t}°C, rakım {round(elev)} m) nedeniyle açık alanda yetişmez"
            elif not is_summer_annual and eff_winter_t > c["winter_t"][1] + 2.0:
                note = "Kış sıcaklığı çok yüksek (soğuklama yetersiz)"
            elif elev > c["elev"][1] + 150:
                note = "Bölge rakımı bu ürün için çok yüksek"
            elif elev < c["elev"][0] - 150:
                note = "Bölge rakımı bu ürün için çok düşük"
            elif summer_t < c["summer_t"][0] - 2.0 or (is_summer_annual and t < c["t"][0] - 2.5):
                note = "Yaz/sezon sıcaklığı olgunlaşma için yetersiz"
            elif summer_t > c["summer_t"][1] + 2.5:
                note = "Yaz sıcaklığı aşırı yüksek (sıcak stresi)"
            elif c.get("rain_strict") and s_r_raw < 0.25:
                note = "Yıllık yağış ve nem bu ürün için yetersiz"
            else:
                note = "Bölge iklim sınırlarının dışında"
            min_gate = min(s_season if is_summer_annual else s_win, s_sum, s_elv, s_r_raw if c.get("rain_strict") else 1.0)
            agro_score = min(0.28, min_gate * 0.50 + 0.08)
            score = 0.18 if mode_blocked else min(0.32 if (legal_blocked or slope_blocked) else 0.38, agro_score + 0.04)
        else:
            if is_summer_annual or pmode in ("sera", "topraksiz"):
                agro_score = (
                    (s_season ** 0.28) * (s_sum ** 0.22) * (s_elv ** 0.14) * (s_r ** 0.14)
                    * (s_rh ** 0.08) * (s_p ** 0.08) * (s_s ** 0.06)
                )
            else:
                agro_score = (
                    (s_win ** 0.26) * (s_sum ** 0.22) * (s_elv ** 0.14) * (s_r ** 0.14)
                    * (s_rh ** 0.10) * (s_p ** 0.08) * (s_s ** 0.06)
                )
            if pmode != "topraksiz":
                if bad_soil and not c["tolerant"]:
                    agro_score *= 0.72
                if bad_soil and c["tolerant"]:
                    agro_score = min(0.97, agro_score * 1.08)
            if pmode == "alcak_tunel" and name in LOW_TUNNEL_CROPS:
                agro_score = min(0.97, agro_score * 1.06)

            slope_note = ""
            if terrain_mode == "orchard_only" and pmode not in ("sera", "topraksiz"):
                if name in FLAT_ROW_CROPS:
                    agro_score *= 0.58
                    slope_note = " (Eğimli yamaçta sürüm erozyon riski taşır)"
                elif name in HILLSIDE_TREE_CROPS:
                    agro_score = min(0.97, agro_score * 1.06)
                    slope_note = " (Yamaç/teraslı araziye uygun çok yıllık)"

            if pmode == "acik_tarla" and c["water_m3"] >= 600 and summer_rain < 45 and c["category"] != "Meyve":
                agro_score *= 0.93

            max_cap = 0.95 if pmode in ("sera", "topraksiz") else 0.93
            agro_score = max(0.20, min(max_cap, agro_score))
            ml_w = 0.0 if pmode in ("sera", "topraksiz") else (0.14 if is_tr else 0.06)
            score = max(0.20, min(max_cap, (1.0 - ml_w) * agro_score + ml_w * (ml_p / 100.0)))
            if pmode == "sera":
                base_note = "Örtü altı serada kontrollü iklimle yüksek verim ve erkenci sezon uyumu"
            elif pmode == "topraksiz":
                base_note = "Topraksız (hidroponik/kokopit) serada doğal topraktan bağımsız maksimum verim"
            elif pmode == "kuru_tarim":
                base_note = "Sulamasız / yağmura dayalı kuru tarım için dayanıklı ve düşük riskli"
            elif pmode == "alcak_tunel":
                base_note = "Alçak tünel / malçlı sistemle 3–4 hafta erkenci pazar avantajı"
            else:
                base_note = "Bölge iklimi, sezon sıcaklığı ve rakımı ile yüksek uyum" if score >= 0.78 else "Bölgede yetiştirilebilir (orta uyum)"
            note = base_note + slope_note

        # Üretim yöntemine göre GERÇEKÇİ verim, fiyat, mazot, sulama, işçilik ve ek maliyet dönüşümü!
        y_mult = 1.0
        p_mult = 1.0
        seed_c = float(c["seed"])
        fert_c = float(c["fert"])
        irrig_c = float(c["irrig"])
        pest_c = float(c["pesticide"])
        labor_c = float(c["labor"])
        other_c = float(c["other"])
        fuel_l_da = float(c["fuel_l"])

        if pmode == "kuru_tarim":
            irrig_c = 0.0
            if name in ("Buğday", "Arpa"):
                fert_c = round(fert_c * 0.78)
                fuel_l_da = max(5.0, round(fuel_l_da - 1.0, 1))
                y_mult = 0.56 if name == "Buğday" else 0.62
            else:
                fert_c = round(fert_c * 0.85)
                y_mult = 0.90 if c["water_week"] == 1 else 1.0
        elif pmode == "sera":
            y_mult = 2.30 if name != "Muz" else 1.35
            p_mult = 1.30
            fuel_l_da = round(max(1.5, fuel_l_da * 0.35), 1)
            seed_c = round(seed_c * 1.35)
            fert_c = round(fert_c * 1.45)
            irrig_c = round(max(2200.0, irrig_c * 1.15))
            labor_c = round(labor_c * 1.45)
            other_c = round(other_c + 9500.0)  # Sera naylon amortisman, ısıtma/tül, bombus arısı
        elif pmode == "topraksiz":
            y_mult = 2.80
            p_mult = 1.38
            fuel_l_da = 1.0  # Traktör sürümü yok, yalnızca jeneratör/taşıma
            seed_c = round(seed_c * 1.50)
            fert_c = round(fert_c * 2.10)  # A+B hidroponik besin tankı
            irrig_c = round(max(3000.0, irrig_c * 1.30))  # Otomasyon & enerji
            pest_c = round(pest_c * 0.70)  # Toprak kaynaklı hastalık yok
            labor_c = round(labor_c * 1.40)
            other_c = round(other_c + 18000.0)  # Kokopit torbası, ısıtma, EC/pH otomasyon
        elif pmode == "alcak_tunel" and name in LOW_TUNNEL_CROPS:
            y_mult = 1.22
            p_mult = 1.18
            other_c = round(other_c + 3200.0)  # Tünel naylonu + yay demiri + siyah malç

        unit_price = round(c["price"] * p_mult, 2)
        # Uygunluğu yüksek (%85+) parsellerde tam bölgesel verime (%97-100) yaklaş; düşük uyumlu parsellerde düşür
        yield_factor = min(1.0, 0.55 + 0.50 * score) if score >= 0.50 else max(0.35, 0.30 + 1.0 * score)
        yield_per_da = round(c["yield_kg"] * y_mult * yield_factor)
        # Hasat işçiliği gerçek verimle orantılı ölçeklenir (verim düşükse toplanmayan mahsule tam toplama ücreti yazılmaz)
        base_target_y = max(1.0, c["yield_kg"] * y_mult)
        labor_c = round(labor_c * (0.40 + 0.60 * min(1.0, yield_per_da / base_target_y)))
        total_yield_kg = round(yield_per_da * area_da)
        total_yield_ton = round(total_yield_kg / 1000.0, 2)

        fuel_l_total = round(fuel_l_da * area_da, 1)
        fuel_da_avg = round(fuel_l_da * d_avg)

        non_fuel_da = seed_c + fert_c + irrig_c + pest_c + labor_c + other_c
        cost_da_avg = non_fuel_da + fuel_da_avg
        cost_da_low = non_fuel_da + round(fuel_l_da * d_low)
        cost_da_high = non_fuel_da + round(fuel_l_da * d_high)

        total_cost_avg = round(cost_da_avg * area_da)
        total_cost_low = round(cost_da_low * area_da)
        total_cost_high = round(cost_da_high * area_da)

        income_da = round(yield_per_da * unit_price)
        total_income = round(income_da * area_da)

        avg_profit = round(total_income - total_cost_avg)
        max_profit = round(total_income - total_cost_low)
        min_profit = round(total_income - total_cost_high)

        gmin, gmax = c["grow_days"]
        pct = round(score * 100)
        pw = tarla_planting_window(name, c, clim)
        if pmode in ("sera", "topraksiz"):
            pw["planting_season"] = "Tek / Çift Ürün Sera Dönemi (Güz: Ağustos–Eylül · Bahar: Ocak–Şubat)"
            pw["in_planting_window_now"] = True
            pw["recommended_start_date"] = datetime.date.today().isoformat()
            pw["season_alert"] = ""
        res.append(dict(
            crop=name,
            category=c["category"],
            production_mode=pmode,
            production_mode_label=PRODUCTION_MODES[pmode]["label"],
            is_flagship=True,
            success=pct,
            recommended=(pct >= 60 and not legal_blocked and not slope_blocked and not mode_blocked),
            legal_blocked=legal_blocked or slope_blocked or mode_blocked,
            legal_warning=legal_warning,
            water_warning=water_warning,
            planting_season=pw["planting_season"],
            in_planting_window_now=pw["in_planting_window_now"],
            recommended_start_date=pw["recommended_start_date"],
            season_alert=pw["season_alert"],
            suitability_note=note,
            ml_confidence=round(ml_p),
            confidence=(
                f"{PRODUCTION_MODES[pmode]['label']} — TR 2026 Tarla Çıkış Referansı (kendi arazisi bazlı, kira ve devlet destekleri hariç; aşağıdan tüm kalemleri düzenleyebilirsin)"
                if is_tr
                else "İklim Bazlı Tahmin (Yurtdışı Referans — yerel hal/piyasa fiyatı ve giderleri düzenleyebilirsiniz)"
            ),
            eco_breakdown={
                ("sezon sıcaklığı" if is_summer_annual else "kış sıcaklığı"): round((s_season if is_summer_annual else s_win) * 100),
                "yaz sıcaklığı": round(s_sum * 100),
                "rakım": round(s_elv * 100),
                "yağış": round(s_r_raw * 100),
                "pH": round(s_p * 100),
                "toprak": round(s_s * 100),
            },
            mean_temp=round(t, 1),
            yield_per_da_kg=yield_per_da,
            total_yield_kg=total_yield_kg,
            total_yield_ton=total_yield_ton,
            unit_price=unit_price,
            grow_days_min=gmin,
            grow_days_max=gmax,
            grow_days_label=f"{gmin} – {gmax} gün",
            spray_count=c["spray_count"],
            spray_details=c["spray_details"],
            pesticide_cost_total=round(pest_c * area_da),
            water_week=0 if pmode == "kuru_tarim" else c["water_week"],
            water_m3_total=0 if pmode == "kuru_tarim" else round(c["water_m3"] * area_da),
            fuel_liters_per_da=fuel_l_da,
            fuel_liters_total=fuel_l_total,
            fuel_cost={
                "low": round(fuel_l_total * d_low),
                "avg": round(fuel_l_total * d_avg),
                "high": round(fuel_l_total * d_high),
            },
            cost_per_da={
                "tohum_fide": round(seed_c),
                "gübre": round(fert_c),
                "sulama": round(irrig_c),
                "ilaçlama": round(pest_c),
                "işçilik": round(labor_c),
                "mazot": fuel_da_avg,
                "diğer": round(other_c),
                "toplam": round(cost_da_avg),
            },
            per_da_income=income_da,
            per_da_cost=round(cost_da_avg),
            per_da_profit=round(income_da - cost_da_avg),
            profit_formula=f"({yield_per_da:,} kg/da × {unit_price} ₺/kg) − {round(cost_da_avg):,} ₺/da maliyet = {round(income_da - cost_da_avg):,} ₺/da",
            total_cost={"low": total_cost_low, "avg": total_cost_avg, "high": total_cost_high},
            income=total_income,
            profit=avg_profit,
            min_profit=min_profit,
            avg_profit=avg_profit,
            max_profit=max_profit,
            tolerant=c["tolerant"],
            guide=_adapt_guide_for_mode(c["guide"], pmode, name),
        ))
    res.sort(key=lambda x: -x["success"])
    return res


def apply_production_mode_to_card(card, production_mode, area_da, fuel_info):
    """FAO EcoCrop kartlarını da seçilen üretim yöntemine (kuru tarım, sera, topraksız, alçak tünel)
    göre verim, mazot, sulama, kâr-zarar ve bakım rehberi açısından uyarlar."""
    pmode = production_mode if production_mode in PRODUCTION_MODES else "acik_tarla"
    card["production_mode"] = pmode
    card["production_mode_label"] = PRODUCTION_MODES[pmode]["label"]
    if pmode == "acik_tarla":
        return card

    d_rng = fuel_info["diesel"]
    d_avg, d_low, d_high = d_rng["avg"], d_rng["low"], d_rng["high"]
    cpd = dict(card.get("cost_per_da") or {})
    seed_c = float(cpd.get("tohum_fide", 0))
    fert_c = float(cpd.get("gübre", 0))
    irrig_c = float(cpd.get("sulama", 0))
    pest_c = float(cpd.get("ilaçlama", 0))
    labor_c = float(cpd.get("işçilik", 0))
    other_c = float(cpd.get("diğer", 0))
    fuel_l_da = float(card.get("fuel_liters_per_da", 6.0))
    y_da = float(card.get("yield_per_da_kg", 500))
    u_price = float(card.get("unit_price", 15.0))

    if pmode == "kuru_tarim":
        irrig_c = 0.0
        fert_c = round(fert_c * 0.82)
        y_da = round(y_da * 0.82)
        card["water_week"] = 0
        card["water_m3_total"] = 0
    elif pmode == "sera":
        y_da = round(y_da * 2.0)
        u_price = round(u_price * 1.25, 2)
        fuel_l_da = round(max(1.5, fuel_l_da * 0.35), 1)
        fert_c = round(fert_c * 1.4)
        labor_c = round(labor_c * 1.35)
        other_c = round(other_c + 8500.0)
        card["planting_season"] = "Tek / Çift Ürün Sera Dönemi (Güz: Ağustos–Eylül · Bahar: Ocak–Şubat)"
        card["in_planting_window_now"] = True
        card["recommended_start_date"] = datetime.date.today().isoformat()
        card["season_alert"] = ""
    elif pmode == "topraksiz":
        y_da = round(y_da * 2.5)
        u_price = round(u_price * 1.35, 2)
        fuel_l_da = 1.0
        fert_c = round(fert_c * 2.0)
        pest_c = round(pest_c * 0.7)
        other_c = round(other_c + 16000.0)
        card["planting_season"] = "Yıl Boyu Topraksız Sera Üretimi"
        card["in_planting_window_now"] = True
        card["recommended_start_date"] = datetime.date.today().isoformat()
        card["season_alert"] = ""
    elif pmode == "alcak_tunel":
        y_da = round(y_da * 1.2)
        u_price = round(u_price * 1.15, 2)
        other_c = round(other_c + 3000.0)

    fuel_da_avg = round(fuel_l_da * d_avg)
    non_fuel = seed_c + fert_c + irrig_c + pest_c + labor_c + other_c
    cost_da_avg = non_fuel + fuel_da_avg
    cost_da_low = non_fuel + round(fuel_l_da * d_low)
    cost_da_high = non_fuel + round(fuel_l_da * d_high)
    inc_da = round(y_da * u_price)
    tot_inc = round(inc_da * area_da)
    tot_cost_avg = round(cost_da_avg * area_da)
    tot_cost_low = round(cost_da_low * area_da)
    tot_cost_high = round(cost_da_high * area_da)
    avg_p = round(tot_inc - tot_cost_avg)

    card["yield_per_da_kg"] = round(y_da)
    card["total_yield_kg"] = round(y_da * area_da)
    card["total_yield_ton"] = round((y_da * area_da) / 1000.0, 2)
    card["unit_price"] = u_price
    card["fuel_liters_per_da"] = fuel_l_da
    card["fuel_liters_total"] = round(fuel_l_da * area_da, 1)
    card["fuel_cost"] = {"low": round(fuel_l_da * area_da * d_low), "avg": round(fuel_l_da * area_da * d_avg), "high": round(fuel_l_da * area_da * d_high)}
    card["pesticide_cost_total"] = round(pest_c * area_da)
    card["cost_per_da"] = {
        "tohum_fide": round(seed_c), "gübre": round(fert_c), "sulama": round(irrig_c),
        "ilaçlama": round(pest_c), "işçilik": round(labor_c), "mazot": fuel_da_avg,
        "diğer": round(other_c), "toplam": round(cost_da_avg),
    }
    card["per_da_income"] = inc_da
    card["per_da_cost"] = round(cost_da_avg)
    card["per_da_profit"] = round(inc_da - cost_da_avg)
    card["profit_formula"] = f"({round(y_da):,} kg/da × {u_price} ₺/kg) − {round(cost_da_avg):,} ₺/da maliyet = {round(inc_da - cost_da_avg):,} ₺/da"
    card["total_cost"] = {"low": tot_cost_low, "avg": tot_cost_avg, "high": tot_cost_high}
    card["income"] = tot_inc
    card["profit"] = avg_p
    card["avg_profit"] = avg_p
    card["min_profit"] = round(tot_inc - tot_cost_high)
    card["max_profit"] = round(tot_inc - tot_cost_low)
    if card.get("guide"):
        card["guide"] = _adapt_guide_for_mode(card["guide"], pmode, card.get("crop", ""))
    return card


def evaluate_crop_query(query, soil, clim, area_da, fuel_info, country_code="tr", terrain=None, city="", production_mode="acik_tarla"):
    """Evrensel ürün arama: önce 42 ana üründe, ardından 1.676 FAO EcoCrop türünde arayıp
    uygunluk %, ekolojik kırılım, şeffaf kâr/maliyet hesabı ve 7 bölümlü detaylı rehber döndürür."""
    q = (query or "").replace("İ", "i").replace("I", "ı").lower().strip()
    if not q:
        return []
    flagships = recommend(soil, clim, area_da, fuel_info, bad_soil=(soil["texture"] in ("taşlı", "killi")), country_code=country_code, terrain=terrain, city=city, production_mode=production_mode)
    matched = [r for r in flagships if q in r["crop"].replace("İ", "i").replace("I", "ı").lower() or q in r["category"].replace("İ", "i").replace("I", "ı").lower()]
    seen_names = {r["crop"].lower() for r in matched}
    try:
        import ecocrop
        eco_hits = ecocrop.evaluate_species(query, clim, soil, area_da, fuel_info, top=14)
        for e in eco_hits:
            if e["crop"].lower() not in seen_names:
                matched.append(apply_production_mode_to_card(e, production_mode, area_da, fuel_info))
                seen_names.add(e["crop"].lower())
    except Exception:
        pass
    matched.sort(key=lambda x: (-(1 if x.get("is_flagship") else 0), -x["success"]))
    return matched[:16]


# ---------- Modül 4: Hava Durumu Analizli Dinamik Bakım ve Sulama Takvimi ----------
def care_calendar(crop, start, lat, lon, production_mode="acik_tarla"):
    pmode = production_mode if production_mode in PRODUCTION_MODES else "acik_tarla"
    c = CROPS.get(crop)
    care_rows = CARE.get(crop, CARE["default"])
    if not c:
        try:
            import ecocrop
            sp = ecocrop.get_species_by_name(crop)
        except Exception:
            sp = None
        if not sp:
            return None
        c = sp
        crop_display = sp["name"]
    else:
        crop_display = crop

    start_d = datetime.date.fromisoformat(start)
    tasks = [
        dict(date=(start_d + datetime.timedelta(weeks=w)).isoformat(), task=t, kind=k)
        for w, t, k in care_rows
    ]
    fc = get_forecast(lat, lon, days=7)
    per_week = 0 if pmode == "kuru_tarim" else int(c.get("water_week", 2))

    # Gerçek 7 günlük Open-Meteo hava verisine ve üretim yöntemine dayalı günlük sulama kararı
    daily_weather_irrigation = []
    cancelled_cnt = 0
    saved_liters_est = 0
    for d in fc.get("days", []):
        rn = float(d["rain_mm"])
        pr = int(d["rain_prob"])
        t_hi = float(d["tmax"])
        wn = float(d["wind_kmh"])
        ev = float(d["et0_mm"])
        if pmode == "topraksiz":
            badge = "OTOMASYON"
            reason = f"Topraksız seraya yağmur girmez; dış sıcaklık {t_hi}°C — günde 8–10 kısa EC/pH fertirigasyon darbesi + %20 drenaj kontrolü."
        elif pmode == "sera":
            if t_hi >= 28.0:
                badge, reason = "ARTIR", f"Dışarısı {t_hi}°C (sera içi 36°C+): kapakları tam açın, sabah erken damla sulama süresini artırın."
            elif rn >= 4.0 or pr >= 65:
                badge, reason = "DİKKAT", f"Dışarıda {rn} mm yağış var ama SERAYA YAĞMUR GİRMEZ; nem yüksek olduğu için suyu %25 azaltıp öğlen havalandırın."
            else:
                badge, reason = "UYGUN", "Sera içi nem/sıcaklık dengeli; sabah kök dibinden normal damla sulama yapın."
        elif per_week == 0 or pmode == "kuru_tarim":
            badge, reason = "YAĞMURA DAYALI", "Kuru tarım / yağmura dayalı üretim: yapay sulama uygulanmaz."
        elif rn >= 4.0 or pr >= 65:
            badge = "İPTAL"
            reason = f"{rn} mm yağış (olasılık %{pr}) bekleniyor; doğal nem yeterli, sulamayı kapatın."
            cancelled_cnt += 1
            saved_liters_est += round(max(1, per_week) * 4500)
        elif t_hi >= 34.0 or ev >= 6.0:
            badge = "ARTIR"
            reason = f"Yüksek sıcaklık ({t_hi}°C) ve buharlaşma (ET0: {ev} mm); sabah 05:30–08:30 arası damla sulama süresini %25 artırın."
        elif wn >= 28.0:
            badge = "DİKKAT"
            reason = f"Rüzgar ({wn} km/sa) yüksek; yağmurlama yapmayın, yalnızca damla sulama tercih edin."
        else:
            badge = "UYGUN"
            reason = f"Sıcaklık ({t_hi}°C), yağış ({rn} mm) ve ET0 ({ev} mm) dengeli; sabah erken normal sulama uygulayın."
        daily_weather_irrigation.append({
            "date": d["date"], "icon": d["icon"], "desc": d["desc"],
            "tmin": d["tmin"], "tmax": t_hi, "rain_mm": rn, "rain_prob": pr,
            "wind_kmh": wn, "et0_mm": ev, "decision": badge, "reason": reason,
        })

    irrig = []
    pattern = {0: [], 1: [2], 2: [1, 4], 3: [0, 2, 4], 4: [0, 2, 4, 6]}.get(per_week, [1, 4])
    for wk in range(0, 6):
        for d in pattern:
            day = start_d + datetime.timedelta(weeks=wk, days=d)
            cancelled = False
            rain_val = 0.0
            if day.isoformat() in fc["dates"]:
                i = fc["dates"].index(day.isoformat())
                rain_val = float(fc["rain"][i] or 0)
                cancelled = rain_val >= 4.0
            irrig.append(dict(
                date=day.isoformat(),
                time="06:00-08:00" if not cancelled else "İptal",
                cancelled=cancelled,
                note=f"Yağış ({rain_val} mm) nedeniyle sulama iptal" if cancelled else "Sabah damla sulaması önerilir",
            ))

    today = datetime.date.today()
    is_future_plan = start_d > (today + datetime.timedelta(days=5))
    if fc.get("live"):
        if is_future_plan:
            summary_note = (
                f"Ekim/dikim başlangıcı ileri bir tarihte ({start_d.isoformat()}) planlandığı için soldaki bakım takvimi o tarihe göre kuruldu. "
                f"Sağdaki 7 günlük hava analizi ise bugünkü arazi hazırlığı / mevcut tesis için geçerlidir ({cancelled_cnt} gün yağışlı)."
            )
        else:
            summary_note = (
                f"Önümüzdeki 7 günde {cancelled_cnt} gün yağış nedeniyle sulama iptal edildi"
                + (f" (dekar başına yaklaşık {saved_liters_est:,} L su tasarrufu)." if saved_liters_est else ".")
            )
    else:
        summary_note = "Canlı hava tahminine ulaşılamadığı için standart sabah sulama planı gösterildi."
    return dict(
        crop=crop_display,
        grow_days=f"{c['grow_days'][0]} – {c['grow_days'][1]} gün",
        spray_count=c["spray_count"],
        spray_details=c["spray_details"],
        guide=c["guide"],
        tasks=tasks,
        irrigation=irrig,
        daily_weather_irrigation=daily_weather_irrigation,
        weather_summary=summary_note,
        is_future_plan=is_future_plan,
        forecast=fc,
        note="Sabah 05:30–08:30 arası buharlaşma az olduğu için en verimli sulama saatidir." if per_week else "Bu ürün genelde yağmura dayalı yetişir; kurak evrelerde destek sulama yeterlidir.",
    )


# ---------- Modül 5: Bölgesel Canlı Haber & Risk Taraması (NLP) ----------
def _classify_news_risk(title):
    return ml_engine.classify_news_nlp(title)


def _classify_intl_news(title):
    low = (title or "").lower()
    if any(k in low for k in (
        "murder", "killed", "crash", "police", "football", "soccer", "election", "concert", "arrested",
        "olive garden", "recipe", "soup", "restaurant", "menu", "pizza", "pasta", "copycat", "taste test", "chef",
    )):
        return "İlgisiz", "yok", 0
    if not any(k in low for k in ("agri", "farm", "crop", "harvest", "drought", "frost", "locust", "pest", "wheat", "vineyard", "citrus", "irrigat", "soil", "flood", "hail", "orchard")):
        return "İlgisiz", "yok", 0
    if any(k in low for k in ("locust", "swarm", "invasion")):
        return "Çekirge / İstila", "yüksek", 78
    if any(k in low for k in ("frost", "freeze")):
        return "Zirai Don", "yüksek", 76
    if any(k in low for k in ("hail", "storm", "flood")):
        return "Dolu / Fırtına", "yüksek", 75
    if any(k in low for k in ("drought", "water shortage", "heatwave")):
        return "Kuraklık", "orta", 74
    if any(k in low for k in ("pest", "beetle", "insect", "blight", "disease", "xylella")):
        return "Zararlı / Böcek", "orta", 72
    return "Tarım Gündemi", "bilgi", 62


def _fetch_google_news(query, intl=False, max_items=22, min_importance=0, force_tag=None):
    if intl:
        url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=en&gl=US&ceid=US:en"
    else:
        url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=tr&gl=TR&ceid=TR:tr"
    r = _get(url, timeout=TIMEOUT)
    root = ET.fromstring(r.text)
    items = []
    seen_norm = set()
    for it in root.findall(".//item")[:max_items]:
        raw_title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        pub = (it.findtext("pubDate") or "").strip()
        src_el = it.find("source")
        publisher = (src_el.text.strip() if src_el is not None and src_el.text else "")
        if " - " in raw_title:
            parts = raw_title.rsplit(" - ", 1)
            if not publisher:
                publisher = parts[1].strip()
            raw_title = parts[0].strip()
        norm_key = re.sub(r"\W+", "", raw_title.lower())[:46]
        if not norm_key or norm_key in seen_norm:
            continue
        seen_norm.add(norm_key)
        rtype, sev, conf = _classify_intl_news(raw_title) if intl else _classify_news_risk(raw_title)
        if rtype == "İlgisiz" or sev == "yok":
            continue
        if force_tag and rtype == "Tarım Gündemi":
            rtype = force_tag
            sev = ml_engine.SEVERITY_MAP.get(force_tag, "bilgi")
        imp = ml_engine.score_news_importance(raw_title, rtype) if not intl else (78 if sev == "yüksek" else 64)
        if imp < min_importance:
            continue
        # Tarihi okunabilir Türkçe formata çevir (ör. "14 Nis 2025")
        date_tr = pub[:16] if pub else ""
        try:
            from email.utils import parsedate_to_datetime
            dt = parsedate_to_datetime(pub)
            date_tr = f"{dt.day} {MONTH_TR[dt.month - 1]} {dt.year}"
        except Exception:
            pass
        items.append({
            "title": raw_title,
            "link": link,
            "pub_date": date_tr,
            "publisher": publisher or ("International Press" if intl else "Yerel/Ulusal Basın"),
            "risk_type": rtype,
            "severity": sev,
            "importance": imp,
            "nlp_confidence": conf,
            "model": "Uluslararası Tarım Filtresi" if intl else "Yüksek Etkili Tarım NLP Filtresi",
        })
    items.sort(key=lambda x: (-x.get("importance", 0), -(1 if x["severity"] == "yüksek" else 0)))
    return items


MONTH_TR = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
_ARCHIVE_MEM_CACHE = {}
_NEWS_MEM_CACHE = {}
NEWS_TTL_SEC = 1800


def _cached_news(key, loader):
    hit = _NEWS_MEM_CACHE.get(key)
    if hit and (time.time() - hit["ts"] < NEWS_TTL_SEC) and hit["items"]:
        return list(hit["items"])
    try:
        items = loader() or []
        if items:
            _NEWS_MEM_CACHE[key] = {"ts": time.time(), "items": items}
        return list(items)
    except Exception:
        return list(hit["items"]) if hit else []


def get_multiyear_climate_profile(lat, lon, clim):
    """Son 10 yılın (veya erişilemezse NASA POWER normalinin) gerçek günlük verilerinden mevsimsel analiz,
    ekstrem hava olayları arşivi, 5 yıllık iklim kayması trendi ve yalnızca iklime dayalı 5 ürün önerisi çıkarır."""
    cache_key = (round(float(lat), 2), round(float(lon), 2))
    cached = _ARCHIVE_MEM_CACHE.get(cache_key)
    if cached and (time.time() - cached["ts"] < 6 * 3600):
        return cached["data"]

    today = datetime.date.today()
    end_d = today - datetime.timedelta(days=2)
    start_year = max(2015, end_d.year - 10)
    start_d = datetime.date(start_year, 1, 1)

    seasons = []
    extremes = {}
    yearly_stats = []
    archive_live = False
    period_label = f"{start_year}–{end_d.year} (10 Yıllık Günlük Arşiv)"

    try:
        r = _get(
            "https://archive-api.open-meteo.com/v1/archive",
            timeout=12,
            params={
                "latitude": round(float(lat), 4),
                "longitude": round(float(lon), 4),
                "start_date": start_d.isoformat(),
                "end_date": end_d.isoformat(),
                "daily": "temperature_2m_max,temperature_2m_min,temperature_2m_mean,precipitation_sum",
                "timezone": "auto",
            },
        )
        d = r.json().get("daily") or {}
        dates = d.get("time") or []
        tmax = d.get("temperature_2m_max") or []
        tmin = d.get("temperature_2m_min") or []
        tmean = d.get("temperature_2m_mean") or []
        rain = d.get("precipitation_sum") or []

        if len(dates) >= 700:
            archive_live = True
            season_defs = [
                ("Kış", "Ara – Şub", {12, 1, 2}),
                ("İlkbahar", "Mar – May", {3, 4, 5}),
                ("Yaz", "Haz – Ağu", {6, 7, 8}),
                ("Sonbahar", "Eyl – Kas", {9, 10, 11}),
            ]
            by_season = {name: {"t": [], "lo": [], "hi": [], "r": 0.0, "frost": 0, "hot": 0, "yrs": set()} for name, _, _ in season_defs}
            by_year = {}
            rec_min = (999.0, "")
            rec_max = (-999.0, "")
            max_rain_day = (0.0, "")
            late_frost_years = set()
            late_frost_days = 0
            total_frost_days = 0
            total_heat_days = 0
            heavy_rain_days = 0

            for i, ds in enumerate(dates):
                hi = tmax[i]
                lo = tmin[i]
                tm = tmean[i]
                rn = rain[i]
                if hi is None or lo is None or tm is None:
                    continue
                rn = float(rn or 0.0)
                hi, lo, tm = float(hi), float(lo), float(tm)
                yr = int(ds[:4])
                mo = int(ds[5:7])

                if lo < rec_min[0]:
                    rec_min = (lo, f"{MONTH_TR[mo - 1]} {yr}")
                if hi > rec_max[0]:
                    rec_max = (hi, f"{MONTH_TR[mo - 1]} {yr}")
                if rn > max_rain_day[0]:
                    max_rain_day = (rn, f"{int(ds[8:10])} {MONTH_TR[mo - 1]} {yr}")
                if lo <= 0.0:
                    total_frost_days += 1
                    if mo in (4, 5):
                        late_frost_days += 1
                        late_frost_years.add(yr)
                if hi >= 35.0:
                    total_heat_days += 1
                if rn >= 25.0:
                    heavy_rain_days += 1

                yb = by_year.setdefault(yr, {"t": [], "r": 0.0, "n": 0, "frost": 0, "hot": 0})
                yb["t"].append(tm)
                yb["r"] += rn
                yb["n"] += 1
                if lo <= 0.0:
                    yb["frost"] += 1
                if hi >= 35.0:
                    yb["hot"] += 1

                for sname, _, mset in season_defs:
                    if mo in mset:
                        sb = by_season[sname]
                        sb["t"].append(tm)
                        sb["lo"].append(lo)
                        sb["hi"].append(hi)
                        sb["r"] += rn
                        sb["yrs"].add(yr)
                        if lo <= 0.0:
                            sb["frost"] += 1
                        if hi >= 35.0:
                            sb["hot"] += 1
                        break

            full_years = sorted(yr for yr, v in by_year.items() if v["n"] >= 330)
            n_yrs = max(1, len(full_years))
            if full_years:
                period_label = f"{full_years[0]}–{full_years[-1]} ({len(full_years)} Tam Yıl Günlük Arşiv)"

            for sname, months_lbl, _ in season_defs:
                sb = by_season[sname]
                sy = max(1, len(sb["yrs"]))
                avg_t = round(float(np.mean(sb["t"])), 1) if sb["t"] else 0.0
                min_r = round(float(min(sb["lo"])), 1) if sb["lo"] else 0.0
                max_r = round(float(max(sb["hi"])), 1) if sb["hi"] else 0.0
                avg_r = round(sb["r"] / sy, 0)
                f_yr = round(sb["frost"] / sy, 1)
                h_yr = round(sb["hot"] / sy, 1)
                if sname == "Kış":
                    note = "Sert don rejimi; soğuğa hassas türler açıkta kışlayamaz." if min_r <= -10 else ("Ilıman kış rejimi; kışlık sebze ve ılıman meyvelere uygun." if min_r >= -2 else "Orta soğuklukta kış; meyve ağaçları için yeterli soğuklama sağlar.")
                elif sname == "İlkbahar":
                    note = f"Geç don riski dikkat gerektirir (mevsim ort. {f_yr} don günü); çiçeklenme koruması önemli." if f_yr >= 4 else "Dengeli bahar ısınması; fide dikimi ve erken ekimler için verimli pencere."
                elif sname == "Yaz":
                    note = f"Yüksek buharlaşma ve sıcak stresi ({h_yr} gün ≥35°C); damla sulama ve malç zorunlu." if (h_yr >= 15 or avg_r < 45) else "Ilımlı ve verimli yaz rejimi; aşırı sıcak stresi düşük."
                else:
                    note = "Erken sonbahar yağışları toprak hazırlığı ve güzlük tahıl ekimi için elverişli." if avg_r >= 90 else "Ilık ve kurak geçişli sonbahar; hasat ve kurutma işlemleri için ideal."
                seasons.append({
                    "season": sname,
                    "months": months_lbl,
                    "avg_t": avg_t,
                    "min_record": min_r,
                    "max_record": max_r,
                    "avg_rain": int(avg_r),
                    "frost_days_yr": f_yr,
                    "hot_days_yr": h_yr,
                    "note": note,
                })

            for yr in full_years:
                v = by_year[yr]
                yearly_stats.append({
                    "year": yr,
                    "mean_t": round(float(np.mean(v["t"])), 1),
                    "rain_mm": int(round(v["r"])),
                    "frost_days": v["frost"],
                    "hot_days": v["hot"],
                })

            driest = min(yearly_stats, key=lambda x: x["rain_mm"]) if yearly_stats else None
            wettest = max(yearly_stats, key=lambda x: x["rain_mm"]) if yearly_stats else None

            # Son 5 yıl vs önceki 5 yıl iklim kayması
            trend_t_delta = 0.0
            trend_r_pct = 0.0
            trend_summary = "Yıllık iklim seyri genel olarak dengeli."
            if len(yearly_stats) >= 6:
                half = len(yearly_stats) // 2
                prev5 = yearly_stats[:half]
                last5 = yearly_stats[-half:]
                t_prev = float(np.mean([x["mean_t"] for x in prev5]))
                t_last = float(np.mean([x["mean_t"] for x in last5]))
                r_prev = max(1.0, float(np.mean([x["rain_mm"] for x in prev5])))
                r_last = float(np.mean([x["rain_mm"] for x in last5]))
                trend_t_delta = round(t_last - t_prev, 1)
                trend_r_pct = round(((r_last - r_prev) / r_prev) * 100.0, 1)
                t_dir = f"+{trend_t_delta}°C daha sıcak" if trend_t_delta > 0.1 else (f"{trend_t_delta}°C daha serin" if trend_t_delta < -0.1 else "benzer sıcaklıkta")
                r_dir = f"%{abs(trend_r_pct):.0f} daha kurak" if trend_r_pct < -4 else (f"%{trend_r_pct:.0f} daha yağışlı" if trend_r_pct > 4 else "benzer yağış rejiminde")
                trend_summary = f"Son {half} yıl ({last5[0]['year']}–{last5[-1]['year']}), önceki {half} yıla ({prev5[0]['year']}–{prev5[-1]['year']}) göre ortalama {t_dir} ve {r_dir} seyretmektedir."

            extremes = {
                "years_analyzed": n_yrs,
                "record_min_t": round(rec_min[0], 1),
                "record_min_date": rec_min[1],
                "record_max_t": round(rec_max[0], 1),
                "record_max_date": rec_max[1],
                "frost_days_per_year": round(total_frost_days / n_yrs, 1),
                "late_frost_years": len(late_frost_years),
                "late_frost_days_total": late_frost_days,
                "heat_days_per_year": round(total_heat_days / n_yrs, 1),
                "heavy_rain_days_10y": heavy_rain_days,
                "max_daily_rain_mm": round(max_rain_day[0], 1),
                "max_daily_rain_date": max_rain_day[1],
                "driest_year": driest,
                "wettest_year": wettest,
                "trend_temp_delta": trend_t_delta,
                "trend_rain_pct": trend_r_pct,
                "trend_summary": trend_summary,
            }
    except Exception:
        archive_live = False

    # Arşiv erişilemediyse NASA POWER aylık normalinden 4 mevsim türet
    if not seasons:
        period_label = "NASA POWER Çok Yıllık İklim Normali"
        t_arr = clim.get("temp") or [5] * 12
        r_arr = clim.get("rain") or [40] * 12
        for sname, mlbl, idxs in [
            ("Kış", "Ara – Şub", (11, 0, 1)),
            ("İlkbahar", "Mar – May", (2, 3, 4)),
            ("Yaz", "Haz – Ağu", (5, 6, 7)),
            ("Sonbahar", "Eyl – Kas", (8, 9, 10)),
        ]:
            avg_t = round(float(np.mean([t_arr[i] for i in idxs])), 1)
            avg_r = int(round(sum(r_arr[i] for i in idxs)))
            seasons.append({
                "season": sname,
                "months": mlbl,
                "avg_t": avg_t,
                "min_record": round(avg_t - 7.0, 1),
                "max_record": round(avg_t + 9.0, 1),
                "avg_rain": avg_r,
                "frost_days_yr": 0,
                "hot_days_yr": 0,
                "note": "Çok yıllık aylık iklim normallerine göre hesaplandı.",
            })
        extremes = {
            "years_analyzed": 10,
            "record_min_t": round(float(clim.get("winter_t", 0)) - 6.0, 1),
            "record_min_date": "Arşiv normali",
            "record_max_t": round(float(clim.get("summer_t", 25)) + 8.0, 1),
            "record_max_date": "Arşiv normali",
            "frost_days_per_year": len([t for t in t_arr if t <= 3.0]) * 12,
            "late_frost_years": 3 if float(t_arr[3]) < 11.0 else 0,
            "late_frost_days_total": 0,
            "heat_days_per_year": 25 if float(clim.get("summer_t", 25)) >= 27 else 6,
            "heavy_rain_days_10y": 0,
            "max_daily_rain_mm": 0,
            "max_daily_rain_date": "-",
            "driest_year": None,
            "wettest_year": None,
            "trend_temp_delta": 0.0,
            "trend_rain_pct": 0.0,
            "trend_summary": "Canlı günlük arşiv bağlantısı kurulamadığı için NASA POWER çok yıllık iklim normali baz alındı.",
        }

    # Bölge için detaylı mevsimsel tarım anlatısı
    narrative = []
    ar = float(clim.get("annual_rain", 500))
    wt = float(clim.get("winter_t", 3))
    st = float(clim.get("summer_t", 24))
    lf_yrs = int(extremes.get("late_frost_years") or 0)
    ny = max(1, int(extremes.get("years_analyzed") or 10))
    if lf_yrs >= 4:
        narrative.append(
            f"Geç İlkbahar Don Uyarısı: Son {ny} yılın {lf_yrs}'inde Nisan–Mayıs döneminde sıcaklık 0°C ve altına indi. "
            f"Erken çiçek açan meyve türlerinde geç çiçeklenen çeşit seçimi veya don pervanesi/yağmurlama önlemi kritik önem taşır."
        )
    elif lf_yrs >= 1:
        narrative.append(
            f"Hafif Bahar Don Riski: Son {ny} yılın {lf_yrs}'inde Nisan–Mayıs aylarında don görüldü; açıkta fide dikiminde Nisan ortasından sonrası daha güvenlidir."
        )
    else:
        narrative.append(
            f"Güvenli Bahar Rejimi: Son {ny} yılda Nisan–Mayıs döneminde ciddi geç don kaydedilmedi; erkenci sebze ve meyvecilik için avantajlıdır."
        )

    if ar < 420:
        narrative.append(
            f"Su ve Kuraklık Yönetimi: Yıllık ortalama yağış ({int(round(ar))} mm) yarı kurak sınırda. Sulamasız arazilerde derin köklü kuru tarım tahılları/baklagiller, sulu arazilerde ise mutlaka basınçlı damla sulama tercih edilmelidir."
        )
    elif ar >= 900:
        narrative.append(
            f"Yüksek Yağış ve Mantar Baskısı: Yıllık ~{int(round(ar))} mm yağış sulama yükünü hafifletir ancak nem kaynaklı mildiyö/karaleke baskısını artırır; drenajlı alan ve hava sirkülasyonu önemlidir."
        )
    else:
        narrative.append(
            f"Dengeli Yağış Rejimi: Yıllık ~{int(round(ar))} mm yağış kış-ilkbahar döneminde toprağı besler; yaz aylarındaki kurak dönemde destek sulama ile yüksek verim alınır."
        )

    if extremes.get("heat_days_per_year", 0) >= 20:
        narrative.append(
            f"Yaz Sıcak Stresi: Yılda ortalama {extremes['heat_days_per_year']} gün 35°C üzeri sıcaklık (rekor {extremes['record_max_t']}°C) ölçülüyor. Gölgeleme, malç ve gece/sabah sulaması çiçek dökülmesini önler."
        )
    if wt <= 0.5:
        narrative.append(
            f"Kış Soğuklama Avantajı: En soğuk ay ortalaması {wt}°C (rekor {extremes['record_min_t']}°C) olduğundan elma, kiraz, ceviz, badem ve kışlık buğday gibi soğuklama isteyen türler yüksek kalite verir; subtropikal/narenciye açıkta yetişmez."
        )
    elif wt >= 8.0:
        narrative.append(
            f"Ilıman Kış Avantajı: En soğuk ay ortalaması {wt}°C ile kışın dahi örtü altı ve açıkta üretim imkânı sunar; buna karşılık yüksek kış soğuklaması isteyen kiraz/elma gibi türler verim düşüklüğü yaşar."
        )

    res = {
        "archive_live": archive_live,
        "period_label": period_label,
        "seasons": seasons,
        "extremes": extremes,
        "yearly_stats": yearly_stats[-10:],
        "narrative": narrative,
    }
    _ARCHIVE_MEM_CACHE[cache_key] = {"ts": time.time(), "data": res}
    return res


def climate_only_recommendations(clim, multiyear, country_code="tr"):
    """TOPRAK YAPISI OLMADAN yalnızca 10 yıllık sıcaklık, mevsimsel yağış, don ve rakım verisiyle
    gerçekçi (abartısız) iklim uyum yüzdeleriyle en uyumlu 5 ürünü ve ürün gruplarını hesaplar."""
    wt = float(clim.get("winter_t", 4.0))
    st = float(clim.get("summer_t", 24.0))
    ar = float(clim.get("annual_rain", 520.0))
    rh = float(clim.get("mean_rh", 62.0))
    elev = float(clim.get("elevation", 500.0))
    ext = (multiyear or {}).get("extremes") or {}
    rec_min = float(ext.get("record_min_t", wt - 6.0))
    late_frost_yrs = int(ext.get("late_frost_years", 0))
    heat_days = float(ext.get("heat_days_per_year", 10.0))
    seasons = (multiyear or {}).get("seasons") or []
    summer_rain = next((float(s.get("avg_rain", 40)) for s in seasons if s.get("season") == "Yaz"), 40.0)

    scored = []
    cat_scores = {}
    for name, c in CROPS.items():
        if country_code != "tr" and name in ("Isparta Gülü", "Çay"):
            continue

        w_lo, w_hi = c["winter_t"]
        s_lo, s_hi = c["summer_t"]
        r_lo, r_hi = c["rain"]
        e_lo, e_hi = c["elev"]
        rh_lo, rh_hi = c["rh"]

        # 1. Kış sıcaklığı & 10 yıllık rekor soğuk dayanımı
        if name in SUMMER_ANNUAL_CROPS:
            w_sc = _crop_score_value(st, s_lo, s_hi, 7.0) * 100.0
        else:
            w_sc = _crop_score_value(wt, w_lo, w_hi, 7.5) * 100.0
            if w_lo >= 5.0 and rec_min <= -4.5:
                w_sc = max(12.0, w_sc - min(42.0, abs(rec_min + 3.0) * 9.0))
            elif w_lo >= 5.0 and rec_min <= -1.5:
                w_sc = max(45.0, w_sc - 5.0)  # Nadir 10 yıllık hafif don riski notu (kıyı Akdeniz'i eleme)
            elif w_lo >= 2.0 and rec_min <= -11.0:
                w_sc = max(25.0, w_sc - 18.0)

        # 2. Yaz sıcaklığı & aşırı sıcak stresi
        s_sc = _crop_score_value(st, s_lo, s_hi, 7.0) * 100.0
        heat_pen = 0.0
        if heat_days >= 22 and s_hi <= 27.0:
            heat_pen = min(14.0, (heat_days - 18.0) * 0.45)

        # 3. Doğal yıllık yağış & yaz kuraklığı sulama yükü (yalnızca hava/yağış!)
        r_sc = _crop_score_value(ar, r_lo, r_hi, 380.0) * 100.0
        dry_pen = 0.0
        if summer_rain < 45 and c["water_week"] >= 3:
            dry_pen = 7.5
        elif summer_rain < 55 and c["water_week"] == 2:
            dry_pen = 3.5

        # 4. Rakım ve bağıl nem uyumu
        e_sc = _crop_score_value(elev, e_lo, e_hi, 550.0) * 100.0
        rh_sc = _crop_score_value(rh, rh_lo, rh_hi, 22.0) * 100.0

        # 5. Geç ilkbahar donu riski (Nisan–Mayıs ≤0°C)
        lf_pen = 0.0
        if late_frost_yrs >= 3:
            if name in ("Kayısı", "Badem", "Şeftali", "Nektarin", "Portakal", "Limon", "Mandalina", "Avokado", "Muz", "Kivi"):
                lf_pen = min(20.0, late_frost_yrs * 3.0)
            elif name in ("Ceviz", "Kiraz", "Üzüm", "Nar", "İncir"):
                lf_pen = min(10.0, late_frost_yrs * 1.6)
            elif name in ("Elma", "Armut", "Ayva", "Isparta Gülü"):
                lf_pen = min(5.0, late_frost_yrs * 0.8)

        # Açık tarla iklim tavanı %92 (hiçbir açık arazi %100 hava risksiz değildir)
        raw = 0.27 * w_sc + 0.27 * s_sc + 0.21 * r_sc + 0.14 * e_sc + 0.11 * rh_sc - lf_pen - heat_pen - dry_pen
        score = round(max(12.0, min(92.0, raw)))
        cat = c["category"]
        cat_scores.setdefault(cat, []).append(score)

        # Dürüst, hem güçlü yönü hem varsa küçük iklim çekincesini söyleyen gerekçe
        pros, caveats = [], []
        if w_sc >= 86:
            pros.append("kış sıcaklık rejimi çok uyumlu")
        if s_sc >= 86:
            pros.append("yaz sıcaklığı ideal bantta")
        if r_sc >= 85:
            pros.append("doğal yağışa uyumlu")
        if lf_pen >= 5.0:
            caveats.append("Nisan geç donlarına dikkat")
        elif dry_pen >= 6.0:
            caveats.append("yazın düzenli sulama gerekir")
        elif heat_pen >= 5.0:
            caveats.append("yüksek sıcaklarda gölge/nem ister")
        if not pros:
            pros.append("mevsimsel geçişe uyumlu")
        reason_str = ", ".join(pros[:2]).capitalize() + (f"; {caveats[0]}." if caveats else ".")

        scored.append({
            "crop": name,
            "category": cat,
            "climate_score": int(score),
            "grow_days": f"{c['grow_days'][0]}–{c['grow_days'][1]} gün",
            "climate_reason": reason_str,
        })

    scored.sort(key=lambda x: -x["climate_score"])

    # Çeşitlilik koruyarak en iyi 5 ürün (aynı kategoriden en fazla 2 ürün)
    top5 = []
    cat_cnt = {}
    for item in scored:
        if len(top5) >= 5:
            break
        if cat_cnt.get(item["category"], 0) >= 2:
            continue
        top5.append(item)
        cat_cnt[item["category"]] = cat_cnt.get(item["category"], 0) + 1

    # En uygun ürün grupları (kategorideki en iyi 3 ürünün ortalaması)
    groups = []
    for cat, vals in cat_scores.items():
        top_vals = sorted(vals, reverse=True)[:3]
        avg_g = int(round(sum(top_vals) / max(1, len(top_vals))))
        groups.append({"category": cat, "score": avg_g})
    groups.sort(key=lambda x: -x["score"])

    return {
        "top5": top5,
        "groups": groups[:4],
        "disclaimer": (
            "Bu liste yalnızca son 10 yıllık hava durumu, don sıklığı, yaz-kış sıcaklıkları ve doğal yağış verisine göre çıkarılmıştır "
            "(toprak pH'ı, kil/kum dokusu ve eğim dâhil edilmemiştir). Parselinizin gerçek toprak yapısıyla birlikte hibrit analiz için Üretim sekmesini kullanın."
        ),
    }


def early_warnings(lat=None, lon=None, city=None, district=None, neighborhood=None):
    if (lat is None or lon is None) and city:
        q = " ".join(x for x in (neighborhood, district, city) if x)
        fg = forward_geocode(q)
        if fg:
            lat, lon = fg["lat"], fg["lon"]
            city = city or fg["city"]
            district = district or fg["district"]
            neighborhood = neighborhood or fg["neighborhood"]
        else:
            lat, lon = REGIONS.get(city, (37.76, 30.55))

    if lat is None or lon is None:
        lat, lon = 37.76, 30.55

    geo = reverse_geocode(lat, lon)
    country_code = geo.get("country_code", "tr")
    country_name = geo.get("country", "Türkiye")
    if not city:
        city = geo["city"]
        district = district or geo["district"]
        neighborhood = neighborhood or geo["neighborhood"]

    loc_label = " / ".join(x for x in (country_name if country_code != "tr" else "", city, district, neighborhood) if x) or city

    def _fetch_regional_events():
        if country_code != "tr":
            def _load_intl():
                q_i = f'"{city}" (drought OR frost OR wildfire OR flood OR "crop loss" OR locust OR "harvest crisis" OR agriculture)'
                res = _fetch_google_news(q_i, intl=True, max_items=18, min_importance=55)
                if len(res) < 4 and country_name:
                    extra = _fetch_google_news(f'"{country_name}" (drought OR frost OR wildfire OR "crop loss" OR farmers OR harvest)', intl=True, max_items=16, min_importance=55)
                    seen = {x["title"] for x in res}
                    res.extend(x for x in extra if x["title"] not in seen)
                return res[:10]
            return _cached_news(f"reg_intl:{country_code}:{city.lower()}", _load_intl)

        term = f"{district} {city}".strip() if district else city
        def _load_tr_reg():
            q1 = f'"{term}" ("zirai don" OR "don vurdu" OR "tarla yangını" OR "anız yangını" OR "dolu vurdu" OR "dolu hasarı" OR kuraklık OR çekirge OR kokarca OR "rekolte kaybı" OR "ürünler yandı" OR "tarlada kaldı")'
            res = _fetch_google_news(q1, intl=False, max_items=20, min_importance=56)
            if len(res) < 5:
                q2 = f'"{city}" ("zirai don" OR "tarla yangını" OR "dolu hasarı" OR kuraklık OR zararlı OR rekolte OR hasat OR çiftçi)'
                extra = _fetch_google_news(q2, intl=False, max_items=20, min_importance=54)
                seen = {x["title"] for x in res}
                res.extend(x for x in extra if x["title"] not in seen)
            return res[:10]
        return _cached_news(f"reg_tr:{term.lower()}", _load_tr_reg)

    def _fetch_market_news():
        if country_code != "tr":
            return _cached_news(
                f"mkt_intl:{country_code}",
                lambda: _fetch_google_news(f'"{country_name}" (agriculture OR crop OR farmers) (price OR export OR shortage OR market)', intl=True, max_items=14, min_importance=55)[:8],
            )
        r1 = _cached_news(
            f"mkt_tr_city:{city.lower()}",
            lambda: _fetch_google_news(f'"{city}" (çiftçi OR üretici OR tarım) ("fiyatı düştü" OR "tarlada kaldı" OR "satamıyor" OR "alım fiyatı" OR rekolte OR "hal fiyat" OR maliyet)', intl=False, max_items=12, min_importance=54, force_tag="Pazar / Fiyat Krizi"),
        )
        r2 = _cached_news(
            "mkt_tr_national",
            lambda: _fetch_google_news('(çiftçi OR üretici OR TMO) ("fiyatı düştü" OR "tarlada kaldı" OR "satamıyor" OR "alım fiyatı" OR "rekolte kaybı" OR "hal fiyatları") (buğday OR mısır OR domates OR pamuk OR zeytin OR fındık OR elma OR patates)', intl=False, max_items=16, min_importance=56, force_tag="Pazar / Fiyat Krizi"),
        )
        seen = set()
        merged = []
        for x in r1:
            if x["title"] not in seen:
                merged.append({**x, "scope": city})
                seen.add(x["title"])
        for x in r2:
            if x["title"] not in seen:
                merged.append({**x, "scope": "Türkiye Geneli"})
                seen.add(x["title"])
        return merged[:10]

    def _fetch_support_news():
        if country_code != "tr":
            return _cached_news(
                f"sup_intl:{country_code}",
                lambda: _fetch_google_news(f'"{country_name}" (agriculture OR farming) (subsidy OR grant OR support OR insurance)', intl=True, max_items=12, min_importance=50)[:8],
            )
        items = _cached_news(
            "sup_tr_national",
            lambda: _fetch_google_news('("tarımsal destek" OR "mazot gübre desteği" OR "fark ödemesi" OR "prim desteği" OR "TARSİM" OR "hibe desteği" OR "üretim planlaması" OR "destek ödemesi") (çiftçi OR tarım OR mısır OR buğday OR pamuk OR ayçiçeği)', intl=False, max_items=18, min_importance=54, force_tag="Tarım Desteği / Hibe"),
        )
        return [{**x, "scope": "Türkiye Geneli"} for x in items[:10]]

    with ThreadPoolExecutor(max_workers=6) as ex:
        f_fc = ex.submit(get_forecast, lat, lon, 16)
        f_clim = ex.submit(get_climate, lat, lon)
        f_elev = ex.submit(get_elevation, lat, lon)
        f_fuel = ex.submit(get_live_fuel_prices, country_code, country_name)
        f_reg_news = ex.submit(_fetch_regional_events)
        f_mkt_news = ex.submit(_fetch_market_news)
        f_sup_news = ex.submit(_fetch_support_news)

        fc = f_fc.result()
        clim = f_clim.result()
        elev = f_elev.result()
        apply_lapse_rate(clim, elev)
        fuel_info = f_fuel.result()

        # 10 yıllık gerçek günlük iklim arşivi
        multiyear = get_multiyear_climate_profile(lat, lon, clim)
        clim_recs = climate_only_recommendations(clim, multiyear, country_code=country_code)

        regional_events = f_reg_news.result() or []
        market_news = f_mkt_news.result() or []
        support_news = f_sup_news.result() or []
        news_live = bool(regional_events or market_news or support_news)

    # 30 günlük (1 aylık) görünüm: ilk 16 gün canlı tahmin + 17–30. günler NASA POWER aylık iklim normali
    days_all = fc.get("days_all", [])
    cur_m = datetime.date.today().month - 1
    hist_t_m = float(clim["temp"][cur_m])
    hist_r_m = float(clim["rain"][cur_m])
    if days_all:
        avg_hi_16 = round(float(np.mean([d["tmax"] for d in days_all])), 1)
        avg_lo_16 = round(float(np.mean([d["tmin"] for d in days_all])), 1)
        mean_16 = round((avg_hi_16 + avg_lo_16) / 2.0, 1)
        rain_16 = round(float(sum(d["rain_mm"] for d in days_all)), 1)
        frost_days = sum(1 for d in days_all if d["tmin"] <= 2.0)
        hot_days = sum(1 for d in days_all if d["tmax"] >= 35.0)
        rainy_days = sum(1 for d in days_all if d["rain_mm"] >= 2.0)
        expected_r_16 = round(hist_r_m * (len(days_all) / 30.0), 1)
        t_anom = round(mean_16 - hist_t_m, 1)
        r_anom = round(rain_16 - expected_r_16, 1)
        outlook_30d = {
            "days_live": len(days_all),
            "avg_tmax_16": avg_hi_16,
            "avg_tmin_16": avg_lo_16,
            "mean_temp_16": mean_16,
            "rain_total_16": rain_16,
            "frost_days": frost_days,
            "hot_days": hot_days,
            "rainy_days": rainy_days,
            "month_normal_temp": hist_t_m,
            "month_normal_rain": hist_r_m,
            "temp_anomaly": t_anom,
            "rain_anomaly": r_anom,
            "summary": (
                f"Önümüzdeki {len(days_all)} gün ortalama sıcaklık {mean_16}°C "
                f"({MONTH_TR[cur_m]} normaline göre {'+' if t_anom >= 0 else ''}{t_anom}°C), "
                f"toplam yağış {rain_16} mm (normal beklenti ~{expected_r_16} mm). "
                f"17–30. günler için NASA POWER {MONTH_TR[cur_m]} ortalaması (~{hist_t_m}°C, aylık ~{hist_r_m} mm) baz alınır."
            ),
            "days_16": days_all,
        }
    else:
        outlook_30d = {
            "days_live": 0,
            "month_normal_temp": hist_t_m,
            "month_normal_rain": hist_r_m,
            "summary": f"Canlı 16 günlük tahmin alınamadı; {MONTH_TR[cur_m]} ayı NASA POWER iklim normali ~{hist_t_m}°C ve ~{hist_r_m} mm'dir.",
            "days_16": [],
        }

    # Çok yıllık geçmiş iklim özeti (10 yıllık günlük arşiv + mevsimler + ekstrem olaylar + saf iklim 5 ürün)
    frost_months = [MONTH_TR[i] for i, t in enumerate(clim["temp"]) if t <= 4.0]
    dry_months = [MONTH_TR[i] for i, r in enumerate(clim["rain"]) if r < 25.0]
    ar = float(clim["annual_rain"])
    wt = float(clim["winter_t"])
    if ar >= 1000:
        c_class = "Nemli / Yüksek Yağışlı İklim"
    elif ar < 360:
        c_class = "Yarı Kurak / Step İklimi"
    elif wt >= 6.0:
        c_class = "Akdeniz / Ilıman Kıyı İklimi"
    elif wt <= -1.0:
        c_class = "Sert Karasal / Yüksek Yayla İklimi"
    else:
        c_class = "Geçiş Tipi Ilıman Karasal İklim"

    historical_climate = {
        "climate_class": c_class,
        "elevation_m": int(round(elev)),
        "mean_t": clim["mean_t"],
        "winter_t": clim["winter_t"],
        "summer_t": clim["summer_t"],
        "annual_rain": clim["annual_rain"],
        "mean_rh": clim["mean_rh"],
        "frost_months": frost_months,
        "dry_months": dry_months,
        "temp": clim["temp"],
        "rain": clim["rain"],
        "source": f"Open-Meteo {multiyear['period_label']} + {clim['source']}" if multiyear["archive_live"] else clim["source"],
        "period_label": multiyear["period_label"],
        "archive_live": multiyear["archive_live"],
        "seasons": multiyear["seasons"],
        "extremes": multiyear["extremes"],
        "yearly_stats": multiyear["yearly_stats"],
        "narrative": multiyear["narrative"],
        "climate_only_crops": clim_recs["top5"],
        "climate_crop_groups": clim_recs["groups"],
        "climate_only_disclaimer": clim_recs["disclaimer"],
    }

    if not news_live:
        for n in FALLBACK_NEWS:
            if n["region"].lower() in city.lower() or city.lower() in n["region"].lower():
                regional_events.append({
                    "title": n["title"], "link": "", "pub_date": "",
                    "publisher": "Çevrimdışı Örnek Havuz",
                    "risk_type": n["kind"], "severity": n["severity"],
                    "importance": 70,
                })

    return {
        "country": country_name,
        "country_code": country_code,
        "region": city,
        "district": district or "",
        "neighborhood": neighborhood or "",
        "location_label": loc_label,
        "lat": lat,
        "lon": lon,
        "fuel": fuel_info,
        "news_live": news_live,
        "news_source": "Yüksek Etkili Çok Kanallı Tarım İstihbaratı" if news_live else "Çevrimdışı Örnek Havuz",
        "news": regional_events[:10],
        "news_channels": {
            "regional_events": regional_events[:10],
            "market_news": market_news[:10],
            "support_news": support_news[:10],
        },
        "weather_alerts": fc.get("weather_alerts", []),
        "forecast": fc,
        "outlook_30d": outlook_30d,
        "historical_climate": historical_climate,
    }


# ---------- Modül 2: 10 Sınıflı Hibrit Toprak Fotoğrafı + SoilGrids Analizi ----------
SOIL_PROFILES = {
    "kumlu": {
        "name": "Kumlu Toprak",
        "base_texture": "kumlu",
        "suitability_status": "İyileştirme ile Uygun",
        "suitability_level": "medium",
        "drainage": "Çok hızlı (su ve besin hızla süzülür)",
        "water_retention": "Düşük",
        "typical_ph": "6.0 – 7.4",
        "summary": "Hızlı ısınan, kolay işlenen ve kök çürüklüğü riski düşük ancak suyu ve gübreyi tutamayan hafif yapılı toprak.",
        "good_for": ["Havuç", "Turp", "Patates", "Yer Fıstığı", "Karpuz", "Lavanta", "Kekik", "Biberiye", "Çilek"],
        "avoid_without_fix": ["Pirinç/Çeltik", "Ağır nem isteyen yapraklı sebzeler (sık sulama yoksa)", "Ortanca"],
        "fixes": [
            "Metrekareye 4–5 kg iyi yanmış çiftlik gübresi veya kompost + 2 L hindistan cevizi torfu/vermikompost karıştırın.",
            "Toprak yüzeyine 5 cm saman veya ağaç kabuğu malçı sererek su kaybını %45 azaltın.",
            "Gübreyi tek seferde değil, 2–3 haftada bir küçük dozlarla (damla sulama veya şerbet) verin.",
        ],
        "recipe_per_m2": {"kompost_kg": 4.5, "torf_l": 3.0, "kil_bentonit_kg": 0.4, "perlit_l": 0.0, "dere_kumu_l": 0.0},
    },
    "kumlu_tinli": {
        "name": "Kumlu-Tınlı Toprak",
        "base_texture": "tinli",
        "suitability_status": "Üretime Çok Uygun",
        "suitability_level": "good",
        "drainage": "İyi (havalanması mükemmel)",
        "water_retention": "Orta-İyi",
        "typical_ph": "6.2 – 7.4",
        "summary": "Sebze, çilek, yumrulu bitkiler ve çiçeklerin büyük bölümü için en dengeli ve sorunsuz bahçe topraklarından biri.",
        "good_for": ["Domates", "Biber", "Salatalık", "Çilek", "Havuç", "Marul", "Gül", "Lavanta", "Fesleğen"],
        "avoid_without_fix": ["Çok asidik toprak isteyen Yaban Mersini / Ortanca (torf takviyesi gerekir)"],
        "fixes": [
            "Her ekim sezonu başında m² başına 2–3 kg kompost veya solucan gübresi ile organik maddeyi canlı tutun.",
            "Yaz sıcaklarında damla sulama + ince malç tabakası ile toprak nemini sabit tutun.",
        ],
        "recipe_per_m2": {"kompost_kg": 2.5, "torf_l": 1.5, "kil_bentonit_kg": 0.0, "perlit_l": 0.0, "dere_kumu_l": 0.0},
    },
    "tinli": {
        "name": "Tınlı Toprak (İdeal)",
        "base_texture": "tinli",
        "suitability_status": "Üretime Çok Uygun",
        "suitability_level": "good",
        "drainage": "Dengeli",
        "water_retention": "Yüksek ve dengeli",
        "typical_ph": "6.4 – 7.5",
        "summary": "Kil, silt ve kum dengesi optimum olan; hem kök havalanması hem su-besin tutma kapasitesi mükemmel ideal tarım toprağı.",
        "good_for": ["Domates", "Biber", "Patlıcan", "Fasulye", "Marul", "Çilek", "Gül", "Meyve Fidanları", "Tüm Aromatik Otlar"],
        "avoid_without_fix": ["Doğrudan açık toprakta Mantar (kapalı ortam/kompost ister)"],
        "fixes": [
            "Doğal dengesi idealdir; yıllık m² başına 2 kg olgun kompost ile mikrobiyal canlılığı koruyun.",
            "Toprağı çamurluyken işlemeyin; yüzey kabuğunu hafif çapa ile kırın.",
        ],
        "recipe_per_m2": {"kompost_kg": 2.0, "torf_l": 0.0, "kil_bentonit_kg": 0.0, "perlit_l": 0.0, "dere_kumu_l": 0.0},
    },
    "siltli_tinli": {
        "name": "Siltli-Tınlı (Alüvyal) Toprak",
        "base_texture": "tinli",
        "suitability_status": "Üretime Çok Uygun",
        "suitability_level": "good",
        "drainage": "Orta-İyi (yağmur sonrası kaymak tabakası yapabilir)",
        "water_retention": "Yüksek",
        "typical_ph": "6.5 – 7.6",
        "summary": "İnce dokulu, mineralce zengin vadi/ova alüvyal toprağı. Verimi çok yüksektir; yalnızca sulama sonrası yüzeyde kabuklaşmaya dikkat edilmelidir.",
        "good_for": ["Domates", "Salatalık", "Kabak", "Mısır", "Ispanak", "Marul", "Pazı", "Maydanoz", "Meyve Ağaçları"],
        "avoid_without_fix": ["Çok kuru taşlık seven Akdeniz otları (drenaj artırılmalı)"],
        "fixes": [
            "Yağış ve sulama sonrası oluşan ince kaymak tabakasını önlemek için m² başına 2–3 kg kompost + yüzey malçı uygulayın.",
            "Sıkışmayı önlemek için ıslakken üzerine basmayın; hobi bahçesinde yürüyüş yolları ayırın.",
        ],
        "recipe_per_m2": {"kompost_kg": 2.5, "torf_l": 1.0, "kil_bentonit_kg": 0.0, "perlit_l": 1.0, "dere_kumu_l": 0.0},
    },
    "killi_tinli": {
        "name": "Killi-Tınlı Toprak",
        "base_texture": "killi",
        "suitability_status": "İyileştirme ile Uygun",
        "suitability_level": "medium",
        "drainage": "Orta-Yavaş",
        "water_retention": "Yüksek",
        "typical_ph": "6.6 – 7.8",
        "summary": "Besin maddelerini çok iyi tutan verimli ancak ağırlaşmaya yatkın toprak. Organik madde ve perlit/kum takviyesiyle yüksek verim verir.",
        "good_for": ["Gül", "Domates", "Brokoli", "Lahana", "Kabak", "Ispanak", "Nane", "Meyve Ağaçları"],
        "avoid_without_fix": ["Havuç/Turp (çatallanma yapabilir)", "Lavanta/Biberiye (kök çürüklüğü riski — drenaj şart)"],
        "fixes": [
            "Sonbaharda m² başına 3–4 kg kaba kompost + 2 L yıkanmış dere kumu/perlit karıştırarak gözenekliliği artırın.",
            "Sık sulamadan kaçının; parmak testiyle 3–4 cm derinlik kurumadan su vermeyin.",
        ],
        "recipe_per_m2": {"kompost_kg": 3.5, "torf_l": 2.0, "kil_bentonit_kg": 0.0, "perlit_l": 2.0, "dere_kumu_l": 2.0},
    },
    "agir_killi": {
        "name": "Ağır Killi Toprak",
        "base_texture": "killi",
        "suitability_status": "Zorlu Toprak — Yükseltilmiş Yatak / Islah Önerilir",
        "suitability_level": "hard",
        "drainage": "Zayıf (su biriktirir, kuruyunca çatlar)",
        "water_retention": "Çok yüksek (kök havasız kalabilir)",
        "typical_ph": "7.0 – 8.2",
        "summary": "Islakken yapışkan çamur, kuruyunca beton gibi sertleşen yoğun kil. Drenaj ve organik madde takviyesi olmadan hassas fidelerde kök çürüklüğü yapar.",
        "good_for": ["Gül (drenajlı çukurda)", "Brokoli", "Pazı", "Nane", "Krizantem", "Yükseltilmiş yatakta tüm sebzeler"],
        "avoid_without_fix": ["Havuç", "Turp", "Patates", "Lavanta", "Kekik", "Çilek (kök boğazı çürüklüğü)"],
        "fixes": [
            "En pratik çözüm: 25–30 cm yüksekliğinde yükseltilmiş ahşap/taş yatak kurup içine %50 tınlı toprak + %30 kompost + %20 perlit/pomza doldurun.",
            "Doğrudan toprakta çalışacaksanız m² başına 5 kg kaba kompost + 4 L pomza/perlit + 300 g tarım jipsi (alçı taşı) karıştırın.",
            "Asla sadece ince kum karıştırmayın (kil+ince kum betonlaşır); mutlaka kaba organik madde ve iri pomza kullanın.",
        ],
        "recipe_per_m2": {"kompost_kg": 5.0, "torf_l": 3.0, "kil_bentonit_kg": 0.0, "perlit_l": 4.0, "dere_kumu_l": 0.0, "jips_kg": 0.3},
    },
    "kirecli": {
        "name": "Kireçli / Alkali Toprak",
        "base_texture": "kumlu",
        "suitability_status": "İyileştirme ile Uygun",
        "suitability_level": "medium",
        "drainage": "Hızlı-Orta",
        "water_retention": "Orta-Düşük",
        "typical_ph": "7.8 – 8.6",
        "summary": "Yüksek kireç (CaCO₃) nedeniyle açık renkli ve alkali tepkimeli toprak. Demir ve fosfor alımı kilitlenebilir (yaprak sararması / kloroz).",
        "good_for": ["Lavanta", "Biberiye", "Kekik", "Adaçayı", "İncir", "Zeytin", "Üzüm", "Nar", "Karanfil", "Sardunya"],
        "avoid_without_fix": ["Yaban Mersini (kesinlikle olmaz — pH 4.5–5.5 ister)", "Ortanca", "Çay", "Kamelya/Açelya"],
        "fixes": [
            "pH'ı dengelemek için m² başına 4 kg asidik çam kabuğu kompostu / sphagnum torfu + 50–80 g toz tarım kükürdü karıştırın.",
            "Yapraklarda damar arası sararma görürseniz şelatlı demir (EDDHA-Fe) uygulayın.",
            "Asit seven bitkileri (Ortanca, Yaban Mersini) bahçe toprağına değil, doğrudan asidik torflu saksıya dikin.",
        ],
        "recipe_per_m2": {"kompost_kg": 4.0, "torf_l": 4.0, "kukurt_g": 60.0, "perlit_l": 1.0, "dere_kumu_l": 0.0},
    },
    "humuslu": {
        "name": "Humuslu / Torflu (Organik) Toprak",
        "base_texture": "tinli",
        "suitability_status": "Üretime Çok Uygun",
        "suitability_level": "good",
        "drainage": "İyi (süngerimsi, gevşek yapı)",
        "water_retention": "Çok iyi",
        "typical_ph": "5.6 – 6.9",
        "summary": "Organik maddece çok zengin, koyu renkli, süngerimsi ve biyolojik olarak çok aktif verimli bahçe toprağı.",
        "good_for": ["Domates", "Çilek", "Marul", "Ispanak", "Fesleğen", "Ortanca", "Begonya", "Menekşe", "Ahududu", "Yaban Mersini"],
        "avoid_without_fix": ["Kurakçıl kaktüs/sukulentler ve aşırı kuru toprak seven Lavanta (ekstra perlit gerekir)"],
        "fixes": [
            "Toprak organik madde yönünden zaten çok zengin; aşırı azotlu gübre vermeyin (yaprak büyür, meyve/çiçek azalır).",
            "Akdeniz otları (Lavanta, Biberiye) dikecekseniz çukuruna %30 perlit/pomza ekleyerek drenajı artırın.",
        ],
        "recipe_per_m2": {"kompost_kg": 1.0, "torf_l": 0.0, "perlit_l": 1.5, "dere_kumu_l": 0.0},
    },
    "terra_rossa": {
        "name": "Kırmızı Akdeniz Toprağı (Terra Rossa)",
        "base_texture": "killi",
        "suitability_status": "İyileştirme ile Uygun",
        "suitability_level": "medium",
        "drainage": "Orta (demir oksitçe zengin, yazın sertleşebilir)",
        "water_retention": "İyi",
        "typical_ph": "7.0 – 7.9",
        "summary": "Akdeniz ve Ege'de kireçtaşı üzerinde oluşan, demir oksit nedeniyle kırmızımsı renkli verimli toprak. Organik maddesi genelde düşüktür; kompostla harika sonuç verir.",
        "good_for": ["Zeytin", "İncir", "Nar", "Üzüm", "Bodur Limon", "Domates", "Biber", "Gül", "Lavanta", "Sardunya"],
        "avoid_without_fix": ["Yaban Mersini", "Ortanca (yüksek pH nedeniyle saksıda asidik torf ister)"],
        "fixes": [
            "Terra Rossa toprağı mineralce zengindir ancak organik maddesi düşüktür: m² başına 3–4 kg yanmış kompost/leonardit ekleyin.",
            "Yazın sert kabuk bağlamaması için kök çevresini 4–5 cm malç ile örtün.",
        ],
        "recipe_per_m2": {"kompost_kg": 3.5, "torf_l": 2.0, "perlit_l": 1.5, "dere_kumu_l": 0.0},
    },
    "tasli": {
        "name": "Taşlı / Çakıllı Toprak",
        "base_texture": "taşlı",
        "suitability_status": "Zorlu Toprak — Yükseltilmiş Yatak / Islah Önerilir",
        "suitability_level": "hard",
        "drainage": "Aşırı hızlı (kök tutunması ve su tutma zayıf)",
        "water_retention": "Çok düşük",
        "typical_ph": "7.2 – 8.2",
        "summary": "Yüksek taş ve çakıl oranı kök gelişimini fiziksel olarak engeller ve su tutmayı düşürür. Sebze için yükseltilmiş yatak veya taş eleme şarttır.",
        "good_for": ["Lavanta", "Kekik", "Biberiye", "Adaçayı", "İncir", "Zeytin", "Badem", "Üzüm (Asma)"],
        "avoid_without_fix": ["Havuç", "Turp", "Patates", "Marul", "Ispanak", "Çilek (yükseltilmiş yatak olmadan)"],
        "fixes": [
            "Sebze ve hassas çiçekler için 30 cm yüksekliğinde yükseltilmiş yatak kurun; altına jeotekstil serip %50 tınlı toprak + %30 kompost + %20 torf/perlit doldurun.",
            "Doğrudan zemine sadece taşlı toprağı seven kurakçıl aromatikler (Lavanta, Kekik, Biberiye) veya geniş çukura toprak doldurarak İncir/Zeytin/Asma dikin.",
            "20 cm derinliğe kadar 3 cm üzeri taşları tırmıkla ayıklayıp m² başına 5 kg kompost + 4 L torf karıştırın.",
        ],
        "recipe_per_m2": {"kompost_kg": 5.0, "torf_l": 4.0, "perlit_l": 1.0, "dere_kumu_l": 0.0, "taze_tinli_toprak_l": 40.0},
    },
}


def soilgrids_to_detailed_class(soil, lat=None, lon=None):
    """Yalnızca gerçek ISRIC SoilGrids sayısal verilerinden (kil%, kum%, silt%, pH, organik madde)
    uluslararası USDA Toprak Doku Üçgeni kurallarıyla sınıf belirler. Şehir/bölge ezberi YAPMAZ."""
    clay = float(soil.get("clay", 25.0))
    sand = float(soil.get("sand", 35.0))
    silt = float(soil.get("silt", max(0.0, 100.0 - clay - sand)))
    ph = float(soil.get("ph", 7.0))
    org = float(soil.get("organic", 20.0))

    if org >= 58.0 or (ph <= 5.7 and org >= 26.0):
        return "humuslu"
    if ph >= 7.8 and clay < 38.0:
        return "kirecli"
    if clay >= 40.0:
        return "agir_killi"
    if clay >= 27.0 and sand <= 45.0:
        return "killi_tinli"
    if sand >= 70.0 and clay < 15.0:
        return "kumlu"
    if sand >= 50.0 and clay < 27.0:
        return "kumlu_tinli"
    if silt >= 50.0 and clay < 27.0:
        return "siltli_tinli"
    return "tinli"


def build_soil_amendment_recipe(soil_code, area_m2=20.0, ph=None):
    """m² alan büyüklüğüne göre gerçek kg/litre toprak iyileştirme reçetesi üretir."""
    prof = SOIL_PROFILES.get(soil_code, SOIL_PROFILES["tinli"])
    m2 = max(1.0, min(5000.0, float(area_m2 or 20.0)))
    r = prof.get("recipe_per_m2", {})
    items = []
    if r.get("kompost_kg", 0) > 0:
        items.append({"material": "Olgun Kompost / Yanmış Çiftlik Gübresi", "amount": f"{round(r['kompost_kg'] * m2, 1)} kg", "why": "Organik maddeyi ve yararlı mikroorganizmaları artırır"})
    if r.get("torf_l", 0) > 0:
        items.append({"material": "Hindistan Cevizi Torfu / Sphagnum Torfu", "amount": f"{round(r['torf_l'] * m2)} L", "why": "Su tutma kapasitesini ve kök gevşekliğini iyileştirir"})
    if r.get("perlit_l", 0) > 0:
        items.append({"material": "Tarım Perliti veya İnce Pomza", "amount": f"{round(r['perlit_l'] * m2)} L", "why": "Kök bölgesinde drenaj ve oksijen dolaşımı sağlar"})
    if r.get("dere_kumu_l", 0) > 0:
        items.append({"material": "Yıkanmış İri Dere Kumu", "amount": f"{round(r['dere_kumu_l'] * m2)} L", "why": "Killi yapıyı gevşetir"})
    if r.get("jips_kg", 0) > 0:
        items.append({"material": "Tarım Jipsi (Kalsiyum Sülfat)", "amount": f"{round(r['jips_kg'] * m2, 1)} kg", "why": "Ağır kilin sıkışmasını pH'ı yükseltmeden çözer"})
    if r.get("taze_tinli_toprak_l", 0) > 0:
        items.append({"material": "Elenmiş Bahçe Tınlı Toprağı (Yükseltilmiş Yatak)", "amount": f"{round(r['taze_tinli_toprak_l'] * m2)} L", "why": "Taşlı zemin üzerinde 25–30 cm verimli kök katmanı oluşturur"})
    kukurt = r.get("kukurt_g", 0.0)
    if ph is not None and float(ph) >= 7.8 and kukurt == 0:
        kukurt = 50.0
    if kukurt > 0:
        total_g = round(kukurt * m2)
        amt = f"{round(total_g / 1000.0, 2)} kg" if total_g >= 1000 else f"{total_g} g"
        items.append({"material": "Toz Tarım Kükürdü (pH Dengeleyici)", "amount": amt, "why": f"Alkali pH'ı (~{ph or '7.8+'}) bitkilerin demir/fosfor alabileceği 6.5–7.0 bandına çeker"})
    if ph is not None and float(ph) <= 5.5:
        total_g = round(80.0 * m2)
        amt = f"{round(total_g / 1000.0, 2)} kg" if total_g >= 1000 else f"{total_g} g"
        items.append({"material": "Tarım Kireci / Dolomit", "amount": amt, "why": f"Asidik toprağı (pH {ph}) sebzeler için dengeler"})
    return items


def analyze_soil_features(
    bright, sat, tex, r_mean, g_mean, b_mean, heatmap,
    dark_ratio=None, light_ratio=None, green_ratio=0.0, blue_ratio=0.0,
    lat=None, lon=None, area_m2=20.0,
):
    # 1. Sıkı toprak dışı fotoğraf / kalite doğrulama filtresi
    if bright < 24 or bright > 242:
        return dict(error="Fotoğraf çok karanlık veya aşırı parlak. Lütfen gölgesiz doğal gün ışığında çıplak toprağı net çekin.")
    if tex < 12:
        return dict(error="Fotoğraf odak dışı veya aşırı bulanık görünüyor. Toprak taneciklerinin net göründüğü bir fotoğraf yükleyin.")
    if float(green_ratio or 0.0) > 0.36 or (g_mean > r_mean * 1.12 and g_mean > b_mean * 1.10):
        return dict(error="Fotoğrafta baskın yeşil bitki örtüsü / çim / yaprak algılandı. Lütfen otları ayırıp doğrudan çıplak toprak yüzeyini yakından çekin.")
    if float(blue_ratio or 0.0) > 0.28 or (b_mean > r_mean * 1.12 and b_mean > g_mean * 1.06):
        return dict(error="Fotoğrafta baskın mavi gökyüzü, su veya yapay nesne algılandı. Lütfen kamerayı doğrudan toprağa dik tutarak çekin.")

    ml_code, ml_conf, top3 = ml_engine.predict_soil_ml(
        bright, sat, tex, r_mean, g_mean, b_mean, heatmap,
        dark_ratio=dark_ratio, light_ratio=light_ratio,
    )
    if not ml_code or ml_code not in SOIL_PROFILES:
        if tex > 820 and sat < 0.24:
            ml_code = "tasli"
        elif bright > 180 and sat < 0.14:
            ml_code = "kirecli"
        elif bright < 72 and float(dark_ratio or 0) > 0.45:
            ml_code = "humuslu"
        elif r_mean > g_mean * 1.32 and sat > 0.38:
            ml_code = "terra_rossa"
        elif sat < 0.25 and bright > 152:
            ml_code = "kumlu"
        elif r_mean > g_mean * 1.15 and bright < 130:
            ml_code = "agir_killi" if tex < 140 else "killi_tinli"
        else:
            ml_code = "tinli"
        ml_conf = 0.68
        top3 = [{"code": ml_code, "prob": ml_conf}]

    prof = SOIL_PROFILES[ml_code]
    dk_v = float(dark_ratio if dark_ratio is not None else max(0.0, min(0.95, (115.0 - bright) / 95.0)))
    lt_v = float(light_ratio if light_ratio is not None else max(0.0, min(0.95, (bright - 140.0) / 95.0)))

    # Görsel humus & nem & taşlılık ipuçları
    humus_visual = "Yüksek (koyu organik görünüm)" if dk_v >= 0.48 else ("Orta-İyi" if dk_v >= 0.18 else "Düşük (organik takviye faydalı)")
    stone_visual = "Yüksek taş/çakıl yoğunluğu" if (tex >= 750 or ml_code == "tasli") else ("Hafif granüler/kesekli" if tex >= 320 else "İnce-dengeli doku")
    moisture_visual = "Nemli / yeni sulanmış olabilir (koyu ton)" if bright < 78 else ("Kuru yüzey" if bright > 155 else "Orta nemli görünüm")

    # 2. Konum verilmişse SoilGrids + İklim ile Hibrit Füzyon
    hybrid_info = None
    final_code = ml_code
    final_conf = ml_conf
    soilgrids_data = None
    ph_est = None
    method = "10 Sınıflı Random Forest Görüntü ML (8 Renk/Doku Özniteliği + 8x8 Isı Haritası)"

    if lat is not None and lon is not None:
        try:
            sg = get_soil(float(lat), float(lon))
            soilgrids_data = sg
            ph_est = sg.get("ph")
            sg_code = soilgrids_to_detailed_class(sg, lat=lat, lon=lon)
            sg_prof = SOIL_PROFILES[sg_code]
            same_exact = (sg_code == ml_code)
            same_family = (sg_prof["base_texture"] == prof["base_texture"])

            if same_exact:
                final_conf = min(0.96, round(ml_conf + 0.14, 2))
                agreement = "Tam Uyumlu"
                fusion_note = (
                    f"Fotoğraf ML tahmini ({prof['name']}) ile bu konumun SoilGrids uydu-toprak verisi "
                    f"({sg_prof['name']}, pH {sg['ph']}, kil %{sg['clay']}, kum %{sg['sand']}) birebir örtüşüyor."
                )
            elif same_family:
                final_conf = min(0.92, round(ml_conf + 0.08, 2))
                agreement = "Aynı Toprak Ailesi"
                fusion_note = (
                    f"Fotoğraf yüzeyi '{prof['name']}' gösteriyor; bölgenin doğal SoilGrids verisi '{sg_prof['name']}' "
                    f"(pH {sg['ph']}, kil %{sg['clay']}, kum %{sg['sand']}). İki veri aynı doku ailesinde — yüzey analizi + pH verisi birleştirildi."
                )
            else:
                agreement = "Yüzey / Alt Toprak Farkı Tespit Edildi"
                fusion_note = (
                    f"Fotoğraftaki yüzey toprağı '{prof['name']}' görünürken, bölgenin doğal SoilGrids ana toprağı "
                    f"'{sg_prof['name']}' (pH {sg['ph']}, kil %{sg['clay']}, kum %{sg['sand']}). "
                    "Bahçenize dışarıdan torf/kompost/dolgu toprağı serilmiş olabilir: sığ köklü sebze ve çiçeklerde fotoğraf sonucu, "
                    "derin köklü meyve ağaçlarında ise doğal alt toprak (SoilGrids) dikkate alınmalıdır."
                )

            hybrid_info = {
                "enabled": True,
                "agreement": agreement,
                "fusion_note": fusion_note,
                "soilgrids_class_code": sg_code,
                "soilgrids_class_name": sg_prof["name"],
                "soilgrids": sg,
            }
            method = "Hibrit ML (10 Sınıflı Fotoğraf Random Forest + SoilGrids 250m Kimyasal/Doku Füzyonu)"
        except Exception:
            hybrid_info = None

    final_prof = SOIL_PROFILES[final_code]
    top3_named = [
        {
            "code": item["code"],
            "name": SOIL_PROFILES.get(item["code"], {}).get("name", item["code"]),
            "prob": round(item["prob"] * 100),
        }
        for item in top3
    ]
    recipe = build_soil_amendment_recipe(final_code, area_m2=area_m2, ph=ph_est)
    greenhouse_tip = (
        "Toprak yapısı zorlu olduğu için 25–30 cm yüksekliğinde ahşap/taş yükseltilmiş yatak kurup içine %50 tınlı bahçe toprağı + %30 olgun kompost + %20 torf/perlit karışımı doldurmanız veya alçak tünel mini sera kullanmanız önerilir."
        if final_prof["suitability_level"] == "hard"
        else (
            "Toprak temel iyileştirme (kompost/drenaj) sonrası doğrudan ekime ve mini sera kurulumuna uygundur."
            if final_prof["suitability_level"] == "medium"
            else "Toprak yapısı doğrudan bahçe ekimi, saksı ve mini sera kurulumu için oldukça elverişlidir."
        )
    )

    return {
        "code": final_code,
        "label": final_prof["name"],
        "base_texture": final_prof["base_texture"],
        "confidence": final_conf,
        "top3": top3_named,
        "suitability_status": final_prof["suitability_status"],
        "suitability_level": final_prof["suitability_level"],
        "summary": final_prof["summary"],
        "drainage": final_prof["drainage"],
        "water_retention": final_prof["water_retention"],
        "typical_ph": f"SoilGrids: pH {ph_est}" if ph_est is not None else f"Tahmini: pH {final_prof['typical_ph']}",
        "visual_cues": {
            "humus": humus_visual,
            "stone": stone_visual,
            "moisture": moisture_visual,
        },
        "good_for": final_prof["good_for"],
        "avoid_without_fix": final_prof["avoid_without_fix"],
        "features": {
            "parlaklık": round(bright),
            "doygunluk": round(sat, 2),
            "doku": round(tex),
            "koyu_oran": round(dk_v * 100),
            "açık_oran": round(lt_v * 100),
        },
        "heatmap": heatmap,
        "fixes": final_prof["fixes"],
        "amendment_recipe": recipe,
        "area_m2_basis": float(area_m2 or 20.0),
        "greenhouse_tip": greenhouse_tip,
        "hybrid": hybrid_info,
        "method": method,
        "warning": (
            "Hibrit analiz; fotoğrafın renk/doku/humus/taş ipuçlarını SoilGrids pH ve kil-kum verileriyle birleştirir. "
            "Kesin NPK, tuzluluk (EC) ve mikro element ppm değerleri için yetkili laboratuvar toprak testi önerilir."
        ),
    }


def analyze_photo(data: bytes):
    try:
        from PIL import Image
    except ImportError:
        return dict(error="Sunucuda Pillow kurulu değil; ön yüz canvas analizi kullanılmalıdır.")
    im = Image.open(io.BytesIO(data)).convert("RGB").resize((256, 256))
    a = np.asarray(im, dtype=np.float32)
    gray = a.mean(axis=2)
    bright = float(gray.mean())
    lap = gray[1:-1, 1:-1] * 4 - gray[:-2, 1:-1] - gray[2:, 1:-1] - gray[1:-1, :-2] - gray[1:-1, 2:]
    tex = float(lap.var())
    r_m, g_m, b_m = [float(a[:, :, i].mean()) for i in range(3)]
    mx, mn = max(r_m, g_m, b_m), min(r_m, g_m, b_m)
    sat = (mx - mn) / (mx + 1e-6)
    heat = [[float(gray[i * 32:(i + 1) * 32, j * 32:(j + 1) * 32].std()) for j in range(8)] for i in range(8)]
    mxh = max(max(x) for x in heat) or 1.0
    heat = [[round(v / mxh, 2) for v in row] for row in heat]
    return analyze_soil_features(bright, sat, tex, r_m, g_m, b_m, heat)
