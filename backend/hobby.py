"""PARSELL Hobi Bahçesi Karar ve Bakım Motoru.
Tek nokta konum + m² alan + güneş/yön + yetiştirme ortamı + isteğe bağlı hibrit toprak fotoğrafı
ve çoklu bitki (sebze, meyve, çiçek/süs, aromatik ot, özel mantar kültürü) analizi yapar.
"""
from concurrent.futures import ThreadPoolExecutor
import datetime
import services as S


SUN_LABELS = {
    "full": "Tam Güneş (Güney Cephe · 6+ saat/gün)",
    "partial": "Yarı Gölge (Doğu / Batı Cephe · 3–5 saat/gün)",
    "shade": "Gölge / Dolaylı Işık (Kuzey Cephe · 1–3 saat/gün)",
    "dark": "Kapalı / Karanlık & Nemli Ortam (Kiler / Çadır / Balkon Dolabı)",
}

MEDIUM_LABELS = {
    "ground": "Doğrudan Bahçe Toprağı",
    "raised": "Yükseltilmiş Yatak (Hazır Karışım)",
    "pot": "Saksı / Balkon / Teras",
    "greenhouse": "Mini Hobi Serası / Alçak Tünel",
    "indoor": "Kapalı Nemli Oda / Mantar Kabini",
}


def _mk(
    cat, sun, sun_ok, m2_unit, min_cnt, pot_ok, pot_cm,
    win_min, sum_max, opt_t, ph, good_soils, water_need, is_annual,
    guide,
    indoor_substrate=False, acid_lover=False, invasive_root=False,
    dry_lover=False, tall_trellis=False, pot_only=False, notes=""
):
    return {
        "cat": cat,
        "sun": sun,
        "sun_ok": set(sun_ok),
        "m2_unit": m2_unit,
        "min_cnt": min_cnt,
        "pot_ok": pot_ok,
        "pot_cm": pot_cm,
        "win_min": win_min,
        "sum_max": sum_max,
        "opt_t": opt_t,
        "ph": ph,
        "good_soils": set(good_soils),
        "water_need": water_need,
        "is_annual": is_annual,
        "indoor_substrate": indoor_substrate,
        "acid_lover": acid_lover,
        "invasive_root": invasive_root,
        "dry_lover": dry_lover,
        "tall_trellis": tall_trellis,
        "pot_only": pot_only,
        "notes": notes,
        "guide": guide,
    }


ALL_GOOD = ("tinli", "kumlu_tinli", "siltli_tinli", "humuslu")
BROAD_SOILS = ("tinli", "kumlu_tinli", "siltli_tinli", "humuslu", "killi_tinli", "terra_rossa")
DRY_SOILS = ("kumlu", "kumlu_tinli", "tinli", "kirecli", "terra_rossa", "tasli")
ACID_SOILS = ("humuslu", "kumlu_tinli", "tinli")

