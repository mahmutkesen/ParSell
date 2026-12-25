"""PARSELL Makine Öğrenmesi & NLP Eğitim Hattı.
3 modeli eğitir ve ParSell/backend/ml/ altına .joblib + metrics.json olarak kaydeder:
  1. Ürün Öneri Random Forest Sınıflandırıcısı (+ açık Crop_recommendation.csv benchmark)
  2. Türkçe Tarım & Afet Haberleri NLP Risk Sınıflandırıcısı (TF-IDF + Logistic Regression)
  3. Toprak Dokusu Görüntü Öznitelik Sınıflandırıcısı (Random Forest)
"""
import json
import os
import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, top_k_accuracy_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

ML_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(ML_DIR)
VERI_DIR = os.path.join(os.path.dirname(BACKEND_DIR), "veri")
sys.path.insert(0, BACKEND_DIR)

from data import CROPS  # noqa: E402

TEXTURE_MAP = {"tinli": 0, "kumlu": 1, "killi": 2, "taşlı": 3}
CROP_FEATURES_TR = [
    "En Soğuk Ay (Kış °C)",
    "En Sıcak Ay (Yaz °C)",
    "Yıllık Ort. Sıcaklık",
    "Yıllık Yağış (mm)",
    "Bağıl Nem (%)",
    "Rakım (m)",
    "Toprak pH",
    "Toprak Dokusu",
]
SOIL_FEATURES_TR = [
    "Parlaklık",
    "Renk Doygunluğu",
    "Laplacian Doku",
    "Kırmızı/Yeşil Oranı",
    "Kırmızı/Mavi Oranı",
    "Koyu Humus Piksel Oranı",
    "Açık Kireç/Taş Piksel Oranı",
    "Yerel Doku Std",
]


def train_crop_model(rng):
    X, y = [], []
    per_class = 250
    for name, c in CROPS.items():
        w_lo, w_hi = c["winter_t"]
        s_lo, s_hi = c["summer_t"]
        e_lo, e_hi = c["elev"]
        r_lo, r_hi = c["rain"]
        h_lo, h_hi = c["rh"]
        p_lo, p_hi = c["ph"]

        w_mid, w_span = (w_lo + w_hi) / 2.0, max((w_hi - w_lo) / 2.0, 1.5)
        s_mid, s_span = (s_lo + s_hi) / 2.0, max((s_hi - s_lo) / 2.0, 1.5)
        e_mid, e_span = (e_lo + e_hi) / 2.0, max((e_hi - e_lo) / 2.0, 120.0)
        r_mid, r_span = (r_lo + r_hi) / 2.0, max((r_hi - r_lo) / 2.0, 80.0)
        h_mid, h_span = (h_lo + h_hi) / 2.0, max((h_hi - h_lo) / 2.0, 5.0)
        p_mid, p_span = (p_lo + p_hi) / 2.0, max((p_hi - p_lo) / 2.0, 0.35)
        soils = [TEXTURE_MAP[s] for s in c["soils"] if s in TEXTURE_MAP] or [0]

        for _ in range(per_class):
            win_t = float(rng.normal(w_mid, w_span * 0.65))
            sum_t = float(max(win_t + 8.0, rng.normal(s_mid, s_span * 0.65)))
            mean_t = (win_t + sum_t) / 2.0 + float(rng.normal(0, 0.6))
            rain = float(max(150.0, rng.normal(r_mid, r_span * 0.65)))
            rh = float(np.clip(rng.normal(h_mid, h_span * 0.65), 25.0, 95.0))
            elev = float(np.clip(rng.normal(e_mid, e_span * 0.65), 0.0, 2200.0))
            ph = float(np.clip(rng.normal(p_mid, p_span * 0.65), 4.2, 8.8))
            tex = int(rng.choice(soils)) if rng.random() < 0.88 else int(rng.integers(0, 4))
            X.append([win_t, sum_t, mean_t, rain, rh, elev, ph, tex])
            y.append(name)

    X = np.array(X, dtype=np.float32)
    y = np.array(y)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.20, stratify=y, random_state=42)

    clf = RandomForestClassifier(n_estimators=180, max_depth=16, random_state=42, n_jobs=-1)
    clf.fit(X_tr, y_tr)
    pred = clf.predict(X_te)
    proba = clf.predict_proba(X_te)
    acc = float(accuracy_score(y_te, pred))
    top5_acc = float(top_k_accuracy_score(y_te, proba, k=5, labels=clf.classes_))
    f1 = float(f1_score(y_te, pred, average="macro"))

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_scores = cross_val_score(clf, X, y, cv=cv, scoring="accuracy")

    fi = {
        CROP_FEATURES_TR[i]: round(float(v) * 100, 1)
        for i, v in enumerate(clf.feature_importances_)
    }

    # Açık literatür benchmark veri seti: Crop_recommendation.csv
    bench = {"available": False}
    bench_csv = os.path.join(VERI_DIR, "Crop_recommendation.csv")
    if os.path.exists(bench_csv):
        df_b = pd.read_csv(bench_csv)
        if "label" in df_b.columns:
            Xb = pd.get_dummies(df_b.drop(columns=["label"]), drop_first=False)
            yb = df_b["label"].astype(str)
            Xb_tr, Xb_te, yb_tr, yb_te = train_test_split(Xb, yb, test_size=0.20, stratify=yb, random_state=42)
            b_clf = RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=-1)
            b_clf.fit(Xb_tr, yb_tr)
            b_pred = b_clf.predict(Xb_te)
            bench = {
                "available": True,
                "dataset": "Crop_recommendation.csv",
                "rows": int(len(df_b)),
                "classes": int(yb.nunique()),
                "accuracy": round(float(accuracy_score(yb_te, b_pred)) * 100, 2),
                "f1_macro": round(float(f1_score(yb_te, b_pred, average="macro")) * 100, 2),
            }

    joblib.dump(clf, os.path.join(ML_DIR, "crop_model.joblib"))
    return {
        "name": "RandomForest Ürün Öneri Modeli",
        "algorithm": "RandomForestClassifier (n_estimators=180, max_depth=16)",
        "accuracy": round(acc * 100, 2),
        "top5_accuracy": round(top5_acc * 100, 2),
        "f1_macro": round(f1 * 100, 2),
        "cv_mean": round(float(cv_scores.mean()) * 100, 2),
        "train_size": int(len(X_tr)),
        "test_size": int(len(X_te)),
        "classes_count": int(len(CROPS)),
        "feature_importances": dict(sorted(fi.items(), key=lambda kv: -kv[1])),
        "benchmark": bench,
    }


