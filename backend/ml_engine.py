"""Eğitilmiş Makine Öğrenmesi & NLP modellerini yükleyen ve tahmin üreten motor."""
import json
import os
import re
import joblib
import numpy as np

ML_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ml")
TEXTURE_MAP = {"tinli": 0, "kumlu": 1, "killi": 2, "taşlı": 3}

_CACHE = {}

SEVERITY_MAP = {
    "Zirai Don": "yüksek",
    "Dolu / Fırtına": "yüksek",
    "Tarla / Arazi Yangını": "yüksek",
    "Çekirge / İstila": "yüksek",
    "Pazar / Fiyat Krizi": "orta",
    "Zararlı / Böcek": "orta",
    "Kuraklık": "orta",
    "Bitki Hastalığı": "orta",
    "Tarım Desteği / Hibe": "bilgi",
    "Tarım Gündemi": "bilgi",
}

# İçinde "tarım/tarla" geçse dahi KESİN elenecek adli/trafik/ölüm/kandil/Yeşilay başlıkları
HARD_BLOCKLIST = (
    "minibüs", "otobüs", "kamyonet", "otomobil", "devrildi", "kazada", "trafik kazası",
    "çarpıştı", "çarpışma", "yaralı", "yaralandı", "öldü", "ölü ", "öldürüldü",
    "hayatını kaybetti", "cesedi", "cinayet", "intihar", "tutuklandı", "gözaltı", "gözaltına",
    "cenaze", "şehit", "vefat", "kan bağışı", "yeşilay", "zararlı alışkanlık", "bağımlılık",
    "bağımsızlık kampüsü", "regaip", "kandil", "camiler dolu", "namaz", "müftülük",
    "siber saldırı", "zararlı yazılım",
)

# Tarım dışı haberleri (siyaset, spor, magazin vb.) eleyen genel kara liste
NON_AGRI_BLOCKLIST = (
    "ölü ", "öldü", "öldürüldü", "hayatını kaybetti", "cesedi", "cinayet", "intihar",
    "kaza", "trafik", "çarpışma", "yaralı", "tutuklandı", "gözaltı", "gözaltına",
    "polis", "jandarma", "emniyet", "mahkeme", "dava", "hapis", "cezaevi", "sanık",
    "futbol", "maç", "gol", "transfer", "süper lig", "basketbol", "voleybol", "teknik direktör", "stadyum", "tribün",
    "konser", "dizi", "film", "şarkıcı", "oyuncu", "magazin", "boşanma",
    "seçim", "parti", "meclis", "milletvekili", "miting",
    "bıçak", "silah", "uyuşturucu", "hırsızlık", "dolandırıcılık", "gasb", "gasp",
    "hastane", "ameliyat", "doktor", "cenaze", "şehit", "yangında öldü", "evinde ölü",
    "kan bağışı", "kan verme", "vefat", "başsağlığı", "düğün", "nişan", "doğum günü",
    # Eş sesli tuzaklar: "zararlı alışkanlık / Yeşilay / bağımlılık" ve "camiler dolu / kandil"
    "yeşilay", "zararlı alışkanlık", "zararlı madde", "zararlı yazılım", "zararlı içerik",
    "sağlığa zararlı", "bağımlılık", "bağımsızlık kampüsü", "sigara", "alkol", "kumar",
    "kandil", "regaip", "miraç", "berat kandili", "mevlid", "cami", "camiler", "namaz",
    "ibadet", "müftülük", "dolu dolu", "coşku dolu", "duygu dolu", "sürpriz dolu",
    "camiler dolu", "sokaklar dolu", "salon dolu", "meydan dolu", "oteller dolu",
    "siber saldırı", "virüs programı", "bilgisayar virüsü",
)

# Risk veya üretim verisi içermeyen bürokratik/protokol/tören haberleri
PR_NOISE_TERMS = (
    "atandı", "görev değişimi", "göreve başladı", "makamında ziyaret", "nezaket ziyareti",
    "plaket", "tebrik ziyareti", "müdürü değişti", "veda ziyareti", "hayırlı olsun",
    "iftar programı", "bayramlaşma", "sergi açılışı", "festivali başladı", "şölen",
    "kutlama mesajı", "törenle açıldı", "kurdele kesti", "ödül töreni", "panel düzenlendi",
)

SURNAME_CIFTCI_RE = re.compile(r"\b[A-ZÇĞİÖŞÜ][a-zçğıöşü]+\s+Çiftçi(?:['’](?:den|dan|nin|nın|ye|ya|yi|yı))?\b")