# 56 özenle hazırlanmış Hobi Bahçesi bitkisi (Sebze, Meyve, Çiçek/Süs, Aromatik Ot, Mantar)
HOBBY_PLANTS = {
    # ===================== SEBZELER (18) =====================
    "Domates": _mk(
        "Sebze", "full", ("full",), 0.50, 4, True, 35,
        -20, 36, (18, 28), (6.0, 7.2), BROAD_SOILS, "yüksek", True,
        tall_trellis=True,
        guide={
            "gunes_konum": "Günde en az 6–8 saat direkt güneş ister. Bahçenin kuzey kenarına dikin ki boylandığında alçak sebzelere gölge yapmasın.",
            "toprak_saksi": "Geveşek, organik maddece zengin tınlı toprak idealdir. Saksıda en az 35 cm derinliğinde 20 L saksı (%60 bahçe toprağı + %25 kompost + %15 perlit) kullanın.",
            "ekim_dikim": "Son bahar donları geçince (toprak >15°C) fideleri 50×70 cm aralıkla derin dikin; alt 2 yaprağı koparıp gövdeyi toprağa gömün (ek kök çıkarır).",
            "sulama": "Haftada 3–4 kez sabah 06:00–08:30 arası yalnızca kök dibine verin. Yapraklara su değdirmeyin (mildiyö/mantar yapar); düzensiz sulama meyve çatlaması ve çiçek burnu çürüklüğü oluşturur.",
            "gubreleme": "Dikimde çukura 1 avuç solucan gübresi/kompost; meyve tutumunda 15 günde bir potasyum ve kalsiyum yönünden zengin organik sıvı besin verin.",
            "budama_bakim": "Sırık çeşitlerde gövde-dal koltuğundan çıkan yan filizleri (koltuk alma) haftada bir elinizle alın; 1.8 m herek veya ipe bağlayın.",
            "hastalik_zararli": "Yaprak biti ve beyazsinek için akşam serinliğinde arap sabunu + neem yağı (1 L suya 5 ml) uygulayın. Dibine Fesleğen ve Kadife Çiçeği dikmek zararlıları %40 azaltır.",
            "hasat_ciceklenme": "Fide dikiminden 65–85 gün sonra ilk kızaran meyveler toplanır; sezon sonuna kadar düzenli hasat verir.",
        },
    ),
    "Çeri Domates": _mk(
        "Sebze", "full", ("full", "partial"), 0.35, 3, True, 30,
        -20, 37, (18, 29), (6.0, 7.3), BROAD_SOILS, "orta-yüksek", True,
        tall_trellis=True,
        guide={
            "gunes_konum": "Günde 5–8 saat güneş ister; balkon ve küçük bahçelerde normal domatesten daha yüksek tutum ve verim verir.",
            "toprak_saksi": "En az 15–20 L drenaj delikli saksı veya yükseltilmiş yatakta tınlı+kompost+perlit karışımı kullanın.",
            "ekim_dikim": "Don tehlikesi bitince 45 cm aralıkla dikin; salkım ağırlığını taşıyacak destek çubuğu yerleştirin.",
            "sulama": "Yazın günaşırı sabah erken dibinden düzenli sulayın; toprağı tamamen kurutup birden su vermeyin (çeri meyveler çatlar).",
            "gubreleme": "Çiçeklenme başlayınca 2 haftada bir organik domates besini veya muz kabuğu/kompost çayı ile potasyum takviyesi yapın.",
            "budama_bakim": "Yere değen en alt 20 cm'lik yaprakları budayıp hava akışı sağlayın; salkım sayısını dengelemek için aşırı sık koltukları temizleyin.",
            "hastalik_zararli": "Kırmızı örümcek ve yaprak bitine karşı sarı yapışkan tuzak asın; dibine Fesleğen dikin.",
            "hasat_ciceklenme": "Dikimden 55–70 gün sonra salkım halinde hasat edilir; tek kökten sezonda 2–4 kg ürün alınır.",
        },
    ),
    "Biber": _mk(
        "Sebze", "full", ("full",), 0.30, 4, True, 30,
        -20, 36, (20, 29), (6.0, 7.2), BROAD_SOILS, "orta-yüksek", True,
        guide={
            "gunes_konum": "Sıcağı ve günde 6+ saat direkt güneşi sever; rüzgardan korunaklı güney cephede meyve tutumu çok yüksektir.",
            "toprak_saksi": "Sıcak, gevşek ve suyu iyi süzen tınlı/kumlu-tınlı toprak ister. Saksıda 12–15 L hacim yeterlidir.",
            "ekim_dikim": "Gece sıcaklığı 13°C üzerine çıktığında 40×50 cm aralıkla dikin; domatesin aksine gövdeyi fazla derine gömmeyin.",
            "sulama": "Kökleri yüzeyseldir; sıcak havalarda 2 günde bir sabah az ama düzenli sulayın. Su stresi biberleri aşırı acılaştırır ve çiçek döktürür.",
            "gubreleme": "Dikimde olgun kompost; çiçeklenme sonrası 2 haftada bir dengeli organik gübre ve kalsiyum desteği verin.",
            "budama_bakim": "İlk çatalda çıkan 'kral çiçeği' koparırsanız bitki daha güçlü dallanır ve sezon boyunca 2 kat fazla meyve verir.",
            "hastalik_zararli": "Yaprak biti ve trips sık görülür; haftada bir yaprak altlarını kontrol edip gerekirse arap sabunu + neem yağı uygulayın.",
            "hasat_ciceklenme": "60–75 günde ilk hasat başlar; meyveleri daldan çekmeden makasla keserek toplayın.",
        },
    ),
    "Patlıcan": _mk(
        "Sebze", "full", ("full",), 0.55, 3, True, 38,
        -20, 38, (22, 31), (6.0, 7.4), BROAD_SOILS, "yüksek", True,
        guide={
            "gunes_konum": "Bahçenin en sıcak ve en güneşli (7–8 saat) köşesini ister; serin gölgede çiçek döker.",
            "toprak_saksi": "Besin isteği yüksektir; bol yanmış gübreli tınlı toprak veya 25 L büyük saksı gerekir.",
            "ekim_dikim": "Toprak 18°C olunca 55×70 cm aralıkla dikin; gövde ağırlaşınca devrilmemesi için kısa herek bağlayın.",
            "sulama": "Yaz sıcaklarında 2 günde bir sabah derin sulayın; kuraklıkta meyveler küçük ve acı olur.",
            "gubreleme": "Ekimde zengin kompost + 15 günde bir solucan gübresi şerbeti verin.",
            "budama_bakim": "Ana gövde altında çıkan cılız dip sürgünlerini temizleyin; 3–4 ana dal üzerinden büyütün.",
            "hastalik_zararli": "Patates böceği ve kırmızı örümceğe karşı yaprak altlarını izleyin; Kadife Çiçeği ile birlikte dikin.",
            "hasat_ciceklenme": "75–90 günde kabuğu parlakken hasat edin; kabuk matlaşmışsa çekirdeklenip kartlaşmıştır.",
        },
    ),
    "Salatalık": _mk(
        "Sebze", "full", ("full", "partial"), 0.50, 3, True, 35,
        -20, 35, (19, 28), (6.0, 7.2), ALL_GOOD + ("killi_tinli",), "yüksek", True,
        tall_trellis=True,
        guide={
            "gunes_konum": "Günde 6 saat güneş idealdir; çok yakıcı 36°C+ öğle güneşinde %30 gölgeleme tülü verimi artırır.",
            "toprak_saksi": "Humusça çok zengin, gevşek, nem tutan toprak ister. Küçük bahçede mutlaka tel/fileye sardırarak dikey yetiştirin (yerden %60 tasarruf).",
            "ekim_dikim": "Don geçince doğrudan tohum (2 cm derin) veya fideyle 45 cm aralıkla dikin; fileye/ipe yönlendirin.",
            "sulama": "Kökleri sığ ve su isteği çok yüksektir; sıcak günlerde her sabah veya günaşırı düzenli sulayın (susuzluk salatalığı acılaştırır).",
            "gubreleme": "Hızlı büyüdüğü için 10–14 günde bir organik sıvı gübre/kompost çayı verin.",
            "budama_bakim": "İlk 40 cm'deki yan sürgün ve küçük meyveleri alın ki bitki önce güçlü kök-gövde kursun.",
            "hastalik_zararli": "Külleme (beyaz pudra) en sık sorundur; yaprak ıslatmayın, erken belirtide 1 L suya 1 çay kaşığı karbonat + 3 damla arap sabunu veya kükürt uygulayın.",
            "hasat_ciceklenme": "50–60 günde hasat başlar; salatalıkları büyüyüp sararmadan 2 günde bir toplayın (topladıkça yeni meyve verir).",
        },
    ),
    "Kabak": _mk(
        "Sebze", "full", ("full",), 0.95, 2, True, 40,
        -20, 36, (18, 29), (6.0, 7.5), BROAD_SOILS, "yüksek", True,
        guide={
            "gunes_konum": "Günde 6+ saat direkt güneş ister; geniş yapraklı olduğu için tek kök bile yaklaşık 1 m² alan kaplar.",
            "toprak_saksi": "Organik madde ve kompostu çok sever; yükseltilmiş yatak kenarlarına dikip kolları dışarı sarkıtabilirsiniz.",
            "ekim_dikim": "İlkbaharda toprak 16°C olunca 90×90 cm aralıkla 2–3 cm derine 2 tohum ekin, güçlü olanı bırakın.",
            "sulama": "Haftada 3–4 kez kök dibinden bolca sulayın; yapraklara su tutmayın (külleme riski).",
            "gubreleme": "Ekimde çukura 2–3 kürek olgun kompost koyun; meyve döneminde 2 haftada bir organik besin verin.",
            "budama_bakim": "Yaşlanan ve sararan alt yaprakları temizleyerek hava akışını açın. Arı azsa sabah 07:00–09:00 arası erkek çiçeği dişi çiçeğe değdirerek elle tozlayın.",
            "hastalik_zararli": "Küllemeye karşı erken dönemde kükürt/karbonat spreyi; kabak böceklerine karşı elle kontrol.",
            "hasat_ciceklenme": "45–55 günde 15–20 cm boydayken toplayın; tek kökten 15–25 adet kabak alınır.",
        },
    ),
    "Marul": _mk(
        "Sebze", "partial", ("full", "partial", "shade"), 0.14, 6, True, 18,
        -20, 29, (12, 22), (6.0, 7.2), ALL_GOOD + ("killi_tinli",), "orta-yüksek", True,
        guide={
            "gunes_konum": "Günde 3–5 saat hafif güneş veya yarı gölge idealdir! Yazın domates/fasulye gölgesine dikerseniz sıcağa bağlı tohuma kaçmaz.",
            "toprak_saksi": "Sığ köklüdür; 18 cm derinlikteki balkon kasalarında veya bahçe kenarlarında humuslu gevşek toprakta harika yetişir.",
            "ekim_dikim": "İlkbahar ve sonbaharda 25×25 cm aralıkla fide dikin ya da tohumu yüzeye serpip 0.5 cm ince torfla örtün.",
            "sulama": "Toprak üstü kurudukça 2–3 günde bir sabah hafifçe sulayın; susuz kalırsa yaprakları acılaşır.",
            "gubreleme": "Ekim öncesi toprağa kompost/solucan gübresi karıştırmak genelde tüm sezon için yeterlidir.",
            "budama_bakim": "Dış yapraklardan kesip iç göbeği bırakarak (kes-büyüsün yöntemi) aynı kökten 3–4 kez hasat alabilirsiniz.",
            "hastalik_zararli": "Sümüklüböcek ve salyangozlara karşı yatak kenarına yumurta kabuğu kırığı veya kahve telvesi serpin.",
            "hasat_ciceklenme": "40–55 günde hasada gelir; sabah erken toplandığında en gevrek halindedir.",
        },
    ),
    "Ispanak": _mk(
        "Sebze", "partial", ("full", "partial", "shade"), 0.10, 10, True, 18,
        -20, 27, (10, 20), (6.2, 7.5), BROAD_SOILS, "orta", True,
        guide={
            "gunes_konum": "Serin mevsim ve yarı gölge/gölge dostu sebzedir; günde 2–4 saat ışıkla bile rahat yetişir. Yaz sıcağında hızla tohuma kalkar.",
            "toprak_saksi": "Azotça zengin, nemli ve gevşek toprak ister; 18–20 cm derin saksılarda çok verimlidir.",
            "ekim_dikim": "Sonbahar (Eylül–Kasım) ve erken ilkbaharda (Şubat–Nisan) 1.5 cm derine, 20 cm sıra arasıyla ekin.",
            "sulama": "Haftada 2–3 kez toprağı nemli tutacak kadar sulayın; göllenme yapmayın.",
            "gubreleme": "Ekimde olgun kompost karıştırın; 3 hafta sonra hafif solucan gübresi şerbeti yaprakları koyu yeşil yapar.",
            "budama_bakim": "Sık çıkan fideleri 8–10 cm aralıkla seyreltin (seyrelttiklerinizi bebek ıspanak olarak tüketin).",
            "hastalik_zararli": "Soğuk havalarda zararlısı çok azdır; mildiyöye karşı akşam geç saatte sulama yapmayın.",
            "hasat_ciceklenme": "40–50 günde dış yapraklardan makasla keserek 2–3 ay boyunca hasat edin.",
        },
    ),
    "Roka": _mk(
        "Sebze", "partial", ("full", "partial", "shade"), 0.08, 12, True, 15,
        -20, 30, (12, 23), (6.0, 7.5), BROAD_SOILS + ("kumlu",), "orta", True,
        guide={
            "gunes_konum": "Yarı gölge ve serin köşeleri çok sever; sıcak yaz güneşinde yaprakları aşırı acılaşır ve hemen çiçek açar.",
            "toprak_saksi": "Her türlü gevşek bahçe toprağı ve 15 cm derin saksıda zahmetsizce büyür.",
            "ekim_dikim": "İlkbahar ve sonbaharda 0.5–1 cm derine serpme veya çizgi ekimi yapın; 4–6 günde çimlenir.",
            "sulama": "Toprağı sürekli hafif nemli tutun (2–3 günde bir); düzenli nem yaprakları körpe tutar.",
            "gubreleme": "İnce bir katman olgun kompost yeterlidir, ekstra kimyasal gübre istemez.",
            "budama_bakim": "Çiçek sapı çıkarsa hemen dibinden kesin; böylece yaprak üretimi sürer.",
            "hastalik_zararli": "Toprak pirelerine karşı ince tül örtü veya düzenli nemlendirme etkilidir.",
            "hasat_ciceklenme": "25–35 günde ilk hasat! Topraktan 3 cm yukarıdan keserek 3–4 biçim alabilirsiniz.",
        },
    ),
    "Turp": _mk(
        "Sebze", "full", ("full", "partial"), 0.06, 15, True, 20,
        -20, 29, (12, 22), (6.0, 7.4), ("kumlu", "kumlu_tinli", "tinli", "siltli_tinli", "humuslu"), "orta", True,
        guide={
            "gunes_konum": "Günde 4–6 saat güneş idealdir; yazın yarı gölgede daha gevrek ve acısız olur.",
            "toprak_saksi": "Taşsız, kilsiz, yumuşak ve gevşek toprak ister (ağır kilde ve taşlı toprakta yumru şekli bozulur).",
            "ekim_dikim": "Doğrudan tohum ekilir (fide yapılmaz): 1 cm derine, 5–7 cm aralıkla ekin; 2 haftada bir kademeli ekimle sürekli taze turp alın.",
            "sulama": "Toprağı eşit nemli tutun; kuruyup yeniden sulanırsa turplar çatlar ve içi süngerleşir.",
            "gubreleme": "Taze gübre vermeyin (yaprak büyür yumru çatlar); sadece eski kompost yeterlidir.",
            "budama_bakim": "Çimlenince 5 cm aralık kalacak şekilde mutlaka seyreltin; sık kalan turplar yumru bağlamaz.",
            "hastalik_zararli": "Çok hızlı olgunlaştığı için hastalık riski düşüktür; toprak piresine karşı odun külü serpilebilir.",
            "hasat_ciceklenme": "Sadece 25–35 günde hasat edilir! Geciktirirseniz içi koflaşır.",
        },
    ),
    "Havuç": _mk(
        "Sebze", "full", ("full", "partial"), 0.08, 15, True, 30,
        -20, 31, (14, 24), (6.0, 7.2), ("kumlu", "kumlu_tinli", "tinli", "siltli_tinli"), "orta", True,
        guide={
            "gunes_konum": "Günde 5–6 saat güneş ister; hafif yarı gölgede de yetişir ancak şeker oranı tam güneşte daha yüksektir.",
            "toprak_saksi": "En az 30 cm derinliğinde TAŞSIZ, keseksiz, kumlu-tınlı gevşek toprak şarttır! Ağır killi/taşlı toprakta kökler çatallanır — böyle yerlerde yükseltilmiş yatak kullanın.",
            "ekim_dikim": "Tohumlar çok küçüktür; doğrudan 0.5 cm derine ekin, 14–21 gün çimlenene kadar üst yüzeyi fısfısla sürekli nemli tutun (kurursa çimlenmez).",
            "sulama": "Çimlenme sonrası haftada 2–3 kez derin sulayın; düzensiz su çatlama yapar.",
            "gubreleme": "Taze ahır gübresi kesinlikle koymayın (çatallanma yapar); potasyum/odun külü ve ince elenmiş olgun kompost kullanın.",
            "budama_bakim": "Fideler 5 cm olunca 4–5 cm aralıkla makasla keserek seyreltin (çekerseniz havuç sineğini çeken koku yayılır).",
            "hastalik_zararli": "Havuç sineğine karşı yanına Taze Soğan veya Biberiye dikin; Dereotu ile yan yana ekmeyin.",
            "hasat_ciceklenme": "70–95 günde omuz çapı 2–3 cm olunca toprağı ıslatıp çekin.",
        },
    ),
    "Taze Soğan": _mk(
        "Sebze", "full", ("full", "partial"), 0.06, 15, True, 18,
        -20, 34, (13, 25), (6.0, 7.5), BROAD_SOILS + ("kumlu",), "orta", True,
        guide={
            "gunes_konum": "Günde 4–6 saat güneş sever; küçük alanlarda ve balkon kasalarında çok az yer kaplar.",
            "toprak_saksi": "Drenajı iyi, gevşek tınlı/kumlu-tınlı toprak; 18 cm derinlikteki saksılar fazlasıyla yeterlidir.",
            "ekim_dikim": "Arpacık soğanlarını uçları toprağa yakın kalacak şekilde 6–8 cm aralıkla dikin; yılın büyük bölümünde ekilebilir.",
            "sulama": "Haftada 2 kez orta düzey sulama; aşırı su soğan dibini çürütür.",
            "gubreleme": "Ekimde az miktarda olgun kompost yeterlidir.",
            "budama_bakim": "Yabancı otları temiz tutun; çiçek sapı çıkarsa koparın.",
            "hastalik_zararli": "Kokusuyla Havuç ve Çilek için harika koruyucudur; Fasulye ve Bezelyeden uzak dikin!",
            "hasat_ciceklenme": "Arpacıktan 35–45 günde yeşil aksamıyla taze olarak toplanır.",
        },
    ),
    "Fasulye": _mk(
        "Sebze", "full", ("full",), 0.25, 6, True, 28,
        -20, 34, (18, 28), (6.0, 7.2), BROAD_SOILS, "orta", True,
        tall_trellis=True,
        guide={
            "gunes_konum": "Günde 6+ saat direkt güneş ister. Sırık fasulyeyi bahçenin kuzey kenarında sırığa sardırarak küçük alanda çok yüksek verim alabilirsiniz.",
            "toprak_saksi": "Sıcak, drenajı iyi tınlı toprak; ağır soğuk killi toprakta tohum çürüyebilir.",
            "ekim_dikim": "Toprak 16°C olunca doğrudan 3–4 cm derine ekin (fide aktarımını sevmez). Oturak 30 cm, sırık 20 cm aralıkla.",
            "sulama": "Çimlenene kadar aşırı sulamayın; çiçeklenme ve bakla dolumunda haftada 3 kez düzenli sulayın.",
            "gubreleme": "Kendi kökünde havadan azot bağlar! Aşırı azotlu gübre vermeyin (yaprak yapar bakla tutmaz); az kompost yeterlidir.",
            "budama_bakim": "Sırık çeşitlerde 2 m bambu çadır/herek kurun; otları nazikçe temizleyin.",
            "hastalik_zararli": "Soğan ve Sarımsak yanına ekmeyin (azot bakterilerini baskılar). Kırmızı örümcek ve yaprak bitine karşı neem yağı.",
            "hasat_ciceklenme": "55–65 günde baklalar taze ve kılçıksızken 2–3 günde bir toplayın.",
        },
    ),
    "Bezelye": _mk(
        "Sebze", "full", ("full", "partial"), 0.20, 8, True, 25,
        -20, 27, (11, 21), (6.0, 7.5), BROAD_SOILS, "orta", True,
        tall_trellis=True,
        guide={
            "gunes_konum": "Günde 4–6 saat güneş sever; serin ilkbahar ve sonbahar bitkisidir (30°C üstü sıcakta verim durur).",
            "toprak_saksi": "Gevşek tınlı/kumlu-tınlı toprak, 25 cm saksı veya bahçe kenarı tel çit dibi idealdir.",
            "ekim_dikim": "Erken ilkbaharda (hafif dona dayanır) 3 cm derine 8–10 cm aralıkla doğrudan ekin.",
            "sulama": "Çiçeklenme döneminde toprağı nemli tutun (haftada 2–3 kez); yaprakları ıslatmayın.",
            "gubreleme": "Azot bağlayıcıdır; sadece ekimde ince kompost yeterlidir.",
            "budama_bakim": "1–1.5 m ince tel veya çırpı desteği verin; sarılıcı dallar hemen tutunur.",
            "hastalik_zararli": "Soğan/Sarımsaktan uzak ekin. Küllemeye karşı havadar yerleşim sağlayın.",
            "hasat_ciceklenme": "60–70 günde taneler dolgunlaşınca alt baklalardan başlayarak toplayın.",
        },
    ),
    "Brokoli": _mk(
        "Sebze", "full", ("full", "partial"), 0.45, 4, True, 32,
        -20, 28, (13, 22), (6.2, 7.5), BROAD_SOILS + ("agir_killi",), "orta-yüksek", True,
        guide={
            "gunes_konum": "Günde 5–6 saat güneş ister; serin sonbahar/kış ve erken ilkbaharda mükemmel taç oluşturur.",
            "toprak_saksi": "Killi-tınlı ve tınlı besince zengin toprakları çok sever; saksıda en az 15–20 L gerekir.",
            "ekim_dikim": "Fide olarak 45×55 cm aralıkla dikin; kök boğazını toprağa sıkıca bastırın.",
            "sulama": "Haftada 2–3 kez kök dibinden düzenli sulayın; susuz kalırsa baş küçükken çiçek açar.",
            "gubreleme": "Ağır besin tüketir; dikimde bol olgun kompost + 3 hafta sonra organik azot/potasyum desteği verin.",
            "budama_bakim": "Ana tacı kestikten sonra kökünü sökmeyin! Yan koltuklardan 4–6 hafta daha küçük brokoli başları verir.",
            "hastalik_zararli": "Lahana kelebeği tırtılına karşı ince böcek tülü veya Bacillus thuringiensis (Bt) biyolojik sprey çok etkilidir.",
            "hasat_ciceklenme": "Fideden 65–85 günde tomurcuklar henüz koyu yeşil ve sıkıyken (sarı çiçek açmadan) kesin.",
        },
    ),
    "Patates": _mk(
        "Sebze", "full", ("full",), 0.40, 6, True, 40,
        -20, 32, (14, 24), (5.5, 6.8), ("kumlu", "kumlu_tinli", "tinli", "siltli_tinli", "humuslu"), "orta", True,
        guide={
            "gunes_konum": "Günde 6+ saat direkt güneş ister; küçük bahçede derin çuval veya 40 L varil içinde de başarıyla yetişir.",
            "toprak_saksi": "Hafif asidik (pH 5.5–6.8), taşsız ve gevşek kumlu-tınlı toprak ister; ağır kilde yumrular küçük kalır ve çürür.",
            "ekim_dikim": "Sertifikalı gözlenmiş tohumluk patatesi 12 cm derine, 35×60 cm aralıkla dikin.",
            "sulama": "Çiçeklenme ve yumru dolumunda haftada 2–3 kez düzenli sulayın; hasada 2 hafta kala suyu kesin.",
            "gubreleme": "Potasyum sever (odun külü ve olgun kompost); taze gübre kabuk uyuzuna yol açar.",
            "budama_bakim": "Bitki 20 cm olunca gövde etrafına toprak/saman yığarak boğaz doldurma yapın (güneş gören yumru yeşillenip zehirli solanin üretir!).",
            "hastalik_zararli": "Domates ile ASLA yan yana dikmeyin (mildiyö ve patates böceği ortak düşmandır).",
            "hasat_ciceklenme": "90–110 günde yapraklar sararıp kuruyunca çatal belle dikkatlice sökün.",
        },
    ),
    "Pazı": _mk(
        "Sebze", "partial", ("full", "partial", "shade"), 0.18, 6, True, 22,
        -20, 33, (12, 26), (6.0, 7.6), BROAD_SOILS + ("agir_killi",), "orta", True,
        guide={
            "gunes_konum": "Hobi bahçesinin en dayanıklı yapraklı sebzesidir! Hem tam güneşte hem 2–3 saat ışık alan yarı gölgede tüm sezon yaprak verir.",
            "toprak_saksi": "Neredeyse her toprakta yetişir; 22 cm saksı veya bahçe kenarında zahmetsizdir.",
            "ekim_dikim": "İlkbahardan sonbahara 2 cm derine, 25 cm aralıkla ekin.",
            "sulama": "Haftada 2–3 kez sulayın; yaz sıcağında bile ıspanak gibi hemen tohuma kaçmaz.",
            "gubreleme": "Ekimde kompost yeterlidir; ayda bir solucan gübresi yaprak saplarını iri ve sulu yapar.",
            "budama_bakim": "Dış yaprakları tabandan 3 cm yukarıdan kesin; orta göbekten kesintisiz yeni yaprak sürer.",
            "hastalik_zararli": "Hastalık direnci çok yüksektir; yaprak galeri sineği görülen yaprakları koparıp uzaklaştırın.",
            "hasat_ciceklenme": "45–55 günde başlar, kış donuna kadar aylarca hasat edilir.",
        },
    ),
    "Sarımsak": _mk(
        "Sebze", "full", ("full",), 0.05, 16, True, 20,
        -15, 34, (12, 24), (6.2, 7.6), BROAD_SOILS + ("kumlu",), "düşük-orta", False,
        guide={
            "gunes_konum": "Günde 6 saat güneş ister; Gül ve Meyve ağaçlarının dibine dikildiğinde zararlıları kovar.",
            "toprak_saksi": "Su tutmayan, drenajı iyi tınlı veya kumlu-tınlı toprak şarttır (su birikirse dişler çürür).",
            "ekim_dikim": "Ekim–Kasım aylarında iri dış dişleri sivri ucu yukarı gelecek şekilde 4 cm derine, 10×20 cm aralıkla dikin.",
            "sulama": "İlkbaharda kurak giderse haftada 1–2 kez sulayın; hasada 3 hafta kala sulamayı tamamen durdurun.",
            "gubreleme": "Sonbaharda olgun kompost, erken ilkbaharda bir kez hafif organik besin verin.",
            "budama_bakim": "Sert boyunlu türlerde kıvrılan çiçek sapını kesin ki tüm enerji baş büyümesine gitsin.",
            "hastalik_zararli": "Doğal böcek kovucudur; ancak Fasulye ve Bezelyenin yanına dikmeyin.",
            "hasat_ciceklenme": "Haziran–Temmuz'da alt 4–5 yaprak sararınca söküp gölgede 2 hafta kurutun.",
        },
    ),

    # ===================== MEYVE & ÇALI (11) =====================
    "Çilek": _mk(
        "Meyve & Çalı", "full", ("full", "partial"), 0.16, 8, True, 20,
        -12, 34, (15, 25), (5.5, 6.8), ("tinli", "kumlu_tinli", "humuslu", "siltli_tinli", "kumlu"), "orta-yüksek", False,
        guide={
            "gunes_konum": "Günde 6+ saat güneş meyveyi tatlı ve aromalı yapar; yarı gölgede de yaşar ama meyve sayısı %30 azalır.",
            "toprak_saksi": "Hafif asidik (pH 5.5–6.8), humuslu ve süzek toprak ister. Saksı, asma sepet ve katlı kule saksılarda çok başarılıdır.",
            "ekim_dikim": "30×35 cm aralıkla dikin; en kritik kural: kök boğazı (taç) tam toprak hizasında kalmalı — gömülürse çürür, açıkta kalırsa kurur.",
            "sulama": "Kökleri yüzeyseldir; yazın 2 günde bir sabah dibinden sulayın. Meyvelerin toprağa değip çürümemesi için altına saman/çam ibresi malç serin.",
            "gubreleme": "Baharda olgun kompost + çiçeklenme sonrası 2 haftada bir potasyum ağırlıklı organik sıvı gübre verin.",
            "budama_bakim": "İlk yıl çıkan kolları (stolon) keserseniz ana bitki güçlenir; 2. yılda kolları köklendirip ücretsiz yeni fideler üretebilirsiniz.",
            "hastalik_zararli": "Gri küf (Botrytis) için malç şarttır; sümüklüböceklere karşı akşam kontrol yapın. Ispanak ve Taze Soğan iyi kardeşidir.",
            "hasat_ciceklenme": "Yediveren çeşitler Mayıs'tan Ekim'e kadar sürekli meyve verir.",
        },
    ),
    "Böğürtlen": _mk(
        "Meyve & Çalı", "full", ("full", "partial"), 1.20, 2, False, 50,
        -15, 35, (15, 26), (5.8, 7.0), BROAD_SOILS, "orta", False,
        tall_trellis=True,
        guide={
            "gunes_konum": "Günde 6 saat güneş idealdir; çit veya duvar kenarında tel sisteme sarılarak küçük bahçede mükemmel yer tasarrufu sağlar.",
            "toprak_saksi": "Organik maddece zengin, drenajlı bahçe toprağı; dikensiz (Jumbo/Chester) çeşitler hobi bahçesi için çok daha konforludur.",
            "ekim_dikim": "Sonbahar veya erken ilkbaharda 1.2–1.5 m aralıkla dikin, 2 sıralı tel gergi kurun.",
            "sulama": "Meyve olgunlaşma döneminde haftada 2–3 kez derin sulayın; kök çevresini malçlayın.",
            "gubreleme": "Her ilkbahar kök çevresine 3–4 kg yanmış kompost veya çiftlik gübresi serin.",
            "budama_bakim": "Meyve vermiş 2 yıllık eski sürgünleri hasat sonrası dipten kesin; taze yeşil sürgünleri gelecek yıl için tele bağlayın.",
            "hastalik_zararli": "Dayanıklıdır; pas hastalığına karşı havadar budama ve dökülen yaprakların temizliği yeterlidir.",
            "hasat_ciceklenme": "2. yıldan itibaren Temmuz–Eylül arası tek kökten 3–5 kg meyve verir.",
        },
    ),
    "Ahududu": _mk(
        "Meyve & Çalı", "full", ("full", "partial"), 0.80, 3, True, 40,
        -18, 32, (13, 24), (5.6, 6.8), ALL_GOOD, "orta-yüksek", False,
        tall_trellis=True,
        guide={
            "gunes_konum": "Günde 5–6 saat güneş sever; çok sıcak (35°C+) güney illerinde öğleden sonra hafif gölge meyve yanmasını önler.",
            "toprak_saksi": "Hafif asidik, humuslu ve su tutmayan toprak ister; ağır killi su biriken zeminde kök çürüklüğü yapar.",
            "ekim_dikim": "Sonbahar–ilkbaharda 60 cm aralıkla sığ dikin, 10 cm malç serin.",
            "sulama": "Kökleri sığdır; yazın haftada 3 kez düzenli ve yumuşak sulayın.",
            "gubreleme": "İlkbaharda kompost + az miktarda çam ibresi/torf ile toprağı hafif asidik tutun.",
            "budama_bakim": "Yediveren (Heritage) çeşitlerde sonbaharda tüm dalları dipten kesebilir veya iki ürün için üst yarısını budayabilirsiniz.",
            "hastalik_zararli": "Kök çürüklüğünden korunmak için drenaj şarttır; ahududu böceğine karşı çiçek sonrası gözlem yapın.",
            "hasat_ciceklenme": "Haziran–Ekim arası parmakla çekildiğinde kolayca ayrılan dolgun meyveleri toplayın.",
        },
    ),
    "Yaban Mersini": _mk(
        "Meyve & Çalı", "full", ("full", "partial"), 0.90, 2, True, 40,
        -18, 32, (12, 24), (4.5, 5.5), ACID_SOILS, "orta-yüksek", False,
        acid_lover=True,
        guide={
            "gunes_konum": "Günde 5–6 saat güneş sever; kışın soğuklama ister (Akdeniz sahilinde düşük soğuklamalı Southern Highbush çeşitleri seçilmelidir).",
            "toprak_saksi": "EN KRİTİK KURAL: Kesinlikle ASİDİK toprak (pH 4.5–5.5) ister! Türkiye'nin kireçli/alkali bahçe topraklarında doğrudan ölür; 40–50 L saksıya %70 asidik sphagnum torfu + %20 çam kabuğu + %10 perlit karışımıyla dikin!",
            "ekim_dikim": "Çapraz tozlaşma için mutlaka 2 farklı çeşit yan yana dikin; yüzeysel kökleri 5 cm çam kabuğu ile malçlayın.",
            "sulama": "Kireçli çeşme suyu pH'ı bozar! Mümkünse yağmur suyu veya 10 L suya 1 yemek kaşığı elma sirkesi/sitrik asit damlatılmış suyla haftada 3 kez sulayın.",
            "gubreleme": "Yalnızca asit seven bitkiler (ortanca/açelya/yaban mersini) için üretilen amonyum sülfat bazlı gübre kullanın; asla normal kireçli gübre/kül vermeyin.",
            "budama_bakim": "İlk yıl çiçekleri koparın ki çalı büyüsün; 3. yıldan itibaren kışın yaşlı ve içe bakan dalları seyreltin.",
            "hastalik_zararli": "Yaprak sararması (demir klorozu) görürseniz toprağın pH'ı yükselmiştir; kükürt + şelatlı demir uygulayın.",
            "hasat_ciceklenme": "Meyveler morardıktan 5–7 gün sonra tam tatlanır; kuşlara karşı ince file örtebilirsiniz.",
        },
    ),
    "Bodur Limon": _mk(
        "Meyve & Çalı", "full", ("full",), 1.50, 1, True, 45,
        2.0, 38, (18, 30), (6.0, 7.2), BROAD_SOILS, "orta", False,
        guide={
            "gunes_konum": "Günde 6–8 saat direkt güneş ve rüzgarsız güney köşe ister. Kışın −2°C altına düşen yerlerde açık toprakta DONAR; büyük saksıda yetiştirip kışın aydınlık kapalı balkona alın!",
            "toprak_saksi": "Drenajı çok iyi, hafif asidik-nötr narenciye toprağı (%50 tınlı + %30 torf + %20 perlit); 45 cm saksı dibine 4 cm çakıl koyun.",
            "ekim_dikim": "Meyer veya Yediveren bodur aşılı fidan seçin; aşı noktası toprağın 10 cm üstünde kalmalıdır.",
            "sulama": "Toprağın üst 4–5 cm'i kurudukça derin sulayın; tabakta asla su bırakmayın (kök çürüklüğü yapar).",
            "gubreleme": "Mart–Eylül arası ayda bir narenciye gübresi ve yılda 2 kez şelatlı demir + çinko verin.",
            "budama_bakim": "İlkbaharda kuru, içe büyüyen ve aşı altından çıkan yabani (turunç) sürgünleri kesin.",
            "hastalik_zararli": "Unlu bit, kabuklu bit ve kırmızı örümceğe karşı yazlık beyaz yağ veya neem yağı uygulayın.",
            "hasat_ciceklenme": "Yediveren limon neredeyse yıl boyu hem mis kokulu çiçek hem meyve taşır.",
        },
    ),
    "İncir": _mk(
        "Meyve & Çalı", "full", ("full",), 5.0, 1, False, 65,
        -6.0, 40, (18, 31), (6.5, 8.0), BROAD_SOILS + ("kirecli", "tasli", "kumlu"), "düşük-orta", False,
        dry_lover=True,
        guide={
            "gunes_konum": "Tam güneş (7–8 saat) ve sıcak duvar önlerini sever. Küçük (<15 m²) bahçelerde kökleri duvar/boru zorlayabileceği için büyük 60 L saksıda bodur budamayla tutun.",
            "toprak_saksi": "Taşlı, kireçli ve fakir topraklara bile çok iyi uyum sağlar; tek düşmanı kışın su biriken taban arazidir.",
            "ekim_dikim": "Sonbahar–erken ilkbaharda derin ve drenajlı çukura dikin; hobi için kendi kendine verimli (Bursa Siyahı / Brown Turkey) seçin.",
            "sulama": "İlk 2 yıl haftada 1–2 kez; oturduktan sonra yazın 10 günde bir derin sulama yeterlidir (olgunlaşırken aşırı su meyveyi çatlatır).",
            "gubreleme": "Aşırı azot sadece yaprak büyütür; yılda bir kez sonbaharda olgun kompost yeterlidir.",
            "budama_bakim": "Kış sonu don tehlikesi geçince ağaç yüksekliğini 2–2.5 m'de tutacak şekilde taç budaması yapın.",
            "hastalik_zararli": "Çok dayanıklıdır; meyve sineği için olgun incirleri dalda bırakmadan toplayın.",
            "hasat_ciceklenme": "Ağustos–Eylül'de boynu hafif bükülüp yumuşadığında (dalından süt akmazken) toplayın.",
        },
    ),
    "Nar": _mk(
        "Meyve & Çalı", "full", ("full",), 3.5, 1, False, 60,
        -8.0, 40, (17, 31), (6.0, 7.8), BROAD_SOILS + ("kirecli", "kumlu"), "düşük-orta", False,
        guide={
            "gunes_konum": "Günde 6–8 saat sıcak güneş ister; hem görkemli kırmızı çiçekleriyle süs bitkisi hem verimli meyve ağacıdır.",
            "toprak_saksi": "Tınlı, kumlu ve kireçli topraklara dayanıklıdır; bodur 'Nana' türü saksıda bile yetişir.",
            "ekim_dikim": "İlkbaharda drenajlı çukura dikin; hobi bahçesinde Hicaz veya tatlı Devedişi çeşitleri idealdir.",
            "sulama": "Düzensiz sulama nar çatlamasının 1 numaralı sebebidir! Yazın haftada 1–2 kez sabit tempoda sulayın.",
            "gubreleme": "İlkbaharda olgun kompost + meyve büyüme döneminde potasyum takviyesi yapın.",
            "budama_bakim": "Kökten çıkan bol dip sürgünlerini düzenli temizleyin; 1 ana gövde veya 3–4 gövdeli çalı formu verin.",
            "hastalik_zararli": "Yaprak bitine karşı neem yağı; harnup güvesi için hasat sonrası ağaçta çürük meyve bırakmayın.",
            "hasat_ciceklenme": "Eylül–Ekim'de kabuk rengi oturup parmakla vurulunca tok metalik ses verdiğinde makasla kesin.",
        },
    ),
    "Üzüm (Asma)": _mk(
        "Meyve & Çalı", "full", ("full",), 2.5, 1, False, 60,
        -14.0, 38, (16, 29), (6.2, 8.0), BROAD_SOILS + ("kirecli", "tasli", "kumlu"), "düşük-orta", False,
        tall_trellis=True,
        guide={
            "gunes_konum": "Günde 7+ saat güneş ister; çardak veya pergola üzerine sardırılarak hem doğal yaz gölgeliği hem üzüm hasadı sağlar.",
            "toprak_saksi": "Derin köklüdür; taşlı, kireçli ve eğimli topraklarda bile harika aroma verir.",
            "ekim_dikim": "Kış sonu – erken ilkbaharda aşılı fidanı (aşı noktası toprak üstünde) 2 m aralıkla dikin.",
            "sulama": "İlk yıl düzenli, sonraki yıllarda yazın 10–14 günde bir derin sulayın; ben düşme (renklenme) sonrası suyu azaltın (şeker artar).",
            "gubreleme": "Kış sonu yanmış kompost + odun külü verin; aşırı azot küllemeyi artırır.",
            "budama_bakim": "Şubat–Mart'ta kış budaması şarttır (geçen yılın dallarını 2–4 göz bırakarak kısaltın); yazın salkımları gölgeleyen fazla yaprakları hafif seyreltin.",
            "hastalik_zararli": "Külleme ve mildiyöye karşı ilkbaharda koruyucu kükürt ve bordo bulamacı/bakır programı uygulayın.",
            "hasat_ciceklenme": "Çeşidine göre Temmuz–Ekim arası salkımlar tatlanınca makasla kesin.",
        },
    ),
    "Kiraz": _mk(
        "Meyve & Çalı", "full", ("full",), 6.0, 1, False, 60,
        -18.0, 33, (12, 25), (6.2, 7.5), ("tinli", "kumlu_tinli", "siltli_tinli", "terra_rossa"), "orta", False,
        guide={
            "gunes_konum": "Tam güneş ve havadar konum ister; kış soğuklaması gerektirir (sıcak Akdeniz sahil şeridinde meyve tutmaz!). Küçük bahçede Gisela-5 bodur anaçlı ve kendine verimli (Lapins/Stella) fidan seçin.",
            "toprak_saksi": "Derin ve su tutmayan tınlı toprak şarttır; ağır killi taban suyunda kökü kısa sürede kurur.",
            "ekim_dikim": "Kasım–Mart arası fidan dikimi yapın; küçük bahçede en az 6 m² taç alanı ayırın.",
            "sulama": "Yazın 7–10 günde bir kök izdüşümüne derin sulayın; hasat öncesi aşırı sulama meyveyi çatlatır.",
            "gubreleme": "Sonbaharda kompost, çiçeklenme sonrası dengeli organik gübre verin.",
            "budama_bakim": "Kiraz sert kış budamasını sevmez (zamklanma yapar); hasat sonrası yaz budaması ile tacı dengede tutun.",
            "hastalik_zararli": "Kiraz sineğine karşı Mayıs'ta sarı yapışkan tuzak asın; kuşlar için file kullanın.",
            "hasat_ciceklenme": "Mayıs–Haziran'da sapıyla birlikte toplayın (sapı koparsa çabuk bozulur).",
        },
    ),
    "Zeytin": _mk(
        "Meyve & Çalı", "full", ("full",), 5.5, 1, False, 65,
        -5.0, 40, (16, 30), (6.5, 8.2), DRY_SOILS + ("killi_tinli",), "düşük", False,
        dry_lover=True,
        guide={
            "gunes_konum": "Günde 7–8 saat direkt güneş ister. Kışın −7°C altı sert don olan karasal şehirlerde açık bahçede zarar görür (büyük saksıda kışın korunaklı kapalı terasa alınmalıdır).",
            "toprak_saksi": "Taşlı, kireçli, fakir ama iyi drene olan topraklara bayılır; su biriken ağır kilden nefret eder.",
            "ekim_dikim": "İlkbaharda drenajlı çukura (Gemlik/Ayvalık) dikin.",
            "sulama": "Kuraklığa çok dayanıklıdır; yazın 10–15 günde bir derin sulama tane iriliğini ve yağını artırır.",
            "gubreleme": "Kış sonu olgun kompost ve az bor/potasyum desteği verin.",
            "budama_bakim": "Mart–Nisan'da tacın ortasını güneş alacak şekilde havalandırma budaması yapın.",
            "hastalik_zararli": "Halkalı leke için sonbahar-ilkbahar bordo bulamacı; zeytin sineği için feromon/besi tuzağı.",
            "hasat_ciceklenme": "Ekim–Aralık arası yeşil veya siyah olgunlukta elle sıyırarak hasat edin.",
        },
    ),
    "Kayısı": _mk(
        "Meyve & Çalı", "full", ("full",), 5.5, 1, False, 60,
        -18.0, 36, (14, 27), (6.5, 7.8), ("tinli", "kumlu_tinli", "siltli_tinli", "kirecli", "terra_rossa"), "düşük-orta", False,
        guide={
            "gunes_konum": "Tam güneş ister; erken çiçek açtığı için bahçenin çukur don biriken alt köşesine değil, hava akışı olan üst kısmına dikin.",
            "toprak_saksi": "Süzek, derin tınlı veya hafif kireçli toprak idealdir; ağır ıslak kilde zamklanma yapar.",
            "ekim_dikim": "Sonbahar–erken ilkbaharda 5–6 m² alan bırakarak dikin.",
            "sulama": "Çekirdek sertleşmesi ve meyve irileşme döneminde 10 günde bir derin sulayın; aşırı su aromayı düşürür.",
            "gubreleme": "Sonbaharda olgun kompost ve az potasyum yeterlidir.",
            "budama_bakim": "Kış sonu kuru ve birbirine sürten dalları temizleyin; monilya kuruyan uçları 15 cm geriden kesin.",
            "hastalik_zararli": "Çiçek monilyasına karşı tomurcuk kabarmasında koruyucu bakır uygulaması önemlidir.",
            "hasat_ciceklenme": "Haziran–Temmuz'da rengi sararıp hafif yumuşadığında toplayın.",
        },
    ),

    # ===================== ÇİÇEK & SÜS BİTKİLERİ (16) =====================
    "Gül": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.65, 2, True, 35,
        -18.0, 36, (14, 26), (6.0, 7.2), BROAD_SOILS + ("agir_killi",), "orta", False,
        guide={
            "gunes_konum": "Bol ve kokulu çiçek için günde en az 6 saat direkt sabah-öğle güneşi ve iyi hava sirkülasyonu ister.",
            "toprak_saksi": "Killi-tınlı, besince zengin ve drenajlı toprakları çok sever. Saksıda en az 35–40 cm derinlik şarttır (kazık köklüdür).",
            "ekim_dikim": "Sonbahar veya erken ilkbaharda 60–70 cm aralıkla dikin; aşı noktası toprak seviyesinde veya soğuk bölgede 3 cm altında olsun.",
            "sulama": "Haftada 2–3 kez sabah yalnızca kök dibine verin! Yaprakları akşam ıslatmak karaleke ve külleme hastalığını doğrudan başlatır.",
            "gubreleme": "İlkbaharda olgun yanmış gübre/kompost + çiçek döneminde ayda bir gül besini veya muz kabuğu/kemik unu takviyesi yapın.",
            "budama_bakim": "Şubat–Mart'ta gözler kabarınca dışa bakan 4–5 göz üzerinden 45° açıyla budayın; yazın solmuş çiçekleri 5 yapraklı boğum üstünden keserek yeni tomurcuk tetikleyin.",
            "hastalik_zararli": "Dibine Lavanta veya Sarımsak dikmek yaprak bitini doğal olarak azaltır! Yaprak bitinde arap sabunu+neem, küllemede kükürt kullanın.",
            "hasat_ciceklenme": "Mayıs'tan Kasım sonuna kadar aralıklarla sürekli çiçek açar.",
        },
    ),
    "Lavanta": _mk(
        "Çiçek & Süs", "full", ("full",), 0.45, 3, True, 28,
        -18.0, 39, (14, 29), (6.8, 8.2), DRY_SOILS, "düşük", False,
        dry_lover=True,
        guide={
            "gunes_konum": "Günde en az 6–8 saat kavurucu güneşi ve esintiyi sever; gölgede dalları uzayıp cılızlaşır ve çiçek açmaz.",
            "toprak_saksi": "EN KRİTİK KURAL: Mükemmel drenaj ve kireçli/kumlu/taşlı toprak ister! Ağır killi ve sık sulanan sebze yataklarında kökü kesinlikle çürür; saksıda %40 perlit/pomza karıştırın.",
            "ekim_dikim": "İlkbahar veya sonbaharda 50–60 cm aralıkla dikin; kök boğazı çevresine beyaz çakıl taşı sermek hem nemi önler hem ışığı yansıtır.",
            "sulama": "İlk ay tutunana kadar haftada 2 kez; tutunduktan sonra yazın bile 7–10 günde bir az su yeterlidir. Az su = yoğun uçucu yağ!",
            "gubreleme": "Gübre sevmez! Aşırı gübre sadece yeşil yaprak üretir, çiçek ve kokuyu azaltır.",
            "budama_bakim": "Çiçeklenme bitince (Ağustos) yeşil sürgünlerin 1/3'ünü kubbe şeklinde budayın; asla alttaki odunsu kuru gövdeye kadar kesmeyin (yeniden sürgün vermez).",
            "hastalik_zararli": "Arı ve kelebekleri bahçeye çeker, sivrisinek ve yaprak bitini kovar; Gül ve Meyve ağaçları için harika komşudur.",
            "hasat_ciceklenme": "Haziran–Temmuz'da başakların yarısı açtığında sabah güneşle kesip gölgede baş aşağı kurutun.",
        },
    ),
    "Lale": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.05, 12, True, 20,
        -20.0, 35, (10, 20), (6.2, 7.5), ("kumlu", "kumlu_tinli", "tinli", "siltli_tinli", "humuslu"), "düşük-orta", False,
        guide={
            "gunes_konum": "İlkbaharda günde 5–6 saat güneş ister; kış soğuklaması şarttır (kışı çok ılık geçen sahillerde soğanları ekimden önce 6 hafta buzdolabı sebzeliğinde soğutun).",
            "toprak_saksi": "Su birikmeyen, süzek kumlu-tınlı toprak şarttır; ıslak killi toprakta soğan çürür.",
            "ekim_dikim": "Ekim–Kasım aylarında soğan yüksekliğinin 2.5–3 katı (yaklaşık 12–15 cm) derine, 10 cm aralıkla sivri ucu yukarı gelecek şekilde dikin.",
            "sulama": "Dikimde can suyu; ilkbaharda toprak kurudukça hafif sulayın. Yapraklar kuruyunca yazın sulamayın (dinlenme dönemi).",
            "gubreleme": "Dikimde az kemik unu veya olgun kompost soğanı güçlendirir.",
            "budama_bakim": "Çiçek solunca tohum kapsülünü kesin ama yeşil yaprakları KESİNLİKLE kendi kendine sararıp kuruyana kadar kesmeyin (gelecek yılın soğanını o yapraklar besler).",
            "hastalik_zararli": "Fare/köstebek varsa soğan sepeti içinde dikin.",
            "hasat_ciceklenme": "Mart sonu – Mayıs başında 2–3 hafta boyunca göz alıcı çiçek açar.",
        },
    ),
    "Sardunya": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.25, 4, True, 22,
        0.0, 38, (16, 29), (6.0, 7.5), BROAD_SOILS + ("kirecli", "kumlu"), "düşük-orta", False,
        guide={
            "gunes_konum": "Günde 5–7 saat bol güneş ister (yarı gölgede yaşar ama çiçekleri azalır). Kışın −1°C altına düşen yerlerde donar; saksıda aydınlık kapalı balkona alın.",
            "toprak_saksi": "Hava alan gevşek saksı/bahçe toprağı (%60 torf/bahçe + %25 kompost + %15 perlit); saksı çok büyük olmamalı (hafif dar saksıda daha çok çiçek açar).",
            "ekim_dikim": "İlkbaharda 30 cm aralıkla dikin; kırılan dalları bile nemli toprağa saplayarak kolayca çoğaltabilirsiniz.",
            "sulama": "Toprağın üst 3 cm'i kurudukça sulayın; aşırı su kök ve gövde kararmasına yol açar.",
            "gubreleme": "Nisan–Eylül arası 15 günde bir fosfor-potasyum ağırlıklı çiçekli bitki besini verin.",
            "budama_bakim": "Solan çiçek saplarını dibinden kırın; ilkbahar başında uzamış cılız dalları 1/3 kısaltarak gürleştirin.",
            "hastalik_zararli": "Sardunya kelebeği kurtçuğuna karşı dallarda delik/kararma kontrolü yapıp gerekirse Bt veya neem yağı uygulayın.",
            "hasat_ciceklenme": "Nisan'dan ilk kış donuna kadar kesintisiz çiçeklenir.",
        },
    ),
    "Ortanca": _mk(
        "Çiçek & Süs", "shade", ("partial", "shade"), 1.0, 2, True, 38,
        -14.0, 31, (14, 24), (5.0, 6.2), ACID_SOILS, "yüksek", False,
        acid_lover=True,
        guide={
            "gunes_konum": "GÖLGE VE YARI GÖLGE KRALİÇESİDİR! Sabah 2–3 saat hafif güneş + öğleden sonra kesinlikle gölge ister. Yakıcı öğle güneşinde yaprakları ve çiçekleri hemen yanar.",
            "toprak_saksi": "Humuslu, nem tutan ve ASİDİK toprak ister! Renk sırrı: pH 5.2–5.5 (asidik + alüminyum sülfat) = MAVİ çiçek; pH 6.5+ (alkali) = PEMBE çiçek açar. Kireçli bahçede büyük saksıda asidik torfla yetiştirin.",
            "ekim_dikim": "İlkbahar veya sonbaharda 90 cm aralıkla dikin; kök çevresine 6 cm çam kabuğu malçı serin.",
            "sulama": "Adı 'Hydrangea' (su küpü) demektir! Yazın neredeyse her gün sabah derin sulayın; susayınca yaprakları hemen boynunu büker.",
            "gubreleme": "İlkbahar ve yaz başında asit seven bitki gübresi + demir şelatı verin.",
            "budama_bakim": "Çoğu klasik ortanca geçen yılın dallarında çiçek açar! Kışın dipten kesmeyin; sadece yaz sonu solmuş çiçek başlarını bir alt gözün üstünden alın.",
            "hastalik_zararli": "Yaprak sararması kireçli su/yüksek pH belirtisidir; yağmur suyu ve şelatlı demir ile düzelir.",
            "hasat_ciceklenme": "Haziran–Eylül arası dev çiçek topları açar; sonbaharda pastel tonlara dönüp kurutmalık olarak da saklanabilir.",
        },
    ),
    "Menekşe": _mk(
        "Çiçek & Süs", "partial", ("full", "partial", "shade"), 0.08, 8, True, 15,
        -12.0, 27, (8, 20), (5.8, 7.0), ALL_GOOD, "orta", False,
        guide={
            "gunes_konum": "Serin havalarda tam güneş veya yarı gölge, ılık günlerde gölge sever! Kışın bile çiçek açarak bahçeyi renklendiren nadir çiçeklerdendir.",
            "toprak_saksi": "Humuslu, gevşek, nem tutan bahçe toprağı veya 15 cm balkon saksısı idealdir.",
            "ekim_dikim": "Eylül–Kasım veya Mart'ta 15–20 cm aralıkla dikin; ağaç altları ve bordür kenarları için kusursuzdur.",
            "sulama": "Toprağı hafif nemli tutun (2–3 günde bir); yaz sıcağında mutlaka gölgeye çekin.",
            "gubreleme": "Ayda bir hafif organik sıvı çiçek besini çiçek sayısını ikiye katlar.",
            "budama_bakim": "Solmuş çiçekleri sapıyla birlikte koparmak (deadheading) bitkinin tohum yapıp durmasını engeller.",
            "hastalik_zararli": "Sümüklüböcek ve yaprak bitine karşı yaprak altlarını kontrol edin.",
            "hasat_ciceklenme": "Sonbahardan ilkbahar sonuna kadar (ılıman bölgelerde tüm kış) kesintisiz çiçek açar.",
        },
    ),
    "Yasemin": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 1.0, 1, True, 40,
        -5.0, 38, (16, 29), (6.0, 7.5), BROAD_SOILS, "orta", False,
        tall_trellis=True,
        guide={
            "gunes_konum": "Günde 5–7 saat güneş ve rüzgarsız duvar/çardak önü ister. Sert karasal kışlarda (−8°C altı) soğuğa dayanıklı Yıldız Yasemin (Trachelospermum) veya saksıda kış koruma tercih edin.",
            "toprak_saksi": "Drenajlı, humuslu tınlı toprak; saksıda en az 35–40 cm derinlik ve tırmanma kafesi gerekir.",
            "ekim_dikim": "İlkbaharda çit veya pergola dibine dikip sürgünleri yumuşak iple yönlendirin.",
            "sulama": "Yazın haftada 3 kez düzenli sulayın; kışın toprağı hafif kuru bırakın.",
            "gubreleme": "İlkbahar ve yaz başında potasyumca zengin çiçekli bitki besini + kompost verin.",
            "budama_bakim": "Çiçeklenme bitince taşan ve karışan dalları şekillendirerek budayın.",
            "hastalik_zararli": "Yaprak biti ve kırmızı örümceğe karşı sıcak günlerde akşam serinliğinde neem yağı uygulayın.",
            "hasat_ciceklenme": "Mayıs–Eylül arası özellikle akşamları tüm bahçeyi saran yoğun parfüm kokulu beyaz çiçekler açar.",
        },
    ),
    "Karanfil": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.14, 6, True, 20,
        -15.0, 34, (13, 25), (6.5, 7.8), BROAD_SOILS + ("kirecli", "kumlu"), "düşük-orta", False,
        guide={
            "gunes_konum": "Günde 5–6 saat güneş ve esintili konum ister; kireçli topraklara en iyi dayanan bahçe çiçeklerinden biridir.",
            "toprak_saksi": "Hafif alkali (pH 6.5–7.8) ve kesinlikle iyi drene olan toprak ister; kök boğazında su birikirse çürür.",
            "ekim_dikim": "İlkbahar veya sonbaharda 20–25 cm aralıkla dikin; kök boğazını gömmeyin.",
            "sulama": "Toprak kurudukça haftada 2 kez dibinden sulayın; yaprakları ıslatmayın.",
            "gubreleme": "Çiçek döneminde 3 haftada bir dengeli çiçek gübresi verin.",
            "budama_bakim": "Solmuş çiçek saplarını dipten kesin; böylece sonbaharda 2. kez yeniden çiçeklenir.",
            "hastalik_zararli": "Kırmızı örümcek ve pas hastalığına karşı havadar aralık bırakın.",
            "hasat_ciceklenme": "Mayıs–Eylül arası mis kokulu kesme çiçek olarak vazoda 10–14 gün dayanır.",
        },
    ),
    "Krizantem": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.30, 4, True, 25,
        -16.0, 35, (14, 26), (6.0, 7.4), BROAD_SOILS + ("agir_killi",), "orta", False,
        guide={
            "gunes_konum": "Günde 5–6 saat güneş sever; diğer tüm çiçeklerin bittiği sonbahar aylarında (Ekim–Kasım) bahçeyi renklendirir.",
            "toprak_saksi": "Besince zengin, drenajlı bahçe toprağı; 25 cm saksılarda çok gür top form oluşturur.",
            "ekim_dikim": "İlkbaharda 35–40 cm aralıkla dikin ki sonbahara kadar güçlü kök kursun.",
            "sulama": "Yazın haftada 3 kez kök dibinden sulayın; üstten sulamak mantar yapar.",
            "gubreleme": "Yaz boyunca ayda bir kompost çayı veya çiçek besini; tomurcuklar renklenince gübreyi kesin.",
            "budama_bakim": "Mayıs ve Haziran'da sürgün uçlarını 2–3 cm çimdiklerseniz (uç alma) bitki 3 kat daha fazla dallanıp dev çiçek topu olur!",
            "hastalik_zararli": "Doğal piretrin içerdiği için birçok zararlıyı kovar; yaprak bitine karşı arap sabunu yeterlidir.",
            "hasat_ciceklenme": "Eylül sonu – Aralık başına kadar (ilk sert dona kadar) muhteşem çiçek açar.",
        },
    ),
    "Kadife Çiçeği": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.12, 8, True, 16,
        -20.0, 38, (16, 30), (6.0, 7.6), BROAD_SOILS + ("kumlu", "kirecli"), "düşük-orta", True,
        guide={
            "gunes_konum": "Günde 5–7 saat güneş sever; sebze bahçesinin 'doğal koruma kalkanı'dır! Domates, Biber ve Patlıcan aralarına mutlaka serpiştirin.",
            "toprak_saksi": "Hiç seçici değildir; fakir toprakta bile bolca çiçek açar (aşırı gübreli toprakta yaprak artar, çiçek azalır).",
            "ekim_dikim": "Don geçince tohum veya fideyi 20–25 cm aralıkla dikin; 5–7 günde çimlenir.",
            "sulama": "Haftada 2–3 kez kök dibinden; aşırı nem yaprak küfü yapabilir.",
            "gubreleme": "Ekstra gübre istemez; bahçe toprağındaki mevcut besin yeterlidir.",
            "budama_bakim": "Solan çiçekleri kopardıkça sonbahar donuna kadar durmaksızın yeni çiçek üretir; son çiçeklerden tohum alıp ertesi yıl ücretsiz ekin.",
            "hastalik_zararli": "Köklerinden salgıladığı alfa-tertienil maddesi topraktaki zararlı nematodları doğal olarak yok eder; kokusu beyazsineği uzaklaştırır.",
            "hasat_ciceklenme": "Mayıs'tan Kasım'a kadar kesintisiz turuncu/sarı çiçek açar.",
        },
    ),
    "Begonya": _mk(
        "Çiçek & Süs", "shade", ("partial", "shade"), 0.14, 6, True, 18,
        2.0, 31, (16, 25), (5.8, 6.8), ALL_GOOD, "orta", True,
        guide={
            "gunes_konum": "GÖLGE VE KUZEY CEPHE DOSTUDUR! Günde 1–3 saat yumuşak sabah ışığı veya aydınlık gölge idealdir; direkt öğle güneşinde yaprakları kavrulur.",
            "toprak_saksi": "Hafif, torflu, bol perlitli gevşek toprak; 18 cm drenajlı saksılarda çok şık durur.",
            "ekim_dikim": "Gece sıcaklığı 12°C üstüne çıkınca 20 cm aralıkla dikin.",
            "sulama": "Toprağın üst 2 cm'i kuruduğunda dibinden sulayın; yapraklara su püskürtmeyin (külleme ve lekelenme yapar).",
            "gubreleme": "Yazın 2 haftada bir yarı doz sıvı çiçek besini verin.",
            "budama_bakim": "Solmuş çiçek ve sararmış yaprakları temizleyin; yumrulu türlerde sonbaharda yumruyu söküp serin kuru yerde saklayın.",
            "hastalik_zararli": "Aşırı sulamaya bağlı kök çürüklüğü en büyük risktir; drenaj deliklerini açık tutun.",
            "hasat_ciceklenme": "Mayıs–Ekim arası gölge alanlarda kesintisiz renk verir.",
        },
    ),
    "Petunya": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.20, 5, True, 20,
        -20.0, 36, (16, 28), (5.8, 7.0), ALL_GOOD, "orta-yüksek", True,
        guide={
            "gunes_konum": "Günde en az 6 saat direkt güneş ister; balkon korkulukları ve asma saksılarda çağlayan gibi sarkar.",
            "toprak_saksi": "Hafif asidik, gevşek ve bol organik maddeli torf+perlit karışımı; 20 cm derin saksılar idealdir.",
            "ekim_dikim": "Don geçince 25–30 cm aralıkla dikin.",
            "sulama": "Yaz sıcaklarında her sabah bolca sulayın (saksı kurursa hemen pörsür); yaprak yerine toprağa dökün.",
            "gubreleme": "Çok iştahlıdır! 10 günde bir çiçekli bitki sıvı gübresi + ayda bir demir şelatı vermezseniz yaprakları sararır.",
            "budama_bakim": "Temmuz ortasında uzayıp ortası açılan dalları yarı yarıya budayıp besin verin; 2 haftada yeniden patlar.",
            "hastalik_zararli": "Yaprak biti ve tütün kurduna karşı haftalık kontrol yapın.",
            "hasat_ciceklenme": "Nisan sonundan Kasım'a kadar en yoğun çiçek veren mevsimliktir.",
        },
    ),
    "Sümbül": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.05, 10, True, 18,
        -18.0, 35, (10, 20), (6.2, 7.5), ("kumlu", "kumlu_tinli", "tinli", "humuslu"), "düşük-orta", False,
        guide={
            "gunes_konum": "Günde 4–6 saat güneş sever; yoğun parfüm kokusuyla bahçe girişlerine veya pencere önü saksılarına çok yakışır.",
            "toprak_saksi": "Süzek, su tutmayan hafif toprak şarttır; 18 cm derin saksılarda grup halinde dikildiğinde harika görünür.",
            "ekim_dikim": "Ekim–Kasım'da 10–12 cm derine, 10 cm aralıkla dikin (soğanı eldivenle tutun, kabuğu cildi hafif kaşındırabilir).",
            "sulama": "İlkbahar büyüme döneminde haftada 1–2 kez hafif sulayın; yaz uykusunda kuru bırakın.",
            "gubreleme": "Dikimde ince kompost yeterlidir.",
            "budama_bakim": "Çiçek geçince sapını kesin ama yeşil yapraklar tamamen sararana kadar dokunmayın.",
            "hastalik_zararli": "Su birikmedikçe neredeyse hiç hastalanmaz.",
            "hasat_ciceklenme": "Mart–Nisan'da 2–3 hafta boyunca yoğun kokulu çiçek açar.",
        },
    ),
    "Nergis": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.06, 10, True, 20,
        -18.0, 36, (10, 21), (6.0, 7.5), BROAD_SOILS + ("kumlu",), "düşük-orta", False,
        guide={
            "gunes_konum": "Tam güneş veya yaprak döken ağaçların altı (ilkbaharda ağaç yapraksızken güneşi alır, yazın gölgede uyur) mükemmeldir.",
            "toprak_saksi": "Drenajı iyi bahçe toprağı; çok yıllıktır ve her yıl soğanları kendiliğinden çoğalarak kümelenir.",
            "ekim_dikim": "Eylül–Kasım'da 12–15 cm derine, 10–12 cm aralıkla dikin.",
            "sulama": "Kış-ilkbahar yağışları genelde yeterlidir; kurak baharda haftada 1 sulama yapın.",
            "gubreleme": "İlkbahar başında ince kompost yeterlidir.",
            "budama_bakim": "Çiçek sonrası yaprakları en az 6 hafta kesmeyin ki soğanlar bölünüp çoğalsın.",
            "hastalik_zararli": "Doğal alkaloit içerdiği için fare, köstebek ve böcekler nergis soğanına dokunmaz!",
            "hasat_ciceklenme": "Şubat–Nisan arası erken baharın en kokulu müjdecisidir.",
        },
    ),
    "Küpe Çiçeği": _mk(
        "Çiçek & Süs", "shade", ("partial", "shade"), 0.25, 3, True, 24,
        2.0, 29, (14, 23), (5.8, 6.8), ALL_GOOD, "yüksek", False,
        guide={
            "gunes_konum": "SERİN GÖLGE VE KUZEY BALKON ÇİÇEĞİDİR! Günde 1–3 saat sabah güneşi + tam gün gölge ister. 30°C üstü direkt güneşte tomurcuklarını döker.",
            "toprak_saksi": "Humuslu, torflu, nem tutan ama suyu süzen saksı karışımı; asma saksılarda dans eden küpe formunda çiçekleriyle benzersizdir.",
            "ekim_dikim": "İlkbaharda gölge bir noktaya dikin; kışın don olan yerde aydınlık serin iç mekana alın.",
            "sulama": "Yazın toprağını asla tam kurutmayın; günaşırı sabah serinliğinde sulayın ve sıcak günlerde etrafını nemlendirin.",
            "gubreleme": "İlkbahar–yaz 2 haftada bir dengeli sıvı çiçek besini verin.",
            "budama_bakim": "İlkbahar başında dalları kısaltmak bol çiçekli kompakt form sağlar; solmuş meyve kapsüllerini koparın.",
            "hastalik_zararli": "Beyazsinek küpe çiçeğini sever; sarı yapışkan tuzak ve neem yağı ile kolayca kontrol edilir.",
            "hasat_ciceklenme": "Mayıs–Ekim arası gölge alanların en zarif sarkan çiçeğidir.",
        },
    ),
    "Akşam Sefası": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.35, 3, True, 25,
        -20.0, 39, (16, 30), (6.0, 7.8), BROAD_SOILS + ("kumlu", "kirecli"), "düşük-orta", True,
        guide={
            "gunes_konum": "Günde 5–7 saat sıcak güneşi sever; adını çiçeklerini öğleden sonra 16:00'dan itibaren açıp tüm akşam mis gibi kokutmasından alır.",
            "toprak_saksi": "Toprak seçmez, sıcaklığa ve kuraklığa çok dayanıklıdır.",
            "ekim_dikim": "İlkbaharda siyah iri tohumlarını 1 gece ılık suda bekletip 2 cm derine, 40 cm aralıkla ekin.",
            "sulama": "Haftada 2 kez orta düzey sulama yeterlidir.",
            "gubreleme": "Ekstra gübre istemez; yılda 1 kez hafif kompost fazlasıyla yeter.",
            "budama_bakim": "Kendiliğinden tohum döküp ertesi yıl tekrar çıkar; istenmeyen filizleri kolayca temizleyebilirsiniz.",
            "hastalik_zararli": "Zararlı ve hastalıklara karşı olağanüstü dirençlidir.",
            "hasat_ciceklenme": "Haziran'dan Ekim sonuna kadar aynı dalda sarı, pembe, beyaz alacalı çiçekler açar.",
        },
    ),

    # ===================== MUTFAK & AROMATİK OTLAR (9) =====================
    "Fesleğen": _mk(
        "Aromatik Ot", "full", ("full", "partial"), 0.12, 4, True, 18,
        -20.0, 36, (18, 29), (6.0, 7.2), ALL_GOOD + ("killi_tinli",), "orta-yüksek", True,
        guide={
            "gunes_konum": "Günde 5–6 saat güneş ve rüzgarsız ılık konum ister; soğuğa (+8°C altı) çok hassastır. Domatesin en iyi kardeş bitkisidir!",
            "toprak_saksi": "Humuslu, gevşek ve nemli toprak; 18 cm saksıda mutfak penceresinde bile yetişir.",
            "ekim_dikim": "Gece sıcaklığı 13°C olunca 20–25 cm aralıkla dikin; tohumu ışığa ihtiyaç duyar, üzerini sadece 2 mm ince torfla örtün.",
            "sulama": "Yazın günaşırı sabah dibinden sulayın; yapraklara soğuk su dökmeyin.",
            "gubreleme": "Ekimde kompost + ayda bir hafif sıvı organik besin (aşırı azot kokusunu seyreltir).",
            "budama_bakim": "EN ÖNEMLİ SIR: Bitki 15 cm olunca üstten 2. yaprak boğumunun hemen üzerinden uç alın ve çiçek tomurcuklarını çıkar çıkmaz koparın — böylece çalı gibi gürleşir ve ömrü 3 kat uzar!",
            "hastalik_zararli": "Domatesin aromasını artırır, sivrisinek ve beyazsineği kovar.",
            "hasat_ciceklenme": "Dikimden 30 gün sonra başlayıp sonbahara kadar yaprak hasadı yapılır.",
        },
    ),
    "Nane": _mk(
        "Aromatik Ot", "partial", ("full", "partial", "shade"), 0.25, 2, True, 22,
        -20.0, 34, (12, 26), (6.0, 7.5), BROAD_SOILS + ("agir_killi",), "yüksek", False,
        invasive_root=True,
        guide={
            "gunes_konum": "Yarı gölge ve serin nemli köşeleri çok sever (günde 2–5 saat güneş idealdir); su musluğu yakınlarında harika gelişir.",
            "toprak_saksi": "KRİTİK UYARI: Nane istilacı yeraltı rizom kökleriyle 1 sezonda tüm bahçeyi ele geçirip diğer bitkileri boğar! Mutlaka ayrı bir saksıda veya tabanı kesilip kenarı 5 cm dışarıda bırakılarak toprağa gömülmüş bariyer saksıda yetiştirin.",
            "ekim_dikim": "İlkbahar veya sonbaharda köklü fide veya suda köklendirilmiş dal çeliği ile dikin.",
            "sulama": "Nem sever; yazın 2 günde bir düzenli sulayın.",
            "gubreleme": "İlkbaharda taze kompost serpmek yeterlidir.",
            "budama_bakim": "Sık sık üst sürgünlerden keserek tüketin; çiçeklenmeye başlarsa yarıdan biçin, 2 haftada taptaze sürer.",
            "hastalik_zararli": "Kokusuyla karınca ve fareleri uzaklaştırır; pas görülürse dipten biçip hastalıklı yaprakları atın.",
            "hasat_ciceklenme": "İlkbahardan sonbahara kadar kesintisiz taze ve kurutmalık hasat verir.",
        },
    ),
    "Biberiye": _mk(
        "Aromatik Ot", "full", ("full",), 0.50, 2, True, 28,
        -10.0, 39, (15, 30), (6.5, 8.0), DRY_SOILS, "düşük", False,
        dry_lover=True,
        guide={
            "gunes_konum": "Günde 6–8 saat direkt güneş ve iyi hava akışı ister; dört mevsim yeşil kalan çalı formunda aromatik bitkidir.",
            "toprak_saksi": "Kumlu, taşlı, kireçli ve çok iyi drene olan toprak ister! Kökü suda kalırsa hemen çürür; saksıda %35 perlit/pomza şarttır.",
            "ekim_dikim": "İlkbaharda 55 cm aralıkla dikin; sert karasal (-12°C altı) yerlerde rüzgarsız güney duvar dibini seçin veya saksıda koruyun.",
            "sulama": "Toprak tamamen kurumadan sulamayın (yazın haftada 1–2 kez az su).",
            "gubreleme": "Gübre istemez; fakir toprakta uçucu yağı ve kokusu çok daha keskindir.",
            "budama_bakim": "Çiçeklenme sonrası taze uçları hafif kısaltın; odunsu kalın gövdeye inmeden şekil verin.",
            "hastalik_zararli": "Havuç sineği ve lahana kelebeğini kovar; neredeyse hiç zararlısı yoktur.",
            "hasat_ciceklenme": "Yıl boyu taze sürgün uçlarından makasla kesilerek kullanılır.",
        },
    ),
    "Kekik": _mk(
        "Aromatik Ot", "full", ("full",), 0.25, 3, True, 18,
        -18.0, 39, (14, 29), (6.5, 8.2), DRY_SOILS, "düşük", False,
        dry_lover=True,
        guide={
            "gunes_konum": "Günde 6+ saat direkt güneş ister; taşlı bahçe kenarları, kaya bahçeleri ve güneşli balkonlar için kusursuzdur.",
            "toprak_saksi": "Taşlı, kumlu, kireçli, fakir ve süzek toprak sever; nemli ağır killi toprağı sevmez.",
            "ekim_dikim": "İlkbaharda 30 cm aralıkla dikin; sığ 18 cm saksılarda bile yıllarca yaşar.",
            "sulama": "Kuraklığa çok dayanıklıdır; yazın haftada 1–2 kez az sulama yeterlidir.",
            "gubreleme": "Gübre vermeyin; gereksiz gübre aromasını zayıflatır.",
            "budama_bakim": "Çiçeklenme bitince 1/3 oranında budayın ki odunlaşmasın.",
            "hastalik_zararli": "Doğal timol yağı sayesinde zararlılara çok dirençlidir; arıları bahçeye çeker.",
            "hasat_ciceklenme": "Çiçek tomurcukları tam açmadan sabah kesilip gölgede kurutulursa aroması zirvededir.",
        },
    ),
    "Maydanoz": _mk(
        "Aromatik Ot", "partial", ("full", "partial", "shade"), 0.12, 6, True, 20,
        -15.0, 32, (12, 24), (6.0, 7.2), ALL_GOOD + ("killi_tinli",), "orta-yüksek", False,
        guide={
            "gunes_konum": "Günde 3–5 saat güneş veya yarı gölgede en körpe ve koyu yeşil yapraklarını verir; çok yakıcı güneşte sararır.",
            "toprak_saksi": "Kazık köklüdür; en az 20 cm derin saksıda humuslu, nem tutan toprakta yetişir.",
            "ekim_dikim": "Çimlenme sırrı: Tohumları ekimden önce 24 saat ılık suda bekletin (çimlenme süresi 21 günden 10 güne iner); 0.5 cm derine ekin.",
            "sulama": "Toprağı sürekli hafif nemli tutun (2–3 günde bir).",
            "gubreleme": "Ekimde kompost + her 2 biçimde bir hafif solucan gübresi şerbeti verin.",
            "budama_bakim": "Her zaman en dış sapları tabandan kesin; orta göbek sürekli yeni yaprak verir.",
            "hastalik_zararli": "Çiçek açıp tohuma kaçan 2. yıl dallarını kesin; zararlardan oldukça az etkilenir.",
            "hasat_ciceklenme": "60–75 günde ilk hasat başlar, 1.5 yıl boyunca sürekli toplanır.",
        },
    ),
    "Dereotu": _mk(
        "Aromatik Ot", "full", ("full", "partial"), 0.10, 8, True, 22,
        -20.0, 31, (13, 24), (6.0, 7.2), ALL_GOOD + ("kumlu",), "orta", True,
        guide={
            "gunes_konum": "Günde 5–6 saat güneş ve rüzgarsız konum ister; yaz sıcağında yarı gölgede daha geç tohuma kalkar.",
            "toprak_saksi": "Derin kazık kökü vardır; doğrudan yerine tohum olarak ekin (fide şaşırtmayı sevmez).",
            "ekim_dikim": "İlkbahar ve sonbaharda 0.5 cm derine ekin; sürekli taze dereotu için 3 haftada bir küçük bir şerit daha ekin.",
            "sulama": "Haftada 2–3 kez düzenli sulayın; susuz kalırsa hemen çiçek açar.",
            "gubreleme": "İnce olgun kompost yeterlidir.",
            "budama_bakim": "Uç yaprakları makasla kırparak toplayın; Havuç ile yan yana ekmeyin (çapraz etkiler).",
            "hastalik_zararli": "Çiçekleri uğur böceği ve faydalı arıları bahçeye çekerek yaprak bitlerini doğal olarak yok eder!",
            "hasat_ciceklenme": "35–45 günde taze yaprak hasadı yapılır.",
        },
    ),
    "Adaçayı": _mk(
        "Aromatik Ot", "full", ("full",), 0.45, 2, True, 25,
        -15.0, 38, (14, 28), (6.5, 7.8), DRY_SOILS, "düşük", False,
        dry_lover=True,
        guide={
            "gunes_konum": "Günde 6+ saat direkt güneş ve kuru esintili yerleri sever; gölge ve aşırı nemde külleme olur.",
            "toprak_saksi": "Kumlu, kireçli, taşlı ve drenajı güçlü toprak; saksıda bol perlit ekleyin.",
            "ekim_dikim": "İlkbaharda 45–50 cm aralıkla dikin; çok yıllık çalı formundadır.",
            "sulama": "Toprak tamamen kuruyunca haftada 1–2 kez az su verin; yaprakları ıslatmayın.",
            "gubreleme": "Gübre gerektirmez; yılda bir ince kompost yeterlidir.",
            "budama_bakim": "İlkbaharda odunsu gövdeye inmeden 1/3 budama yaparak gençleştirin.",
            "hastalik_zararli": "Brokoli/lahana zararlılarını kovar; güçlü doğal aroması böcekleri uzak tutar.",
            "hasat_ciceklenme": "Çiçeklenmeden hemen önce sabah yaprakları toplanıp gölgede kurutulur.",
        },
    ),
    "Melisa": _mk(
        "Aromatik Ot", "partial", ("full", "partial", "shade"), 0.30, 2, True, 25,
        -18.0, 34, (13, 26), (6.0, 7.4), ALL_GOOD + ("killi_tinli",), "orta", False,
        guide={
            "gunes_konum": "Limon kokulu yapraklarıyla yarı gölgede (3–5 saat güneş) harika yetişir; gölge bahçelerin favori bitki çayıdır.",
            "toprak_saksi": "Nemli, humuslu bahçe toprağı; 25 cm saksıda da çok verimlidir (kendi tohumuyla yayılabilir, çiçek açmadan budayın).",
            "ekim_dikim": "İlkbaharda 35–40 cm aralıkla dikin.",
            "sulama": "Haftada 2–3 kez toprağı nemli tutacak şekilde sulayın.",
            "gubreleme": "İlkbaharda olgun kompost yeterlidir.",
            "budama_bakim": "Çiçek açmadan önce biçerseniz hem aroması daha yoğun olur hem sezonda 3 kez taze sürgün verir.",
            "hastalik_zararli": "Bal arılarını bahçeye çeker (tozlaşmayı artırır), sivrisinekleri uzaklaştırır.",
            "hasat_ciceklenme": "Mayıs–Eylül arası taze çay veya kurutmalık olarak toplanır.",
        },
    ),
    "Kişniş": _mk(
        "Aromatik Ot", "partial", ("full", "partial"), 0.10, 8, True, 20,
        -20.0, 29, (12, 23), (6.2, 7.4), ALL_GOOD + ("kumlu",), "orta", True,
        guide={
            "gunes_konum": "Serin havalarda güneş, ılık havalarda yarı gölge ister; 28°C üstünde hızla çiçeklenip tohuma kalkar.",
            "toprak_saksi": "Gevşek tınlı/kumlu-tınlı toprak; şaşırtmayı sevmediği için doğrudan yerine ekin.",
            "ekim_dikim": "İlkbahar ve sonbaharda tohumları hafif çatlatıp 1 cm derine ekin.",
            "sulama": "Toprağı düzenli nemli tutun (haftada 2–3 kez).",
            "gubreleme": "Ekimde ince kompost yeterlidir.",
            "budama_bakim": "Dış yapraklardan kesin; çiçeklenirse kurutup baharatlık kişniş tohumu olarak değerlendirebilirsiniz.",
            "hastalik_zararli": "Faydalı avcı böcekleri bahçeye çeker.",
            "hasat_ciceklenme": "35–45 günde yaprak, 90 günde kuru tohum hasadı yapılır.",
        },
    ),

    # ===================== ÖZEL KÜLTÜR / MANTAR (2) =====================
    "Kültür Mantarı": _mk(
        "Özel Kültür (Mantar)", "dark", ("dark",), 0.50, 2, True, 25,
        -30, 45, (14, 20), (6.8, 7.5), ("humuslu",), "yüksek", True,
        indoor_substrate=True,
        guide={
            "gunes_konum": "AÇIK BAHÇE TOPRAĞINDA VE GÜNEŞTE YETİŞMEZ! Mantar fotosentez yapmaz; direkt güneş ve rüzgar miseli kurutup öldürür. 14–20°C sabit sıcaklıkta, %80–85 nemli karanlık/loş kiler, bodrum veya izole hobi çadırı şarttır.",
            "toprak_saksi": "Normal bahçe toprağında yetişmez! Pastörize edilmiş özel kültür mantarı kompostu (fermente saman + at/tavuk gübresi + alçı) ve üzerine 4 cm steril örtü toprağı (torf + kireçtaşı) gereklidir.",
            "ekim_dikim": "Hobi için en hatasız yol: misel sarılı hazır kültür mantarı kompost poşeti/kutu kiti alıp 18–22°C'de 14 gün sarım, ardından örtü toprağı serip 15–17°C şoklama yapmaktır.",
            "sulama": "Doğrudan su dökmeyin! Günde 1–2 kez ince sisleme (fısfıs) ile sadece örtü toprağını nemli ve ortam nemini %80–85 bandında tutun.",
            "gubreleme": "Ekstra gübre verilmez; tüm besin pastörize kompostun içindedir. Hijyen çok önemlidir — eldivenle dokunun.",
            "budama_bakim": "Pin (iğne başı) çıkışı başlayınca karbondioksiti düşürmek için günde 3–4 kez taze serin hava dolaşımı sağlayın; rüzgar cereyanı yapmayın.",
            "hastalik_zararli": "Yeşil küf (Trichoderma) en büyük düşmandır: kirli bahçe toprağı, sinek ve aşırı sıcak (>24°C) anında yeşil küf başlatır.",
            "hasat_ciceklenme": "Örtü toprağından 18–25 gün sonra ilk flaş başlar; 3–4 dalga halinde 10 kg komposttan ~2–2.5 kg taze mantar alınır.",
        },
    ),
    "İstiridye Mantarı": _mk(
        "Özel Kültür (Mantar)", "dark", ("dark",), 0.45, 2, True, 25,
        -30, 45, (15, 23), (6.0, 7.5), ("humuslu",), "yüksek", True,
        indoor_substrate=True,
        guide={
            "gunes_konum": "AÇIK BAHÇE TOPRAĞINDA VE DİREKT GÜNEŞTE YETİŞMEZ! Kuluçka (15–20 gün) tam karanlıkta 22–24°C; meyve verme döneminde ise kitap okunabilecek kadar hafif dolaylı ışık, 15–21°C sıcaklık ve %80–90 nemli kapalı ortam (balkon dolabı / kiler / mini hobi çadırı) gerekir.",
            "toprak_saksi": "Toprakta değil, pastörize edilmiş buğday samanı, pamuk tohumu kabuğu veya kavak/kayın talaşı dolu delikli kompost poşetlerinde (veya aşılanmış kavak kütüğünde) yetişir.",
            "ekim_dikim": "Hobi başlangıcı için hazır misel sarılı 5–10 kg istiridye mantarı kiti alıp raf üzerine yerleştirin ve yanlarından küçük 'X' kesikleri açın.",
            "sulama": "Kompostu sulamayın; ortam havasını ve poşet kesiklerini günde 2–3 kez klorsuz suyla ince fısfıs yaparak %85 nemde tutun.",
            "gubreleme": "Gübre kullanılmaz; temiz içme/dinlendirilmiş su ve temiz hava yeterlidir.",
            "budama_bakim": "İstiridye mantarı meyve verirken oksijen ister; havalandırma yetersizse saplar uzun, şapkalar küçük (trompet gibi) olur.",
            "hastalik_zararli": "Mantar sineği için kapalı alana sarı yapışkan şerit asın; 25°C üstü sıcakta yeşil küf riski hızla artar.",
            "hasat_ciceklenme": "Kesik açıldıktan 7–14 gün sonra şapka kenarları tam düzleşmeden salkım halinde döndürerek koparın; 2–3 flaş verir.",
        },
    ),
    "Şitake Mantarı": _mk(
        "Özel Kültür (Mantar)", "dark", ("dark",), 0.45, 2, True, 25,
        -30, 45, (14, 22), (5.5, 6.8), ("humuslu",), "yüksek", True,
        indoor_substrate=True,
        guide={
            "gunes_konum": "AÇIK GÜNEŞLİ TOPRAKTA YETİŞMEZ! Meşe/kayın kütüğü veya pastörize talaş bloğunda serin, loş ve %80–85 nemli kapalı ortam (kiler veya tam gölge nemli köşe) ister.",
            "toprak_saksi": "Sert ağaç talaşı (meşe/kayın) bloğu veya misel çivili taze meşe kütüğü kullanılır.",
            "ekim_dikim": "Hazır şitake bloğunu 16–20°C nemli kabine yerleştirin; soğuk su şokuyla (12 saat) meyve oluşumu tetiklenir.",
            "sulama": "Bloğu değil ortam havasını günde 2 kez ince fısfısla nemlendirin.",
            "gubreleme": "Gübre kullanılmaz; tüm besin odun talaşındadır.",
            "budama_bakim": "Şapka oluşumunda düzenli taze hava dolaşımı verin.",
            "hastalik_zararli": "Yüksek sıcaklık (>25°C) ve durgun hava küf başlatır.",
            "hasat_ciceklenme": "Şapka kenarları hafif içe kıvrıkken sapından keserek toplayın; 3–4 flaş verir.",
        },
    ),

    # ===================== EK POPÜLER HOBİ TÜRLERİ (SEBZE, MEYVE, ÇİÇEK & SUKULENT) =====================
    "Bamya": _mk(
        "Sebze", "full", ("full",), 0.35, 6, True, 32,
        -20, 40, (22, 33), (6.0, 7.6), BROAD_SOILS + ("kumlu",), "orta", True,
        guide={
            "gunes_konum": "Yaz sıcağına ve günde 7–8 saat yakıcı güneşe bayılır; serin gölgede çiçek açmaz.",
            "toprak_saksi": "Sıcak, drenajlı tınlı toprak veya 15–20 L derin saksı.",
            "ekim_dikim": "Tohumları 1 gece ılık suda bekletip toprak >18°C olunca 30×50 cm aralıkla 2 cm derine ekin.",
            "sulama": "Haftada 2–3 kez kök dibinden düzenli sulayın.",
            "gubreleme": "Ekimde olgun kompost; çiçeklenme sonrası 2 haftada bir organik besin.",
            "budama_bakim": "Alt yaşlı yaprakları hafif temizleyin; toplarken eldiven giyin (ince tüyler kaşındırabilir).",
            "hastalik_zararli": "Yaprak biti ve kırmızı örümceğe karşı neem yağı yeterlidir.",
            "hasat_ciceklenme": "55–65 günde başlar; bamyalar 4–7 cm körpeyken 2 günde bir makasla kesin (büyürse kartlaşır).",
        },
    ),
    "Semizotu": _mk(
        "Sebze", "full", ("full", "partial"), 0.12, 8, True, 16,
        -20, 39, (18, 32), (6.0, 7.8), BROAD_SOILS + ("kumlu", "kirecli"), "düşük-orta", True,
        guide={
            "gunes_konum": "Tam güneş ve sıcak yaz günlerinin en zahmetsiz, omega-3 zengini yeşilliğidir.",
            "toprak_saksi": "Her türlü gevşek toprak ve 15 cm balkon saksısında hızla büyür.",
            "ekim_dikim": "Tohumlar çok küçüktür; yüzeye serpip bastırın, üzerini kapatmayın (çimlenmek için ışık ister).",
            "sulama": "Etli yaprakları su tutar; haftada 2–3 kez hafif sulama yeterlidir.",
            "gubreleme": "Ekstra gübre istemez; ince kompost fazlasıyla yeter.",
            "budama_bakim": "Sürgünleri tabandan 4 cm yukarıdan keserek sezonda 4–5 biçim alın.",
            "hastalik_zararli": "Zararlılara karşı son derece dirençlidir.",
            "hasat_ciceklenme": "30–40 günde hasada gelir.",
        },
    ),
    "Pırasa": _mk(
        "Sebze", "full", ("full", "partial"), 0.12, 10, True, 30,
        -15, 31, (12, 23), (6.2, 7.5), ALL_GOOD + ("killi_tinli",), "orta-yüksek", False,
        guide={
            "gunes_konum": "Günde 5–6 saat güneş sever; kış soğuğuna çok dayanıklı kışlık bahçe sebzesidir.",
            "toprak_saksi": "Derin, humuslu ve taşsız toprak ister; beyaz gövde uzatmak için derin yatak/saksı şarttır.",
            "ekim_dikim": "Haziran–Ağustos'ta kalem kalınlığındaki fideleri 15 cm derin çukurlara 15 cm aralıkla dikin.",
            "sulama": "Haftada 2–3 kez düzenli sulayın.",
            "gubreleme": "Dikimde bol yanmış kompost + 4 hafta sonra organik azot desteği.",
            "budama_bakim": "Büyüdükçe gövde çevresine kademeli toprak yığarak (boğaz doldurma) uzun beyaz sap elde edin.",
            "hastalik_zararli": "Soğan sineği ve pas için havadar aralık bırakın.",
            "hasat_ciceklenme": "Sonbahar sonundan kış boyu ihtiyaç oldukça sökülerek tüketilir.",
        },
    ),
    "Enginar": _mk(
        "Sebze", "full", ("full",), 1.0, 2, False, 50,
        -4.0, 35, (14, 24), (6.5, 7.8), BROAD_SOILS, "orta-yüksek", False,
        guide={
            "gunes_konum": "Günde 6+ saat güneş ve ılıman kış sever (Ege/Akdeniz/Marmara mükemmel; sert −6°C karasal kışta kök üstü kalın samanla örtülmelidir).",
            "toprak_saksi": "Derin, besince zengin tınlı toprak ister; çok yıllıktır (4–5 yıl aynı yerden ürün verir).",
            "ekim_dikim": "Sonbaharda veya erken ilkbaharda 90×90 cm aralıkla dikin.",
            "sulama": "Baş oluşum döneminde haftada 2–3 kez derin sulayın.",
            "gubreleme": "Sonbahar ve ilkbaharda kök çevresine bol olgun kompost serin.",
            "budama_bakim": "Hasat sonrası kuruyan gövdeleri dipten kesin; kökten çıkan fazla dip sürgünlerinden en güçlü 2'sini bırakın.",
            "hastalik_zararli": "Yaprak bitine karşı arap sabunu + neem yağı uygulayın.",
            "hasat_ciceklenme": "Nisan–Haziran arası pullar sıkı ve kapalıyken sapıyla birlikte kesin (açarsa mor dev çiçeğe döner).",
        },
    ),
    "Kuşkonmaz": _mk(
        "Sebze", "full", ("full",), 0.45, 4, False, 45,
        -20, 34, (14, 26), (6.5, 7.6), ("kumlu", "kumlu_tinli", "tinli", "siltli_tinli"), "orta", False,
        guide={
            "gunes_konum": "Günde 6–8 saat tam güneş ister; bir kez kurulunca 15–20 yıl boyunca her bahar taze sürgün veren kalıcı yatak bitkisidir.",
            "toprak_saksi": "Çok iyi drene olan kumlu-tınlı derin toprak şarttır (kışın su birikirse pençe kökler çürür).",
            "ekim_dikim": "Mart–Nisan'da 20 cm derin karıklara 1–2 yaşlı pençe kökleri 40 cm aralıkla dikin.",
            "sulama": "İlk 2 yıl haftada 2 kez düzenli sulayın; yabancı otları elle temizleyin.",
            "gubreleme": "Her kış sonu yatağa 5 cm olgun kompost örtün.",
            "budama_bakim": "Sonbaharda eğrelti görünümlü dallar tamamen sararınca dipten biçin.",
            "hastalik_zararli": "Kuşkonmaz böceğine karşı elle kontrol ve neem yağı.",
            "hasat_ciceklenme": "İlk yıl hasat yapmayın (kök güçlensin); 2. yıldan itibaren Nisan–Haziran arası 20 cm sürgünleri kesin.",
        },
    ),
    "Kavun": _mk(
        "Sebze", "full", ("full",), 1.1, 2, False, 45,
        -20, 40, (21, 32), (6.2, 7.6), ("kumlu_tinli", "tinli", "siltli_tinli", "kumlu", "terra_rossa"), "orta", True,
        guide={
            "gunes_konum": "Bol güneş (7–8 saat) ve kuru sıcak hava şeker oranını zirveye taşır.",
            "toprak_saksi": "Gevşek, sıcak, bol kompostlu tınlı/kumlu-tınlı toprak; küçük bahçede meyveleri file/hamakla destekleyerek tele sardırabilirsiniz.",
            "ekim_dikim": "Toprak 18°C olunca 100×120 cm aralıkla ekin.",
            "sulama": "Meyve irileşirken haftada 2–3 kez; olgunlaşmaya 2 hafta kala suyu azaltın (aşırı su tadını yavanlaştırır).",
            "gubreleme": "Ekimde bol kompost + meyve döneminde potasyum ağırlıklı organik besin.",
            "budama_bakim": "Ana kol 5 yaprak olunca uç alın — yan kollarda çok daha fazla dişi çiçek açar.",
            "hastalik_zararli": "Küllemeye karşı yaprak ıslatmayın; sabah sulayın.",
            "hasat_ciceklenme": "80–95 günde sap dibinde çatlama ve yoğun kavun kokusu çıkınca toplayın.",
        },
    ),
    "Karpuz": _mk(
        "Sebze", "full", ("full",), 1.4, 2, False, 50,
        -20, 40, (22, 33), (6.0, 7.4), ("kumlu", "kumlu_tinli", "tinli", "siltli_tinli"), "orta-yüksek", True,
        guide={
            "gunes_konum": "Günde 8 saat yakıcı güneş ve geniş yayılma alanı ister (küçük balkon yerine toprak bahçe için uygundur).",
            "toprak_saksi": "Derin, gevşek kumlu-tınlı toprak.",
            "ekim_dikim": "Mayıs başında toprak >18°C olunca 120×150 cm aralıkla dikin.",
            "sulama": "Meyve büyüme döneminde haftada 2–3 kez derin sulayın; hasada 10 gün kala suyu kesin.",
            "gubreleme": "Dikimde bol kompost + çiçeklenme sonrası potasyum takviyesi.",
            "budama_bakim": "Çok küçük bahçede her kökte en güçlü 2–3 meyveyi bırakıp diğerlerini alırsanız iri ve tatlı olur.",
            "hastalik_zararli": "Külleme ve kırmızı örümcek için yaprak altlarını izleyin.",
            "hasat_ciceklenme": "85–100 günde meyve sapındaki kıvrık bıyık kuruyup alt leke krem-sarıya dönünce hasat edin.",
        },
    ),
    "Avokado": _mk(
        "Meyve & Çalı", "full", ("full",), 5.0, 1, False, 65,
        3.0, 36, (18, 29), (6.0, 7.0), ("kumlu_tinli", "tinli", "humuslu"), "orta-yüksek", False,
        guide={
            "gunes_konum": "Günde 6+ saat güneş ve rüzgarsız ılıman iklim ister. Kışın −1°C altında donar (yalnızca Akdeniz sahil şeridinde açık toprakta meyve verir; diğer şehirlerde süs/saksı bitkisi olarak kışın iç mekanda bakılır).",
            "toprak_saksi": "EN KRİTİK KURAL: Kökleri su birikmesine aşırı hassastır (Phytophthora çürüklüğü). %30 perlit/pomzalı çok süzek hafif asidik toprak şarttır.",
            "ekim_dikim": "Meyve almak için çekirdekten değil (çekirdek 8–12 yıl sürer ve meyve tutmaz), aşılı Fuerte/Hass/Bacon fidan dikin.",
            "sulama": "Toprağın üst 5 cm'i kurudukça derin sulayın; asla çamurda bırakmayın.",
            "gubreleme": "İlkbahar–yaz ayda bir organik narenciye/avokado gübresi + çinko.",
            "budama_bakim": "Saksıda 60 cm olunca uç alarak dallandırın; bahçede taç yüksekliğini 3 m'de tutun.",
            "hastalik_zararli": "Yaprak uçlarında kahverengileşme tuzlu/kireçli su belirtisidir; dinlendirilmiş su kullanın.",
            "hasat_ciceklenme": "Aşılı fidan 3–4. yılda meyve verir; meyve dalda olgunlaşır, koparılınca oda sıcaklığında 5–7 günde yumuşar.",
        },
    ),
    "Kivi": _mk(
        "Meyve & Çalı", "full", ("full", "partial"), 3.5, 2, False, 55,
        -10.0, 32, (14, 25), (5.5, 6.8), ALL_GOOD, "yüksek", False,
        tall_trellis=True,
        guide={
            "gunes_konum": "Nemli ılıman iklimleri (Karadeniz, Marmara, serin vadiler) sever; kuru kavurucu rüzgardan korunaklı çardak/pergola ister.",
            "toprak_saksi": "Hafif asidik (pH 5.5–6.8), humuslu ve süzek toprak ister; kireçli toprakta demir eksikliği yaşar.",
            "ekim_dikim": "Meyve tutumu için mutlaka 1 Erkek + 1–3 Dişi fidan (veya kendine verimli Issai/Jenny) dikilmelidir!",
            "sulama": "Geniş yaprakları çok su tüketir; yazın haftada 3–4 kez düzenli sulama + malç şarttır.",
            "gubreleme": "İlkbaharda bol kompost + organik potasyum ve şelatlı demir.",
            "budama_bakim": "Güçlü sarılıcıdır; kış uykusunda (Aralık–Ocak) sert taç budaması yapmazsanız çardağı kapatıp meyve vermez.",
            "hastalik_zararli": "Kök boğazı çürüklüğü için gövde dibine su biriktirmeyin.",
            "hasat_ciceklenme": "Ekim sonu – Kasım'da ilk don öncesi sertken toplanır, serin yerde elma yanında yumuşatılır.",
        },
    ),
    "Papatya": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.16, 6, True, 20,
        -18.0, 36, (13, 25), (6.0, 7.6), BROAD_SOILS + ("kumlu", "kirecli"), "düşük-orta", False,
        guide={
            "gunes_konum": "Günde 5–7 saat güneş sever; bahçeye doğal kır görünümü verir ve faydalı tozlayıcı arıları çeker.",
            "toprak_saksi": "Toprak seçmez, drenajı iyi her bahçe toprağında ve 20 cm saksıda kolayca büyür.",
            "ekim_dikim": "İlkbahar veya sonbaharda tohumu yüzeye serpip hafif bastırın (çimlenme için ışık ister).",
            "sulama": "Haftada 2 kez orta düzey sulama yeterlidir; kuraklığa dayanıklıdır.",
            "gubreleme": "Aşırı gübre istemez; yılda bir ince kompost yeter.",
            "budama_bakim": "Solan çiçekleri düzenli keserseniz tüm yaz yeniden çiçek açar.",
            "hastalik_zararli": "Domates ve Lahana yakınında faydalı böcekleri çekerek zararlıları azaltır.",
            "hasat_ciceklenme": "Mayıs–Temmuz arası tam açmış çiçek başlarını sabah toplayıp gölgede kurutarak bitki çayı yapabilirsiniz.",
        },
    ),
    "Orkide": _mk(
        "Çiçek & Süs", "shade", ("shade", "partial"), 0.12, 2, True, 16,
        12.0, 30, (18, 25), (5.5, 6.5), ("humuslu",), "düşük-orta", False,
        pot_only=True,
        guide={
            "gunes_konum": "AÇIK BAHÇE TOPRAĞINDA VE DİREKT GÜNEŞTE YETİŞMEZ! Aydınlık dolaylı ışık alan iç mekan pencere önü veya korunaklı gölge veranda (16–26°C) ister.",
            "toprak_saksi": "Normal toprak kullanılmaz! Kökleri hava almak ister; şeffaf delikli saksıda %100 iri çam kabuğu + sphagnum yosunu orkide harcı kullanın.",
            "ekim_dikim": "2 yılda bir çiçeklenme bittikten sonra çürüyen kökleri steril makasla alıp taze orkide kabuğuna geçirin.",
            "sulama": "Kökler yeşilse sulamayın! Gümüşi-gri renge dönünce (yaklaşık 7–10 günde bir) saksıyı 10 dk oda sıcaklığında klorsuz suya daldırıp tamamen süzün.",
            "gubreleme": "Ayda 1–2 kez suya yarı doz sıvı orkide besini ekleyin.",
            "budama_bakim": "Çiçekler dökülünce yeşil kalan sapı alttan 3. boğumun 2 cm üstünden kesin (yeniden dal verebilir); tamamen kuruyan sapı dipten kesin.",
            "hastalik_zararli": "Yaprak göbeğinde su kalırsa gövde çürür — sularken göbeğe su kaçırmayın.",
            "hasat_ciceklenme": "Sonbahar–kış geceleri hafif 16–18°C serinlik görürse yeni çiçek sapı çıkarır; çiçekleri 2–4 ay dayanır.",
        },
    ),
    "Aloe Vera": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.20, 2, True, 22,
        4.0, 40, (18, 32), (6.5, 7.8), DRY_SOILS, "düşük", False,
        dry_lover=True,
        guide={
            "gunes_konum": "Bol aydınlık ışık ve günde 4–6 saat yumuşak güneş sever (çok yakıcı öğle güneşinde yaprakları kızarır). +4°C altında donar; soğuk şehirlerde saksıda kışın içeri alın.",
            "toprak_saksi": "Kaktüs/sukulent toprağı (%50 bahçe/torf + %50 iri perlit/pomza/dere kumu) ve mutlaka drenaj delikli toprak saksı şarttır.",
            "ekim_dikim": "Ana bitkinin dibinden çıkan yavruları ilkbaharda ayırıp 2 gün yarasını kuruttuktan sonra ayrı saksıya dikin.",
            "sulama": "Toprak dibine kadar tamamen kurumadan ASLA sulamayın (yazın 10–14 günde bir, kışın ayda 1).",
            "gubreleme": "İlkbahar ve yazda yılda 2 kez yarı doz kaktüs besini yeterlidir.",
            "budama_bakim": "Kullanmak için en dıştaki en yaşlı dolgun yaprakları tabandan kesin.",
            "hastalik_zararli": "Tek düşmanı fazla sulamaya bağlı kök/gövde çürüklüğüdür.",
            "hasat_ciceklenme": "Dört mevsim yaprak jeli için hazır; 3+ yaşlı bitkiler yazın turuncu çiçek sapı açar.",
        },
    ),
    "Kaktüs / Sukulent": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.10, 4, True, 15,
        2.0, 42, (16, 33), (6.0, 7.6), DRY_SOILS, "düşük", False,
        dry_lover=True,
        guide={
            "gunes_konum": "Günde 5–7 saat bol güneş ve düşük nem sever; gölgede formları bozulup uzar.",
            "toprak_saksi": "Suyu saniyeler içinde süzen mineral ağırlıklı karışım (%40 torf + %60 pomza/lav kırığı/perlit); sığ delikli saksılar idealdir.",
            "ekim_dikim": "İlkbaharda dikin; dikim sonrası ilk 5 gün su vermeyin ki kök yaraları iyileşsin.",
            "sulama": "Yazın 10–14 günde bir toprak tamamen kuruyunca; kışın dinlenme döneminde ayda bir az su.",
            "gubreleme": "Nisan–Ağustos arası ayda bir düşük azotlu kaktüs besini.",
            "budama_bakim": "Koparılan sağlıklı yaprak veya yavruyu 3 gün kurutup kuru toprağa koyarak kolayca çoğaltın.",
            "hastalik_zararli": "Unlu bit görülürse pamuğa alkol damlatıp silin veya neem yağı uygulayın.",
            "hasat_ciceklenme": "Kışın serin (8–12°C) ve susuz dinlenme gören kaktüsler baharda rengarenk çiçek açar.",
        },
    ),
    "Hanımeli": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 1.0, 1, True, 40,
        -18.0, 36, (13, 27), (6.0, 7.8), BROAD_SOILS, "orta", False,
        tall_trellis=True,
        guide={
            "gunes_konum": "Çit, duvar ve pergola için en dayanıklı ve en mis kokulu sarmaşıktır; kökleri serin, üst dalları güneşli olmayı sever.",
            "toprak_saksi": "Neredeyse her bahçe toprağında ve 40 cm derin saksıda kolayca büyür.",
            "ekim_dikim": "İlkbahar veya sonbaharda destek teli dibine dikin, kök üstünü malçlayın.",
            "sulama": "Yazın haftada 2–3 kez derin sulayın.",
            "gubreleme": "İlkbaharda kök çevresine olgun kompost serin.",
            "budama_bakim": "Çiçeklenme sonrası taşan dalları 1/3 kısaltarak kompakt ve bol çiçekli tutun.",
            "hastalik_zararli": "Hava akışı zayıfsa yaprak biti görülebilir; arap sabunu + neem yağıyla çözülür.",
            "hasat_ciceklenme": "Mayıs–Eylül arası tüm bahçeyi saran yoğun vanilya-bal kokulu çiçekler açar.",
        },
    ),
    "Şakayık": _mk(
        "Çiçek & Süs", "full", ("full", "partial"), 0.70, 2, False, 40,
        -25.0, 32, (10, 23), (6.5, 7.5), BROAD_SOILS, "orta", False,
        guide={
            "gunes_konum": "Günde 6 saat güneş ve soğuk kış ister! Kış soğuklaması olmadan tomurcuk açmaz (İç Anadolu, Göller Yöresi, Karadeniz içleri ve Marmara için harika; çok sıcak Akdeniz sahilinde zorlanır).",
            "toprak_saksi": "Derin, humuslu, drenajlı bahçe toprağı; yer değiştirmeyi hiç sevmez, 50 yıl aynı yerde yaşayabilir.",
            "ekim_dikim": "EN KRİTİK KURAL: Sonbaharda dikerken pembe büyüme gözleri toprağın EN FAZLA 3–5 cm altında kalmalıdır! Daha derine gömülürse yaprak yapar ama ASLA çiçek açmaz.",
            "sulama": "İlkbahar tomurcuk döneminde haftada 2 kez kök dibinden sulayın.",
            "gubreleme": "Sonbaharda kompost + ilkbaharda fosfor-potasyum desteği.",
            "budama_bakim": "Sonbaharda yapraklar kızarıp kuruyunca dipten kesin ve yaprakları bahçeden uzaklaştırın (mantar önlemi).",
            "hastalik_zararli": "Tomurcuklardaki karıncalar ZARARLI DEĞİLDİR (tatlı özsu içer, böceklerden korur — ilaçlamayın).",
            "hasat_ciceklenme": "Mayıs–Haziran'da dev katmerli, parfüm kokulu çiçekler açar.",
        },
    ),
}