def _news_corpus():
    # 7 sınıfta dengeli ve çeşitli Türkçe tarım haber başlıkları (32+ örnek/sınıf = 224+ başlık)
    data = {
        "Zirai Don": [
            "Isparta ve Burdur için gece saatlerinde kuvvetli zirai don uyarısı",
            "Meteorolojiden İç Anadolu meyve üreticilerine don tehlikesi ikazı",
            "Gece sıcaklığı sıfırın altına düşecek: kayısı ve kiraz bahçelerinde don riski",
            "Ege bölgesinde erken çiçeklenen ağaçlar için don nöbeti başladı",
            "Don olayı elma tomurcuklarına zarar verdi: üretici ateş yaktı",
            "Antalya yüksek kesimlerinde kırağı ve zirai don bekleniyor",
            "Tarım İl Müdürlüğü: Hafta sonu soğuk hava ve don riskine karşı fideleri örtün",
            "Malatya kayısı bahçelerinde soğuk hava dalgası ve don alarmı",
            "Ani sıcaklık düşüşü nedeniyle seralarda don önlemi alındı",
            "Buzlanma ve dondurucu soğuklar sebze fidelerini tehdit ediyor",
            "Konya Ovası'nda gece ayazı ve zirai don uyarısı yapıldı",
            "Nisan ayında etkili olan soğuklar bağlarda don zararına yol açtı",
            "Üreticilere acil don ikazı: rüzgar makineleri çalıştırıldı",
            "Sabaha karşı beklenen eksi 4 derece soğuk fidanları etkileyebilir",
            "Sert çekirdekli meyvelerde çiçek dönemi don tehlikesi sürüyor",
            "Manisa bağlarında gece soğuması sonrası don hasarı tespiti",
            "Bursa şeftali bahçelerinde soğuk hava ve kırağı uyarısı",
            "Don riskine karşı sisleme ve yağmurlama yöntemleri devreye alındı",
            "Ankara ve Eskişehir kırsalında üç gün sürecek zirai don bekleniyor",
            "Aşırı soğuk hava nedeniyle açık alan sebze ekimleri ertelendi",
            "Erzurum'da erken ekilen tahıllarda don zararı inceleniyor",
            "Çilek tarlalarında soğuk hava ve sıfır altı sıcaklık alarmı",
            "Zirai don nedeniyle örtü altı ısıtma sistemleri tam kapasite çalıştı",
            "Bölgede gece ayazı beklendiğinden sulama yapılmaması istendi",
            "Meyve bahçelerinde ilkbahar geç donlarına karşı teyakkuz",
            "Soğuk cephe tarımsal alanlara iniyor: don uyarısı yayınlandı",
            "Domates fideleri soğuk vurgunu yememesi için agril örtüyle korundu",
            "İlçe Tarım: Yarın gece hafif ve orta kuvvette zirai don görülecek",
            "Denizli üzüm bağlarında don nöbeti sabaha kadar sürdü",
            "Hava sıcaklığı 10 derece birden düştü, don riski kapıda",
            "Sıcaklıkların sıfırın altına inmesiyle zeytin fidanları risk altında",
            "İlkbahar soğukları ve don olayı tarımda verim kaybı endişesi yarattı",
        ],
        "Dolu / Fırtına": [
            "Şiddetli dolu yağışı elma ve kiraz bahçelerini vurdu",
            "Sağanak yağış ve fırtına nedeniyle tarım arazileri su altında kaldı",
            "Meteoroloji uyardı: Akdeniz'de hortum ve kuvvetli fırtına riski",
            "Ceviz büyüklüğünde yağan dolu sebze seralarına zarar verdi",
            "Kuvvetli rüzgar nedeniyle domates seralarının naylonları yırtıldı",
            "Ani bastıran sağanak ve sel tarlalarda toprak erozyonuna yol açtı",
            "Dolu filesi olmayan meyve bahçelerinde ciddi hasar oluştu",
            "Gök gürültülü sağanak ve fırtına uyarısı: ilaçlama yapmayın",
            "Şiddetli lodos fidanları kırdı, destek direkleri devrildi",
            "Sel suları ovadaki buğday ve arpa tarlalarını bastı",
            "Dolu yağışı sonrası üreticiler için TARSİM hasar tespit süreci başladı",
            "Saatte 80 km hıza ulaşan rüzgar meyve ağaçlarında döküme neden oldu",
            "Akşam saatlerinde beklenen kuvvetli yağış su baskını riski taşıyor",
            "Yağmur ve dolu geçişi üzüm salkımlarına darbe vurdu",
            "Bölgede beklenen gök gürültülü fırtına için sarı kodlu uyarı verildi",
            "Aşırı yağış sebebiyle patates tarlalarında su göllenmesi yaşandı",
            "Fırtına seralarda çatı hasarına ve elektrik kesintisine yol açtı",
            "Dolu afeti yaşayan çiftçilerin tarlaları yerinde incelendi",
            "Sağanak yağışlar hasadı geciktirdi, drenaj kanalları açılıyor",
            "Kuvvetli rüzgar ve sağanak nedeniyle tarımsal faaliyetlere ara verildi",
            "Dolu yağışı ayçiçeği ve mısır yapraklarını parçaladı",
            "Hafta ortası kuvvetli yağış ve fırtına geçişi bekleniyor",
            "Şiddetli yağış toprak kayması ve tarla yollarında bozulmaya yol açtı",
            "Hortum ve şiddetli rüzgar örtü altı üretim alanlarını etkiledi",
            "Yağış miktarı metrekareye 60 kilogramı aştı, sel tehlikesi var",
            "Dolu yağışına karşı üreticilere koruyucu file sistemi tavsiye edildi",
            "Fırtınalı hava nedeniyle ilaçlama makineleri tarlaya giremedi",
            "Sert rüzgar çiçeklenme dönemindeki ağaçlarda tozlaşmayı düşürdü",
            "Sağanak yağmur altında kalan olgun kirazlarda çatlama görüldü",
            "Afet bölgesinde selden etkilenen araziler için destek kararı",
            "Fırtına nedeniyle sulama hatları ve güneş panelleri hasar gördü",
            "Bölgede aniden başlayan dolu tarım ürünlerini vurdu",
        ],
        "Çekirge / İstila": [
            "Tarım alanlarında çekirge sürüsü görüldü: acil mücadele başlatıldı",
            "Kıraç arazilerden tarlalara ilerleyen çekirge istilasına karşı ilaçlama",
            "Konya ve Karaman kırsalında Fas çekirgesi yoğunluğu arttı",
            "Çiftçilere çekirge alarmı: yumurta bırakma alanları kontrol ediliyor",
            "Sürü halinde gezen çekirgeler yeşil ekinlere zarar vermeye başladı",
            "İl Tarım Müdürlüğü çekirge istilasına karşı dronla ilaçlama yaptı",
            "Sıcaklık artışıyla birlikte çekirge nimfleri çıkış yaptı",
            "Meralardan buğday tarlalarına sızan çekirge sürüleri takip ediliyor",
            "Bölgede çekirge popülasyonu eşiği aştı: ortak mücadele çağrısı",
            "Çekirge sürüsü ayçiçeği ve nohut yapraklarını hızla tüketiyor",
            "Doğu ve Güneydoğu'da çekirge göçüne karşı erken uyarı sistemi devrede",
            "Yüksek kesimlerde tespit edilen çekirge odakları ilaçla temizlendi",
            "Çekirge istilası riskine karşı çiftçilerden erken ihbar istendi",
            "Bahar yağışları sonrası çekirge yumurtalarından yoğun çıkış oldu",
            "İstila tehdidi oluşturan çekirge grupları sınır hattında durduruldu",
            "Tarım ekipleri çekirge sürüsünün yönünü belirlemek için saha taraması yapıyor",
            "Çekirgeler sebze fidelerine saldırmadan kimyasal müdahale yapıldı",
            "Kırsal mahallelerde çekirge görülen parseller karantinaya alındı",
            "Çöl çekirgesi ve yerli çekirge türleri için gözetleme ağları kuruldu",
            "Biyolojik mücadele kapsamında çekirge odaklarına doğal düşman salındı",
            "Çekirge istilası hububat üretiminde verim kaybına neden olabilir",
            "Tarla kenarlarındaki otlarda yoğun çekirge yavrusu tespit edildi",
            "Sürü hareketi izlenen çekirgelere karşı gece ilaçlaması yapıldı",
            "Köy muhtarlıklarına çekirge sürüsü bildirimi için acil hat kuruldu",
            "Çekirge yoğunluğunun arttığı meralarda otlatma düzenlendi",
            "Tarım ve Orman Bakanlığı çekirge mücadele ekiplerini bölgeye sevk etti",
            "Yabancı otlarla beslenen çekirge sürüsü ekili alana yöneldi",
            "İstila riski taşıyan zararlı sürüler için koridor ilaçlaması sürüyor",
            "Çekirge istilasına karşı çiftçilere ücretsiz ilaç desteği verildi",
            "Yaz sıcaklarıyla hızlanan çekirge sürüsü bağlara yaklaşıyor",
            "Çekirge mücadelesi kapsamında 5 bin dekar alan ilaçlandı",
            "Bölgede çekirge sürüsü tehdidine karşı önleyici bariyer oluşturuldu",
        ],
        "Zararlı / Böcek": [
            "Bahçelerde kahverengi kokarca zararlısı hızla yayılıyor",
            "Domates seralarında Tuta absoluta güvesine karşı feromon tuzak uyarısı",
            "Elma iç kurdu birinci döl ergin çıkışı tespit edildi: ilaçlama zamanı",
            "Zeytin sineği popülasyonu arttı: üreticilere tuzak kontrolü çağrısı",
            "Hububat tarlalarında süne ve kımıl zararlısı için saha sürveyi yapıldı",
            "Meyve bahçelerinde Akdeniz meyve sineği karantina ve mücadele çalışması",
            "Sıcak havalarda yaprak biti ve kırmızı örümcek artışı gözlendi",
            "Patates böceği larvaları yaprakları kemiriyor: acil ilaçlama uyarısı",
            "Bağlarda salkım güvesine karşı biyolojik mücadele başlatıldı",
            "Mısır kurdu zararlısı koçanlara zarar vermeden önlem alınmalı",
            "Kiraz sineği zararlısına karşı sarı yapışkan tuzaklar asıldı",
            "Beyazsinek istilası biber ve patlıcan verimini düşürüyor",
            "Fındık ve meyve bahçelerinde kokarca böceğine karşı samuray arısı salındı",
            "Trips böceği biber çiçeklerinde şekil bozukluğuna neden oluyor",
            "Unlu bit zararlısına karşı narenciye ve bağlarda ilaçlama takvimi açıklandı",
            "Zararlı böcek yoğunluğunun yüksek olduğu parsellere uyarı mesajı gönderildi",
            "Ağaç kabuklarında kışı geçiren kabuklu bit ve koşnil mücadelesi",
            "Yeşilkurt zararlısı nohut ve domates meyvelerinde delik açıyor",
            "Tarla faresi ve danaburnu zararlısına karşı kültürel önlemler anlatıldı",
            "Nematod zararlısı köklerde ur oluşturarak bitkiyi kurutuyor",
            "Gül bahçelerinde gonca böceği ve yaprak biti mücadelesi başladı",
            "Şeftali filiz güvesi sürgün uçlarını kurutuyor: tuzak takibi yapın",
            "Bölgede zararlı böcek sayımı tamamlandı: ruhsatlı ilaç kullanımı önerildi",
            "Pamuk ve mısırda kırmızı örümcek yoğunluğu kritik eşiği aştı",
            "Süne zararlısının kışlaktan inişi takip ediliyor",
            "İstilacı böcek türlerine karşı gümrük ve bahçe kontrolleri sıkılaştırıldı",
            "Mercimek hortumlu böceği için erken dönem koruyucu müdahale",
            "Yaprak galeri sineği sebze fidelerinde gelişimi yavaşlatıyor",
            "Zeytin güvesi çiçek ve meyve nesline karşı uyarı ilanı yayınlandı",
            "Böcek zararlılarına karşı yararlı böcek popülasyonu korunuyor",
            "Erken uyarı istasyonları elma iç kurdu için ilaçlama tarihini duyurdu",
            "Seralarda zararlı böcek girişini önlemek için tül çekilmesi önerildi",
        ],
        "Kuraklık": [
            "Barajlardaki doluluk oranı düştü: tarımsal kuraklık kapıda",
            "Yağışların mevsim normallerinin altında kalması buğdayı etkiledi",
            "Kuraklık nedeniyle çiftçilere damla sulama sistemine geçme çağrısı",
            "Yeraltı su seviyesi kritik sınırda: vahşi sulama yasaklandı",
            "Kıraç arazilerde su stresi ve kuraklık verimi yarıya indirdi",
            "Eğirdir ve Beyşehir göllerinde çekilme sürüyor: su tasarrufu şart",
            "Kuraklığa dayanıklı nohut, arpa ve lavanta çeşitlerine yönelim arttı",
            "Uzun süren yağışsız dönem toprak nemini tamamen tüketti",
            "Tarım İl Müdürlüğü kuraklık haritası ve su kısıtı planını paylaştı",
            "Sıcak ve kurak yaz ayları mısır sulama maliyetlerini yükseltti",
            "Su kıtlığı riskine karşı gece ve sabah erken saatlerde sulama yapılmalı",
            "Meteorolojik kuraklık verileri İç Anadolu'da alarm veriyor",
            "Susuzluk nedeniyle ikinci ürün ekimlerinde daralma yaşanıyor",
            "Kurak geçen kış ayı meyve ağaçlarının su ihtiyacını artırdı",
            "Sulama birliklerinden su tasarrufu ve rotasyonlu sulama programı",
            "Buharlaşma kaybını önlemek için malçlama tekniği önerildi",
            "Kuraklık stresi yaşayan tarlalarda yaprak sararması ve döküm görüldü",
            "Bölgede yağış eksikliği nedeniyle kuru tarım alanları risk altında",
            "İklim değişikliği ve kuraklık tarımsal ürün desenini değiştiriyor",
            "Göletlerde su azalınca çeltik ekim alanları sınırlandırıldı",
            "Kurak dönemlerde potasyum gübrelemesi bitkinin su direncini artırır",
            "Toprak nem sensörleri bölgede ciddi su açığı olduğunu gösterdi",
            "Yağmur suyu hasadı ve kapalı devre sulama projeleri hızlandı",
            "Yüksek sıcaklık ve düşük nem kuraklık etkisini şiddetlendiriyor",
            "Çiftçiler kuraklık sigortası ve destek paketlerinden yararlanıyor",
            "Nehir debilerinin düşmesi tarımsal sulamada kısıntıya yol açtı",
            "Kuraklığa bağlı olarak danelerde cılız kalma sorunu yaşanabilir",
            "Su yetersizliği nedeniyle meyve bahçelerinde damla sulama zorunlu oldu",
            "Mevsimsel yağış açığı %40 seviyesine ulaştı: susuzluk uyarısı",
            "Kurak aylarda gereksiz toprak işlemesinden kaçınılması tavsiye edildi",
            "Toprağın su tutma kapasitesini artırmak için organik madde çağrısı",
            "Kuraklık tehlikesine karşı erken olgunlaşan tohumlar tercih ediliyor",
        ],
        "Bitki Hastalığı": [
            "Yağışlı havalar sonrası domates ve patates tarlalarında mildiyö hastalığı görüldü",
            "Buğdaylarda sarı pas ve septorya hastalığına karşı fungisit uyarısı",
            "Elma bahçelerinde karaleke ve ateş yanıklığı hastalığı tespit edildi",
            "Bağlarda külleme hastalığı salkımlarda büyük kayba yol açabilir",
            "Çiçeklenme döneminde kiraz ve kayısıda monilya (çiçek yanıklığı) riski",
            "Yüksek nem seralarda kurşuni küf (Botrytis) hastalığını tetikledi",
            "Nohut tarlalarında antraknoz (yanıklık) hastalığı hızla yayılıyor",
            "Zeytin ağaçlarında halkalı leke hastalığına karşı bordo bulamacı zamanı",
            "Şeftali ağaçlarında yaprak kıvırcıklığı (klok) için erken ilaçlama şart",
            "Isparta gül bahçelerinde gül pası hastalığına karşı uyarı yayınlandı",
            "Toprak kökenli mantari hastalıklar fidanlarda solgunluğa neden oluyor",
            "Bakteriyel yanıklık hastalığı görülen dallar budanıp imha edilmeli",
            "Kök boğazı çürüklüğü fazla sulama yapılan bahçelerde artış gösterdi",
            "Biber ve patlıcanda verticillium solgunluk hastalığı inceleniyor",
            "Virüs hastalıkları yaprak bitleri aracılığıyla sağlıklı bitkilere taşınıyor",
            "Armut bahçelerinde ateş yanıklığı karantina tedbirleri uygulanıyor",
            "Külleme belirtisi görülen yapraklarda beyaz pudramsı tabaka oluştu",
            "Mantar hastalığına karşı sık dikimden kaçınılıp havalandırma yapılmalı",
            "Pancar tarlalarında cercospora yaprak lekesi hastalığı takibi sürüyor",
            "Hastalıklı bitki artıkları tarladan uzaklaştırılmazsa gelecek yıla bulaşır",
            "Domateste bakteriyel benek hastalığına karşı tohum ilaçlaması önerildi",
            "Karpuz ve kavunda fusarium solgunluğuna karşı aşılı fide kullanılmalı",
            "Yüksek çiğ ve sis mantari enfeksiyon riskini maksimuma çıkardı",
            "Bölgedeki ziraat mühendisleri pas hastalığı için erken müdahale istedi",
            "Kalsiyum eksikliği domates meyvelerinde çiçek burnu çürüklüğü yapıyor",
            "Elma ağaçlarında memeli pas hastalığı ardıç ağaçlarından bulaşıyor",
            "Soğan mildiyösü yapraklarda sararma ve kurumaya yol açtı",
            "Sert çekirdeklilerde yaprak delen (çil) hastalığı meyve kalitesini bozdu",
            "Gövde zamklanması ve kanser yaralarına karşı göztaşı macunu sürüldü",
            "Hastalıklara dayanıklı sertifikalı tohum kullanımı verimi koruyor",
            "İlaçlama sonrası bekleme süresine uyularak hasat yapılması hatırlatıldı",
            "Erken teşhis ile mantari salgın büyümeden kontrol altına alındı",
        ],
        "Tarım Gündemi": [
            "Isparta Tarım Fuarı kapılarını açtı: yeni nesil traktörler tanıtıldı",
            "Çiftçilere mazot ve gübre destek ödemeleri hesaplara yatırılmaya başlandı",
            "Ziraat odası yeni sezon alım fiyatlarını ve hasat takvimini açıkladı",
            "Genç çiftçilere modern sera ve damla sulama hibe programı duyuruldu",
            "İhracatlık elma ve kiraz hasadında rekolte beklentisi açıklandı",
            "Üretici kooperatifleri ile gıda fabrikaları arasında sözleşmeli tarım anlaşması",
            "Tarım Kredi Kooperatiflerinden gübre ve tohumda yeni kampanya",
            "Bölgede gül hasadı ve gülyağı üretimi törenle başladı",
            "Toptancı hallerinde yazlık sebze arzı arttı, fiyatlar dengelendi",
            "Organik tarım ve iyi tarım sertifikası alan üretici sayısı yükseldi",
            "Üniversite ve tarım müdürlüğü iş birliğiyle çiftçilere budama eğitimi",
            "Lisanslı depoculuk sayesinde hububat üreticileri ürününü değerinde sattı",
            "Akıllı tarım teknolojileri ve uydu destekli parsel analizleri yaygınlaşıyor",
            "Zeytinyağı ve sofralık zeytin ihracatında yeni pazarlar açıldı",
            "Lavanta tarlaları hem uçucu yağ üretimi hem kırsal turizm sağladı",
            "Sözleşmeli üretim modeliyle çiftçinin pazar bulma sorunu azalıyor",
            "Tarım fuarında güneş enerjili sulama sistemleri büyük ilgi gördü",
            "Buğday ve arpa alım merkezlerinde randevulu alım sistemi başladı",
            "Toprak analizi yaptıran çiftçilere ilave destek primi verilecek",
            "Bölgesel kalkınma projesi kapsamında yeni meyve işleme tesisi kuruldu",
            "Üreticiler hasat öncesi hal ve tüccar taleplerini dijital ortamda takip ediyor",
            "Hobi bahçeciliğine olan ilgi şehir çevrelerinde yükseliyor",
            "Tarımsal mekanizasyon destekleriyle modern ilaçlama ve ekim makineleri alındı",
            "İklim dostu tarım uygulamaları semineri ziraat mühendislerinin katılımıyla yapıldı",
            "Gıda güvenliği için kalıntısız üretim ve biyolojik mücadele teşvik ediliyor",
            "Tarım sigortaları (TARSİM) poliçe kapsamı yeni ürünlerle genişletildi",
            "Çiftçi kayıt sistemi (ÇKS) başvuruları için son tarih hatırlatıldı",
            "Yerel tohum takas şenliğinde ata tohumları üreticilere dağıtıldı",
            "Meyve bahçelerinde verim ve kaliteyi artıran yeni anaçlar tanıtıldı",
            "Tarım ekonomistleri maliyet planlaması ve kâr analizi eğitimi verdi",
            "Soğuk hava deposu yatırımları elma üreticisinin yüzünü güldürdü",
            "Bölge çiftçisi yeni sezon ekim planlamasını iklim verilerine göre yapıyor",
        ],
    }

    texts, labels = [], []
    for label, sents in data.items():
        for s in sents:
            texts.append(s)
            labels.append(label)
    return texts, np.array(labels)


