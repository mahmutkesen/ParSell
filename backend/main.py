from concurrent.futures import ThreadPoolExecutor
import os
from typing import Optional
from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
import services as S
import hobby as H
import accounts as A
import ml_engine
from data import CROPS, EDUCATION_MODULES, SOIL_FIX

app = FastAPI(title="PARSELL - Tarımsal Karar Destek Platformu")


def _extract_token(authorization: Optional[str]) -> str:
    if not authorization:
        return ""
    if authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return authorization.strip()


def _current_user(authorization: Optional[str]):
    return A.get_user_by_token(_extract_token(authorization))


def _require_user(authorization: Optional[str]) -> dict:
    u = _current_user(authorization)
    if not u:
        raise HTTPException(401, "Bu işlem için giriş yapmanız gerekiyor.")
    return u


@app.middleware("http")
async def no_cache(request, call_next):
    resp = await call_next(request)
    resp.headers["Cache-Control"] = "no-store, max-age=0"
    return resp
FRONT = os.path.join(os.path.dirname(__file__), "..", "frontend")


@app.get("/api/fuel")
def fuel(country_code: str = "tr", country_name: str = "Türkiye"):
    return S.get_live_fuel_prices(country_code=country_code, country_name=country_name)


@app.get("/api/ml-metrics")
def ml_metrics():
    return ml_engine.get_metrics()


@app.post("/api/analyze")
def analyze(body: dict):
    try:
        polygon = body.get("polygon")
        if polygon and len(polygon) >= 3:
            lat, lon, area_m2, area = S.polygon_area_and_center(polygon)
        else:
            lat, lon = float(body["lat"]), float(body["lon"])
            area = max(0.05, float(body.get("area_da", 10)))
            area_m2 = round(area * 1000.0, 1)
    except Exception as e:
        raise HTTPException(400, f"Geçersiz konum veya poligon verisi: {e}")

    with ThreadPoolExecutor(max_workers=4) as ex:
        f_geo = ex.submit(S.reverse_geocode, lat, lon)
        f_soil = ex.submit(S.get_soil, lat, lon)
        f_clim = ex.submit(S.get_climate, lat, lon)
        f_terr = ex.submit(S.get_terrain_profile, lat, lon, polygon)
        geo = f_geo.result()
        soil = f_soil.result()
        clim = f_clim.result()
        terrain = f_terr.result()

    S.apply_lapse_rate(clim, terrain["elevation_m"])
    country_code = geo.get("country_code", "tr")
    country_name = geo.get("country", "Türkiye")
    fuel_info = S.get_live_fuel_prices(country_code=country_code, country_name=country_name)

    land = S.validate_land(lat, lon, polygon=polygon, geo=geo, terrain=terrain)
    if not land["suitable"]:
        return dict(
            blocked=True,
            land=land,
            terrain=terrain,
            location=geo,
            country=country_name,
            country_code=country_code,
            lat=lat,
            lon=lon,
            area_da=area,
            area_m2=area_m2,
            climate=clim,
            fuel=fuel_info,
        )

    if body.get("soil_override"):
        photo_lbl = body.get("soil_photo_label") or body["soil_override"]
        soil = {
            **soil,
            "texture": body["soil_override"],
            "detailed_class": photo_lbl,
            "source": f"Hibrit ML: Fotoğraf ({photo_lbl}) + SoilGrids (pH {soil.get('ph')})",
        }

    production_mode = str(body.get("production_mode", "acik_tarla"))
    if production_mode not in S.PRODUCTION_MODES:
        production_mode = "acik_tarla"

    bad = soil["texture"] in ("taşlı", "killi") or soil["ph"] < 5.0 or soil["ph"] > 8.5
    city_name = geo.get("city") or S.region_of(lat, lon)
    # Parsel içinde kısmi ev/bina tespit edildiyse maliyet ve verimi yalnızca NET ekilebilir alan üzerinden hesapla
    gross_area_da = area
    plantable_ratio = float(land.get("plantable_ratio", 1.0)) if land.get("has_partial_building") else 1.0
    net_area_da = max(0.05, round(gross_area_da * plantable_ratio, 2))
    built_area_da = round(max(0.0, gross_area_da - net_area_da), 2)

    crops = S.recommend(soil, clim, net_area_da, fuel_info, bad_soil=bad, country_code=country_code, terrain=terrain, city=city_name, production_mode=production_mode)
    eco_total_count = 0
    try:
        import ecocrop
        eco_total_count = ecocrop.catalog_stats()["total_species"]
        plants = ecocrop.suitability(clim, soil, top=80)
        # Sera/Topraksız modda yalnızca örtü altına uygun sebze/çiçekleri, Kuru Tarım'da yağmura dayalı türleri ekle
        extra_eco = ecocrop.top_named_recommendations(
            clim, soil, net_area_da, fuel_info,
            exclude_names=[c["crop"] for c in crops],
            min_score=65,
            limit=32,
        )
        if production_mode == "sera":
            extra_eco = [e for e in extra_eco if e["crop"] in ("Marul", "Ispanak", "Roka", "Tere", "Semizotu", "Pazı", "Fesleğen / Reyhan", "Maydanoz", "Nane", "Karanfil", "Krizantem", "Zambak", "Glayöl", "Sakız Kabağı", "Brokoli")]
        elif production_mode == "topraksiz":
            extra_eco = [e for e in extra_eco if e["crop"] in ("Marul", "Ispanak", "Roka", "Fesleğen / Reyhan", "Maydanoz", "Nane", "Karanfil", "Krizantem", "Zambak", "Glayöl", "Tere", "Semizotu", "Pazı")]
        elif production_mode == "kuru_tarim":
            extra_eco = [e for e in extra_eco if e.get("water_week", 1) <= 1 and e["category"] not in ("Orman/Ağaç", "Çevre/Koruma", "Endüstriyel/Hammadde") and e["crop"] not in ("Ihlamur", "Okaliptüs", "Fıstık Çamı")]
        extra_eco = [S.apply_production_mode_to_card(e, production_mode, net_area_da, fuel_info) for e in extra_eco]
        crops = crops + extra_eco
        crops.sort(key=lambda x: (-x["success"], -(1 if x.get("is_flagship") else 0)))
    except Exception:
        plants = []

    return dict(
        blocked=False,
        production_mode=production_mode,
        production_mode_info=S.PRODUCTION_MODES[production_mode],
        land=land,
        terrain=terrain,
        location=geo,
        country=country_name,
        country_code=country_code,
        lat=lat,
        lon=lon,
        area_da=net_area_da,
        gross_area_da=gross_area_da,
        built_area_da=built_area_da,
        area_m2=area_m2,
        soil=soil,
        soil_bad=bad,
        soil_fix=SOIL_FIX.get(soil["texture"], []),
        climate=clim,
        fuel=fuel_info,
        diesel_range=fuel_info["diesel"],
        gasoline_range=fuel_info["gasoline"],
        crops=crops,
        plants=plants,
        eco_total_count=eco_total_count,
        region=geo.get("city") or S.region_of(lat, lon),
    )