# ===================== KARDEŞ / ZARARLI KOMŞULUK KURALLARI =====================
ANTAGONIST_RULES = [
    ({"Domates", "Çeri Domates"}, {"Patates"}, "yüksek",
     "Domates ve Patates aynı (Solanaceae) familyadandır: yan yana dikildiğinde mildiyö (geç yanıklık) ve patates böceği birinden diğerine hızla sıçrar, ayrıca toprakta yoğun besin rekabeti oluşur. Aralarına en az 2–3 m mesafe veya farklı yatak koyun."),
    ({"Domates", "Çeri Domates"}, {"Salatalık"}, "orta",
     "Domates ve Salatalık su/nem rejimi açısından çatışır: salatalık yoğun su ve nem isterken bu ortam domateste mantari hastalık (mildiyö/külleme) riskini ciddi biçimde yükseltir. Aynı yatakta sıkıştırmayın."),
    ({"Domates", "Çeri Domates"}, {"Brokoli"}, "orta",
     "Domates ve Brokoli yüksek besin tüketicisidir; yan yana dikildiğinde kök rekabeti yüzünden her ikisinin de gelişimi zayıflar."),
    ({"Domates", "Çeri Domates"}, {"Patlıcan", "Biber"}, "düşük",
     "Aynı familyadan (Solanaceae) oldukları için ortak zararlı (beyazsinek/kırmızı örümcek) ve toprak hastalığı (verticillium) riski taşırlar; aynı yatakta iseler araya mutlaka Fesleğen veya Kadife Çiçeği dikin."),
    ({"Taze Soğan", "Sarımsak"}, {"Fasulye", "Bezelye"}, "yüksek",
     "Soğan ve Sarımsak köklerinden salınan kükürtlü bileşikler, Fasulye ve Bezelyenin köklerindeki faydalı azot bağlayıcı (Rhizobium) bakterileri baskılar ve baklagil verimini ciddi oranda düşürür! Farklı yataklara ayırın."),
    ({"Havuç"}, {"Dereotu"}, "orta",
     "Havuç ve Dereotu aynı familyadandır; dereotu kök salgıları havuç gelişimini baskılar ve çiçeklenme döneminde çapraz etkileşim yaratır. Ayrı sıralara ekin."),
    ({"Lavanta", "Biberiye", "Kekik", "Adaçayı"}, {"Marul", "Ispanak", "Roka", "Salatalık", "Kabak", "Ortanca", "Nane", "Begonya", "Küpe Çiçeği"}, "yüksek",
     "Tam zıt su ve drenaj rejimi! Akdeniz aromatikleri (Lavanta/Biberiye/Kekik/Adaçayı) kuru-süzek toprak isterken; nem seven sebze/çiçeklerin (Marul, Salatalık, Ortanca, Nane) düzenli sulaması aromatiklerin köklerini çürütür. Farklı bölge veya ayrı saksılarda tutun."),
    ({"Gül"}, {"Ortanca", "Yaban Mersini"}, "orta",
     "Tam zıt güneş ve toprak pH isteği: Gül tam güneş ve nötr (pH 6.5–7.2) toprak isterken, Ortanca/Yaban Mersini yarı gölge ve asidik (pH 4.5–5.8) toprak ister. Aynı yatakta ikisinden biri mutlaka zarar görür."),
    ({"Kültür Mantarı", "İstiridye Mantarı"}, {"Domates", "Çeri Domates", "Biber", "Patlıcan", "Salatalık", "Kabak", "Gül", "Lavanta", "Çilek", "Sardunya", "Biberiye", "Kekik"}, "yüksek",
     "Mantar kültürü ile güneşli bahçe bitkileri aynı ortamda yetişmez: mantar karanlık/loş, %80–90 nemli kapalı alan ve steril kompost isterken bahçe bitkileri açık güneş ve toprak ister. Mantarı kiler/balkon dolabı gibi ayrı kapalı bir köşede planlayın."),
]