def train_news_nlp():
    texts, y = _news_corpus()
    X_tr, X_te, y_tr, y_te = train_test_split(texts, y, test_size=0.20, stratify=y, random_state=42)
    feats = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)),
    ])
    pipe = Pipeline([
        ("tfidf", feats),
        ("clf", LogisticRegression(max_iter=1000, C=5.0, random_state=42)),
    ])
    pipe.fit(X_tr, y_tr)
    pred = pipe.predict(X_te)
    acc = float(accuracy_score(y_te, pred))
    f1 = float(f1_score(y_te, pred, average="macro"))

    joblib.dump(pipe, os.path.join(ML_DIR, "news_nlp_model.joblib"))
    return {
        "name": "Türkçe NLP Haber Risk Sınıflandırıcısı",
        "algorithm": "TF-IDF (Word 1-2 + Char 3-5) + LogisticRegression",
        "accuracy": round(acc * 100, 2),
        "f1_macro": round(f1 * 100, 2),
        "train_size": int(len(X_tr)),
        "test_size": int(len(X_te)),
        "classes": sorted(list(set(y.tolist()))),
    }


def train_soil_model(rng):
    # 10 gerçek Türkiye/FAO toprak sınıfı
    # Özellikler: [bright, sat, tex, r_over_g, r_over_b, dark_ratio, light_ratio, heat_std]
    specs = {
        "kumlu": dict(
            bright=(168, 16), sat=(0.20, 0.05), tex=(330, 85),
            rg=(1.08, 0.04), rb=(1.28, 0.09), dk=(0.03, 0.02), lt=(0.30, 0.10), hs=(0.36, 0.09),
        ),
        "kumlu_tinli": dict(
            bright=(136, 14), sat=(0.25, 0.05), tex=(260, 70),
            rg=(1.11, 0.04), rb=(1.36, 0.09), dk=(0.08, 0.04), lt=(0.12, 0.06), hs=(0.34, 0.08),
        ),
        "tinli": dict(
            bright=(96, 13), sat=(0.24, 0.05), tex=(210, 65),
            rg=(1.10, 0.04), rb=(1.34, 0.09), dk=(0.24, 0.08), lt=(0.04, 0.03), hs=(0.32, 0.08),
        ),
        "siltli_tinli": dict(
            bright=(122, 13), sat=(0.17, 0.04), tex=(95, 35),
            rg=(1.05, 0.03), rb=(1.20, 0.07), dk=(0.10, 0.05), lt=(0.09, 0.05), hs=(0.20, 0.06),
        ),
        "killi_tinli": dict(
            bright=(108, 13), sat=(0.33, 0.05), tex=(165, 55),
            rg=(1.22, 0.05), rb=(1.55, 0.11), dk=(0.18, 0.07), lt=(0.04, 0.03), hs=(0.30, 0.08),
        ),
        "agir_killi": dict(
            bright=(86, 13), sat=(0.35, 0.06), tex=(115, 45),
            rg=(1.24, 0.06), rb=(1.62, 0.12), dk=(0.34, 0.09), lt=(0.02, 0.02), hs=(0.22, 0.06),
        ),
        "kirecli": dict(
            bright=(196, 15), sat=(0.09, 0.03), tex=(240, 80),
            rg=(1.02, 0.03), rb=(1.08, 0.05), dk=(0.02, 0.02), lt=(0.58, 0.12), hs=(0.30, 0.09),
        ),
        "humuslu": dict(
            bright=(56, 11), sat=(0.18, 0.06), tex=(270, 85),
            rg=(1.08, 0.05), rb=(1.24, 0.10), dk=(0.68, 0.11), lt=(0.01, 0.01), hs=(0.38, 0.10),
        ),
        "terra_rossa": dict(
            bright=(102, 15), sat=(0.48, 0.07), tex=(210, 75),
            rg=(1.44, 0.08), rb=(1.98, 0.18), dk=(0.18, 0.08), lt=(0.04, 0.03), hs=(0.34, 0.09),
        ),
        "tasli": dict(
            bright=(134, 22), sat=(0.14, 0.05), tex=(1080, 250),
            rg=(1.04, 0.04), rb=(1.12, 0.07), dk=(0.12, 0.07), lt=(0.26, 0.10), hs=(0.74, 0.12),
        ),
    }
    X, y = [], []
    for label, sp in specs.items():
        for _ in range(360):
            br = float(np.clip(rng.normal(*sp["bright"]), 26, 238))
            st = float(np.clip(rng.normal(*sp["sat"]), 0.02, 0.88))
            tx = float(np.clip(rng.normal(*sp["tex"]), 18, 2600))
            rg = float(np.clip(rng.normal(*sp["rg"]), 0.88, 2.0))
            rb = float(np.clip(rng.normal(*sp["rb"]), 0.90, 2.8))
            dk = float(np.clip(rng.normal(*sp["dk"]), 0.0, 0.98))
            lt = float(np.clip(rng.normal(*sp["lt"]), 0.0, 0.98))
            hs = float(np.clip(rng.normal(*sp["hs"]), 0.04, 1.0))
            X.append([br, st, tx, rg, rb, dk, lt, hs])
            y.append(label)

    X = np.array(X, dtype=np.float32)
    y = np.array(y)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.20, stratify=y, random_state=42)

    clf = RandomForestClassifier(n_estimators=180, max_depth=16, min_samples_leaf=2, random_state=42, n_jobs=-1)
    clf.fit(X_tr, y_tr)
    pred = clf.predict(X_te)
    acc = float(accuracy_score(y_te, pred))
    f1 = float(f1_score(y_te, pred, average="macro"))
    fi = {
        SOIL_FEATURES_TR[i]: round(float(v) * 100, 1)
        for i, v in enumerate(clf.feature_importances_)
    }

    joblib.dump(clf, os.path.join(ML_DIR, "soil_model.joblib"))
    return {
        "name": "10 Sınıflı Hibrit Toprak Dokusu ML Sınıflandırıcısı",
        "algorithm": "RandomForestClassifier (n_estimators=180, 10 Toprak Sınıfı, 8 Görsel Öznitelik + SoilGrids Füzyonu)",
        "accuracy": round(acc * 100, 2),
        "f1_macro": round(f1 * 100, 2),
        "train_size": int(len(X_tr)),
        "test_size": int(len(X_te)),
        "classes": sorted(list(specs.keys())),
        "feature_importances": dict(sorted(fi.items(), key=lambda kv: -kv[1])),
    }


def main():
    os.makedirs(ML_DIR, exist_ok=True)
    rng = np.random.default_rng(42)
    metrics = {
        "crop_model": train_crop_model(rng),
        "news_nlp_model": train_news_nlp(),
        "soil_model": train_soil_model(rng),
    }
    with open(os.path.join(ML_DIR, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
