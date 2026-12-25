# PARSELL

Uydu arazi örtüsü, küresel toprak veritabanları, çok yıllık iklim kayıtları ve makine öğrenmesi modellerini bir araya getiren web tabanlı **Tarımsal Karar Destek Platformu**. Hem büyük ölçekli tarım arazileri hem de küçük hobi bahçeleri için ekim öncesinden hasat ve satış aşamasına kadar rehberlik sunar.

## Temel Özellikler

- **Uydu ve Eğim Tabanlı Arazi Doğrulama:** Haritadan çizilen parselin jeodezik alanını (m² / dekar) hesaplar; Sentinel-2 10 m arazi örtüsüyle bina/yol/su alanlarını ayırt eder, kısmi yapıları net ekilebilir alandan düşer ve Open-Meteo DEM eğim profiline göre dik yamaçlara uygun ürünleri filtreler.
- **Hibrit Toprak Analizi:** Koordinata özel ISRIC SoilGrids 250 m verileri ve USDA toprak doku üçgeniyle gerçek toprak sınıfını belirler. İsteğe bağlı yüklenen toprak fotoğrafını 10 sınıflı Random Forest ML modeliyle (%95,56 test doğruluğu) analiz ederek m² bazlı iyileştirme reçetesi üretir.
- **İklim Analizi ve 1.718 Türde Ürün Önerisi:** NASA POWER 20 yıllık iklim normali ve Open-Meteo 10 yıllık günlük arşivi kullanarak 42 ana Türkiye ürünü ve 1.676 FAO EcoCrop türü için uygunluk puanı ve kâr-zarar hesabı çıkarır.
- **5 Üretim Yöntemi ve Şeffaf Maliyet Hesabı:** Açık tarla, kuru tarım, örtü altı sera, topraksız (hidroponik) tarım ve alçak tünel seçenekleriyle canlı akaryakıt aralığı (±3 TL/L veya yurtdışı yerel para birimi) dâhil düzenlenebilir gider ve gelir tablosu sunar.
- **İki Aşamalı Hobi Bahçesi Modülü:** Tek tık konum seçimi, güneş geliş açısı, balkon/saksı/sera/kapalı ortam kuralları, 1.748 bitki türünde canlı arama, komşuluk analizi ve m² alan bütçesiyle bireysel yetiştiricilik planı oluşturur.
- **Erken Uyarı, İklim Arşivi ve Haber Analizi:** 7 günlük ve 30 günlük hava tahminleri, 10 yıllık aşırı hava olayları özeti, yalnızca iklime dayalı ürün önerileri ve Türkçe NLP filtreli bölgesel afet/fiyat/destek haber takibi sağlar.
- **Canlı Tarım Asistanı ve Pazar Yeri:** İsteğe bağlı hesap oluşturarak kaydedilen tarla veya bahçeler için haftalık sulama/bakım takibi, üretici-alıcı ilanları ve doğrudan teklif/mesajlaşma akışı sunar.

## Teknoloji Yığını

- **Backend:** Python 3.11+, FastAPI, Uvicorn, HTTPX, SQLite
- **Makine Öğrenmesi & Veri:** Scikit-learn, NumPy, Pandas, Shapely, Pillow, Joblib
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Leaflet.js
- **Açık Veri Kaynakları:** Esri World Imagery & Sentinel-2 10m LULC, Open-Meteo (Forecast, Archive, Elevation), NASA POWER, ISRIC SoilGrids 250m, OpenStreetMap Nominatim, FAO EcoCrop

## Proje Yapısı

```text
ParSell/
├── backend/
│   ├── main.py            # FastAPI uygulama giriş noktası ve REST uç noktaları
│   ├── services.py        # Uydu, toprak, iklim, maliyet, takvim ve haber servisleri
│   ├── hobby.py           # Hobi bahçesi karar ve bakım motoru
│   ├── ecocrop.py         # 1.676 türlük FAO EcoCrop katalog ve skorlama motoru
│   ├── accounts.py        # Kullanıcı hesapları, kayıtlı bahçeler ve pazar yeri (SQLite)
│   ├── ml_engine.py       # Eğitilmiş ML/NLP modelleri çıkarım katmanı
│   ├── data.py            # 42 ana ürün veritabanı ve yetiştirme rehberleri
│   └── ml/
│       ├── train_models.py  # Toprak, ürün ve Türkçe haber NLP modellerini eğitir
│       └── metrics.json     # Kayıtlı model değerlendirme metrikleri
├── frontend/
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   ├── scrolly.js
│   └── assets/story/
├── veri/
│   ├── EcoCrop_DB.csv
│   └── Crop_recommendation.csv
├── requirements.txt
└── package.json
```

## Kurulum ve Çalıştırma

### 1. Depoyu Klonlayın

```bash
git clone https://github.com/mahmutkesen/ParSell.git
cd ParSell
```

### 2. Python Bağımlılıklarını Kurun

```bash
pip install -r requirements.txt
```

### 3. Makine Öğrenmesi Modellerini Eğitin

Büyük boyutlu `.joblib` model dosyaları depoda tutulmamaktadır. İlk kurulumda aşağıdaki komutla modelleri yerel olarak oluşturun:

```bash
python backend/ml/train_models.py
```

### 4. Uygulamayı Başlatın

Doğrudan Uvicorn ile:

```bash
python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Veya npm scripti ile:

```bash
npm start
```

Sunucu ayağa kalktıktan sonra tarayıcıda [http://127.0.0.1:8000](http://127.0.0.1:8000) adresini açın.

## Notlar

- Tüm harici uydu, toprak ve iklim servisleri anahtarsız açık API'lerdir; ek bir `.env` veya API anahtarı kurulumu gerekmez.
- Kullanıcı hesapları, kayıtlı parseller ve pazar ilanları ilk çalıştırmada `backend/market.db` SQLite dosyasında yerel olarak oluşturulur ve `.gitignore` kapsamındadır.