COMPANION_RULES = [
    ({"Domates", "Çeri Domates"}, {"Fesleğen"},
     "Mükemmel kardeş ikili! Fesleğen domatesin aromasını güçlendirir, beyazsinek ve yaprak bitini kokusuyla uzaklaştırır."),
    ({"Domates", "Çeri Domates", "Biber", "Patlıcan", "Patates"}, {"Kadife Çiçeği"},
     "Harika doğal koruma! Kadife Çiçeği kök salgıları topraktaki zararlı nematodları doğal olarak bastırır ve sebze fidelerini korur."),
    ({"Gül"}, {"Lavanta", "Sarımsak", "Kekik"},
     "Gülün en iyi dostları! Lavanta ve Sarımsak, gül yaprak bitini ve karaleke riskini doğal olarak azaltır."),
    ({"Havuç"}, {"Taze Soğan", "Sarımsak", "Biberiye", "Turp"},
     "Akıllı koku kamuflajı! Soğan/Biberiye kokusu havuç sineğini şaşırtır, havuç kokusu da soğan sineğini uzak tutar."),
    ({"Çilek"}, {"Ispanak", "Marul", "Taze Soğan", "Sarımsak"},
     "Verimli alan paylaşımı! Ispanak/Marul çilek aralarında zemini gölgeleyerek nemi korur, Taze Soğan ise mantar riskini azaltır."),
    ({"Fasulye", "Bezelye"}, {"Kabak", "Salatalık", "Turp", "Havuç"},
     "Doğal azot ortaklığı! Baklagiller toprağa azot bağlar, geniş yapraklı kabak ise zemini gölgeleyip yabancı otları bastırır."),
    ({"Brokoli"}, {"Adaçayı", "Biberiye", "Dereotu", "Nane"},
     "Güçlü kokulu aromatikler lahana kelebeğini şaşırtır; Dereotu çiçekleri ise tırtılları yiyen faydalı böcekleri bahçeye çeker."),
]