@app.post("/api/evaluate-crop")
def evaluate_crop(body: dict):
    query = (body.get("query") or "").strip()
    if not query:
        return {"results": []}
    soil = body.get("soil") or {"ph": 7.0, "texture": "tinli"}
    clim = body.get("climate")
    if not clim:
        lat = float(body.get("lat", 37.76))
        lon = float(body.get("lon", 30.55))
        clim = S.get_climate(lat, lon)
        clim["elevation"] = S.get_elevation(lat, lon)
    area_da = max(0.05, float(body.get("area_da", 10)))
    country_code = body.get("country_code", "tr")
    country_name = body.get("country", "Türkiye")
    terrain = body.get("terrain")
    fuel_info = S.get_live_fuel_prices(country_code=country_code, country_name=country_name)
    results = S.evaluate_crop_query(query, soil, clim, area_da, fuel_info, country_code=country_code, terrain=terrain, city=body.get("city", ""), production_mode=str(body.get("production_mode", "acik_tarla")))
    return {"query": query, "results": results}


@app.get("/api/calendar")
def calendar(crop: str, lat: float, lon: float, start: str, production_mode: str = "acik_tarla"):
    r = S.care_calendar(crop, start, lat, lon, production_mode=production_mode)
    if not r:
        raise HTTPException(404, "Ürün bulunamadı")
    return r


@app.get("/api/warnings")
def warnings(lat: float = None, lon: float = None, city: str = None, district: str = None, neighborhood: str = None):
    return S.early_warnings(lat=lat, lon=lon, city=city, district=district, neighborhood=neighborhood)


@app.post("/api/soil-photo")
async def soil_photo(file: UploadFile = File(...)):
    return S.analyze_photo(await file.read())