# Kısa ve eş sesli kelimelerde kelime sınırı zorunluluğu (örn. "bağ" -> "bağımsızlık" eşleşmesin, "sel" -> "görsel" eşleşmesin)
WORD_BOUNDARY_AGRI_RE = re.compile(
    r"(?<![a-zçğıöşü])("
    r"tarım\w*|çiftçi\w*|hasat\w*|mahsul\w*|tarla\w*|bahçe\w*|sera\w*|fidan\w*|tohum\w*|"
    r"gübre\w*|sulama\w*|zirai|rekolte\w*|tmo|tarsim|çks|ziraat\w*|anız|biçerdöver\w*|"
    r"bağcılık|bağlar\w*|üzüm bağ\w*|meyve bahçe\w*|sebze\w*|meyve\w*|üretici\w*|"
    r"buğday\w*|arpa\w*|mısır\w*|zeytin\w*|fındık\w*|üzüm\w*|elma\w*|kiraz\w*|domates\w*|"
    r"biber\w*|pamuk\w*|fıstık\w*|incir\w*|narenciye\w*|portakal\w*|limon\w*|mandalina\w*|"
    r"muz\w*|avokado\w*|patates\w*|nohut\w*|mercimek\w*|pancar\w*|ayçiçeği|lavanta\w*|"
    r"çeltik\w*|kayısı\w*|şeftali\w*|karpuz\w*|kavun\w*|çilek\w*|soğan\w*|sarımsak\w*|"
    r"çekirge\w*|kokarca\w*|süne\w*|kımıl|tuta|mildiyö|külleme|karaleke|monilya|nematod|"
    r"kuraklık\w*|don uyarısı|don riski|don vurdu|don felaket\w*|dolu yağış\w*|dolu vurdu|dolu zarar\w*|"
    r"dolu afet\w*|dolu felaket\w*|fırtına\w*|sağanak\w*|sel felaket\w*|sel bastı|tarım zararlı\w*|"
    r"bitki zararlı\w*|böcek istila\w*|zararlı böcek\w*|yaprak biti|kırmızı örümcek|"
    r"meyve sineği|zeytin sineği|ilaçlama\w*|budama\w*|hayvancılık|toptancı hal\w*|hal fiyat\w*"
    r")(?![a-zçğıöşü])"
)

STRONG_AGRI_RE = re.compile(
    r"(?<![a-zçğıöşü])("
    r"tarım\w*|çiftçi\w*|hasat\w*|mahsul\w*|tarla\w*|sera\w*|zirai|tarsim|rekolte\w*|"
    r"ziraat\w*|tmo|çks|meyve bahçe\w*|fidan\w*|sulama birliği|çekirge\w*|kokarca\w*|"
    r"mildiyö|süne|tuta|tarım zararlı\w*|bitki zararlı\w*|böcek istila\w*"
    r")(?![a-zçğıöşü])"
)

# Eş sesli risk kelimeleri için bağlam doğrulamalı desenler
HAIL_WEATHER_RE = re.compile(
    r"(dolu\s*(yağ|vur|zarar|afet|felaket|uyar|etkili|fırtına|tarla|bahçe|ürün|ekin|ekili|hasar|bastı|etkiledi|yağdı)|"
    r"(sağanak|yağmur|fırtına|ceviz büyüklüğünde|şiddetli)\s+(ve\s+)?dolu|"
    r"fırtına|hortum|sel felaket|sel bastı|şiddetli yağış)"
)
PEST_AGRI_RE = re.compile(
    r"(kokarca|süne|kımıl|tuta|meyve sineği|zeytin sineği|kiraz sineği|elma iç kurdu|mısır kurdu|"
    r"patates böceği|kırmızı örümcek|yaprak biti|beyazsinek|unlu bit|kabuklu bit|nematod|danaburnu|tarla faresi|"
    r"tarım zararlı|bitki zararlı|zararlı böcek|böcek istila|zararlısı|haşere|zararlıyla mücadele|zararlı mücadele)"
)


def _tr_lower(text):
    return (text or "").replace("İ", "i").replace("I", "ı").lower()


def _load_model(name):
    if name not in _CACHE:
        path = os.path.join(ML_DIR, f"{name}.joblib")
        if os.path.exists(path):
            _CACHE[name] = joblib.load(path)
        else:
            _CACHE[name] = None
    return _CACHE[name]


