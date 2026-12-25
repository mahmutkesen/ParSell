<div align="center">

# PARSELL

**Uydu, Toprak, İklim ve Makine Öğrenmesi Destekli Tarımsal Karar Destek Platformu**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Scikit-Learn](https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=for-the-badge&logo=leaflet&logoColor=white)](https://leafletjs.com/)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-E8C772?style=for-the-badge)](LICENSE)

*Haritadan seçilen herhangi bir parsel için uydu arazi doğrulaması, koordinat bazlı toprak/iklim analizi, 1.718 kültür bitkisinde uygunluk ve şeffaf kâr-zarar hesabı, hava duyarlı bakım takvimi ve bölgesel erken uyarı sunan uçtan uca web platformu.*

<br />

![PARSELL Ana Ekran](docs/screenshots/01_home.png)

</div>

---

## Ekran Görüntüleri

### 1. Uydu Parsel Doğrulama, Toprak/İklim Analizi ve Ürün Önerileri
Haritada poligon çizilerek jeodezik alan hesaplanır; Sentinel-2 10 m arazi örtüsü, Open-Meteo DEM eğimi, ISRIC SoilGrids 250 m toprak kimyası ve NASA POWER iklim arşivi birleştirilerek en uygun ürünler başarı oranlarıyla sıralanır.

![Parsel Analizi ve Uygun Ürünler](docs/screenshots/02_parcel_analysis.png)

### 2. Şeffaf Maliyet, Kâr-Zarar Hesabı ve Yetiştirme Rehberi
Seçilen ürün ve parsel büyüklüğü için 5 farklı üretim yöntemine (açık tarla, kuru tarım, sera, topraksız tarım, alçak tünel) göre canlı akaryakıt aralığı (±3 TL/L), düzenlenebilir birim fiyat/verim alanları ve 7 aşamalı bakım takvimi üretilir.

![Maliyet, Kâr-Zarar ve Rehber](docs/screenshots/03_cost_guide.png)

### 3. Bölgesel Erken Uyarı, İklim Arşivi ve Canlı Akaryakıt Takibi
7 günlük ve 30 günlük tarımsal hava tahmini, son 10 yıllık aşırı hava olayları (geç don, sıcak dalgası), yalnızca iklime dayalı ürün önerileri ve Türkçe NLP filtreli bölgesel afet/fiyat/destek haber akışı sunulur.

![Erken Uyarı ve Bölge İzleme](docs/screenshots/04_early_warning.png)

---

## Temel Yetenekler

| Modül | Teknik Kapsam |
| :--- | :--- |
| **Uydu & Eğim Doğrulama** | Leaflet poligon çizimi, jeodezik dekar hesabı, Esri Sentinel-2 10 m LULC piksel taraması (bina/su reddi ve kısmi yapı kesintisi), Open-Meteo DEM eğim profili |
| **Hibrit Toprak Analizi** | ISRIC SoilGrids 250 m (pH, kil, kum, silt, organik karbon) + USDA doku üçgeni + isteğe bağlı toprak fotoğrafı ile 10 sınıflı Random Forest ML ve m² iyileştirme reçetesi |
| **İklim & 1.718 Ürün Motoru** | NASA POWER 20 yıllık iklim normali + Open-Meteo 10 yıllık günlük arşiv + yükseklik sıcaklık indirgemesi + 42 ana Türkiye ürünü ve 1.676 FAO EcoCrop türü |
| **Şeffaf Maliyet & 5 Üretim Modu** | Açık tarla, kuru tarım, örtü altı sera, hidroponik ve alçak tünel için 82 kalibre ürün ekonomisi, canlı Türkiye/yurtdışı akaryakıt referansı ve düzenlenebilir gider kalemleri |
| **2 Aşamalı Hobi Bahçesi** | Tek tık konum, güneş geliş açısı, balkon/saksı/sera/kapalı ortam kuralları, 1.748 bitki türünde canlı arama, kardeş/zararlı komşuluk kontrolü ve m² alan bütçesi |
| **Erken Uyarı & Canlı Asistan** | 7/30 günlük yağış/ET0 duyarlı sulama kararları, Türkçe NLP destekli 3 kanallı tarım haberleri, kullanıcı profili, kayıtlı bahçeler ve üretici-alıcı pazar yeri |

---

## Makine Öğrenmesi Modelleri

| Model | Algoritma & Öznitelikler | Performans |
| :--- | :--- | :--- |
| **Hibrit Toprak Sınıflandırıcı** | `RandomForestClassifier` (180 ağaç, 8 görsel öznitelik + SoilGrids füzyonu, 10 toprak sınıfı) | **%95,56** doğruluk · **%95,58** Makro-F1 |
| **Ürün Uygunluk Modeli** | `RandomForestClassifier` (180 ağaç, 8 iklim + toprak özniteliği, 42 ürün sınıfı) | **%69,43** Top-5 · **%98,93** dış kıyas (`Crop_rec`) |
| **Türkçe Tarım Risk NLP** | `TF-IDF` (kelime 1-2 + karakter 3-5) + `LogisticRegression` (7 tarımsal risk sınıfı) | **%82,22** doğruluk · **%82,14** Makro-F1 |

---

## Teknoloji Yığını

- **Backend:** Python 3.11+, FastAPI, Uvicorn, HTTPX, ThreadPoolExecutor, SQLite (`PBKDF2-SHA256` kimlik doğrulama)
- **Veri & ML:** Scikit-learn, NumPy, Pandas, Shapely, Pillow, Joblib
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Leaflet.js, HTML5 Canvas
- **Açık Veri Servisleri:** Esri World Imagery & Sentinel-2 10m LULC, Open-Meteo (Forecast, Archive, Elevation), NASA POWER, ISRIC SoilGrids 250m, OpenStreetMap Nominatim, FAO EcoCrop

---

## Proje Yapısı

```text
ParSell/
├── backend/
│   ├── main.py              # FastAPI uygulaması ve 36 REST API uç noktası
│   ├── services.py          # Uydu, toprak, iklim, maliyet, takvim ve haber servisleri
│   ├── hobby.py             # İki aşamalı Hobi Bahçesi karar ve bakım motoru
│   ├── ecocrop.py           # 1.676 türlük FAO EcoCrop katalog ve skorlama motoru
│   ├── accounts.py          # Kullanıcı hesapları, canlı tarım asistanı ve pazar yeri (SQLite)
│   ├── ml_engine.py         # Eğitilmiş ML ve Türkçe NLP modelleri çıkarım katmanı
│   ├── data.py              # 42 ana ürün veritabanı ve detaylı yetiştirme rehberleri
│   └── ml/
│       ├── train_models.py  # Toprak, ürün ve Türkçe haber NLP modellerini eğitir
│       └── metrics.json     # Model değerlendirme metrikleri
├── frontend/
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   ├── scrolly.js
│   └── assets/story/
├── docs/screenshots/
├── veri/
│   ├── EcoCrop_DB.csv
│   └── Crop_recommendation.csv
├── requirements.txt
├── package.json
└── LICENSE
```

---

## Kurulum ve Çalıştırma

### 1. Depoyu Klonlayın
```bash
git clone https://github.com/mahmutkesen/ParSell.git
cd ParSell
```

### 2. Bağımlılıkları Kurun
```bash
pip install -r requirements.txt
```

### 3. Makine Öğrenmesi Modellerini Oluşturun
Büyük boyutlu `.joblib` ağırlık dosyaları depoda tutulmamaktadır. İlk kurulumda aşağıdaki komutla tüm modelleri yerel olarak eğitin:
```bash
python backend/ml/train_models.py
```

### 4. Uygulamayı Başlatın
```bash
python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```
veya:
```bash
npm start
```
Tarayıcıda **[http://127.0.0.1:8000](http://127.0.0.1:8000)** adresini açın.

> **Not:** Tüm harici uydu, toprak ve iklim servisleri anahtarsız açık API'lerdir; ek bir `.env` veya API anahtarı yapılandırması gerekmez. Yerel veritabanı (`backend/market.db`) ilk çalıştırmada örnek pazar ilanlarıyla birlikte otomatik oluşturulur.

---

## Lisans

Bu proje [MIT Lisansı](LICENSE) altında lisanslanmıştır.