@app.post("/api/soil-features")
def soil_features(body: dict):
    try:
        return S.analyze_soil_features(
            float(body["bright"]),
            float(body["sat"]),
            float(body["tex"]),
            float(body["r"]),
            float(body["g"]),
            float(body["b"]),
            body["heatmap"],
            dark_ratio=float(body["dark_ratio"]) if body.get("dark_ratio") is not None else None,
            light_ratio=float(body["light_ratio"]) if body.get("light_ratio") is not None else None,
            green_ratio=float(body.get("green_ratio", 0.0)),
            blue_ratio=float(body.get("blue_ratio", 0.0)),
            lat=float(body["lat"]) if body.get("lat") is not None else None,
            lon=float(body["lon"]) if body.get("lon") is not None else None,
            area_m2=float(body.get("area_m2", 20.0)),
        )
    except Exception as e:
        raise HTTPException(400, f"Geçersiz görüntü öznitelikleri: {e}")


@app.get("/api/hobby-catalog")
def hobby_catalog():
    return H.list_hobby_catalog()


@app.get("/api/hobby-search")
def hobby_search(q: str = "", limit: int = 18):
    return H.search_hobby_species(q=q, limit=max(1, min(30, limit)))


@app.post("/api/hobby-analyze")
def hobby_analyze(body: dict):
    try:
        lat = float(body["lat"])
        lon = float(body["lon"])
    except Exception as e:
        raise HTTPException(400, f"Lütfen haritadan hobi bahçenizin konumuna tıklayın: {e}")
    return H.analyze_hobby(
        lat=lat,
        lon=lon,
        area_m2=float(body.get("area_m2", 20.0)),
        sun_exposure=str(body.get("sun_exposure", "full")),
        growing_medium=str(body.get("growing_medium", "ground")),
        selected_plants=body.get("selected_plants") or [],
        soil_photo=body.get("soil_photo"),
    )


@app.post("/api/hobby-plan")
def hobby_plan(body: dict):
    try:
        lat = float(body["lat"])
        lon = float(body["lon"])
    except Exception as e:
        raise HTTPException(400, f"Konum bilgisi eksik: {e}")
    plants = body.get("final_plants") or []
    if not plants:
        raise HTTPException(400, "Lütfen önce ekilecek en az bir bitki seçin.")
    return H.build_hobby_planting_plan(
        lat=lat,
        lon=lon,
        area_m2=float(body.get("area_m2", 20.0)),
        sun_exposure=str(body.get("sun_exposure", "full")),
        growing_medium=str(body.get("growing_medium", "ground")),
        final_plants=plants,
        soil_photo=body.get("soil_photo"),
        start_date=body.get("start_date"),
    )


# ===================== KİMLİK DOĞRULAMA =====================
@app.post("/api/auth/register")
def auth_register(body: dict):
    try:
        return A.register_user(body.get("name", ""), body.get("phone", ""), body.get("password", ""))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/auth/login")
def auth_login(body: dict):
    try:
        return A.login_user(body.get("phone", ""), body.get("password", ""))
    except ValueError as e:
        raise HTTPException(401, str(e))


@app.post("/api/auth/logout")
def auth_logout(authorization: Optional[str] = Header(default=None)):
    A.logout_token(_extract_token(authorization))
    return {"ok": True}


@app.get("/api/auth/me")
def auth_me(authorization: Optional[str] = Header(default=None)):
    return {"user": _current_user(authorization)}