def get_metrics():
    if "metrics" not in _CACHE:
        path = os.path.join(ML_DIR, "metrics.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                _CACHE["metrics"] = json.load(f)
        else:
            _CACHE["metrics"] = {}
    return _CACHE["metrics"]


def predict_crop_probs(soil, clim):
    """42 ürün için Random Forest tahmin olasılıklarını (0-100) 8 öznitelikle döndürür."""
    clf = _load_model("crop_model")
    if clf is None:
        return {}
    temps = clim["temp"]
    win_t = float(clim.get("winter_t", np.min(temps)))
    sum_t = float(clim.get("summer_t", np.max(temps)))
    mean_t = float(clim.get("mean_t", np.mean(temps)))
    annual_rain = float(clim.get("annual_rain", np.sum(clim["rain"])))
    mean_rh = float(clim.get("mean_rh", 62.0))
    elev = float(clim.get("elevation", 500.0))
    ph = float(soil.get("ph", 7.2))
    tex = TEXTURE_MAP.get(soil.get("texture", "tinli"), 0)

    X = np.array([[win_t, sum_t, mean_t, annual_rain, mean_rh, elev, ph, tex]], dtype=np.float32)
    probs = clf.predict_proba(X)[0]
    classes = list(clf.classes_)

    out = {name: float(probs[i]) for i, name in enumerate(classes)}
    mx = max(out.values()) or 1.0
    return {k: round((v / mx) ** 0.35 * 100, 1) for k, v in out.items()}


def _explicit_risk_keyword(low):
    if any(k in low for k in ("çekirge", "çekirge istila", "çekirge sürüsü")):
        return "Çekirge / İstila"
    if any(k in low for k in ("tarla yangın", "anız yangın", "ekin yangın", "buğday tarlası yandı", "tarım arazisi yandı", "tarlalar yandı", "bahçeler yandı", "sera yangın", "zeytinlik yandı", "orman ve tarım")):
        return "Tarla / Arazi Yangını"
    if any(k in low for k in ("zirai don", "don riski", "don uyarısı", "don vurdu", "don felaket", "don hasar", "dondan zarar", "buzlanma")):
        return "Zirai Don"
    if HAIL_WEATHER_RE.search(low):
        return "Dolu / Fırtına"
    if any(k in low for k in ("kuraklık", "kurak geç", "susuzluk", "baraj doluluk", "yağış az", "su kıtlığı", "rekolte kaybı", "rekolte düştü")):
        return "Kuraklık"
    if PEST_AGRI_RE.search(low):
        return "Zararlı / Böcek"
    if any(k in low for k in ("bitki hastalığı", "mildiyö", "külleme", "sarı pas", "pas hastalığı", "karaleke", "monilya", "ateş yanıklığı", "kök çürüklüğü", "antraknoz", "halkalı leke")):
        return "Bitki Hastalığı"
    if any(k in low for k in ("tarlada kaldı", "satamıyor", "fiyatı düştü", "fiyatlar düştü", "zararına sat", "alım fiyatı", "hal fiyat", "ihracat yasağı", "maliyet artış", "üretici zor")):
        return "Pazar / Fiyat Krizi"
    if any(k in low for k in ("destekleme", "tarımsal destek", "mazot gübre desteği", "mazot ve gübre", "fark ödemesi", "prim desteği", "hibe desteği", "tarsim ödeme", "tarsim destek", "üretim planlaması", "destek ödemesi", "destek verilecek", "destek artışı", "sübvansiyon")):
        return "Tarım Desteği / Hibe"
    return None


def score_news_importance(title: str, risk_type: str) -> int:
    """Önemsiz rutin duyuruları aşağı itip yüksek etkili tarım olaylarını öne çıkarır (0–100)."""
    low = _tr_lower(title)
    score = 45
    if risk_type in ("Zirai Don", "Tarla / Arazi Yangını", "Çekirge / İstila", "Dolu / Fırtına"):
        score += 32
    elif risk_type in ("Kuraklık", "Pazar / Fiyat Krizi", "Tarım Desteği / Hibe", "Zararlı / Böcek", "Bitki Hastalığı"):
        score += 22
    high_impact_terms = (
        "felaket", "yok oldu", "yandı", "vurdu", "zarar", "hasar", "kayıp", "rekolte",
        "tarlada kaldı", "satamıyor", "düştü", "kriz", "destek", "hibe", "prim", "tarsim",
        "tmo", "alım fiyatı", "milyar", "milyon", "yüzde", "alarm", "uyarı", "istila",
    )
    hits = sum(1 for k in high_impact_terms if k in low)
    score += min(24, hits * 8)
    if any(p in low for p in PR_NOISE_TERMS):
        score -= 35
    return max(0, min(100, score))


def classify_news_nlp(title):
    """Haber başlığını önce sıkı kelime-sınırlı tarımsal alaka ve eş-sesli filtresinden geçirir, sonra NLP ile sınıflandırır.
    Alakasız/adli/spor/din/Yeşilay/siyaset/protokol haberleri ('İlgisiz', 'yok', 0) olarak elenir."""
    cleaned = SURNAME_CIFTCI_RE.sub("", title or "")
    low = _tr_lower(cleaned)
    has_strong_agri = bool(STRONG_AGRI_RE.search(low))
    has_agri = bool(WORD_BOUNDARY_AGRI_RE.search(low))
    has_hard_blocked = any(b in low for b in HARD_BLOCKLIST)
    has_blocked = any(b in low for b in NON_AGRI_BLOCKLIST)
    explicit = _explicit_risk_keyword(low)

    # Trafik kazası ("tarım işçilerini taşıyan minibüs devrildi"), ölüm, cinayet, Yeşilay, kandil kesin elenir
    if has_hard_blocked:
        return "İlgisiz", "yok", 0
    # Spor/siyaset/magazin haberi ve güçlü tarım bağlamı yoksa kesin ele
    if has_blocked and not has_strong_agri:
        return "İlgisiz", "yok", 0
    # Gerçek kelime-sınırlı tarım/iklim terimi yoksa kesin ele
    if not has_agri:
        return "İlgisiz", "yok", 0
    # Atama / görev değişimi / protokol haberlerini (risk/hasat/fiyat içermiyorsa) ele
    if any(p in low for p in PR_NOISE_TERMS) and not explicit and not any(k in low for k in ("hasat", "rekolte", "fiyat", "destek", "sulama", "gübre", "mazot", "don", "kuraklık")):
        return "İlgisiz", "yok", 0
    pipe = _load_model("news_nlp_model")
    if pipe is not None:
        probs = pipe.predict_proba([title])[0]
        idx = int(np.argmax(probs))
        label = str(pipe.classes_[idx])
        conf = round(float(probs[idx]) * 100)

        if explicit:
            if label == "Tarım Gündemi" or conf < 55:
                label = explicit
                conf = max(conf, 74)
        else:
            # Açık bağlamlı risk kelimesi yoksa Dolu / Zararlı / Çekirge / Don etiketi uydurma!
            if conf < 62 or label in ("Çekirge / İstila", "Zararlı / Böcek", "Zirai Don", "Dolu / Fırtına"):
                label = "Tarım Gündemi"
                conf = max(conf, 58)
        return label, SEVERITY_MAP.get(label, "bilgi"), conf

    if explicit:
        return explicit, SEVERITY_MAP.get(explicit, "bilgi"), 74
    return "Tarım Gündemi", "bilgi", 60


def predict_soil_ml(bright, sat, tex, r_m, g_m, b_m, heatmap, dark_ratio=None, light_ratio=None):
    """10 sınıflı Toprak Dokusu Random Forest sınıflandırıcısı (top-3 olasılıkla)."""
    clf = _load_model("soil_model")
    if clf is None:
        return None, 0.0, []
    rg = r_m / max(g_m, 1.0)
    rb = r_m / max(b_m, 1.0)
    hs = float(np.std(np.array(heatmap, dtype=np.float32))) if heatmap else 0.35
    if dark_ratio is None:
        dark_ratio = max(0.0, min(0.95, (115.0 - bright) / 95.0))
    if light_ratio is None:
        light_ratio = max(0.0, min(0.95, (bright - 140.0) / 95.0))
    n_feat = getattr(clf, "n_features_in_", 8)
    if n_feat == 8:
        X = np.array([[bright, sat, tex, rg, rb, float(dark_ratio), float(light_ratio), hs]], dtype=np.float32)
    else:
        X = np.array([[bright, sat, tex, rg, rb, hs]], dtype=np.float32)
    probs = clf.predict_proba(X)[0]
    order = np.argsort(probs)[::-1]
    top3 = [
        {"code": str(clf.classes_[int(i)]), "prob": round(float(probs[int(i)]), 3)}
        for i in order[:3]
    ]
    best_i = int(order[0])
    return str(clf.classes_[best_i]), round(float(probs[best_i]), 2), top3