def _tr_norm(s):
    return (s or "").replace("İ", "i").replace("I", "ı").lower().strip()


def _find_hobby_key(name):
    q = _tr_norm(name)
    for k in HOBBY_PLANTS:
        if _tr_norm(k) == q:
            return k
    for k in HOBBY_PLANTS:
        if q in _tr_norm(k) or _tr_norm(k) in q:
            return k
    return None


def list_hobby_catalog():
    """Ön yüz için küratörlü hobi türleri + toplam aranabilir 1.700+ tür istatistiğini döndürür."""
    out = []
    for name, p in HOBBY_PLANTS.items():
        out.append({
            "name": name,
            "category": p["cat"],
            "sun": p["sun"],
            "sun_label": SUN_LABELS[p["sun"]].split(" (")[0],
            "m2_unit": p["m2_unit"],
            "pot_ok": p["pot_ok"],
            "indoor_substrate": p["indoor_substrate"],
            "acid_lover": p["acid_lover"],
            "invasive_root": p["invasive_root"],
            "source": "Özel Hobi Rehberi",
        })
    eco_cnt = 0
    try:
        import ecocrop
        eco_cnt = ecocrop.catalog_stats()["total_species"]
    except Exception:
        pass
    return {
        "total": len(out),
        "total_searchable": len(out) + eco_cnt,
        "categories": ["Sebze", "Meyve & Çalı", "Çiçek & Süs", "Aromatik Ot", "Özel Kültür (Mantar)"],
        "items": out,
    }


def search_hobby_species(q="", limit=18):
    """71+ özel hobi türü + 1.676 FAO EcoCrop türünde (~1.750 tür) anlık canlı arama yapar."""
    ql = _tr_norm(q)
    if not ql:
        return {"query": q, "results": []}

    hits = []
    seen = set()

    # 1. Önce özel hobi veritabanı (tam komşuluk, saksı, güneş ve 8 aşamalı rehberli)
    for name, p in HOBBY_PLANTS.items():
        nl = _tr_norm(name)
        cl = _tr_norm(p["cat"])
        if ql in nl or ql in cl:
            rank = 0 if nl.startswith(ql) else 1
            seen.add(nl)
            hits.append({
                "rank": rank,
                "name": name,
                "scientific": "",
                "category": p["cat"],
                "sun": p["sun"],
                "sun_label": SUN_LABELS[p["sun"]].split(" (")[0],
                "m2_unit": p["m2_unit"],
                "source": "Özel Hobi Rehberi",
            })

    hits.sort(key=lambda x: (x["rank"], len(x["name"]), x["name"]))
    for h in hits:
        h.pop("rank", None)

    # 2. Ardından 1.676 FAO EcoCrop veritabanı (tekrarsız birleştir)
    try:
        import ecocrop
        eco_hits = ecocrop.search_names(q, limit=limit + 8)
        for e in eco_hits:
            nl = _tr_norm(e["name"])
            if nl in seen or any(nl == s or (len(s) >= 4 and nl.startswith(s + " (")) for s in seen):
                continue
            seen.add(nl)
            hits.append(e)
    except Exception:
        pass

    return {"query": q, "total": len(hits), "results": hits[:limit]}


def compute_solar_and_greenhouse(lat, sun_exposure, growing_medium, area_m2, clim, soil_code):
    """Gerçek enlem astronomisine göre yaz/ekinoks/kış öğle güneş geliş açısını,
    bahçe içi yerleşim yönünü ve mini sera/gölgeleme tavsiyelerini hesaplar.
    Kapalı/karanlık mantar ortamında güneş açısı yerine iç ortam iklim hedeflerini verir."""
    if sun_exposure == "dark" or growing_medium == "indoor":
        return {
            "is_indoor_mode": True,
            "indoor_cards": [
                {"value": "15 – 22°C", "label": "İdeal Oda Sıcaklığı"},
                {"value": "%80 – 90", "label": "Hedef Bağıl Nem"},
                {"value": "Günde 3×", "label": "Taze Hava (CO₂ Atımı)"},
            ],
            "summer_angle_deg": None,
            "equinox_angle_deg": None,
            "winter_angle_deg": None,
            "tall_edge": "",
            "low_edge": "",
            "sun_label": SUN_LABELS.get(sun_exposure, sun_exposure),
            "medium_label": MEDIUM_LABELS.get(growing_medium, growing_medium),
            "placement_tips": [
                "Kapalı / karanlık ortam güneş isteyen bahçe bitkileri için uygun değildir; ancak İstiridye, Kültür ve Şitake Mantarı yetiştiriciliği için idealdir.",
                "Kompost poşetlerini doğrudan zemine değil, paslanmaz veya plastik raf sistemine (yerden 20 cm yukarı) yerleştirerek hijyen ve hava dolaşımı sağlayın.",
                "Kuluçka (ilk 15–20 gün) tam karanlık ve 21–24°C; meyve verme (pin) döneminde 15–20°C, kitap okunabilecek kadar hafif dolaylı ışık ve düzenli taze hava akışı gerekir.",
            ],
            "structure_tips": [
                "Ucuz bir dijital sıcaklık-nem ölçer (higrometre) ve klorsuz su sisleme fısfısı edinmek başarı oranını %90 üzerine çıkarır.",
                "Oda sıcaklığı 25°C üstüne çıkarsa yeşil küf riski artar; serin kuzey odası, kiler veya bodrum tercih edin.",
            ],
        }

    alat = abs(float(lat))
    summer_alt = round(max(10.0, min(90.0, 90.0 - abs(alat - 23.44))), 1)
    equinox_alt = round(max(10.0, min(90.0, 90.0 - alat)), 1)
    winter_alt = round(max(5.0, min(85.0, 90.0 - abs(alat + 23.44))), 1)

    hemi = "Kuzey Yarımküre" if float(lat) >= 0 else "Güney Yarımküre"
    tall_edge = "KUZEY" if float(lat) >= 0 else "GÜNEY"
    low_edge = "GÜNEY" if float(lat) >= 0 else "KUZEY"

    winter_t = float(clim.get("winter_t", 3.0))
    summer_t = float(clim.get("summer_t", 26.0))
    tips = [
        f"Enleminiz ({round(float(lat), 2)}°, {hemi}) için öğle güneş yüksekliği yazın {summer_alt}°, bahar/güzde {equinox_alt}°, kışın {winter_alt}° olur.",
        f"Gölgelenmeyi önlemek için boylu/sırık bitkileri (Domates, Fasulye, Salatalık) alanınızın {tall_edge} kenarına; alçak bitkileri (Çilek, Marul, Turp, Kekik) {low_edge} kenarına yerleştirin.",
    ]

    if sun_exposure == "full":
        if summer_t >= 29.0:
            tips.append(f"Yaz ortalama sıcaklığınız yüksek ({summer_t}°C). Temmuz–Ağustos öğle saatlerinde hassas sebze ve fideler için %35–40 yeşil gölgeleme tülü germek çiçek dökümünü ve güneş yanığını önler.")
        else:
            tips.append("Tam güneş cepheniz sebze, meyve ve kokulu çiçekler için en verimli ışıktır; gölge seven Ortanca/Begonya gibi türleri büyük ağaç veya pergola gölgesine yerleştirin.")
    elif sun_exposure == "partial":
        tips.append("Yarı gölge (3–5 saat ışık) Marul, Ispanak, Pazı, Roka, Maydanoz, Nane, Melisa, Çilek, Ortanca ve Menekşe için çok dengelidir. Domates/Biber için en çok sabah-öğle güneşi alan en aydınlık şeridi ayırın.")
    elif sun_exposure == "shade":
        tips.append("Kuzey/gölge cephede meyve veren sebzeler (Domates, Biber, Patlıcan) verim vermez! Bunun yerine Ortanca, Begonya, Küpe Çiçeği, Menekşe, Ispanak, Roka, Marul, Pazı, Nane ve Maydanoz seçin.")

    # Mini sera / yükseltilmiş yatak tavsiyesi
    gh_rec = []
    if winter_t <= 4.0 and growing_medium != "greenhouse":
        gh_rec.append(f"Kış ortalamanız serin ({winter_t}°C): 1.5–2 m²'lik polikarbonat mini hobi serası veya PVC borulu alçak tünel kurarak ilkbahar ekimini 4–6 hafta erkene çekip kışın bile Ispanak, Marul, Roka ve Maydanoz üretebilirsiniz.")
    elif winter_t > 8.0 and growing_medium != "greenhouse":
        gh_rec.append(f"Kışlarınız ılıman ({winter_t}°C): Ağır ısıtmalı seraya gerek yoktur; hafif zirai don tülü (17–30 g/m²) olası soğuk gecelerde tüm fideleri korur.")

    soil_prof = S.SOIL_PROFILES.get(soil_code, S.SOIL_PROFILES["tinli"])
    if soil_prof["suitability_level"] == "hard" and growing_medium == "ground":
        bed_m2 = min(round(area_m2 * 0.65, 1), 15.0)
        gh_rec.append(f"Mevcut toprağınız ({soil_prof['name']}) doğrudan sebze ekimi için zorlu: {bed_m2} m² alan için 30 cm yüksekliğinde ahşap/taş yükseltilmiş yatak kurup hazır tınlı+kompost+perlit karışımı doldurmanız başarı şansını %90'ın üzerine çıkarır.")
    elif growing_medium == "pot":
        gh_rec.append("Saksı/Balkon düzeninde mutlaka alt drenaj deliği ve 2–3 cm ponza/çakıl drenaj katmanı kullanın; koyu renkli plastik saksılar yaz güneşinde kökleri yakabileceği için açık renkli veya toprak saksı seçin.")

    return {
        "is_indoor_mode": False,
        "indoor_cards": [],
        "summer_angle_deg": summer_alt,
        "equinox_angle_deg": equinox_alt,
        "winter_angle_deg": winter_alt,
        "tall_edge": tall_edge,
        "low_edge": low_edge,
        "sun_label": SUN_LABELS.get(sun_exposure, sun_exposure),
        "medium_label": MEDIUM_LABELS.get(growing_medium, growing_medium),
        "placement_tips": tips,
        "structure_tips": gh_rec,
    }