# ===================== PROFİLİM: KAYITLI TARLA / HOBİ & CANLI ASİSTAN =====================
@app.get("/api/farms")
def farms_list(authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    return {"farms": A.list_user_farms(u["id"])}


@app.post("/api/farms")
def farms_create(body: dict, authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    try:
        return {"farm": A.create_saved_farm(u["id"], body)}
    except (ValueError, KeyError) as e:
        raise HTTPException(400, str(e))


@app.patch("/api/farms/{farm_id}")
def farms_update(farm_id: int, body: dict, authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    try:
        return {"farm": A.update_saved_farm(u["id"], farm_id, body)}
    except KeyError as e:
        raise HTTPException(404, str(e))


@app.delete("/api/farms/{farm_id}")
def farms_delete(farm_id: int, authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    try:
        A.delete_saved_farm(u["id"], farm_id)
        return {"ok": True}
    except KeyError as e:
        raise HTTPException(404, str(e))


@app.get("/api/farms/{farm_id}/live")
def farms_live(farm_id: int, authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    try:
        return A.get_farm_live_dashboard(u["id"], farm_id)
    except KeyError as e:
        raise HTTPException(404, str(e))


@app.post("/api/farms/{farm_id}/toggle-task")
def farms_toggle_task(farm_id: int, body: dict, authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    tk = str(body.get("task_key") or "").strip()
    if not tk:
        raise HTTPException(400, "task_key gerekli")
    try:
        done = A.toggle_farm_task(u["id"], farm_id, tk)
        return {"ok": True, "completed_tasks": done}
    except KeyError as e:
        raise HTTPException(404, str(e))


# ===================== PAZAR YERİ & TEKLİF / MESAJLAŞMA =====================
@app.get("/api/market")
def market(crop: str = None, city: str = None, listing_type: str = None, authorization: Optional[str] = Header(default=None)):
    u = _current_user(authorization)
    return A.list_market_listings(crop=crop, city=city, listing_type=listing_type, current_user_id=(u["id"] if u else None))


@app.post("/api/market")
def market_add(body: dict, authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    try:
        row = A.create_market_listing(u, body)
        return {"ok": True, "listing": row}
    except (ValueError, KeyError) as e:
        raise HTTPException(400, str(e))


@app.delete("/api/market/{listing_id}")
def market_delete(listing_id: int, authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    try:
        A.delete_market_listing(u["id"], listing_id)
        return {"ok": True}
    except KeyError as e:
        raise HTTPException(404, str(e))


@app.get("/api/offers")
def offers_list(authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    return A.list_user_offers(u["id"])


@app.post("/api/market/{listing_id}/offers")
def offers_create(listing_id: int, body: dict, authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    try:
        return A.create_offer(u, listing_id, body)
    except KeyError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.post("/api/offers/{offer_id}/messages")
def offers_add_message(offer_id: int, body: dict, authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    try:
        return A.add_offer_message(u["id"], offer_id, body.get("body", ""))
    except KeyError as e:
        raise HTTPException(403, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.patch("/api/offers/{offer_id}/status")
def offers_set_status(offer_id: int, body: dict, authorization: Optional[str] = Header(default=None)):
    u = _require_user(authorization)
    try:
        return A.update_offer_status(u["id"], offer_id, body.get("status", ""))
    except KeyError as e:
        raise HTTPException(403, str(e))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/crops")
def crops():
    return list(CROPS)


@app.get("/api/education")
def education(q: str = "", cat: str = "", limit: int = 48, offset: int = 0):
    ql = (q or "").replace("İ", "i").replace("I", "ı").lower().strip()
    flagship_guides = []
    for name, c in CROPS.items():
        if cat and c["category"] != cat:
            continue
        if ql and ql not in name.replace("İ", "i").replace("I", "ı").lower() and ql not in c["category"].replace("İ", "i").replace("I", "ı").lower():
            continue
        flagship_guides.append({
            "crop": name,
            "scientific": "",
            "category": c["category"],
            "grow_days": f"{c['grow_days'][0]}–{c['grow_days'][1]} gün",
            "water_week": c["water_week"],
            "spray_count": c["spray_count"],
            "source": "PARSELL 2026 Detaylı Türkiye Rehberi",
            "is_flagship": True,
            "guide": c["guide"],
        })

    eco_total = 0
    eco_matched = 0
    eco_items = []
    eco_cats = []
    try:
        import ecocrop
        stats = ecocrop.catalog_stats()
        eco_total = stats["total_species"]
        eco_cats = stats["categories"]
        res = ecocrop.list_catalog(q=q, cat=cat, limit=max(1, min(120, limit)), offset=max(0, offset))
        eco_matched = res["total_matched"]
        eco_items = res["items"]
    except Exception:
        pass

    all_cats = sorted(set([c["category"] for c in CROPS.values()] + eco_cats))
    merged = flagship_guides + [e for e in eco_items if e["crop"].lower() not in {f["crop"].lower() for f in flagship_guides}]
    return {
        "modules": EDUCATION_MODULES,
        "flagship_count": len(CROPS),
        "total_species": len(CROPS) + eco_total,
        "eco_total": eco_total,
        "matched_count": len(flagship_guides) + eco_matched,
        "categories": all_cats,
        "crop_guides": merged,
    }


app.mount("/", StaticFiles(directory=FRONT, html=True), name="front")
