import datetime
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import services as S
import hobby as H
from data import CROPS

DB_PATH = os.path.join(os.path.dirname(__file__), "market.db")


def _now_iso() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D+", "", str(raw or ""))
    if len(digits) == 12 and digits.startswith("90"):
        digits = "0" + digits[2:]
    elif len(digits) == 10 and digits.startswith("5"):
        digits = "0" + digits
    return digits


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        alg, salt, expected = stored.split("$", 2)
        if alg != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
        return hmac.compare_digest(dk.hex(), expected)
    except Exception:
        return False


def get_db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")

    con.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS saved_farms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            farm_type TEXT NOT NULL DEFAULT 'tarla',
            title TEXT NOT NULL,
            location_label TEXT DEFAULT '',
            city TEXT DEFAULT '',
            district TEXT DEFAULT '',
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            area_value REAL NOT NULL DEFAULT 10,
            production_mode TEXT DEFAULT 'acik_tarla',
            sun_exposure TEXT DEFAULT 'full',
            growing_medium TEXT DEFAULT 'ground',
            soil_summary TEXT DEFAULT '',
            crops_json TEXT NOT NULL DEFAULT '[]',
            start_date TEXT NOT NULL,
            expected_yield_kg REAL DEFAULT 0,
            grow_days_min INTEGER DEFAULT 90,
            grow_days_max INTEGER DEFAULT 120,
            completed_tasks_json TEXT NOT NULL DEFAULT '[]',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            buyer TEXT,
            kind TEXT,
            crop TEXT,
            qty_kg REAL,
            price REAL,
            city TEXT,
            contact TEXT,
            demo INTEGER DEFAULT 0
        )
    """)

    # Mevcut listings tablosuna yeni sütunları geriye uyumlu şekilde ekle
    cols = {r["name"] for r in con.execute("PRAGMA table_info(listings)").fetchall()}
    if "user_id" not in cols:
        con.execute("ALTER TABLE listings ADD COLUMN user_id INTEGER")
    if "listing_type" not in cols:
        con.execute("ALTER TABLE listings ADD COLUMN listing_type TEXT DEFAULT 'alim'")
    if "description" not in cols:
        con.execute("ALTER TABLE listings ADD COLUMN description TEXT DEFAULT ''")
    if "status" not in cols:
        con.execute("ALTER TABLE listings ADD COLUMN status TEXT DEFAULT 'aktif'")
    if "created_at" not in cols:
        con.execute("ALTER TABLE listings ADD COLUMN created_at TEXT DEFAULT ''")

    con.execute("""
        CREATE TABLE IF NOT EXISTS offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL,
            from_user_id INTEGER NOT NULL,
            to_user_id INTEGER,
            qty_kg REAL DEFAULT 0,
            offer_price REAL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'beklemede',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (listing_id) REFERENCES listings(id) ON DELETE CASCADE,
            FOREIGN KEY (from_user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            offer_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (offer_id) REFERENCES offers(id) ON DELETE CASCADE,
            FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Demo ilanlar yoksa 2026 gerçekçi referans fiyatlarla ekle (hem Alım hem Satılık)
    if con.execute("SELECT COUNT(*) FROM listings").fetchone()[0] == 0:
        now = _now_iso()
        samples = [
            ("Isparta Yaş Meyve Hali", "hal", "Elma", 25000, 28.0, "Isparta", "0246 000 00 01", 1, None, "alim", "Starking ve Golden sınıfı 1. kalite soğuk hava teslim.", "aktif", now),
            ("Antalya Toptancı Hali", "hal", "Domates", 18000, 22.0, "Antalya", "0242 000 00 02", 1, None, "alim", "Sera salkım veya beef domates, kasalı günlük alım.", "aktif", now),
            ("Konya Un ve Tahıl A.Ş.", "fabrika", "Buğday", 120000, 16.5, "Konya", "0332 000 00 03", 1, None, "alim", "Ekmeklik yüksek proteinli buğday, siloya teslim.", "aktif", now),
            ("Ege Gıda Konserve", "fabrika", "Biber", 12000, 30.0, "İzmir", "0232 000 00 04", 1, None, "alim", "Kapya ve salçalık biber, sözleşmeli alım.", "aktif", now),
            ("Göller Yöresi Uçucu Yağ", "fabrika", "Lavanta", 8000, 65.0, "Isparta", "0246 000 00 05", 1, None, "alim", "Yağlık taze veya kuru saplı lavanta çiçeği.", "aktif", now),
            ("Anadolu Tarım Kooperatifi", "tüccar", "Nohut", 15000, 52.0, "Ankara", "0312 000 00 06", 1, None, "alim", "8–9 mm iri koçbaşı nohut, çuvallı.", "aktif", now),
            ("Kadirli Üretici Birliği", "üretici", "Yer Fıstığı", 9500, 74.0, "Osmaniye", "0530 000 00 07", 1, None, "satis", "Yeni sezon kabuklu NC-7 yer fıstığı, nem oranı düşük.", "aktif", now),
            ("Eğirdir Bahçe Üreticisi", "üretici", "Kiraz", 4500, 88.0, "Isparta", "0530 000 00 08", 1, None, "satis", "0900 Ziraat ihracat kalibre, dalından taze hasat.", "aktif", now),
        ]
        for s in samples:
            con.execute(
                """INSERT INTO listings(buyer,kind,crop,qty_kg,price,city,contact,demo,user_id,listing_type,description,status,created_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                s,
            )
    else:
        # Var olan eski demo tablosunda hiç 'satis' yoksa 2 örnek satılık hasat ekle
        has_satis = con.execute("SELECT COUNT(*) FROM listings WHERE listing_type='satis'").fetchone()[0]
        if has_satis == 0:
            now = _now_iso()
            for s in [
                ("Kadirli Üretici Birliği", "üretici", "Yer Fıstığı", 9500, 74.0, "Osmaniye", "0530 000 00 07", 1, None, "satis", "Yeni sezon kabuklu NC-7 yer fıstığı, nem oranı düşük.", "aktif", now),
                ("Eğirdir Bahçe Üreticisi", "üretici", "Kiraz", 4500, 88.0, "Isparta", "0530 000 00 08", 1, None, "satis", "0900 Ziraat ihracat kalibre, dalından taze hasat.", "aktif", now),
            ]:
                con.execute(
                    """INSERT INTO listings(buyer,kind,crop,qty_kg,price,city,contact,demo,user_id,listing_type,description,status,created_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    s,
                )

    con.commit()
    return con


# ===================== KİMLİK DOĞRULAMA (AD SOYAD · TELEFON · ŞİFRE) =====================
def register_user(name: str, phone: str, password: str) -> dict:
    clean_name = (name or "").strip()
    clean_phone = normalize_phone(phone)
    pw = str(password or "")
    if len(clean_name) < 2:
        raise ValueError("Lütfen geçerli bir ad soyad veya firma adı girin.")
    if len(clean_phone) < 10:
        raise ValueError("Lütfen geçerli bir telefon numarası girin (en az 10 hane, örn. 05xx xxx xx xx).")
    if len(pw) < 4:
        raise ValueError("Şifreniz en az 4 karakter olmalıdır.")

    con = get_db()
    try:
        exists = con.execute("SELECT id FROM users WHERE phone=?", (clean_phone,)).fetchone()
        if exists:
            raise ValueError("Bu telefon numarası ile kayıtlı bir hesap zaten var. Giriş yapabilirsiniz.")
        now = _now_iso()
        cur = con.execute(
            "INSERT INTO users(name, phone, password_hash, created_at) VALUES(?,?,?,?)",
            (clean_name, clean_phone, hash_password(pw), now),
        )
        uid = cur.lastrowid
        token = secrets.token_urlsafe(32)
        con.execute("INSERT INTO sessions(token, user_id, created_at) VALUES(?,?,?)", (token, uid, now))
        con.commit()
        return {"token": token, "user": {"id": uid, "name": clean_name, "phone": clean_phone, "created_at": now}}
    finally:
        con.close()


def login_user(phone: str, password: str) -> dict:
    clean_phone = normalize_phone(phone)
    pw = str(password or "")
    if not clean_phone or not pw:
        raise ValueError("Telefon numarası ve şifre gereklidir.")

    con = get_db()
    try:
        row = con.execute("SELECT * FROM users WHERE phone=?", (clean_phone,)).fetchone()
        if not row or not verify_password(pw, row["password_hash"]):
            raise ValueError("Telefon numarası veya şifre hatalı.")
        token = secrets.token_urlsafe(32)
        now = _now_iso()
        con.execute("INSERT INTO sessions(token, user_id, created_at) VALUES(?,?,?)", (token, row["id"], now))
        con.commit()
        return {
            "token": token,
            "user": {"id": row["id"], "name": row["name"], "phone": row["phone"], "created_at": row["created_at"]},
        }
    finally:
        con.close()


def logout_token(token: str):
    if not token:
        return
    con = get_db()
    try:
        con.execute("DELETE FROM sessions WHERE token=?", (token,))
        con.commit()
    finally:
        con.close()


def get_user_by_token(token: str):
    if not token:
        return None
    con = get_db()
    try:
        row = con.execute(
            """SELECT u.id, u.name, u.phone, u.created_at
               FROM sessions s JOIN users u ON u.id = s.user_id
               WHERE s.token=?""",
            (token,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        con.close()


# ===================== KAYITLI TARLALAR & HOBİ BAHÇELERİ (CANLI ASİSTAN) =====================
def _stage_summary(start_date_str: str, grow_min: int, grow_max: int) -> dict:
    today = datetime.date.today()
    try:
        sd = datetime.date.fromisoformat(str(start_date_str)[:10])
    except Exception:
        sd = today
    total_days = max(30, int(round((int(grow_min or 90) + int(grow_max or 120)) / 2)))
    elapsed = (today - sd).days
    if elapsed < 0:
        return {
            "days_elapsed": elapsed,
            "days_until_start": abs(elapsed),
            "days_left": total_days + abs(elapsed),
            "total_days": total_days,
            "progress_pct": 0,
            "stage": f"Ekim / Dikime {abs(elapsed)} Gün Kaldı",
            "harvest_est_date": (sd + datetime.timedelta(days=total_days)).isoformat(),
        }
    pct = min(100, max(0, int(round((elapsed / total_days) * 100))))
    days_left = max(0, total_days - elapsed)
    if pct < 15:
        stage = "Çimlenme ve Kök Tutunma"
    elif pct < 42:
        stage = "Vejetatif Gelişme ve Dallanma"
    elif pct < 65:
        stage = "Çiçeklenme ve Döllenme"
    elif pct < 88:
        stage = "Meyve Tutumu / Dane Dolumu"
    elif pct < 100:
        stage = "Olgunlaşma ve Hasada Hazırlık"
    else:
        stage = "Hasat Dönemi"
    return {
        "days_elapsed": elapsed,
        "days_until_start": 0,
        "days_left": days_left,
        "total_days": total_days,
        "progress_pct": pct,
        "stage": stage,
        "harvest_est_date": (sd + datetime.timedelta(days=total_days)).isoformat(),
    }


def list_user_farms(user_id: int) -> list:
    con = get_db()
    try:
        rows = con.execute(
            "SELECT * FROM saved_farms WHERE user_id=? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            crops = json.loads(d.get("crops_json") or "[]")
            done = json.loads(d.get("completed_tasks_json") or "[]")
            d["crops"] = crops
            d["completed_tasks"] = done
            d["progress"] = _stage_summary(d["start_date"], d["grow_days_min"], d["grow_days_max"])
            d["production_mode_label"] = S.PRODUCTION_MODES.get(d["production_mode"], {}).get("label", d["production_mode"])
            out.append(d)
        return out
    finally:
        con.close()


def create_saved_farm(user_id: int, body: dict) -> dict:
    farm_type = "hobi" if body.get("farm_type") == "hobi" else "tarla"
    title = (body.get("title") or "").strip()
    crops = body.get("crops") or ([] if not body.get("crop") else [body["crop"]])
    if isinstance(crops, str):
        crops = [crops]
    crops = [str(c).strip() for c in crops if str(c).strip()]
    if not crops:
        raise ValueError("Kaydetmek için en az bir ürün veya bitki seçili olmalıdır.")
    if not title:
        title = f"{crops[0]} ({'Hobi Bahçesi' if farm_type == 'hobi' else 'Tarla'})"

    lat = float(body["lat"])
    lon = float(body["lon"])
    area_val = max(0.05, float(body.get("area_value") or (20 if farm_type == "hobi" else 10)))
    start_date = (body.get("start_date") or datetime.date.today().isoformat())[:10]

    # Büyüme gün aralığını bul
    gmin = int(body.get("grow_days_min") or 0)
    gmax = int(body.get("grow_days_max") or 0)
    if gmin <= 0 or gmax <= 0:
        if farm_type == "tarla" and crops[0] in CROPS:
            gmin, gmax = CROPS[crops[0]]["grow_days"]
        elif farm_type == "hobi" and crops[0] in H.HOBBY_PLANTS:
            hd = int(H.HOBBY_PLANTS[crops[0]].get("harvest_days", 75))
            gmin, gmax = max(25, hd - 10), hd + 15
        else:
            gmin, gmax = 80, 120

    now = _now_iso()
    con = get_db()
    try:
        cur = con.execute(
            """INSERT INTO saved_farms(
                user_id, farm_type, title, location_label, city, district, lat, lon,
                area_value, production_mode, sun_exposure, growing_medium, soil_summary,
                crops_json, start_date, expected_yield_kg, grow_days_min, grow_days_max,
                completed_tasks_json, notes, created_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                user_id,
                farm_type,
                title,
                str(body.get("location_label") or ""),
                str(body.get("city") or ""),
                str(body.get("district") or ""),
                lat,
                lon,
                area_val,
                str(body.get("production_mode") or "acik_tarla"),
                str(body.get("sun_exposure") or "full"),
                str(body.get("growing_medium") or "ground"),
                str(body.get("soil_summary") or ""),
                json.dumps(crops, ensure_ascii=False),
                start_date,
                float(body.get("expected_yield_kg") or 0),
                gmin,
                gmax,
                "[]",
                str(body.get("notes") or ""),
                now,
            ),
        )
        fid = cur.lastrowid
        con.commit()
        row = dict(con.execute("SELECT * FROM saved_farms WHERE id=?", (fid,)).fetchone())
        row["crops"] = crops
        row["completed_tasks"] = []
        row["progress"] = _stage_summary(start_date, gmin, gmax)
        return row
    finally:
        con.close()


def update_saved_farm(user_id: int, farm_id: int, body: dict) -> dict:
    con = get_db()
    try:
        row = con.execute("SELECT * FROM saved_farms WHERE id=? AND user_id=?", (farm_id, user_id)).fetchone()
        if not row:
            raise KeyError("Kayıtlı tarla/bahçe bulunamadı.")
        title = (body.get("title") or row["title"]).strip()
        start_date = (body.get("start_date") or row["start_date"])[:10]
        notes = body.get("notes") if body.get("notes") is not None else row["notes"]
        con.execute(
            "UPDATE saved_farms SET title=?, start_date=?, notes=? WHERE id=? AND user_id=?",
            (title, start_date, str(notes), farm_id, user_id),
        )
        con.commit()
        updated = dict(con.execute("SELECT * FROM saved_farms WHERE id=?", (farm_id,)).fetchone())
        updated["crops"] = json.loads(updated.get("crops_json") or "[]")
        updated["completed_tasks"] = json.loads(updated.get("completed_tasks_json") or "[]")
        updated["progress"] = _stage_summary(updated["start_date"], updated["grow_days_min"], updated["grow_days_max"])
        return updated
    finally:
        con.close()


def delete_saved_farm(user_id: int, farm_id: int):
    con = get_db()
    try:
        cur = con.execute("DELETE FROM saved_farms WHERE id=? AND user_id=?", (farm_id, user_id))
        con.commit()
        if cur.rowcount == 0:
            raise KeyError("Kayıtlı tarla/bahçe bulunamadı.")
    finally:
        con.close()


def toggle_farm_task(user_id: int, farm_id: int, task_key: str) -> list:
    con = get_db()
    try:
        row = con.execute("SELECT completed_tasks_json FROM saved_farms WHERE id=? AND user_id=?", (farm_id, user_id)).fetchone()
        if not row:
            raise KeyError("Kayıtlı tarla/bahçe bulunamadı.")
        done = json.loads(row["completed_tasks_json"] or "[]")
        if task_key in done:
            done.remove(task_key)
        else:
            done.append(task_key)
        con.execute(
            "UPDATE saved_farms SET completed_tasks_json=? WHERE id=? AND user_id=?",
            (json.dumps(done, ensure_ascii=False), farm_id, user_id),
        )
        con.commit()
        return done
    finally:
        con.close()


def _bucket_tasks(raw_tasks: list, completed: set) -> dict:
    today = datetime.date.today()
    urgent, upcoming, completed_or_past = [], [], []
    for idx, t in enumerate(raw_tasks):
        dstr = str(t.get("date") or "")[:10]
        kind = str(t.get("kind") or "Bakım")
        plant = str(t.get("plant") or "")
        key = f"{plant}|{dstr}|{kind}|{idx}"
        is_done = key in completed
        try:
            td = datetime.date.fromisoformat(dstr)
            delta = (td - today).days
        except Exception:
            delta = 999
        item = {
            "task_key": key,
            "date": dstr,
            "days_from_today": delta,
            "plant": plant,
            "kind": kind,
            "action": t.get("task") or t.get("action") or "",
            "week": t.get("week") or "",
            "done": is_done,
        }
        if is_done:
            completed_or_past.append(item)
        elif -10 <= delta <= 10:
            urgent.append(item)
        elif delta > 10:
            upcoming.append(item)
        else:
            completed_or_past.append(item)
    urgent.sort(key=lambda x: x["date"])
    upcoming.sort(key=lambda x: x["date"])
    completed_or_past.sort(key=lambda x: x["date"], reverse=True)
    return {"urgent": urgent, "upcoming": upcoming, "past": completed_or_past}


def get_farm_live_dashboard(user_id: int, farm_id: int) -> dict:
    con = get_db()
    try:
        row = con.execute("SELECT * FROM saved_farms WHERE id=? AND user_id=?", (farm_id, user_id)).fetchone()
        if not row:
            raise KeyError("Kayıtlı tarla/bahçe bulunamadı.")
        farm = dict(row)
    finally:
        con.close()

    crops = json.loads(farm.get("crops_json") or "[]")
    completed = set(json.loads(farm.get("completed_tasks_json") or "[]"))
    farm["crops"] = crops
    farm["completed_tasks"] = list(completed)
    progress = _stage_summary(farm["start_date"], farm["grow_days_min"], farm["grow_days_max"])
    farm["progress"] = progress
    farm["production_mode_label"] = S.PRODUCTION_MODES.get(farm["production_mode"], {}).get("label", farm["production_mode"])

    lat, lon = float(farm["lat"]), float(farm["lon"])
    city = farm.get("city") or ""
    district = farm.get("district") or ""

    with ThreadPoolExecutor(max_workers=2) as ex:
        f_warn = ex.submit(S.early_warnings, lat=lat, lon=lon, city=city or None, district=district or None)
        if farm["farm_type"] == "tarla":
            primary_crop = crops[0] if crops else "Domates"
            f_cal = ex.submit(
                S.care_calendar,
                primary_crop,
                farm["start_date"],
                lat,
                lon,
                production_mode=farm.get("production_mode") or "acik_tarla",
            )
            cal = f_cal.result() or {}
            warn = f_warn.result() or {}
            raw_tasks = [{**t, "plant": primary_crop} for t in (cal.get("tasks") or [])]
            daily_weather = cal.get("daily_weather_irrigation") or cal.get("daily_weather") or []
            weather_summary = cal.get("weather_summary") or cal.get("note") or ""
            hobby_zones = []
        else:
            f_hp = ex.submit(
                H.build_hobby_planting_plan,
                lat=lat,
                lon=lon,
                area_m2=float(farm["area_value"] or 20),
                sun_exposure=farm.get("sun_exposure") or "full",
                growing_medium=farm.get("growing_medium") or "ground",
                final_plants=crops[:12],
                start_date=farm["start_date"],
            )
            hp = f_hp.result() or {}
            warn = f_warn.result() or {}
            raw_tasks = []
            for pp in hp.get("plant_plans") or []:
                for ct in pp.get("care_tasks") or []:
                    raw_tasks.append({
                        "date": ct.get("date"),
                        "week": ct.get("week"),
                        "kind": ct.get("kind"),
                        "action": ct.get("action"),
                        "plant": pp.get("name"),
                    })
            first_pp = (hp.get("plant_plans") or [{}])[0]
            daily_weather = first_pp.get("daily_weather_care") or []
            weather_summary = first_pp.get("weather_strip_note") or "7 günlük canlı meteoroloji verisine göre sulama ve koruma kararları güncellendi."
            hobby_zones = hp.get("zone_groups") or []

    task_buckets = _bucket_tasks(raw_tasks, completed)

    # Bugün ve bu hafta için dinamik eylem özeti oluştur
    brief = []
    if daily_weather:
        d0 = daily_weather[0]
        d1 = daily_weather[1] if len(daily_weather) > 1 else None
        dec0 = d0.get("decision") or ""
        reason0 = d0.get("reason") or d0.get("note") or ""
        brief.append(f"Bugün ({d0.get('date', '')[5:]}): {dec0} — {reason0}")
        if d1 and any(k in (d1.get("decision") or "") for k in ("İPTAL", "DON", "ACİL", "RİSK")):
            brief.append(f"Yarın ({d1.get('date', '')[5:]}): {d1.get('decision')} — {d1.get('reason') or d1.get('note') or ''}")

    if task_buckets["urgent"]:
        nxt = task_buckets["urgent"][0]
        when = "Bugün" if nxt["days_from_today"] == 0 else (f"{abs(nxt['days_from_today'])} gün geçti" if nxt["days_from_today"] < 0 else f"{nxt['days_from_today']} gün sonra")
        brief.append(f"Yaklaşan Bakım ({when} · {nxt['date']}): [{nxt['plant']} — {nxt['kind']}] {nxt['action']}")
    elif task_buckets["upcoming"]:
        nxt = task_buckets["upcoming"][0]
        brief.append(f"Sıradaki Planlı İşlem ({nxt['date']}): [{nxt['plant']} — {nxt['kind']}] {nxt['action']}")

    high_w = [a for a in (warn.get("weather_alerts") or []) if a.get("severity") == "yüksek"]
    if high_w:
        brief.append(f"Acil Meteoroloji Uyarısı: {high_w[0]['type']} — {high_w[0]['text']}")

    risk_news = [n for n in (warn.get("news") or []) if n.get("severity") in ("yüksek", "orta")]
    if risk_news:
        brief.append(f"Bölgesel Risk Haberi ({risk_news[0].get('risk_type', 'Tarım')}): {risk_news[0].get('title', '')}")

    return {
        "farm": farm,
        "progress": progress,
        "today_brief": brief,
        "weather_summary": weather_summary,
        "daily_weather": daily_weather,
        "weather_alerts": warn.get("weather_alerts") or [],
        "outlook_30d": warn.get("outlook_30d") or {},
        "news": (warn.get("news") or [])[:8],
        "news_source": warn.get("news_source") or "",
        "tasks": task_buckets,
        "hobby_zones": hobby_zones,
    }


# ===================== PAZAR YERİ & TEKLİF / MESAJLAŞMA KORİDORU =====================
def list_market_listings(crop=None, city=None, listing_type=None, current_user_id=None) -> list:
    con = get_db()
    try:
        rows = con.execute(
            """SELECT l.*,
                      (SELECT COUNT(*) FROM offers o WHERE o.listing_id = l.id) AS offer_count
               FROM listings l
               WHERE COALESCE(l.status, 'aktif') = 'aktif'
               ORDER BY l.id DESC"""
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["listing_type"] = d.get("listing_type") or "alim"
            d["description"] = d.get("description") or ""
            d["is_mine"] = bool(current_user_id and d.get("user_id") == current_user_id)
            out.append(d)
    finally:
        con.close()

    if listing_type in ("alim", "satis"):
        out = [r for r in out if r["listing_type"] == listing_type]
    if crop:
        q = crop.replace("İ", "i").replace("I", "ı").lower().strip()
        out = [r for r in out if q in (r.get("crop") or "").replace("İ", "i").replace("I", "ı").lower()]
    if city:
        cq = city.replace("İ", "i").replace("I", "ı").lower().strip()
        out = [r for r in out if cq in (r.get("city") or "").replace("İ", "i").replace("I", "ı").lower()]
    return out


def create_market_listing(user: dict, body: dict) -> dict:
    ltype = "satis" if body.get("listing_type") == "satis" else "alim"
    buyer = (body.get("buyer") or user["name"]).strip()
    kind = (body.get("kind") or ("üretici" if ltype == "satis" else "tüccar")).strip()
    crop = (body.get("crop") or "").strip()
    city = (body.get("city") or "").strip()
    contact = (body.get("contact") or user["phone"]).strip()
    desc = (body.get("description") or "").strip()
    qty = float(body.get("qty_kg") or 0)
    price = float(body.get("price") or 0)

    if not crop or not city or qty <= 0 or price <= 0:
        raise ValueError("Ürün adı, şehir, miktar (kg) ve fiyat (₺/kg) zorunludur.")

    now = _now_iso()
    con = get_db()
    try:
        cur = con.execute(
            """INSERT INTO listings(buyer, kind, crop, qty_kg, price, city, contact, demo, user_id, listing_type, description, status, created_at)
               VALUES(?,?,?,?,?,?,?,0,?,?,?,'aktif',?)""",
            (buyer, kind, crop, qty, price, city, contact, user["id"], ltype, desc, now),
        )
        lid = cur.lastrowid
        con.commit()
        return dict(con.execute("SELECT * FROM listings WHERE id=?", (lid,)).fetchone())
    finally:
        con.close()


def delete_market_listing(user_id: int, listing_id: int):
    con = get_db()
    try:
        cur = con.execute("DELETE FROM listings WHERE id=? AND user_id=?", (listing_id, user_id))
        con.commit()
        if cur.rowcount == 0:
            raise KeyError("Yalnızca kendi yayınladığınız ilanı kaldırabilirsiniz.")
    finally:
        con.close()


def create_offer(user: dict, listing_id: int, body: dict) -> dict:
    qty = float(body.get("qty_kg") or 0)
    price = float(body.get("offer_price") or 0)
    msg = (body.get("message") or "").strip()
    if qty <= 0 or price <= 0:
        raise ValueError("Lütfen geçerli bir miktar (kg) ve teklif fiyatı (₺/kg) girin.")
    if not msg:
        msg = f"{qty:,.0f} kg için {price:.2f} ₺/kg teklifimi iletiyorum."

    con = get_db()
    try:
        lst = con.execute("SELECT * FROM listings WHERE id=?", (listing_id,)).fetchone()
        if not lst:
            raise KeyError("İlan bulunamadı.")
        if lst["user_id"] and lst["user_id"] == user["id"]:
            raise ValueError("Kendi ilanınıza teklif gönderemezsiniz.")

        now = _now_iso()
        cur = con.execute(
            """INSERT INTO offers(listing_id, from_user_id, to_user_id, qty_kg, offer_price, status, created_at, updated_at)
               VALUES(?,?,?,?,?,'beklemede',?,?)""",
            (listing_id, user["id"], lst["user_id"], qty, price, now, now),
        )
        oid = cur.lastrowid
        con.execute(
            "INSERT INTO messages(offer_id, sender_id, body, created_at) VALUES(?,?,?,?)",
            (oid, user["id"], msg, now),
        )
        con.commit()
        return {"ok": True, "offer_id": oid}
    finally:
        con.close()


def list_user_offers(user_id: int) -> dict:
    con = get_db()
    try:
        rows = con.execute(
            """SELECT o.*,
                      l.crop, l.city, l.buyer AS listing_owner_label, l.listing_type, l.price AS listing_price, l.qty_kg AS listing_qty_kg, l.contact AS listing_contact,
                      u_from.name AS from_name, u_from.phone AS from_phone,
                      u_to.name AS to_name, u_to.phone AS to_phone
               FROM offers o
               JOIN listings l ON l.id = o.listing_id
               JOIN users u_from ON u_from.id = o.from_user_id
               LEFT JOIN users u_to ON u_to.id = o.to_user_id
               WHERE o.from_user_id = ? OR o.to_user_id = ?
               ORDER BY o.updated_at DESC, o.id DESC""",
            (user_id, user_id),
        ).fetchall()

        incoming, outgoing = [], []
        for r in rows:
            d = dict(r)
            msgs = [
                dict(m)
                for m in con.execute(
                    """SELECT m.id, m.sender_id, u.name AS sender_name, m.body, m.created_at
                       FROM messages m JOIN users u ON u.id = m.sender_id
                       WHERE m.offer_id=? ORDER BY m.id ASC""",
                    (d["id"],),
                ).fetchall()
            ]
            d["messages"] = msgs
            d["is_incoming"] = bool(d.get("to_user_id") == user_id)
            if d["is_incoming"]:
                incoming.append(d)
            else:
                outgoing.append(d)
        return {"incoming": incoming, "outgoing": outgoing}
    finally:
        con.close()


def add_offer_message(user_id: int, offer_id: int, body: str) -> dict:
    text = (body or "").strip()
    if not text:
        raise ValueError("Mesaj boş olamaz.")
    con = get_db()
    try:
        o = con.execute("SELECT * FROM offers WHERE id=?", (offer_id,)).fetchone()
        if not o or (o["from_user_id"] != user_id and o["to_user_id"] != user_id):
            raise KeyError("Bu görüşmeye erişim yetkiniz yok.")
        now = _now_iso()
        con.execute("INSERT INTO messages(offer_id, sender_id, body, created_at) VALUES(?,?,?,?)", (offer_id, user_id, text, now))
        con.execute("UPDATE offers SET updated_at=? WHERE id=?", (now, offer_id))
        con.commit()
        return {"ok": True}
    finally:
        con.close()


def update_offer_status(user_id: int, offer_id: int, status: str) -> dict:
    if status not in ("beklemede", "gorusuluyor", "anlasildi", "reddedildi"):
        raise ValueError("Geçersiz teklif durumu.")
    con = get_db()
    try:
        o = con.execute("SELECT * FROM offers WHERE id=?", (offer_id,)).fetchone()
        if not o or o["to_user_id"] != user_id:
            raise KeyError("Yalnızca ilan sahibi teklif durumunu güncelleyebilir.")
        now = _now_iso()
        con.execute("UPDATE offers SET status=?, updated_at=? WHERE id=?", (status, now, offer_id))
        con.commit()
        return {"ok": True, "status": status}
    finally:
        con.close()