def _evaluate_single_plant(name, p, clim, soil_code, ph, sun_exposure, growing_medium, area_m2):
    """Tek bir hobi bitkisini ışık, ortam, iklim, toprak, pH ve alan kriterlerine göre dürüstçe değerlendirir."""
    reasons_neg = []
    reasons_pos = []
    conditions = []
    score = 92
    hard_no = False

    win_t = float(clim.get("winter_t", 4.0))
    sum_t = float(clim.get("summer_t", 27.0))
    mean_t = float(clim.get("mean_t", 15.0))

    # 1. Özel mantar / kapalı ortam kontrolü (EN KESİN KURAL)
    if p["indoor_substrate"]:
        if sun_exposure != "dark" and growing_medium != "indoor":
            hard_no = True
            score = 8
            reasons_neg.append(
                f"OLMAZ (Açık Bahçe/Toprak): {name} fotosentez yapmaz; açık bahçe toprağında ve güneşte kuruyup ölür veya yabancı küflerle bozulur. "
                "Yalnızca 14–22°C, %80–90 nemli karanlık/loş kapalı oda, kiler veya hobi mantar çadırında pastörize kompost/saman kütüğünde yetişir."
            )
            conditions.append("Bahçenin yanındaki kapalı kiler, bodrum veya izole hobi kabininde hazır misel sarılı kompost kiti ile ayrı olarak yetiştirebilirsiniz.")
        else:
            score = 93
            reasons_pos.append("Kapalı ve nemli ortam seçiminiz mantar kültürü için tam uygundur (pastörize hazır kompost kiti + %80–90 nem ile yüksek verim).")
    else:
        # Normal bitkiler karanlık/kapalı ortamda yetişmez
        if sun_exposure == "dark" or growing_medium == "indoor":
            hard_no = True
            score = 10
            reasons_neg.append(
                f"OLMAZ (Karanlık Ortam): {name} fotosentez için doğal güneş ışığına ihtiyaç duyar; karanlık/kapalı ortamda çürür veya cılız kalıp ölür."
            )
            conditions.append("Güneş alan bir bahçe/balkon konumuna taşıyın veya güçlü full-spectrum bitki yetiştirme LED lambası kurun.")

    # 2. Güneş / Gölge uyumu
    if not hard_no and not p["indoor_substrate"]:
        if sun_exposure in p["sun_ok"]:
            if sun_exposure == p["sun"]:
                reasons_pos.append(f"Işık seviyesi ({SUN_LABELS[sun_exposure].split(' (')[0]}) bu bitki için tam ideal.")
            else:
                score -= 7
                reasons_pos.append(f"Bu ışık koşulunda yetişebilir (optimumu: {SUN_LABELS[p['sun']].split(' (')[0]}).")
        else:
            if p["sun"] == "full" and sun_exposure == "shade":
                hard_no = True
                score = min(score, 22)
                reasons_neg.append(f"OLMAZ (Yetersiz Güneş): {name} günde en az 6 saat direkt güneş ister; kuzey/gölge cephede çiçek/meyve tutamaz.")
            elif p["sun"] == "full" and sun_exposure == "partial":
                score -= 26
                conditions.append(f"{name} tam güneş (6+ saat) sever; yarı gölgede verim %30–40 düşer, bahçenin en aydınlık noktasına koyun.")
            elif p["sun"] == "shade" and sun_exposure == "full":
                score -= 30
                conditions.append(f"{name} gölge/yarı gölge bitkisidir; tam yakıcı güneşte yaprakları yanar. Mutlaka ağaç/pergola gölgesine veya %50 gölge tülü altına alın.")
            else:
                score -= 22
                conditions.append(f"{name} için bu ışık seviyesi ideal değil (optimumu: {SUN_LABELS[p['sun']].split(' (')[0]}); gelişim ve verim zayıf kalır.")

    # 3. İklim / Kış donu & Yaz sıcağı kontrolü
    if not hard_no and not p["indoor_substrate"]:
        eff_win = win_t + (4.5 if growing_medium == "greenhouse" else 0.0)
        if not p["is_annual"] and eff_win < p["win_min"]:
            if p["pot_ok"] and growing_medium == "pot":
                score -= 14
                conditions.append(f"Bölge kış ortalaması ({win_t}°C) bu bitki için soğuk (sınır {p['win_min']}°C); saksıda yetiştirip kışın aydınlık kapalı balkona/iç mekana alın.")
            elif p["pot_ok"]:
                score -= 38
                conditions.append(f"Açık toprakta kış donu riski yüksek (en soğuk ay {win_t}°C < {p['win_min']}°C). Açık zemine değil, kışın içeri alabileceğiniz büyük saksıya veya mini seraya dikin!")
            else:
                hard_no = True
                score = min(score, 24)
                reasons_neg.append(f"OLMAZ (Kış Donu): Bölge kışı ({win_t}°C) bu çok yıllık bitkinin açık alan eşiği ({p['win_min']}°C) altında.")
        elif not p["is_annual"] and name == "Kiraz" and win_t > 9.5:
            hard_no = True
            score = min(score, 26)
            reasons_neg.append(f"OLMAZ (Soğuklama Yetersiz): Kış sıcaklığı ({win_t}°C) kirazın meyve tutması için gereken kış soğuklamasını karşılamaz.")
        else:
            reasons_pos.append(f"Bölge iklimi (kış {win_t}°C / yaz {sum_t}°C) bu türün büyüme sezonuna uyumlu.")

        if sum_t > p["sum_max"]:
            score -= 18
            conditions.append(f"Yaz sıcaklığı ({sum_t}°C) bu serin iklim bitkisi için yüksek; ilkbahar/sonbahar döneminde ekin veya yazın gölgeleme yapın.")
        if p["is_annual"] and sum_t < p["opt_t"][0] - 2.0:
            score -= 22
            conditions.append(f"Yazlar serin ({sum_t}°C); mini sera veya siyah malçla toprağı ısıtmak verimi belirgin artırır.")

    # 4. Ortam (Saksı / Balkon / Mini Sera) ve Toprak-pH kontrolü
    LARGE_TREES_NO_GREENHOUSE = {"Zeytin", "İncir", "Nar", "Kiraz", "Kayısı", "Kivi", "Avokado", "Üzüm (Asma)", "Böğürtlen"}
    soil_prof = S.SOIL_PROFILES.get(soil_code, S.SOIL_PROFILES["tinli"])
    if not hard_no and not p["indoor_substrate"]:
        if p.get("pot_only") and growing_medium != "pot":
            hard_no = True
            score = min(score, 15)
            reasons_neg.append(
                f"OLMAZ (Açık Toprak): {name} normal bahçe toprağında kök çürüklüğü yaparak ölür; "
                "yalnızca şeffaf delikli saksıda iri çam kabuğu/orkide harcında ve aydınlık iç/gölge ortamda yetiştirilebilir."
            )
        elif growing_medium == "pot" and not p["pot_ok"]:
            hard_no = True
            score = min(score, 18)
            reasons_neg.append(
                f"OLMAZ (Saksı / Balkon): {name} derin kök ve geniş taç isteyen bahçe ağacı / geniş tarla bitkisidir; "
                "standart balkon saksısında sağlıklı gelişip verim veremez (açık toprak bahçe gerektirir)."
            )
        elif growing_medium == "greenhouse" and name in LARGE_TREES_NO_GREENHOUSE:
            hard_no = True
            score = min(score, 20)
            reasons_neg.append(
                f"OLMAZ (Mini Hobi Serası): {name} çok yıllık boylu ağaç/asma türüdür; alçak mini hobi serası yüksekliğine sığmaz."
            )
        elif growing_medium in ("raised", "pot"):
            reasons_pos.append(f"{'Saksı' if growing_medium == 'pot' else 'Yükseltilmiş yatak'} kullandığınız için doğal toprak kusurları hazır karışımla tamamen aşılabilir.")
        else:
            # Doğrudan bahçe toprağı
            if p["acid_lover"] and (ph > 6.4 or soil_code in ("kirecli", "agir_killi", "terra_rossa")):
                score -= 42
                conditions.append(
                    f"DİKKAT (Asit Seven Bitki): {name} pH {p['ph'][0]}–{p['ph'][1]} asidik toprak ister; mevcut toprağınız {soil_prof['name']} (pH ~{ph}). "
                    "Doğrudan bahçe toprağında sararıp kurur! Mutlaka asidik sphagnum torfu dolu ayrı büyük saksıya veya izole çukura dikin."
                )
            elif soil_code not in p["good_soils"]:
                if soil_code in ("tasli", "agir_killi"):
                    score -= 32
                    conditions.append(f"Mevcut {soil_prof['name']} doğrudan {name} için zorlu; 25–30 cm yükseltilmiş yatak veya yoğun kompost+perlit ıslahı gerekir.")
                elif p["dry_lover"] and soil_code in ("humuslu", "agir_killi", "killi_tinli"):
                    score -= 20
                    conditions.append(f"{name} kuru ve süzek toprak ister; {soil_prof['name']} içinde kök çürüklüğü olmaması için çukuruna %35 iri perlit/çakıl karıştırın.")
                else:
                    score -= 14
                    conditions.append(f"{soil_prof['name']} orta uyumlu; ekim öncesi önerilen kompost reçetesini uygulayın.")
            else:
                reasons_pos.append(f"{soil_prof['name']} bu bitkinin kök yapısına doğrudan uygun.")

            if ph < p["ph"][0] - 0.6 or ph > p["ph"][1] + 0.6:
                if not p["acid_lover"]:
                    score -= 8
                    conditions.append(f"Toprak pH'ı ({ph}) ideal bandın ({p['ph'][0]}–{p['ph'][1]}) hafif dışında; reçetedeki pH dengeleyiciyi uygulayın.")

    # 5. Alan yeterliliği (tek bitki için bile alan çok küçük mü?)
    if not hard_no and area_m2 < p["m2_unit"] * 0.85:
        score -= 30
        conditions.append(f"Tek bir {name} bitkisi dahi en az {p['m2_unit']} m² ister; {area_m2} m² alanınız bunun için çok dar.")

    # 6. İstilacı kök uyarısı (Nane)
    if p["invasive_root"] and growing_medium in ("ground", "raised"):
        conditions.append("İSTİLACI KÖK UYARISI: Nane toprağa serbest dikilirse tüm yatağı sarıp komşu bitkileri boğar. Mutlaka ayrı saksıda veya toprağa gömülü bariyer saksıda yetiştirin!")

    score = max(5, min(98, round(score)))
    if hard_no or score < 38:
        verdict = "UYGUN DEĞİL"
        verdict_code = "no"
    elif score < 72 or len(conditions) >= 2:
        verdict = "KOŞULLU UYGUN"
        verdict_code = "conditional"
    else:
        verdict = "UYGUN"
        verdict_code = "yes"

    return {
        "name": name,
        "category": p["cat"],
        "verdict": verdict,
        "verdict_code": verdict_code,
        "score": score,
        "m2_unit": p["m2_unit"],
        "min_cnt": p["min_cnt"],
        "pot_ok": p["pot_ok"],
        "pot_cm": p["pot_cm"],
        "sun_pref": SUN_LABELS[p["sun"]],
        "water_need": p["water_need"],
        "indoor_substrate": p["indoor_substrate"],
        "invasive_root": p["invasive_root"],
        "tall_trellis": p["tall_trellis"],
        "reasons_pos": reasons_pos,
        "reasons_neg": reasons_neg,
        "conditions": conditions,
        "guide": p["guide"],
    }


def _evaluate_custom_ecocrop(query, clim, soil, sun_exposure, growing_medium):
    """56 küratörlü hobi bitkisi dışındaki bir tür arandığında 1.676 FAO EcoCrop veritabanından analiz eder."""
    try:
        import ecocrop
        fuel_dummy = {"diesel": {"avg": 50, "low": 47, "high": 53}}
        hits = ecocrop.evaluate_species(query, clim, soil, 0.02, fuel_dummy, top=1)
        if not hits:
            return None
        h = hits[0]
        sc = int(h["success"])
        if sun_exposure == "dark":
            sc = 12
            v, vc = "UYGUN DEĞİL", "no"
            neg = ["Karanlık/kapalı ortam güneş isteyen bitkiler için uygun değildir."]
            cond = []
        else:
            v = "UYGUN" if sc >= 70 else ("KOŞULLU UYGUN" if sc >= 45 else "UYGUN DEĞİL")
            vc = "yes" if sc >= 70 else ("conditional" if sc >= 45 else "no")
            neg = [h["suitability_note"]] if vc == "no" else []
            cond = [h["suitability_note"]] if vc == "conditional" else []
        g = h.get("guide", {})
        return {
            "name": h["crop"],
            "category": h.get("category", "Genel Bitki"),
            "verdict": v,
            "verdict_code": vc,
            "score": sc,
            "m2_unit": 0.45,
            "min_cnt": 2,
            "pot_ok": True,
            "pot_cm": 30,
            "sun_pref": "Tam Güneş / Yarı Gölge",
            "water_need": "orta",
            "indoor_substrate": False,
            "invasive_root": False,
            "tall_trellis": False,
            "reasons_pos": [h["suitability_note"]] if vc == "yes" else [],
            "reasons_neg": neg,
            "conditions": cond,
            "guide": {
                "gunes_konum": "Bölgenizin güneş ve iklim verilerine göre aydınlık, hava sirkülasyonu olan bir nokta seçin.",
                "toprak_saksi": g.get("toprak", "Drenajı iyi, organik maddece zengin tınlı toprak kullanın."),
                "ekim_dikim": g.get("ekim", "Don tehlikesi geçtikten sonra uygun sıra mesafesiyle ekim yapın."),
                "sulama": g.get("sulama", "Toprak nemini kontrol ederek sabah erken kök dibinden sulayın."),
                "gubreleme": g.get("gubre", "Ekim öncesi olgun kompost, büyüme döneminde dengeli organik besin verin."),
                "budama_bakim": g.get("bakim", "Kuruyan ve hastalıklı yaprakları temizleyin, yabancı ot kontrolü yapın."),
                "hastalik_zararli": g.get("ilac", "Doğal arap sabunu, neem yağı ve sarı tuzak ile erken önlem alın."),
                "hasat_ciceklenme": g.get("hasat", "Olgunluk belirtilerine göre düzenli hasat yapın."),
            },
        }
    except Exception:
        return None


def audit_companions_and_conflicts(selected_names):
    """Seçilen bitkiler arasındaki zararlı komşulukları (antagonist) ve faydalı kardeş bitkileri denetler."""
    sel_set = set(selected_names)
    conflicts = []
    synergies = []

    for g1, g2, sev, msg in ANTAGONIST_RULES:
        m1 = sorted(sel_set & g1)
        m2 = sorted(sel_set & g2)
        if m1 and m2:
            # Aynı bitki iki kümede de olmasın
            if set(m1) == set(m2) and len(m1) == 1:
                continue
            conflicts.append({
                "severity": sev,
                "pair": f"{', '.join(m1)} ↔ {', '.join(m2)}",
                "message": msg,
            })

    if "Nane" in sel_set and len(sel_set) >= 2:
        conflicts.append({
            "severity": "orta",
            "pair": "Nane ↔ Diğer Tüm Bahçe Bitkileri",
            "message": "Nane istilacı yeraltı kökleriyle komşu bitkilerin alanını hızla işgal eder. Aynı bahçede yetiştirebilirsiniz ancak mutlaka ayrı bir saksıda veya toprağa gömülü bariyer saksıda izole edin.",
        })

    for g1, g2, msg in COMPANION_RULES:
        m1 = sorted(sel_set & g1)
        m2 = sorted(sel_set & g2)
        if m1 and m2:
            synergies.append({
                "pair": f"{', '.join(m1)} + {', '.join(m2)}",
                "message": msg,
            })

    return {"conflicts": conflicts, "synergies": synergies}


def audit_space_budget(evals, area_m2):
    """m² alan bütçesi denetçisi: seçilen ürünlerin alana sığıp sığmadığını ve önerilen fide adedini hesaplar."""
    m2 = max(0.5, float(area_m2))
    # Yürüyüş yolu / bakım boşluğu (bahçe büyüdükçe ~%15, balkonda %0)
    usable_m2 = round(m2 * (0.85 if m2 >= 12 else 0.92), 2)
    feasible = [e for e in evals if e["verdict_code"] != "no" and not e["indoor_substrate"]]

    if not feasible:
        return {
            "total_area_m2": m2,
            "usable_m2": usable_m2,
            "needed_min_m2": 0.0,
            "utilization_pct": 0,
            "status": "info",
            "headline": "Alan planlaması için uygun açık alan bitkisi seçilmedi.",
            "allocations": [],
            "tips": ["Aşağıdaki PARSELL önerilerinden bahçenize uygun türleri ekleyerek alan dağılımını görebilirsiniz."],
        }

    # Her uygun bitki için minimum mantıklı alan (en az 1–3 kök veya min_cnt'in yarısı)
    min_needs = []
    for e in feasible:
        base_cnt = max(1, min(e["min_cnt"], 2 if e["m2_unit"] >= 0.45 else 4))
        need = round(base_cnt * e["m2_unit"], 2)
        min_needs.append((e, base_cnt, need))

    total_min_needed = round(sum(x[2] for x in min_needs), 2)
    util_pct = round((total_min_needed / max(usable_m2, 0.5)) * 100)

    allocations = []
    tips = []
    if total_min_needed > usable_m2:
        status = "over"
        deficit = round(total_min_needed - usable_m2, 1)
        headline = (
            f"ALAN AŞIMI ({util_pct}%): Seçtiğiniz {len(feasible)} bitkinin sağlıklı gelişmesi için en az "
            f"~{total_min_needed} m² ekim alanı gerekiyor; kullanılabilir alanınız {usable_m2} m² (eksik: ~{deficit} m²)."
        )
        tips.append("Sık dikim bitkilerde hava akışını keser, gölgelenme ve mantar (mildiyö/külleme) hastalıklarını hızla artırır.")
        tips.append("Çözüm: 2–3 ana ürüne odaklanıp diğerlerini azaltın VEYA sırık Domates/Salatalık/Fasulyeyi tel/fileye dikey sardırıp Çilek/Otları duvar/balkon askı saksılarına taşıyın.")
        scale = usable_m2 / total_min_needed
        for e, base_cnt, need in min_needs:
            adj_m2 = round(need * scale, 2)
            adj_cnt = max(1, int(adj_m2 / max(e["m2_unit"], 0.05)))
            allocations.append({
                "name": e["name"],
                "recommended_m2": adj_m2,
                "recommended_count": adj_cnt,
                "ideal_min_m2": need,
                "tight": True,
            })
    else:
        # Kalan alanı orantılı dağıtarak ideal fide sayısı öner
        remaining = usable_m2 - total_min_needed
        if util_pct >= 72:
            status = "tight"
            headline = (
                f"SIKI AMA UYGULANABİLİR YERLEŞİM (%{util_pct} doluluk): {usable_m2} m² kullanılabilir alana "
                f"{len(feasible)} tür sığabilir; dikey destek (herek/file) ve düzenli budama önerilir."
            )
            tips.append("Boylu bitkileri kuzey kenarda sırığa/fileye alın, alçak ot ve çiçekleri yatak kenarlarına bordür gibi yerleştirin.")
        else:
            status = "ok"
            headline = (
                f"İDEAL ALAN DENGESİ (%{util_pct} başlangıç doluluğu): {usable_m2} m² alanınız seçtiğiniz "
                f"{len(feasible)} tür için oldukça ferah; yaklaşık {round(remaining, 1)} m² ek alanınız kalıyor."
            )
            tips.append("Boş kalan alana kardeş bitkiler (Fesleğen, Kadife Çiçeği, Lavanta) veya kademeli salata yeşillikleri (Marul/Roka/Turp) ekleyebilirsiniz.")

        # Ağırlıklı paylaşım (en fazla %85'ini doldur)
        extra_pool = remaining * 0.65
        for e, base_cnt, need in min_needs:
            share = extra_pool * (need / max(total_min_needed, 0.1))
            alloc_m2 = round(need + share, 2)
            alloc_cnt = max(base_cnt, min(40, int(alloc_m2 / max(e["m2_unit"], 0.05))))
            allocations.append({
                "name": e["name"],
                "recommended_m2": alloc_m2,
                "recommended_count": alloc_cnt,
                "ideal_min_m2": need,
                "tight": False,
            })

    return {
        "total_area_m2": m2,
        "usable_m2": usable_m2,
        "needed_min_m2": total_min_needed,
        "utilization_pct": util_pct,
        "status": status,
        "headline": headline,
        "allocations": allocations,
        "tips": tips,
    }


def build_hobby_weather_care(fc, growing_medium="ground"):
    """7 günlük canlı Open-Meteo verisinden yetiştirme ortamına (açık toprak / mini sera / balkon / kapalı oda)
    uyumlu erken uyarılar ve günlük bakım planı üretir."""
    days = fc.get("days", [])[:7]
    alerts = []
    daily_care = []

    if growing_medium == "indoor":
        alerts.append({
            "severity": "bilgi",
            "type": "Kapalı Ortam (Dış Yağıştan Bağımsız)",
            "date": days[0]["date"] if days else "",
            "text": "Kapalı oda / kabin seçili olduğu için dış yağmur ve rüzgar sulamanızı etkilemez; oda sıcaklığını (15–22°C) ve nemi (%80–90) sabit tutmanız yeterlidir.",
        })
        return {"live": bool(fc.get("live")), "source": fc.get("source", ""), "alerts": alerts, "daily_care": []}

    for d in days:
        dt = d["date"]
        t_lo = float(d["tmin"])
        t_hi = float(d["tmax"])
        rn = float(d["rain_mm"])
        pr = int(d["rain_prob"])
        wn = float(d["wind_kmh"])

        actions = []
        if growing_medium == "greenhouse":
            if t_lo <= 1.0:
                alerts.append({
                    "severity": "yüksek",
                    "type": "Sera İçi Gece Don Uyarısı",
                    "date": dt,
                    "text": f"{dt} gecesi dışarıda {t_lo}°C bekleniyor. Mini sera kapı ve pencerelerini akşamdan sıkıca kapatın; hassas fidelerin üstüne iç don tülü çekin.",
                })
                actions.append("Sera kapısını kapat + iç örtü")
            if t_hi >= 28.0:
                alerts.append({
                    "severity": "orta",
                    "type": "Sera İçi Aşırı Isınma Riski",
                    "date": dt,
                    "text": f"{dt} günü dışarısı {t_hi}°C → sera içi 36–40°C'ye fırlayabilir! Sabah erken havalandırma kapaklarını tamamen açın ve sabah sulama yapın.",
                })
                actions.append("Kapakları tam aç + sabah sula")
            elif rn >= 5.0 or pr >= 65:
                actions.append(f"Dışarıda yağış ({rn}mm) — SERAYA YAĞMUR GİRMEZ, nem yüksek olduğu için az sula + havalandır")
            else:
                actions.append("Sera içi toprak nemini kontrol edip sabah sula")
            if wn >= 38.0:
                alerts.append({
                    "severity": "orta",
                    "type": "Kuvvetli Rüzgar — Sera Örtüsü Kontrolü",
                    "date": dt,
                    "text": f"{dt} günü rüzgar {wn} km/sa. Mini sera naylonunu, klipslerini ve gergi iplerini kontrol edin.",
                })
                actions.append("Sera örtüsünü sabitle")
        elif growing_medium == "pot":
            if t_lo <= 3.0:
                alerts.append({
                    "severity": "yüksek",
                    "type": "Balkon / Saksı Gece Soğuğu",
                    "date": dt,
                    "text": f"{dt} gecesi {t_lo}°C! Saksı kökleri bahçe toprağından daha çabuk üşür; hassas saksıları duvar dibine çekin veya içeri/örtü altına alın.",
                })
                actions.append("Saksıları içeri/örtü altına al")
            if rn >= 5.0 or pr >= 65:
                actions.append(f"Dış yağış ({rn}mm): Balkon üstü kapalıysa normal sula, açık terassa atla")
            elif t_hi >= 32.0:
                alerts.append({
                    "severity": "orta",
                    "type": "Saksıda Hızlı Kuruma (Sıcak)",
                    "date": dt,
                    "text": f"{dt} günü {t_hi}°C — balkon saksıları bahçe toprağından 2 kat hızlı kurur. Sabah erken bolca sulayıp öğle güneşinde gölgeleyin.",
                })
                actions.append("Sabah derin saksı sulaması")
            else:
                actions.append("Parmak testiyle kuruyan saksıları sabah sula")
            if wn >= 35.0:
                alerts.append({
                    "severity": "orta",
                    "type": "Balkon Rüzgar Güvenliği",
                    "date": dt,
                    "text": f"{dt} günü rüzgar {wn} km/sa. Korkuluk/yüksek askı saksılarını devrilmeye karşı yere indirin.",
                })
                actions.append("Yüksek saksıları yere indir")
        else:
            # Açık bahçe toprağı (ground) veya açık yükseltilmiş yatak (raised)
            if t_lo <= 3.0:
                alerts.append({
                    "severity": "yüksek",
                    "type": "Gece Soğuğu / Don Uyarısı",
                    "date": dt,
                    "text": f"{dt} gecesi {t_lo}°C bekleniyor! Hassas fideleri akşamdan zirai don tülüyle örtün.",
                })
                actions.append("Akşam don örtüsü çekin")
            if rn >= 5.0 or pr >= 65:
                actions.append(f"Sulamayı İPTAL edin ({rn} mm yağış)")
                if rn >= 20.0:
                    alerts.append({
                        "severity": "orta",
                        "type": "Kuvvetli Yağış / Drenaj Uyarısı",
                        "date": dt,
                        "text": f"{dt} günü {rn} mm kuvvetli yağış bekleniyor. Yatak drenajlarını kontrol edin, sulamayı kapatın.",
                    })
            elif t_hi >= 33.0:
                alerts.append({
                    "severity": "orta",
                    "type": "Sıcak Stresi & Buharlaşma",
                    "date": dt,
                    "text": f"{dt} günü {t_hi}°C sıcaklık bekleniyor. Sabah 06:00–08:00 arası derin sulama yapın; gölge çiçeklerini koruyun.",
                })
                actions.append("Sabah derin sulama + öğle gölgeleme")
            else:
                actions.append("Sabah erken kontrol & gerekiyorsa kök dibi sulama")
            if wn >= 35.0:
                alerts.append({
                    "severity": "orta",
                    "type": "Kuvvetli Rüzgar",
                    "date": dt,
                    "text": f"{dt} günü rüzgar {wn} km/sa. Domates/Gül/Fasulye destek iplerini sıkılaştırın, sprey ilaçlama yapmayın.",
                })
                actions.append("Herek & ip sabitleme")

        daily_care.append({
            "date": dt,
            "icon": d["icon"],
            "desc": d["desc"],
            "tmin": t_lo,
            "tmax": t_hi,
            "rain_mm": rn,
            "rain_prob": pr,
            "wind_kmh": wn,
            "action": " · ".join(actions),
        })

    if not alerts and days:
        alerts.append({
            "severity": "bilgi",
            "type": "Hava Dengeli",
            "date": days[0]["date"],
            "text": "Önümüzdeki 7 günde seçtiğiniz yetiştirme ortamı için ekstrem don, fırtına veya aşırı sıcak dalgası beklenmiyor.",
        })

    return {"live": bool(fc.get("live")), "source": fc.get("source", ""), "alerts": alerts[:8], "daily_care": daily_care}


def analyze_hobby(
    lat, lon,
    area_m2=20.0,
    sun_exposure="full",
    growing_medium="ground",
    selected_plants=None,
    soil_photo=None,
):
    """Hobi Bahçesi tam analiz motoru."""
    lat = float(lat)
    lon = float(lon)
    area_m2 = max(0.5, min(2000.0, float(area_m2 or 20.0)))
    sun_exposure = sun_exposure if sun_exposure in SUN_LABELS else "full"
    growing_medium = growing_medium if growing_medium in MEDIUM_LABELS else "ground"
    selected_plants = [str(x).strip() for x in (selected_plants or []) if str(x).strip()]

    # Paralel canlı veri çekimi (tek nokta — yerleşim/bina engellemesi YOK, ev bahçesi serbest!)
    with ThreadPoolExecutor(max_workers=4) as ex:
        f_geo = ex.submit(S.reverse_geocode, lat, lon)
        f_soil = ex.submit(S.get_soil, lat, lon)
        f_clim = ex.submit(S.get_climate, lat, lon)
        f_elev = ex.submit(S.get_elevation, lat, lon)
        f_fc = ex.submit(S.get_forecast, lat, lon, 7)
        geo = f_geo.result()
        sg_soil = f_soil.result()
        clim = f_clim.result()
        elev = f_elev.result()
        fc = f_fc.result()

    S.apply_lapse_rate(clim, elev)

    # Hibrit toprak profili (isteğe bağlı fotoğraf varsa SoilGrids ile birleştir, yoksa SoilGrids esas al)
    sg_code = S.soilgrids_to_detailed_class(sg_soil, lat=lat, lon=lon)
    ph = float(sg_soil.get("ph", 7.1))
    photo_used = bool(soil_photo and soil_photo.get("code") in S.SOIL_PROFILES)

    if photo_used:
        soil_code = soil_photo["code"]
        soil_prof = S.SOIL_PROFILES[soil_code]
        sg_prof = S.SOIL_PROFILES[sg_code]
        if sg_soil.get("soil_unavailable"):
            soil_source = f"Toprak Fotoğrafı ML ({soil_prof['name']}) — SoilGrids şu an erişilemedi"
        elif soil_code == sg_code:
            soil_source = f"Hibrit ML Doğrulandı: Fotoğraf ({soil_prof['name']}) + {sg_soil['source']} (pH {ph})"
        else:
            soil_source = f"Hibrit ML: Yüzey Fotoğrafı ({soil_prof['name']}) + Doğal Alt Toprak ({sg_prof['name']}, pH {ph})"
    else:
        soil_code = sg_code
        soil_prof = S.SOIL_PROFILES[soil_code]
        soil_source = sg_soil.get("source", f"ISRIC SoilGrids 250m (pH {ph})")

    soil_unavail = bool(sg_soil.get("soil_unavailable") and not photo_used)
    # Ortama özel toprak/karışım reçetesi: Saksı/Balkon ve Kapalı Odada doğal arazi kükürt/kompost hesabı YAPMA!
    if growing_medium == "indoor" or sun_exposure == "dark":
        recipe_title = "Kapalı Mantar Ortamı Substrat Reçetesi (Bahçe Toprağı Kullanılmaz)"
        soil_recipe = [
            {"material": "Hazır Misel Sarılı Pastörize Kompost / Saman Poşeti", "amount": f"{max(2, round(area_m2 * 4))} kg (~{max(1, round(area_m2 / 2))} adet 5–10 kg blok)", "why": "Mantar normal bahçe toprağında yetişmez; steril besin ortamı şarttır"},
            {"material": "Steril Örtü Toprağı (Kültür Mantarı için: %80 Torf + %20 Kireçtaşı)", "amount": f"{max(4, round(area_m2 * 6))} L", "why": "İstiridye mantarında gerekmez; kültür mantarında şapka oluşumu için 4 cm serilir"},
            {"material": "Dijital Higrometre + Klorsuz Su Sisleme Fısfısı", "amount": "1 set", "why": "Ortam nemini %80–90 ve sıcaklığı 15–22°C bandında takip etmek için"},
        ]
    elif growing_medium == "pot":
        recipe_title = f"Saksı / Balkon Hazır Toprak Karışım Oranı ({area_m2} m² alan için)"
        est_liters = max(30, round(area_m2 * 22))
        soil_recipe = [
            {"material": "Kaliteli Elenmiş Torf / Hindistan Cevizi Torfu (%55)", "amount": f"~{round(est_liters * 0.55)} L", "why": "Saksıyı hafif tutar, köklerin rahat nefes almasını sağlar"},
            {"material": "Olgun Kompost / Solucan Gübresi (%25)", "amount": f"~{round(est_liters * 0.25)} L", "why": "Saksı bitkilerine uzun süreli doğal besin sağlar"},
            {"material": "Tarım Perliti veya İnce Pomza (%20)", "amount": f"~{round(est_liters * 0.20)} L", "why": "Saksıda sıkışmayı ve kök çürüklüğünü önler"},
            {"material": "İri Ponza / Çakıl (Saksı Altı Drenaj Katmanı)", "amount": f"~{max(5, round(est_liters * 0.12))} L", "why": "Her saksının tabanına 2–3 cm serilerek fazla suyu süzer"},
        ]
    elif growing_medium == "raised":
        recipe_title = f"Yükseltilmiş Yatak Dolgu Karışımı (30 cm derinlik · {area_m2} m²)"
        bed_l = max(120, round(area_m2 * 240))
        soil_recipe = [
            {"material": "Elenmiş Bahçe Tınlı Toprağı (%50)", "amount": f"~{round(bed_l * 0.50)} L", "why": "Yükseltilmiş yatağın mineral ana gövdesini oluşturur"},
            {"material": "Olgun Kompost / Yanmış Çiftlik Gübresi (%30)", "amount": f"~{round(bed_l * 0.30)} L", "why": "Zengin organik besin ve mikrobiyal canlılık sağlar"},
            {"material": "Torf + İri Perlit / Pomza (%20)", "amount": f"~{round(bed_l * 0.20)} L", "why": "Yatağın hafif, gevşek ve mükemmel drenajlı kalmasını sağlar"},
        ]
    else:
        recipe_title = f"{area_m2} m² Doğal Toprak İyileştirme Reçetesi"
        soil_recipe = [] if soil_unavail else S.build_soil_amendment_recipe(soil_code, area_m2=area_m2, ph=ph)

    soil_summary = {
        "code": soil_code,
        "name": (
            "Kapalı Ortam — Pastörize Substrat Gerekli"
            if (growing_medium == "indoor" or sun_exposure == "dark")
            else ("Saksı / Balkon — Hazır Karışım Kullanılır" if growing_medium == "pot" and not photo_used else ("Toprak Verisi Alınamadı (Fotoğraf Yükleyebilirsiniz)" if soil_unavail else soil_prof["name"]))
        ),
        "base_texture": soil_prof["base_texture"],
        "suitability_status": (
            "Özel Substrat / Karışım"
            if growing_medium in ("pot", "raised", "indoor") or sun_exposure == "dark"
            else ("SoilGrids Erişilemedi" if soil_unavail else soil_prof["suitability_status"])
        ),
        "suitability_level": "good" if growing_medium in ("pot", "raised", "indoor") else ("medium" if soil_unavail else soil_prof["suitability_level"]),
        "summary": (
            "Saksı / Balkon modunda bölgenin doğal zemin toprağı yerine aşağıda verilen hafif ve drenajlı hazır saksı karışımı kullanılır."
            if growing_medium == "pot" and not photo_used
            else (
                "Kapalı mantar ortamında bahçe toprağı kullanılmaz; pastörize kompost/saman blokları kullanılır."
                if (growing_medium == "indoor" or sun_exposure == "dark")
                else ("ISRIC SoilGrids sunucusuna şu an ulaşılamadığı için ezberden toprak türü uydurulmadı. Tekrar deneyebilir veya toprak fotoğrafı yükleyebilirsiniz." if soil_unavail else soil_prof["summary"])
            )
        ),
        "drainage": "-" if soil_unavail else soil_prof["drainage"],
        "water_retention": "-" if soil_unavail else soil_prof["water_retention"],
        "ph": None if (soil_unavail or growing_medium in ("pot", "indoor") or sun_exposure == "dark") else ph,
        "clay": None if (soil_unavail or growing_medium in ("pot", "indoor") or sun_exposure == "dark") else sg_soil.get("clay"),
        "sand": None if (soil_unavail or growing_medium in ("pot", "indoor") or sun_exposure == "dark") else sg_soil.get("sand"),
        "organic": None if (soil_unavail or growing_medium in ("pot", "indoor") or sun_exposure == "dark") else sg_soil.get("organic"),
        "photo_used": photo_used,
        "soil_unavailable": soil_unavail,
        "source": soil_source,
        "recipe_title": recipe_title,
        "fixes": [] if (soil_unavail or growing_medium in ("pot", "indoor")) else soil_prof["fixes"],
        "amendment_recipe": soil_recipe,
        "good_for": [] if soil_unavail else soil_prof["good_for"],
        "avoid_without_fix": [] if soil_unavail else soil_prof["avoid_without_fix"],
    }

    # Güneş açısı & mini sera / yerleşim planı
    solar = compute_solar_and_greenhouse(lat, sun_exposure, growing_medium, area_m2, clim, soil_code)

    # Kullanıcının seçtiği bitkileri değerlendir
    user_evals = []
    resolved_names = []
    seen_sel = set()
    for raw_name in selected_plants:
        key = _find_hobby_key(raw_name)
        if key:
            if key in seen_sel:
                continue
            seen_sel.add(key)
            resolved_names.append(key)
            user_evals.append(_evaluate_single_plant(
                key, HOBBY_PLANTS[key], clim, soil_code, ph, sun_exposure, growing_medium, area_m2
            ))
        else:
            # 1.676 EcoCrop yedeği
            custom = _evaluate_custom_ecocrop(raw_name, clim, sg_soil, sun_exposure, growing_medium)
            if custom and custom["name"] not in seen_sel:
                seen_sel.add(custom["name"])
                resolved_names.append(custom["name"])
                user_evals.append(custom)

    # Kardeş / Zararlı komşuluk ve Alan Bütçesi denetimleri
    companion_audit = audit_companions_and_conflicts(resolved_names)
    space_audit = audit_space_budget(user_evals, area_m2)

    # PARSELL'in kendi önerileri:
    # 1) "En İyiler": Tüm kategorilerden dengeli en iyi 10 tür
    # 2) Her kategori sekmesi ("Sebze", "Meyve & Çalı", "Çiçek & Süs", "Aromatik Ot", "Tahıl & Baklagil"):
    #    "En İyiler"deki 10 ürünü TEKRARLAMADAN, o kategoriye özel 10'ar yeni uygun ürün (72 özel hobi + FAO EcoCrop Türkçe türler)
    all_recs = []
    for k, p in HOBBY_PLANTS.items():
        ev = _evaluate_single_plant(k, p, clim, soil_code, ph, sun_exposure, growing_medium, area_m2)
        all_recs.append(ev)
    all_recs.sort(key=lambda x: (-x["score"], abs(x["m2_unit"] - 0.35)))

    POT_FRIENDLY_ECO_FRUITS = {"Kamkat", "Siyah Frenk Üzümü", "Kırmızı Frenk Üzümü", "Çilek", "Ahududu", "Yaban Mersini"}

    def _eco_topup_category(hobby_cat, eco_cats, excl_norm, need_n):
        if need_n <= 0 or sun_exposure in ("dark", "shade") or growing_medium == "indoor":
            return []
        # Balkon / saksıda tarla tahılları ve büyük meyve ağaçları önerilmez!
        if growing_medium == "pot" and hobby_cat == "Tahıl & Baklagil":
            return []
        # Mini serada büyük meyve ağaçları önerilmez!
        if growing_medium in ("pot", "greenhouse") and hobby_cat == "Meyve & Çalı":
            allow_fruits = POT_FRIENDLY_ECO_FRUITS
        else:
            allow_fruits = None
        try:
            import ecocrop
            d = ecocrop.load()
            fuel_dummy = {"diesel": {"avg": 50, "low": 47, "high": 53}}
            out_cards = []
            seen_loc = set(excl_norm)
            for r in d.itertuples(index=False):
                sci = str(r.ScientificName)
                if sci not in ecocrop.TR_NAME:
                    continue
                cat_tr = ecocrop._pick_category(r.CAT)
                if cat_tr not in eco_cats:
                    continue
                disp = ecocrop.TR_NAME[sci]
                if allow_fruits is not None and disp not in allow_fruits:
                    continue
                if growing_medium == "pot" and disp in ("Karpuz", "Kavun", "Bal Kabağı", "Misk Kabağı", "Enginar", "Kuşkonmaz"):
                    continue
                dl = _tr_norm(disp)
                if dl in seen_loc or any(dl == s or (len(s) >= 4 and (dl.startswith(s + " ") or s.startswith(dl + " "))) for s in seen_loc):
                    continue
                card = ecocrop._build_evaluated_card(r, disp, clim, sg_soil, 0.02, fuel_dummy)
                sc = int(card["success"])
                if sun_exposure == "partial":
                    sc = max(45, sc - 8)
                if sc < 58:
                    continue
                seen_loc.add(dl)
                g = card.get("guide", {})
                v = "UYGUN" if sc >= 70 else "KOŞULLU UYGUN"
                vc = "yes" if sc >= 70 else "conditional"
                m2_u = 0.25 if hobby_cat in ("Tahıl & Baklagil", "Aromatik Ot") else (3.0 if hobby_cat == "Meyve & Çalı" else 0.35)
                pot_cm = 45 if hobby_cat == "Meyve & Çalı" else 28
                out_cards.append({
                    "name": disp,
                    "category": hobby_cat,
                    "verdict": v,
                    "verdict_code": vc,
                    "score": sc,
                    "m2_unit": m2_u,
                    "min_cnt": 2 if m2_u >= 1.0 else 4,
                    "pot_ok": (hobby_cat != "Meyve & Çalı"),
                    "pot_cm": pot_cm,
                    "sun_pref": "Tam Güneş / Yarı Gölge",
                    "water_need": "düşük-orta" if hobby_cat == "Tahıl & Baklagil" else "orta",
                    "indoor_substrate": False,
                    "invasive_root": False,
                    "tall_trellis": False,
                    "reasons_pos": [f"Bölge iklimi ve toprak verisine göre FAO EcoCrop uyumu %{sc}."],
                    "reasons_neg": [],
                    "conditions": [] if vc == "yes" else [card.get("suitability_note", "Orta düzey bölgesel uyum.")],
                    "guide": {
                        "gunes_konum": "Bölgenizin güneş ve iklim verilerine göre bol aydınlık, hava sirkülasyonu olan bir nokta seçin.",
                        "toprak_saksi": g.get("toprak", "Drenajı iyi, organik maddece zengin tınlı toprak kullanın."),
                        "ekim_dikim": g.get("ekim", "Don tehlikesi geçtikten sonra uygun sıra mesafesiyle ekim yapın."),
                        "sulama": g.get("sulama", "Toprak nemini kontrol ederek sabah erken kök dibinden sulayın."),
                        "gubreleme": g.get("gubre", "Ekim öncesi olgun kompost, büyüme döneminde dengeli organik besin verin."),
                        "budama_bakim": g.get("bakim", "Kuruyan yaprakları temizleyin, düzenli ot ve havalandırma bakımı yapın."),
                        "hastalik_zararli": g.get("ilac", "Doğal arap sabunu, neem yağı ve sarı yapışkan tuzakla önlem alın."),
                        "hasat_ciceklenme": g.get("hasat", "Olgunluk belirtilerine göre sabah serinliğinde hasat edin."),
                    },
                })
            out_cards.sort(key=lambda x: -x["score"])
            return out_cards[:need_n]
        except Exception:
            return []

    # 1) Tüm uygun küratörlü havuzları kategori bazlı çıkar
    curated_pools = {}
    for cat in ("Sebze", "Meyve & Çalı", "Çiçek & Süs", "Aromatik Ot", "Özel Kültür (Mantar)"):
        curated_pools[cat] = [r for r in all_recs if r["category"] == cat and r["verdict_code"] != "no"]

    # Tahıl & Baklagil başlangıç havuzu (EcoCrop'tan)
    grain_pool = _eco_topup_category("Tahıl & Baklagil", {"Tahıl", "Baklagil"}, set(), 14)

    # 2) "En İyiler" (Tam 10 dengeli ürün)
    top_recs = []
    seen_top = set()
    if sun_exposure == "dark" or growing_medium == "indoor":
        round_cats = ["Özel Kültür (Mantar)"]
    elif growing_medium == "pot":
        round_cats = ["Sebze", "Çiçek & Süs", "Aromatik Ot", "Meyve & Çalı"]
    else:
        round_cats = ["Sebze", "Çiçek & Süs", "Meyve & Çalı", "Aromatik Ot", "Tahıl & Baklagil"]
    all_pools_for_top = {**curated_pools, "Tahıl & Baklagil": grain_pool}
    for _ in range(4):
        for cat in round_cats:
            pool = [r for r in all_pools_for_top.get(cat, []) if r["verdict_code"] == "yes" and _tr_norm(r["name"]) not in seen_top]
            if pool and len(top_recs) < 10:
                top_recs.append(pool[0])
                seen_top.add(_tr_norm(pool[0]["name"]))
    if len(top_recs) < 10:
        for r in all_recs + (grain_pool if growing_medium != "pot" else []):
            if r["verdict_code"] != "no" and _tr_norm(r["name"]) not in seen_top:
                top_recs.append(r)
                seen_top.add(_tr_norm(r["name"]))
            if len(top_recs) >= 10:
                break

    # 3) Her kategori sekmesi: "En İyiler"de OLMAYAN 10 yeni uygun ürün!
    ECO_CAT_MAP = {
        "Sebze": {"Sebze", "Kök/Yumru"},
        "Meyve & Çalı": {"Meyve/Kuruyemiş"},
        "Çiçek & Süs": {"Süs bitkisi/Çiçek"},
        "Aromatik Ot": {"Tıbbi/Aromatik", "İçecek/Baharat"},
        "Tahıl & Baklagil": {"Tahıl", "Baklagil"},
    }
    recs_by_cat = {}
    if sun_exposure == "dark" or growing_medium == "indoor":
        target_cats = ("Özel Kültür (Mantar)",)
    elif growing_medium == "pot":
        target_cats = ("Sebze", "Meyve & Çalı", "Çiçek & Süs", "Aromatik Ot")
    else:
        target_cats = ("Sebze", "Meyve & Çalı", "Çiçek & Süs", "Aromatik Ot", "Tahıl & Baklagil")
    for cat in target_cats:
        base_pool = grain_pool if cat == "Tahıl & Baklagil" else curated_pools.get(cat, [])
        fresh = [r for r in base_pool if _tr_norm(r["name"]) not in seen_top][:10]
        if len(fresh) < 10 and cat in ECO_CAT_MAP:
            excl_here = set(seen_top) | {_tr_norm(x["name"]) for x in fresh}
            extra = _eco_topup_category(cat, ECO_CAT_MAP[cat], excl_here, 10 - len(fresh))
            fresh = fresh + extra
        # Çok az seçenek kalan (örn. karanlık/gölge) durumda boş kalmaması için yalnızca gerekirse mevcut havuzdan göster
        if not fresh and base_pool:
            fresh = base_pool[:10]
        if fresh:
            recs_by_cat[cat] = fresh[:10]

    # 7 günlük hobi hava durumu erken uyarısı & günlük bakım
    weather_care = build_hobby_weather_care(fc, growing_medium=growing_medium)

    return {
        "location": geo,
        "lat": lat,
        "lon": lon,
        "elevation_m": elev,
        "area_m2": area_m2,
        "sun_exposure": sun_exposure,
        "growing_medium": growing_medium,
        "climate": clim,
        "soil": soil_summary,
        "solar": solar,
        "user_picks": user_evals,
        "companion_audit": companion_audit,
        "space_audit": space_audit,
        "recommended_top": top_recs,
        "recommended_by_category": recs_by_cat,
        "weather_care": weather_care,
    }


# ===================== AŞAMA 2: KESİN EKİLECEKLER İÇİN KİŞİSEL PLAN & EŞLEŞTİRME =====================
MONTH_NAMES_TR = [
    "", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]

# Bitki gruplarına göre gerçek ekim ayları, minimum gece sıcaklığı ve bakım/budama kilometre taşları
WARM_ANNUALS = {
    "Domates", "Çeri Domates", "Biber", "Patlıcan", "Salatalık", "Kabak",
    "Fasulye", "Fesleğen", "Kadife Çiçeği", "Begonya", "Petunya", "Akşam Sefası", "Sardunya",
    "Bamya", "Semizotu", "Kavun", "Karpuz",
}
COOL_GREENS_ROOTS = {
    "Marul", "Ispanak", "Roka", "Turp", "Havuç", "Taze Soğan", "Pırasa",
    "Bezelye", "Brokoli", "Patates", "Pazı", "Maydanoz", "Dereotu", "Kişniş", "Menekşe",
}
AUTUMN_BULBS = {"Lale", "Sümbül", "Nergis", "Sarımsak"}
MED_DRY_HERBS = {"Lavanta", "Biberiye", "Kekik", "Adaçayı", "Aloe Vera", "Kaktüs / Sukulent"}
WOODY_FRUITS = {"İncir", "Nar", "Üzüm (Asma)", "Kiraz", "Zeytin", "Kayısı", "Böğürtlen", "Ahududu", "Yaban Mersini", "Bodur Limon", "Avokado", "Kivi"}


def _plant_season_profile(name, p, clim):
    """Bölgenin kış/yaz sıcaklığına göre o bitkinin ideal ekim aylarını ve minimum gece sıcaklığını verir."""
    win_t = float(clim.get("winter_t", 4.0))
    mild_coast = win_t >= 8.0
    cold_highland = win_t <= 0.5

    if p.get("indoor_substrate"):
        return {
            "sow_months": list(range(1, 13)),
            "season_label": "Yıl Boyu (Kapalı, 15–22°C ve %80–90 nemli ortamda)",
            "min_night_c": 12.0,
            "water_freq_days": 1,
            "water_group": "Kapalı Nem & Sisleme (%80–90 nem)",
        }
    if name in WARM_ANNUALS:
        months = [3, 4, 5] if mild_coast else ([5, 6] if cold_highland else [4, 5, 6])
        lbl = "Mart ortası – Mayıs" if mild_coast else ("Mayıs ortası – Haziran (don sonrası)" if cold_highland else "Nisan ortası – Haziran")
        return {
            "sow_months": months,
            "season_label": f"İlkbahar (Toprak >15°C): {lbl}",
            "min_night_c": 11.0,
            "water_freq_days": 2 if p["water_need"] == "yüksek" else 3,
            "water_group": "Yüksek Su & Tam Güneş (2 günde 1)" if p["water_need"] == "yüksek" else "Orta-Yüksek Su (Haftada 2–3)",
        }
    if name in AUTUMN_BULBS:
        return {
            "sow_months": [9, 10, 11],
            "season_label": "Sonbahar (Eylül sonu – Kasım; kış soğuklaması için şart)",
            "min_night_c": -4.0,
            "water_freq_days": 5,
            "water_group": "Az–Orta Su (Haftada 1–2, drenajlı)",
        }
    if name in COOL_GREENS_ROOTS:
        months = [2, 3, 4, 9, 10, 11] if mild_coast else [3, 4, 5, 8, 9, 10]
        lbl = "Şubat–Nisan ve Eylül–Kasım" if mild_coast else "Mart–Mayıs (İlkbahar) ve Ağustos sonu–Ekim (Sonbahar)"
        return {
            "sow_months": months,
            "season_label": f"Serin Mevsimler: {lbl}",
            "min_night_c": 3.0 if name != "Patates" else 7.0,
            "water_freq_days": 2 if p["water_need"] in ("yüksek", "orta-yüksek") else 3,
            "water_group": "Orta-Yüksek Su (Haftada 2–3, serin/nemli)",
        }
    if name in MED_DRY_HERBS:
        months = [3, 4, 5, 9, 10]
        return {
            "sow_months": months,
            "season_label": "İlkbahar (Mart–Mayıs) veya Sonbahar (Eylül–Ekim)",
            "min_night_c": 4.0,
            "water_freq_days": 7,
            "water_group": "Az Su / Kurakçıl (Haftada 1, bol drenaj)",
        }
    if name in WOODY_FRUITS:
        months = [2, 3, 4, 11] if mild_coast else [3, 4, 10, 11]
        if name == "Bodur Limon":
            months = [4, 5, 6] if not mild_coast else [3, 4, 5, 9, 10]
        return {
            "sow_months": months,
            "season_label": "İlkbahar (Mart–Nisan) veya Sonbahar fidan dikimi (Ekim–Kasım)" if name != "Bodur Limon" else "İlkbahar (Nisan–Mayıs, don riski sonrası)",
            "min_night_c": 4.0 if name == "Bodur Limon" else -2.0,
            "water_freq_days": 5 if p["water_need"] in ("düşük", "düşük-orta") else 3,
            "water_group": "Az Su / Derin Sulama (Haftada 1)" if p["water_need"] in ("düşük", "düşük-orta") else "Orta Su (Haftada 2–3)",
        }
    # Çilek, Gül, Ortanca, Yasemin, Karanfil, Krizantem, Küpe Çiçeği, Nane, Melisa
    months = [3, 4, 5, 9, 10]
    if p["sun"] == "shade":
        wg = "Yarı Gölge / Gölge & Düzenli Nem (2–3 günde 1)"
    elif p["water_need"] in ("yüksek", "orta-yüksek"):
        wg = "Orta-Yüksek Su (Haftada 2–3)"
    else:
        wg = "Orta Su (Haftada 2)"
    return {
        "sow_months": months,
        "season_label": "İlkbahar (Mart–Mayıs) veya Sonbahar (Eylül–Ekim)",
        "min_night_c": 5.0 if name in ("Küpe Çiçeği", "Yasemin") else 2.0,
        "water_freq_days": 2 if p["water_need"] == "yüksek" else 3,
        "water_group": wg,
    }


def _care_milestones_for(name, p):
    """Bitkiye özel tarihli ekim, budama, bağlama, gübreleme ve hasat adımlarını üretir (hafta ofseti)."""
    if p.get("indoor_substrate"):
        return [
            (0, "Kurulum", "Pastörize hazır kompost/misel kitini 18–22°C karanlık/loş rafa yerleştirin, eldivenle hijyen sağlayın."),
            (2, "Şoklama / Nem", "Misel tamamen beyazlaşınca sıcaklığı 15–18°C'ye çekin, günde 2–3 kez klorsuz suyla fısfıs sisleme başlatın."),
            (3, "Havalandırma", "Pin (iğne başı) çıkışı görülünce CO₂ atımı için günde 3 kez kısa taze hava akışı verin."),
            (4, "1. Flaş Hasat", "Şapkalar tam açılmadan döndürerek hasat edin; yüzeyi temizleyip nemi koruyun."),
            (6, "2. Flaş Hasat", "10–14 gün dinlenme sonrası ikinci mantar dalgasını toplayın."),
        ]
    if name in ("Domates", "Çeri Domates"):
        return [
            (0, "Dikim", "Fideleri alt 2 yaprağı kopararak derin dikin, can suyu + 1 avuç solucan gübresi verin."),
            (2, "Herek / İpe Bağlama", "1.8 m herek veya ip desteği kurun; gövdeyi 8-şeklinde gevşek bağlayın."),
            (3, "Budama (Koltuk Alma)", "Gövde-dal arasındaki yan koltuk filizlerini sabah elle temizleyin; yere değen en alt yaprakları alın."),
            (5, "Besleme & Koruma", "İlk çiçek ve küçük meyvelerde potasyum-kalsiyum organik besin verin; yaprak altlarını beyazsinek için kontrol edin."),
            (7, "2. Budama & İp", "Uç büyüdükçe yeni bağ atın, sıkışan iç yaprakları hafif seyreltin (havalandırma mildiyöyü önler)."),
            (10, "Hasat Başlangıcı", "Kızaran meyveleri sabah serinliğinde makasla toplayın; sezon boyu haftalık koltuk temizliğine devam edin."),
        ]
    if name in ("Biber", "Patlıcan"):
        return [
            (0, "Dikim", "Gece sıcaklığı 13°C üzerindeyken fidenin kök boğazını gömmeden dikin ve can suyu verin."),
            (2, "Uç / Kral Çiçeği", "İlk çataldaki kral çiçeğini koparın ki bitki güçlü dallanıp 2 kat fazla ürün versin."),
            (4, "Destek & Gübre", "Kısa destek çubuğu bağlayın; 15 günde bir solucan gübresi şerbeti + kalsiyum takviyesi yapın."),
            (6, "Zararlı Kontrolü", "Yaprak altlarında yaprak biti/kırmızı örümcek kontrolü yapın; gerekirse akşam arap sabunu + neem yağı uygulayın."),
            (9, "Hasat Başlangıcı", "Meyveler parlak ve diri iken dalı kırmadan makasla keserek hasat edin."),
        ]
    if name in ("Salatalık", "Kabak", "Fasulye", "Bezelye"):
        return [
            (0, "Ekim / Dikim", "Tohum veya fideyi bol kompostlu yatağa yerleştirin; sarılıcı türler için file/sırık kurun."),
            (2, "Yönlendirme", "Sürgünleri tel/fileye nazikçe yönlendirin; yüzey kurumasın diye ince saman malç serin."),
            (4, "Budama & Besleme", "En alttaki 30 cm'de sıkışan yaprak/yan filizleri hafif temizleyin; organik sıvı gübre verin."),
            (6, "Külleme Önlemi", "Yaprakları asla ıslatmayın; beyaz pudra başlarsa erken dönemde karbonat/kükürt spreyi uygulayın."),
            (7, "Düzenli Hasat", "Meyveler körpeyken 2–3 günde bir toplayın — topladıkça bitki yeni çiçek ve meyve üretir."),
        ]
    if name in ("Gül", "Ortanca", "Lavanta", "Sardunya", "Krizantem", "Karanfil", "Petunya", "Begonya", "Küpe Çiçeği"):
        return [
            (0, "Dikim", "Drenajlı toprak/saksıya yerleştirin; kök çevresine 4 cm malç serin (asit seven Ortanca'da çam kabuğu)."),
            (2, "Uç Alma / Şekil", "Cılız uzayan uçları hafif çimdikleyerek gür dallanma ve daha çok tomurcuk teşvik edin."),
            (4, "Çiçek Besini", "Fosfor-potasyum ağırlıklı organik çiçek besini (Ortanca'da asidik gübre + demir şelatı) verin."),
            (6, "Solmuş Çiçek Kesimi", "Solan çiçek başlarını bir alt yaprak boğumunun üzerinden makasla kesin — yeni çiçek dalgası başlar."),
            (8, "Hastalık Kontrolü", "Sabah sadece kök dibinden sulayın; yaprak biti görülürse arap sabunu + neem yağı uygulayın."),
            (12, "Sezon Sonu Budama", "Çiçeklenme bitince (Lavanta 1/3 yeşil sürgün; Gül ilkbaharda 4–5 göz) şekil budaması yapın."),
        ]
    if name in WOODY_FRUITS:
        return [
            (0, "Fidan Dikimi", "Drenajlı geniş çukur veya büyük saksıya (aşı noktası 10 cm yukarıda) dikip hereğe bağlayın."),
            (2, "Malç & İlk Sulama", "Kök çevresine 5–6 cm organik malç serin; gövde dibine değdirmeyin."),
            (4, "Dip Sürgünü Temizliği", "Aşı altından veya kökten çıkan yabani sürgünleri keskin makasla dipten alın."),
            (8, "Besleme & Şekil", "Organik kompost + potasyum takviyesi yapın; içe doğru büyüyen zayıf dalları seyreltin."),
            (16, "Mevsimsel Bakım", "Yaz sıcaklarında sabit tempoda derin sulayın (meyve çatlamasını önler); kış sonu taç budaması planlayın."),
        ]
    if name in ("Fesleğen", "Nane", "Maydanoz", "Dereotu", "Biberiye", "Kekik", "Adaçayı", "Melisa", "Kişniş"):
        return [
            (0, "Ekim / Dikim", "Nane için bariyer saksı, Akdeniz otları için bol perlitli süzek toprak hazırlayıp dikin."),
            (2, "İlk Uç Alma", "Fesleğen/Nane 15 cm olunca üst 2. boğumdan uç alın — çalı gibi gürleşir."),
            (4, "Biçim & Hasat", "Dış yapraklardan veya sürgün uçlarından düzenli makasla keserek hasat edin."),
            (6, "Çiçek Tomurcuğu Kesimi", "Fesleğen/Nane/Roka'da çiçek sapı belirirse hemen kesin (yaprak kalitesi ve aroması korunur)."),
            (10, "Gençleştirme Budaması", "Odunlaşmayı önlemek için sürgünlerin 1/3'ünü kısaltıp hafif kompost ekleyin."),
        ]
    # Marul, Ispanak, Roka, Turp, Havuç, Taze Soğan, Çilek, Brokoli, Patates, Pazı, Sarımsak, Lale, Sümbül, Nergis
    return [
        (0, "Ekim / Dikim", "Taşsız, gevşek ve kompostlu yatağa uygun aralıkla tohum/fide yerleştirin."),
        (2, "Seyreltme", "Sık çıkan fideleri (Turp/Havuç/Ispanak) makasla seyreltin ki kök ve yapraklar iri gelişsin."),
        (4, "Boğaz / Malç & Besin", "Patateste boğaz doldurma, Çilek'te saman malç serimi ve hafif solucan gübresi şerbeti yapın."),
        (6, "İlk Hasat", "Dış yapraklardan veya olgunlaşan köklerden sabah serinliğinde taze hasat başlatın."),
        (9, "Kademeli Yenileme", "Boşalan şeritlere 2. parti tohum ekerek sezon boyu kesintisiz taze ürün alın."),
    ]


def _build_zone_groups(final_evals, growing_medium):
    """Seçilen bitkileri aynı su, güneş ve toprak isteğine göre yan yana dikilebilecek bahçe bölgelerine ayırır."""
    zones = {
        "high_sun": {"title": "Bölge A — Güneşli & Sık Sulama Yatağı (2 günde 1)", "why": "Aynı damla sulama hattına veya aynı sulama rutinine bağlanabilirler; bol güneş ve düzenli nem severler.", "plants": []},
        "mid_sun": {"title": "Bölge B — Güneşli & Orta Sulama Yatağı (Haftada 2–3)", "why": "Dengeli su ve besin isterler; birlikte kolayca yönetilirler.", "plants": []},
        "dry_med": {"title": "Bölge C — Az Su / Kurakçıl & Drenajlı Alan (Haftada 1)", "why": "Çok su köklerini çürütür! Sık sulanan sebzelerden ayrı, bol perlitli/çakıllı yüksek kenarda yan yana dikilmelidirler.", "plants": []},
        "shade": {"title": "Bölge D — Yarı Gölge / Gölge & Serin Köşe", "why": "Öğle güneşinden korunaklı, serin ve nemli duvar/ağaç altı köşesinde yan yana harika gelişirler.", "plants": []},
        "isolated": {"title": "Bölge E — Ayrı Saksı / İzole Özel Ortam", "why": "İstilacı kök (Nane), özel asidik torf (Yaban Mersini/Ortanca kireçli zeminde) veya kapalı karanlık alan (Mantar) gerektiği için ayrı tutulmalıdırlar.", "plants": []},
    }
    for ev in final_evals:
        name = ev["name"]
        p = HOBBY_PLANTS.get(name)
        if ev.get("indoor_substrate") or ev.get("invasive_root") or (p and p.get("acid_lover") and growing_medium == "ground"):
            zones["isolated"]["plants"].append(name)
        elif p and p["sun"] == "shade":
            zones["shade"]["plants"].append(name)
        elif p and p.get("dry_lover"):
            zones["dry_med"]["plants"].append(name)
        elif ev.get("water_need") in ("yüksek", "orta-yüksek"):
            zones["high_sun"]["plants"].append(name)
        else:
            zones["mid_sun"]["plants"].append(name)

    return [z for z in zones.values() if z["plants"]]


def build_hobby_planting_plan(
    lat, lon,
    area_m2=20.0,
    sun_exposure="full",
    growing_medium="ground",
    final_plants=None,
    soil_photo=None,
    start_date=None,
):
    """Aşama 2: Kullanıcının kesin olarak ekmeye karar verdiği bitkiler için
    hava analizli ekim zamanı, yan yana sulama/yatak eşleştirmesi, 7 günlük ürün bazlı sulama
    ve tarihli budama/bakım takvimi oluşturur."""
    lat = float(lat)
    lon = float(lon)
    area_m2 = max(0.5, min(2000.0, float(area_m2 or 20.0)))
    sun_exposure = sun_exposure if sun_exposure in SUN_LABELS else "full"
    growing_medium = growing_medium if growing_medium in MEDIUM_LABELS else "ground"
    final_plants = [str(x).strip() for x in (final_plants or []) if str(x).strip()]

    today = datetime.date.today()
    try:
        user_start = datetime.date.fromisoformat(start_date) if start_date else today
    except Exception:
        user_start = today

    with ThreadPoolExecutor(max_workers=5) as ex:
        f_geo = ex.submit(S.reverse_geocode, lat, lon)
        f_soil = ex.submit(S.get_soil, lat, lon)
        f_clim = ex.submit(S.get_climate, lat, lon)
        f_elev = ex.submit(S.get_elevation, lat, lon)
        f_fc = ex.submit(S.get_forecast, lat, lon, 16)
        geo = f_geo.result()
        sg_soil = f_soil.result()
        clim = f_clim.result()
        elev = f_elev.result()
        fc = f_fc.result()

    S.apply_lapse_rate(clim, elev)
    sg_code = S.soilgrids_to_detailed_class(sg_soil, lat=lat, lon=lon)
    ph = float(sg_soil.get("ph", 7.1))
    soil_code = soil_photo["code"] if (soil_photo and soil_photo.get("code") in S.SOIL_PROFILES) else sg_code

    evals = []
    resolved = []
    seen = set()
    for raw in final_plants:
        key = _find_hobby_key(raw)
        if key:
            if key in seen:
                continue
            seen.add(key)
            resolved.append(key)
            evals.append(_evaluate_single_plant(key, HOBBY_PLANTS[key], clim, soil_code, ph, sun_exposure, growing_medium, area_m2))
        else:
            custom = _evaluate_custom_ecocrop(raw, clim, sg_soil, sun_exposure, growing_medium)
            if custom and custom["name"] not in seen:
                seen.add(custom["name"])
                resolved.append(custom["name"])
                evals.append(custom)

    space_audit = audit_space_budget(evals, area_m2)
    companion_audit = audit_companions_and_conflicts(resolved)
    zone_groups = _build_zone_groups(evals, growing_medium)
    weather_care = build_hobby_weather_care(fc, growing_medium=growing_medium)

    days_16 = fc.get("days_all", []) or fc.get("days", [])
    days_7 = days_16[:7]
    cur_month = user_start.month

    alloc_map = {a["name"]: a for a in space_audit.get("allocations", [])}
    plant_plans = []

    for ev in evals:
        name = ev["name"]
        p = HOBBY_PLANTS.get(name, {
            "sun": "full", "water_need": "orta", "indoor_substrate": False,
            "is_annual": True, "dry_lover": False,
        })
        sprof = _plant_season_profile(name, p, clim)
        in_season = cur_month in sprof["sow_months"]
        eff_min_night = sprof["min_night_c"] - (4.5 if growing_medium == "greenhouse" else 0.0)

        # 16 günlük canlı hava tahminine göre en uygun ekim günlerini veya doğru ayı belirle
        good_sow_days = []
        min_fc_night = min((float(d["tmin"]) for d in days_16), default=10.0) if days_16 else 10.0
        for d in days_16:
            t_lo = float(d["tmin"])
            rn = float(d["rain_mm"])
            wn = float(d["wind_kmh"])
            if t_lo >= eff_min_night and rn < 10.0 and wn < 35.0:
                good_sow_days.append(d["date"])

        if ev["verdict_code"] == "no":
            sow_status = "UYGUN DEĞİL"
            sow_badge = "no"
            sow_advice = (ev["reasons_neg"][0] if ev["reasons_neg"] else "Mevcut ortam/ışık koşullarında açık ekim önerilmez.")
            base_task_date = user_start
        elif p.get("indoor_substrate"):
            sow_status = "HEMEN BAŞLANABİLİR (Kapalı Ortam)"
            sow_badge = "yes"
            sow_advice = f"Dış hava durumundan bağımsız olarak kapalı ortamda ({sprof['season_label']}) bugün kurulum yapabilirsiniz."
            base_task_date = user_start
        elif in_season and good_sow_days:
            sow_status = "BU HAFTA EKİLEBİLİR"
            sow_badge = "yes"
            sample_days = ", ".join(good_sow_days[:4])
            sow_advice = (
                f"{MONTH_NAMES_TR[cur_month]} ayı {name} için ideal ekim dönemindedir. "
                f"16 günlük hava analizine göre don ve şiddetli yağış olmayan en uygun ekim/dikim günleri: {sample_days}."
            )
            base_task_date = datetime.date.fromisoformat(good_sow_days[0])
        elif in_season and not good_sow_days:
            sow_status = "HAVA DÜZELİNCE EKİN"
            sow_badge = "conditional"
            sow_advice = (
                f"Mevsim uygun ancak önümüzdeki günlerde gece sıcaklığı {min_fc_night}°C'ye düşüyor (gerekli eşik ≥{round(eff_min_night, 1)}°C). "
                "Gece don/soğuk dalgası geçene kadar birkaç gün bekleyin veya mini sera / don tülü kullanın."
            )
            base_task_date = user_start + datetime.timedelta(days=10)
        else:
            # Sonraki en yakın ideal ekim ayını bul
            next_m = next((m for m in sorted(sprof["sow_months"]) if m > cur_month), sorted(sprof["sow_months"])[0])
            next_yr = user_start.year + (1 if next_m < cur_month else 0)
            next_m_tr = MONTH_NAMES_TR[next_m].replace("i", "İ").replace("ı", "I").upper()
            sow_status = f"EN İDEAL DÖNEM: {next_m_tr}"
            sow_badge = "conditional"
            sow_advice = (
                f"Şu an ({MONTH_NAMES_TR[cur_month]}, önümüzdeki günlerde gece en düşük {min_fc_night}°C) {name} için açık alan ekim mevsimi değil. "
                f"En sağlıklı sonuç için {sprof['season_label']} dönemini bekleyin (sıradaki en yakın ideal ay: {MONTH_NAMES_TR[next_m]} {next_yr}). "
                + ("Şimdilik iç mekanda fide hazırlığı veya mini serada erken deneme yapabilirsiniz." if name in WARM_ANNUALS else "Bu sürede toprağa kompost karıştırıp yatak hazırlığını tamamlayabilirsiniz.")
            )
            base_task_date = datetime.date(next_yr, next_m, 10)

        # 7 günlük ÜRÜN BAZLI ve ORTAMA DUYARLI sulama & koruma kararı
        # UYGUN DEĞİL olan bitkide çelişkili sulama/bakım takvimi üretme; mevsim dışındaysa bunu açıkça işaretle!
        is_off_season = (not in_season) and (not p.get("indoor_substrate")) and (ev["verdict_code"] != "no")
        weather_strip_note = ""
        if ev["verdict_code"] == "no":
            daily_plan = []
            tasks = []
            weather_strip_note = "Bu bitki seçtiğiniz ortam/ışık koşullarında yetişmeye uygun olmadığı için sulama ve bakım takvimi oluşturulmadı."
        else:
            if is_off_season:
                weather_strip_note = (
                    f"Not: Şu an ({MONTH_NAMES_TR[cur_month]}) açık alan ekim mevsimi değil (ideal dönem: {sprof['season_label']}). "
                    "Aşağıdaki 7 günlük hava notu yalnızca hali hazırda mevcut/sera/saksı bitkiniz varsa koruma içindir; yeni ekecekseniz önerilen dönemi bekleyin."
                )
            freq = sprof["water_freq_days"]
            daily_plan = []
            for idx, d in enumerate(days_7):
                rn = float(d["rain_mm"])
                pr = int(d["rain_prob"])
                t_lo = float(d["tmin"])
                t_hi = float(d["tmax"])
                wn = float(d["wind_kmh"])

                if p.get("indoor_substrate") or growing_medium == "indoor":
                    dec, note = "SİSLEME", "Dış yağıştan bağımsız: günde 2 kez klorsuz fısfısla nemi %80–90 tutun; oda 15–21°C."
                elif growing_medium == "greenhouse":
                    if t_lo <= eff_min_night - 2.0:
                        dec, note = "DON KORUMA", f"Gece dışarıda {t_lo}°C! Sera kapısını akşamdan kapatın, hassas fidelere iç örtü çekin."
                    elif t_hi >= 28.0 and idx % freq == 0:
                        dec, note = "HAVALANDIR + SULA", f"Dışarısı {t_hi}°C (sera içi 36°C+)! Kapakları tam açın, sabah erken kök dibinden sulayın."
                    elif (rn >= 4.0 or pr >= 65) and idx % freq == 0:
                        dec, note = "SERADA AZ SULA", f"Dışarıda {rn} mm yağış var ama SERAYA YAĞMUR GİRMEZ; yüksek nem yüzünden %25 az sulayıp öğlen kısa havalandırın."
                    elif idx % freq == 0:
                        dec, note = "SULAMA GÜNÜ", "Sera içi toprak nemini kontrol edip sabah 07:00–09:00 arası kök dibinden sulayın."
                    else:
                        dec, note = "HAVALANDIR / KONTROL", "Öğlen 1–2 saat sera havalandırması yapın; toprak nemliyse sulamaya gerek yok."
                elif growing_medium == "pot":
                    if t_lo <= eff_min_night - 2.0:
                        dec, note = "DON KORUMA", f"Gece {t_lo}°C! Saksı kökleri çabuk donar; saksıyı duvar dibine/içeri alın veya örtün."
                    elif rn >= 4.0 or pr >= 65:
                        dec, note = "KAPALIYSA SULA", f"Dışarıda {rn} mm yağış var. Balkonunuz üstü kapalıysa saksı yağmur almaz — kuruduysa normal sulayın; açık terassa bugün atlayın."
                    elif idx % freq == 0:
                        if t_hi >= 32.0:
                            dec, note = "DERİN SULAMA", f"Sıcak ({t_hi}°C) — saksı toprağı hızla kurur! Sabah erken alt delikten su gelene dek sulayın."
                        elif wn >= 35.0:
                            dec, note = "SULA + SABİTLE", f"Rüzgar ({wn} km/s) var; yüksek saksıları yere indirip dipten sulayın."
                        else:
                            dec, note = "SULAMA GÜNÜ", "Parmak testiyle üst 3 cm kuruduysa sabah kök dibinden sulayın (tabakta su bırakmayın)."
                    else:
                        dec, note = "DİNLENDİR", "Saksı üst 3 cm'i nemliyse bugün sulamayın."
                else:
                    if rn >= 4.0 or pr >= 65:
                        dec, note = "SULAMA İPTAL", f"{rn} mm açık alan yağışı (%{pr}) bekleniyor; doğal nem yeterli, sulamayı kapatın."
                    elif t_lo <= eff_min_night - 2.0:
                        dec, note = "DON KORUMA", f"Gece {t_lo}°C! Akşamdan don tülü çekin; soğukta akşam sulaması yapmayın."
                    elif idx % freq == 0:
                        if t_hi >= 33.0:
                            dec, note = "DERİN SULAMA", f"Sıcak ({t_hi}°C) — sabah 06:00–07:30 arası kök dibinden derin sulayın, öğlen gölgeleyin."
                        elif wn >= 32.0:
                            dec, note = "DİPTEN SULA + DESTEK", f"Rüzgar ({wn} km/s) var; yaprak ıslatmadan dipten sulayın, herek/ipleri sıkılaştırın."
                        else:
                            dec, note = "SULAMA GÜNÜ", "Sabah 06:30–08:30 arası yalnızca kök dibine sakin sulama yapın."
                    else:
                        dec, note = "DİNLENDİR", "Toprak üst 3 cm'i parmakla kontrol edin; nemliyse sulamaya gerek yok."

                daily_plan.append({
                    "date": d["date"],
                    "icon": d["icon"],
                    "tmin": t_lo,
                    "tmax": t_hi,
                    "rain_mm": rn,
                    "wind_kmh": wn,
                    "decision": dec,
                    "note": note,
                })

            milestones = _care_milestones_for(name, p)
            tasks = [
                {
                    "date": (base_task_date + datetime.timedelta(weeks=wk)).isoformat(),
                    "week": f"Hafta {wk}" if wk > 0 else "Başlangıç",
                    "kind": kind,
                    "action": act,
                }
                for wk, kind, act in milestones
            ]

        plant_plans.append({
            "name": name,
            "category": ev["category"],
            "verdict": ev["verdict"],
            "verdict_code": ev["verdict_code"],
            "score": ev["score"],
            "allocation": alloc_map.get(name),
            "water_group": sprof["water_group"],
            "season_label": sprof["season_label"],
            "sow_status": sow_status,
            "sow_badge": sow_badge,
            "sow_advice": sow_advice,
            "is_off_season": is_off_season,
            "weather_strip_note": weather_strip_note,
            "good_sow_days": good_sow_days[:5],
            "daily_weather_care": daily_plan,
            "care_tasks": tasks,
            "guide": ev["guide"],
        })

    return {
        "location": geo,
        "area_m2": area_m2,
        "sun_exposure": sun_exposure,
        "growing_medium": growing_medium,
        "space_audit": space_audit,
        "companion_audit": companion_audit,
        "zone_groups": zone_groups,
        "weather_alerts": weather_care.get("alerts", []),
        "weather_live": weather_care.get("live", False),
        "plant_plans": plant_plans,
    }
