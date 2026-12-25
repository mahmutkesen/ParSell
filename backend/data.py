"""Bilgi havuzu: 42 Türkiye tarım ürünü, 6 boyutlu agro-iklim profili, 2026 maliyet/fiyat kalemleri,
7 aşamalı bakım rehberi ve eğitim modülleri."""

# Kasım 2026 Türkiye ortalama akaryakıt fiyatları (canlı Opet API erişilemezse yedek)
DEFAULT_DIESEL_PRICE = 89.8
DEFAULT_GASOLINE_PRICE = 69.3


def _g(th, ed, sp, gb, bb, ip, hs):
    return {
        "toprak_hazirligi": th,
        "ekim_dikim": ed,
        "sulama_programi": sp,
        "gubreleme": gb,
        "budama_baglama": bb,
        "ilaclama_programi": ip,
        "hasat": hs,
    }


# winter_t: en soğuk ay ortalaması (°C), summer_t: en sıcak ay ortalaması (°C),
# elev: uygun rakım (m), rain: yıllık yağış (mm), rh: yıllık ortalama bağıl nem (%)
CROPS = {
    # ---------- SUBTROPİKAL & AKDENİZ MEYVELERİ ----------
    "Muz": dict(
        category="Meyve",
        frost_sensitive=True,
        winter_t=(10.0, 19.0), summer_t=(26.5, 35.0), elev=(0, 300), t=(18, 28), rain=(600, 1500), rh=(55, 85),
        ph=(5.5, 7.5), soils=["tinli", "kumlu"], season=(1, 12),
        grow_days=(240, 300), yield_kg=5500, price=44.0,
        seed=12000, fert=14500, irrig=10000, pesticide=6200, labor=48000, other=24000, fuel_l=7,
        spray_count=5, spray_details="Kırmızı örümcek, nematod ve yaprak lekesine karşı 5 koruyucu uygulama.",
        water_week=4, water_m3=1100, tolerant=False, rain_strict=False,
        guide=_g(
            "Rüzgardan korunaklı güney yamaçta 50 cm derin sürüm yapın; bol yanmış ahır gübresi karıştırın.",
            "İlkbaharda doku kültürü veya sağlam dip sürgünü (piç) fidelerini 3x2 m aralıkla dikin.",
            "Sığ köklüdür ve nem sever; yazın haftada 4 kez damla sulama veya mini spring çalıştırın.",
            "Yüksek potasyum ve azot ister; aylık olarak damlamadan dengeli NPK ve mikro element verin.",
            "Her ocakta sadece 1 ana gövde + 1 yedek piç bırakın; kuruyan yaprakları ve çiçek püskülünü kesin.",
            "Toprak nemi dengeliyken nematod ve kırmızı örümceğe karşı biyolojik/ruhsatlı koruma yapın.",
            "Meyve parmakları köşeli halden dolgun yuvarlak forma geçip %75 dolduğunda hevenk olarak kesin."
        ),
    ),
    "Avokado": dict(
        category="Meyve",
        frost_sensitive=True,
        winter_t=(9.5, 18.5), summer_t=(25.5, 34.0), elev=(0, 350), t=(17, 27), rain=(600, 1400), rh=(55, 85),
        ph=(5.5, 7.2), soils=["tinli", "kumlu"], season=(1, 12),
        grow_days=(180, 240), yield_kg=1800, price=88.0,
        seed=0, fert=8500, irrig=6500, pesticide=4800, labor=24000, other=11000, fuel_l=6,
        spray_count=4, spray_details="Phytophthora kök çürüklüğü, trips ve kırmızı örümceğe karşı 4 uygulama.",
        water_week=3, water_m3=750, tolerant=False, rain_strict=False,
        guide=_g(
            "Drenajı kusursuz, su tutmayan tınlı-kumlu toprak seçin; gerekiyorsa 50 cm sırt (sedde) yapın.",
            "Aşılı Fuerte/Hass/Bacon fidanlarını A ve B çiçek gruplarını karıştırarak 6x5 m aralıkla dikin.",
            "Kökler oksijensiz kalırsa hızla hastalanır; toprağı göllendirmeden haftada 2-3 kez damla sulayın.",
            "İlkbahar ve yaz başında azot, çinko ve demir şelatlı gübreleme uygulayın.",
            "İlk yıllarda hafif şekil budaması yapın; gövdeyi güneş yanıklığına karşı beyaz su bazlı boya ile koruyun.",
            "Kök boğazını kuru tutup trips ve kabuklu bit takibi yapın.",
            "Çeşide göre kuru madde oranı %21-25'e ulaşınca (sonbahar-kış) makasla saplı toplayın; ağaçta olgunlaşmaz, depoda yumuşar."
        ),
    ),
    "Portakal": dict(
        category="Meyve",
        frost_sensitive=True,
        winter_t=(8.0, 16.5), summer_t=(25.5, 34.0), elev=(0, 260), t=(16, 27), rain=(500, 1200), rh=(55, 80),
        ph=(5.8, 7.8), soils=["tinli", "kumlu"], season=(1, 12),
        grow_days=(220, 270), yield_kg=3800, price=20.0,
        seed=0, fert=6200, irrig=4800, pesticide=6500, labor=19500, other=6500, fuel_l=8,
        spray_count=6, spray_details="Akdeniz meyve sineği, kabuklu bit, kırmızı örümcek ve yaprak galerigüvesi için 6 uygulama.",
        water_week=2, water_m3=680, tolerant=False, rain_strict=False,
        guide=_g(
            "Derin sürüm sonrası taban suyunu kontrol edin; turunçgil kökleri ağır killi toprakta boğulur.",
            "İlkbaharda turunç veya Carrizo anacı üzerine aşılı fidanları 6x4 m aralıkla dikin.",
            "Nisan-Ekim arasında haftada 1-2 kez düzenli damla sulama yapın.",
            "Şubat-Mart'ta azot-fosfor, yazın potasyum ve yapraktan çinko-mangan-demir verin.",
            "Hasat sonrası kuruyan, içe bakan ve obur dalları budayarak taç içini havalandırın.",
            "Yaz sonu renk dönümünde Akdeniz meyve sineğine karşı tuzak ve zehirli yem uygulaması yapın.",
            "Şeker/asit oranı (olgunluk indeksi) standart seviyeye gelince kuru havalarda makasla toplayın."
        ),
    ),
    "Limon": dict(
        category="Meyve",
        frost_sensitive=True,
        winter_t=(8.5, 17.0), summer_t=(25.5, 34.0), elev=(0, 240), t=(17, 27), rain=(550, 1200), rh=(55, 80),
        ph=(5.8, 7.6), soils=["tinli", "kumlu"], season=(1, 12),
        grow_days=(200, 260), yield_kg=3500, price=24.0,
        seed=0, fert=6500, irrig=5000, pesticide=7500, labor=22000, other=7000, fuel_l=8,
        spray_count=7, spray_details="Mal secco (kurutan), kırmızı örümcek, pas böcüsü ve Akdeniz sineği için 7 uygulama.",
        water_week=2, water_m3=700, tolerant=False, rain_strict=False,
        guide=_g(
            "Don çukuru olmayan, ılık kıyı kuşağı veya güneşli yamaçta drenajlı toprak hazırlayın.",
            "Don riski geçince 6x5 m aralıkla sağlıklı sertifikalı limon fidanı dikin.",
            "Diğer narenciyelere göre suya daha duyarlıdır; yaz aylarında düzenli nem sağlayın.",
            "Yılda 3 dönem sürgün verdiği için azot ve mikro elementleri bölerek uygulayın.",
            "Kuruyan uçları mutlaka sağlıklı dokudan kesip macunlayın (Mal secco koruması).",
            "Sonbahar yağmurlarından önce bakırlı preparat ile fungal hastalıklara karşı koruma yapın.",
            "Meyve suyu oranı %30'u geçip kabuk sararmaya başlayınca sapını sıfır keserek toplayın."
        ),
    ),
    "Mandalina": dict(
        category="Meyve",
        frost_sensitive=True,
        winter_t=(7.5, 16.0), summer_t=(25.0, 33.5), elev=(0, 270), t=(15, 26), rain=(500, 1150), rh=(55, 80),
        ph=(5.8, 7.8), soils=["tinli", "kumlu"], season=(1, 12),
        grow_days=(190, 250), yield_kg=3600, price=21.5,
        seed=0, fert=5800, irrig=4600, pesticide=6200, labor=20500, other=6200, fuel_l=7,
        spray_count=6, spray_details="Akdeniz meyve sineği, unlu bit ve pas böcüsüne karşı 6 uygulama.",
        water_week=2, water_m3=650, tolerant=False, rain_strict=False,
        guide=_g(
            "Orta bünyeli, süzek ve organik maddesi yüksek toprak hazırlayın.",
            "Satsuma/Nova/W.Murcott çeşitlerini 5x4 m aralıkla ilkbaharda dikin.",
            "Meyve irileşme döneminde düzenli sulayın; hasada yakın aşırı su kabuğu gevşetir.",
            "Çiçeklenme öncesi ve yaz ortasında potasyum ağırlıklı gübreleme yapın.",
            "Periyodisiteyi (var yılı-yok yılı) azaltmak için her yıl dengeli kış sonu budaması yapın.",
            "Meyveler yeşilden sarıya dönerken meyve sineği tuzaklarını mutlaka aktif tutun.",
            "Kabuğu zedelemeden çift kesim makasla toplayıp havalandırılmış kasalara dizin."
        ),
    ),
    "Nar": dict(
        category="Meyve",
        winter_t=(3.0, 15.0), summer_t=(26.5, 35.0), elev=(0, 750), t=(16, 28), rain=(350, 1050), rh=(45, 72),
        ph=(5.5, 8.0), soils=["tinli", "kumlu", "killi", "taşlı"], season=(3, 10),
        grow_days=(150, 190), yield_kg=2800, price=28.0,
        seed=0, fert=4200, irrig=3400, pesticide=4600, labor=17000, other=5200, fuel_l=6,
        spray_count=4, spray_details="Nar beyaz sineği, yaprak biti ve meyve kurdu için 4 uygulama.",
        water_week=2, water_m3=480, tolerant=True, rain_strict=False,
        guide=_g(
            "Kireçli ve hafif taşlı topraklara dahi uyum sağlar; dikim öncesi derin sürüm yapın.",
            "Hicaznar gibi verimli çeşitleri 5x3 m veya 5x4 m aralıkla çoklu ya da tek gövdeli dikin.",
            "Meyve çatlamasını önlemek için sulamayı kesintiye uğratmayın; düzenli aralıkla sulayın.",
            "İlkbaharda azot, meyve dolumunda potasyum ve kalsiyum takviyesi yapın.",
            "Kışın dip sürgünlerini (piçleri) ve çok sıkışık iç dalları temizleyin.",
            "Meyveler ceviz büyüklüğündeyken harnup güvesi ve yaprak biti kontrolü yapın.",
            "Sonbaharda kabuk tam kızarıp taneler koyu kırmızı olunca makasla sap dibinden kesin."
        ),
    ),

    # ---------- ÇUKUROVA / SICAK OVA / EGE ENDÜSTRİYEL & YAĞ BİTKİLERİ ----------
    "Yer Fıstığı": dict(
        category="Baklagil",
        winter_t=(5.5, 12.5), summer_t=(27.0, 33.5), elev=(0, 260), t=(20, 30), rain=(480, 820), rh=(56, 74),
        ph=(5.8, 7.2), soils=["kumlu", "tinli"], season=(4, 9),
        grow_days=(130, 155), yield_kg=420, price=72.0,
        seed=2800, fert=2100, irrig=2400, pesticide=1600, labor=4200, other=1800, fuel_l=9,
        spray_count=3, spray_details="Yabancı ot, kırmızı örümcek ve yaprak lekesi hastalığına karşı 3 uygulama.",
        water_week=2, water_m3=520, tolerant=False, rain_strict=False,
        guide=_g(
            "Mutlaka gevşek, kumlu-tınlı ve kabuk bağlamayan toprak seçin (çiçek sapları toprağa girip meyve bağlar).",
            "Nisan-Mayıs'ta toprak 18°C olunca 70 cm sıra arasına 15-20 cm arayla ekim yapın.",
            "Çiçeklenme ve meyve bağlama (gineforların toprağa girişi) evresinde düzenli sulayın.",
            "Baklagil olduğu için azot az verilir; kalsiyum (alçı/jips) boş meyve oluşumunu önler.",
            "Çıkıştan sonra sıra arası çapa ve hafif boğaz doldurma yaparak toprağı yumuşak tutun.",
            "Sıcak yaz aylarında yaprak lekesi ve yeşilkurda karşı yaprak kontrolü yapın.",
            "Kapsül iç zarı kahverengileşip damarlanınca söküm makinesiyle çıkarın, tarlada kurutup harmanlayın."
        ),
    ),
    "Pamuk": dict(
        category="Endüstriyel",
        winter_t=(2.0, 11.5), summer_t=(27.0, 36.0), elev=(0, 700), t=(21, 31), rain=(300, 850), rh=(45, 72),
        ph=(6.0, 8.0), soils=["tinli", "killi"], season=(4, 9),
        grow_days=(150, 180), yield_kg=540, price=36.0,
        seed=1700, fert=3100, irrig=2700, pesticide=2600, labor=1800, other=1400, fuel_l=11,
        spray_count=5, spray_details="Yeşilkurt, pembe kurt, beyazsinek ve yaprak bitine karşı 5 uygulama.",
        water_week=2, water_m3=650, tolerant=False, rain_strict=False,
        guide=_g(
            "Sonbaharda derin sürüm yapıp ilkbaharda diskaro ve tapanla düz, nemli tohum yatağı hazırlayın.",
            "Nisan ortasından Mayıs başına dek toprak 15°C'yi geçince 70 cm sıra arasına ekin.",
            "Taraklanma ve koza oluşumu döneminde 4-5 kez düzenli sulayın; koza açımında suyu kesin.",
            "Ekimde taban gübresi, ilk sulama öncesi üre/amonyum nitrat üst gübrelemesi yapın.",
            "Aşırı boylanmayı kontrol etmek için gerektiğinde büyüme düzenleyici uygulayın.",
            "Beyazsinek ve yeşilkurt yumurta takibini haftalık yapıp ekonomik zarar eşiğinde ilaçlayın.",
            "Kozaların %70-80'i açtığında yaprak döktürücü sonrası pamuk toplama makinesiyle hasat edin."
        ),
    ),
    "Soya": dict(
        category="Baklagil",
        winter_t=(5.5, 13.0), summer_t=(26.5, 33.0), elev=(0, 280), t=(20, 29), rain=(450, 900), rh=(55, 75),
        ph=(6.0, 7.2), soils=["tinli", "killi"], season=(4, 9),
        grow_days=(115, 140), yield_kg=430, price=29.0,
        seed=1550, fert=1250, irrig=2100, pesticide=1200, labor=550, other=800, fuel_l=8,
        spray_count=3, spray_details="Yabancı ot herbisiti, kırmızı örümcek ve yeşilkurt için 3 uygulama.",
        water_week=2, water_m3=480, tolerant=False, rain_strict=False,
        guide=_g(
            "İnce işlenmiş, düz ve yabancı otsuz bir tohum yatağı hazırlayın (biçim kaybını azaltır).",
            "Tohumu bakteri (Rhizobium) ile aşılayıp Nisan-Haziran arası 70 cm sıra arasına ekin.",
            "Çiçeklenme ve bakla dolum evresinde su stresi yaşatmayın; 10-12 günde bir sulayın.",
            "Kök bakterisi azot sağladığı için az miktarda başlangıç azotu ve fosfor yeterlidir.",
            "Çıkış sonrası sıra arası çapa yaparak yabancı otları temizleyin.",
            "Sıcak ve kuru haftalarda yaprak altlarında kırmızı örümceğe karşı önlem alın.",
            "Yapraklar tamamen dökülüp taneler %13-14 neme inince biçerdöverle alttan biçin."
        ),
    ),
    "İncir": dict(
        category="Meyve",
        winter_t=(4.2, 14.0), summer_t=(25.5, 33.5), elev=(0, 650), t=(16, 27), rain=(450, 950), rh=(50, 72),
        ph=(6.0, 8.0), soils=["tinli", "kumlu", "taşlı"], season=(3, 9),
        grow_days=(130, 165), yield_kg=1200, price=82.0,
        seed=0, fert=3200, irrig=1900, pesticide=2800, labor=28000, other=6500, fuel_l=6,
        spray_count=3, spray_details="İncir kanlı balsırası, ekşilik böceği ve akmaya karşı 3 kontrol/uygulama.",
        water_week=1, water_m3=300, tolerant=True, rain_strict=False,
        guide=_g(
            "Derin, kireçli-tınlı yamaç veya vadi topraklarını seçin; taban suyundan kaçının.",
            "Kış sonunda 7x7 m veya 8x8 m aralıkla fidanları dikin; dişi incirde Haziran'da ilekleme yapın.",
            "Kurutmalık incirde yaz sonu sulaması kaliteyi bozar; yalnızca kurak ilkbaharda 1-2 sulama yeterlidir.",
            "Kışın organik çiftlik gübresi ve dengeli fosfor-potasyum verin.",
            "İncir hafif budama ister; sadece kuruyan, kırılan ve taç içini boğan dalları alın.",
            "Meyveler olgunlaşırken ekşilik böceğine karşı tuzak ve bahçe hijyeni uygulayın.",
            "Taze tüketim için tam irileşip yumuşayınca; kurutmalık için ağaçta buruşup yere dökülünce toplayın."
        ),
    ),

    # ---------- GÜNEYDOĞU / KURU SICAK ----------
    "Antep Fıstığı": dict(
        category="Meyve",
        winter_t=(-2.5, 5.5), summer_t=(27.5, 36.0), elev=(350, 1150), t=(14, 27), rain=(250, 560), rh=(35, 62),
        ph=(6.8, 8.3), soils=["tinli", "taşlı", "kumlu", "killi"], season=(3, 9),
        grow_days=(140, 180), yield_kg=220, price=360.0,
        seed=0, fert=4200, irrig=2000, pesticide=5500, labor=24000, other=6800, fuel_l=7,
        spray_count=4, spray_details="Fıstık psillidi, karagöz kurdu ve meyve iç güvesi için 4 uygulama.",
        water_week=0, water_m3=180, tolerant=True, rain_strict=False,
        guide=_g(
            "Kireçli, taşlı, kurak yamaçlarda dahi gelişir; derin sürümle yağmur suyunu tutacak toprak yapısı kurun.",
            "Yüksek kış soğuklaması + çok sıcak kuru yaz ister; 8x8 m aralıkla anaç dikip göz aşısı yapın (1 erkek / 8 dişi).",
            "Kuru tarıma dayanıklıdır; Haziran-Temmuz'da 1-2 destek sulama çıtlama oranını ve verimi artırır.",
            "Sonbaharda organik gübre, ilkbaharda azot-fosfor ve çinko-bor takviyesi yapın.",
            "Kış sonunda periyodisiteyi dengeleyen hafif aralama ve kuru dal budaması yapın.",
            "İlkbaharda fıstık psillidi (ballık) ve karagöz kurduna karşı budama artığı imhası ve ilaçlama yapın.",
            "Dış kırmızı kabuk yumuşayıp iç kabuk çıtlayınca (Ağustos-Eylül) örtü üzerine silkeleyerek toplayın."
        ),
    ),
    "Badem": dict(
        category="Meyve",
        winter_t=(-3.0, 7.0), summer_t=(25.0, 34.0), elev=(200, 1250), t=(13, 25), rain=(300, 880), rh=(40, 68),
        ph=(6.2, 8.2), soils=["tinli", "kumlu", "taşlı"], season=(3, 9),
        grow_days=(150, 185), yield_kg=350, price=165.0,
        seed=0, fert=3800, irrig=2500, pesticide=4200, labor=13500, other=4800, fuel_l=7,
        spray_count=4, spray_details="Monilya, yaprak delen ve badem iç kurdu için 4 uygulama.",
        water_week=1, water_m3=320, tolerant=True, rain_strict=False,
        guide=_g(
            "Drenajı yüksek, taşlı-kireçli yamaçlarda mükemmel yetişir; don çukurundan kaçının.",
            "Geç çiçeklenen (Ferragnes, Ferraduel) çeşitleri tozlayıcılarıyla 5x5 m aralıkla dikin.",
            "Kuraklığa dayanıklıdır ancak yaz başında verilen damla sulama iç dolgunluğunu %40 artırır.",
            "İlkbaharda azot, meyve iç dolumunda potasyum ve bor uygulayın.",
            "İlk 3 yıl goble şekil budaması, sonrasında sadece sık dalları seyreltme yapın.",
            "Çiçeklenme başında monilya ve yaprak delene karşı koruyucu fungisit uygulayın.",
            "Dış yeşil kabuk (kavlat) tamamen yarılıp kuruduğunda (Ağustos-Eylül) sarsarak hasat edin."
        ),
    ),

    # ---------- KARADENİZ NEMLİ & YAĞIŞLI KUŞAK ----------
    "Çay": dict(
        category="Endüstriyel",
        winter_t=(0.0, 9.5), summer_t=(18.5, 25.5), elev=(0, 700), t=(10, 22), rain=(1000, 2600), rh=(72, 92),
        ph=(4.5, 6.2), soils=["tinli", "killi"], season=(4, 10),
        grow_days=(150, 210), yield_kg=1600, price=26.5,
        seed=0, fert=2800, irrig=0, pesticide=300, labor=14000, other=1800, fuel_l=3,
        spray_count=1, spray_details="Yüksek doğal dirence sahiptir; genellikle kimyasal ilaçlama gerekmez.",
        water_week=0, water_m3=0, tolerant=False, rain_strict=True,
        guide=_g(
            "Mutlaka asidik (pH 4.5-6.0), bol yağışlı ve nemli yamaç arazilerde teraslama yaparak toprak hazırlayın.",
            "Çelikten üretilmiş çay fidanlarını sıra arası 100 cm, sıra üzeri 40 cm olacak şekilde şaşırtın.",
            "Yıllık 1200+ mm yağış ve yüksek nem ister; doğal yağışla yetişir, yapay sulama gerektirmez.",
            "Asit karakterli azotlu gübreler (amonyum sülfat vb.) sürgün dönemlerinde uygulanır.",
            "Her 4-5 yılda bir kış sonunda ocakları 30-40 cm seviyesinden gençleştirme budamasına alın.",
            "Kimyasal ilaçlama yapılmaz; yabancı ot temizliği mekanik olarak yapılır.",
            "Mayıs, Temmuz ve Eylül aylarında 3 sürgün halinde 2.5 yaprak + tomurcuk şeklinde makasla toplayın."
        ),
    ),
    "Fındık": dict(
        category="Meyve",
        winter_t=(-1.0, 8.5), summer_t=(19.0, 26.0), elev=(0, 800), t=(11, 22), rain=(800, 2200), rh=(68, 90),
        ph=(5.2, 7.2), soils=["tinli", "killi"], season=(3, 9),
        grow_days=(140, 175), yield_kg=190, price=185.0,
        seed=0, fert=2800, irrig=0, pesticide=3200, labor=13500, other=2800, fuel_l=4,
        spray_count=3, spray_details="Fındık kurdu, kahverengi kokarca ve külleme için 3 uygulama.",
        water_week=0, water_m3=0, tolerant=True, rain_strict=True,
        guide=_g(
            "Eğimli nemli yamaçlarda dikim öncesi ocak yerlerini açıp organik madde ile zenginleştirin.",
            "Sonbahar-kış döneminde 4x4 m aralıkla her ocağa 4-5 fidan (Tombul, Çakıldak) dikin.",
            "Bol yağışlı ve nemli iklim bitkisidir; kuru yazlarda imkan varsa 1-2 destek sulama randımanı korur.",
            "Kış sonunda fosfor-potasyum ve kireç (pH 5.5 altıysa), baharda azotlu gübre uygulayın.",
            "Her sonbahar/kış ocak içi dip sürgünlerini (ışkın) temizleyip yaşlı dalları gençleştirin.",
            "Mayıs'ta fındık kurdu ve yazın kahverengi kokarca zararlısına karşı bölge takvimine uyun.",
            "Zuruflar sararıp meyve kabuğu kahverengileşince (Ağustos) yerden veya daldan toplayıp kurutun."
        ),
    ),
    "Kivi": dict(
        category="Meyve",
        winter_t=(0.5, 9.5), summer_t=(19.5, 26.5), elev=(0, 550), t=(11, 23), rain=(850, 2200), rh=(68, 90),
        ph=(5.5, 6.8), soils=["tinli", "kumlu"], season=(3, 10),
        grow_days=(170, 210), yield_kg=3000, price=52.0,
        seed=0, fert=7200, irrig=4500, pesticide=3800, labor=28000, other=10500, fuel_l=7,
        spray_count=3, spray_details="Bakteriyel kanser (PSA), kurşuni küf ve kabuklu bit için 3 uygulama.",
        water_week=3, water_m3=650, tolerant=False, rain_strict=True,
        guide=_g(
            "Rüzgar kıran ağaçlar kurup T-telli veya pergola yüksek terbiye sistemi tesis edin; su birikmeyen tınlı toprak seçin.",
            "Hayward dişi fidanlarını 1 erkek / 7 dişi oranında 4x4 m aralıkla dikin.",
            "Geniş yapraklıdır ve çok terler; yazın nemli iklimde bile düzenli damla/mikro-spring sulama ister.",
            "İlkbahardan yaz ortasına kadar bölünmüş dozlarda azot ve potasyum verin.",
            "Kış budaması (1 yaşlı dalları 8-12 gözden kesim) ve yazın obur sürgün temizliği verim için şarttır.",
            "Sonbahar yaprak dökümü sonrası ve kış budaması ardından bakırlı koruma uygulayın.",
            "Brix şeker değeri %6.5'i geçtiğinde (Kasım) sertken toplayıp soğuk hava deposunda muhafaza edin."
        ),
    ),

    # ---------- İÇ ANADOLU / TRAKYA / YAYLA ----------
    "Şeker Pancarı": dict(
        category="Endüstriyel",
        legal_note="Şeker fabrikası ekim kotası ve sözleşmeli üretim gerektirir.",
        winter_t=(-9.0, 4.0), summer_t=(20.5, 26.5), elev=(500, 1550), t=(12, 22), rain=(280, 620), rh=(45, 68),
        ph=(6.5, 8.0), soils=["tinli", "killi"], season=(4, 10),
        grow_days=(165, 195), yield_kg=7500, price=3.4,
        seed=1350, fert=3600, irrig=3900, pesticide=1800, labor=2800, other=1600, fuel_l=13,
        spray_count=4, spray_details="Yabancı ot herbisiti, cercospora yaprak lekesi ve toprak kurtlarına karşı 4 uygulama.",
        water_week=2, water_m3=680, tolerant=False, rain_strict=False,
        guide=_g(
            "Sonbaharda 30 cm derin pulluk sürümü yapın; ilkbaharda kaymak tabakasız ince tohum yatağı hazırlayın.",
            "Mart sonu-Nisan'da 45 cm sıra arasına 16-20 cm sıra üzeri ile pnömatik mibzerle ekim yapın.",
            "Haziran-Eylül arasında 5-6 kez düzenli sulayın; hasattan 20 gün önce şeker birikimi için suyu kesin.",
            "Ekimde fosfor-potasyum, tekleme/çapa evresinde azotlu üst gübre uygulayın.",
            "Çıkış sonrası sıra arası çapa yaparak toprağı havalandırın ve yabancı otları yok edin.",
            "Yaz ortasında yüksek nemde cercospora yaprak lekesine karşı fungisit uygulayın.",
            "Eylül-Kasım arası pancar söküm makinesiyle başını keserek söküp şeker fabrikasına sevk edin."
        ),
    ),
    "Çeltik (Pirinç)": dict(
        category="Tahıl",
        max_slope=1.8,
        legal_permit_cities={
            "Edirne", "Balıkesir", "Samsun", "Çanakkale", "Çorum", "Tekirdağ", "Sinop",
            "Bursa", "Sakarya", "Kastamonu", "Diyarbakır", "Şanlıurfa", "Adana", "Osmaniye",
            "Mersin", "Kahramanmaraş", "Kırklareli", "Tokat", "Amasya", "Ankara", "Bolu",
            "Düzce", "Karabük", "Bilecik", "Kocaeli",
        },
        legal_note="3039 sayılı Çeltik Ekimi Kanunu gereği Çeltik Komisyonu ruhsatı ve düz (<%1.8) dere/ova tavası zorunludur.",
        winter_t=(-2.5, 6.5), summer_t=(23.5, 30.0), elev=(0, 260), t=(18, 27), rain=(450, 950), rh=(55, 78),
        ph=(5.5, 7.5), soils=["killi", "tinli"], season=(5, 9),
        grow_days=(125, 150), yield_kg=850, price=34.0,
        seed=1600, fert=2600, irrig=4200, pesticide=1800, labor=1400, other=1200, fuel_l=12,
        spray_count=3, spray_details="Darıcan/yabancı ot mücadelesi ve çeltik yanıklığı (Pyricularia) için 3 uygulama.",
        water_week=4, water_m3=1200, tolerant=False, rain_strict=False,
        guide=_g(
            "Lazer tesviyeli düz tavalarda geçirimsiz kil tabakası olan su tutucu arazi hazırlayın.",
            "Mayıs'ta tavalar su ile doldurulup ön çimlendirilmiş tohumu dekara 18-20 kg serpin.",
            "Tüm vejetasyon boyunca tavalarda 5-12 cm sürekli su katmanı bulundurun; hasattan 15 gün önce tahliye edin.",
            "Ekim öncesi tabana fosfor-çinko, kardeşlenme ve salkım öncesi azot uygulayın.",
            "Tava setlerinin ot temizliği ve su seviye kontrolünü haftalık yapın.",
            "Çıkış sonrası yabancı ot (darıcan) herbisiti ve nemli gecelerde yanıklığa karşı fungisit kullanın.",
            "Salkımların %85'i saman sarısına dönüp dane nemi %20-22 olunca paletli biçerdöverle biçin."
        ),
    ),
    "Ceviz": dict(
        category="Meyve",
        winter_t=(-7.0, 5.5), summer_t=(20.0, 29.0), elev=(300, 1600), t=(11, 22), rain=(400, 880), rh=(48, 72),
        ph=(6.2, 7.8), soils=["tinli", "kumlu"], season=(3, 10),
        grow_days=(160, 195), yield_kg=450, price=200.0,
        seed=0, fert=4800, irrig=3800, pesticide=5200, labor=12000, other=5200, fuel_l=8,
        spray_count=5, spray_details="Ceviz iç kurdu, antraknoz ve bakteriyel yanıklık için 5 uygulama.",
        water_week=2, water_m3=520, tolerant=False, rain_strict=False,
        guide=_g(
            "Derin profilli (en az 2 m), taban suyu olmayan süzek topraklarda 80x80 cm çukur açın.",
            "Chandler veya Fernor gibi geç uyanan aşılı fidanları tozlayıcılarıyla 7x5 m veya 8x8 m dikin.",
            "Özellikle Temmuz-Ağustos iç doldurma döneminde haftada 1-2 kez derin damla sulama yapın.",
            "İlkbaharda azot, yaz başında potasyum ve çinko-bor yaprak gübresi uygulayın.",
            "İlk 4 yıl merkezi lider terbiye budaması yapıp güneş yanıklığına karşı gövdeyi koruyun.",
            "İlkbahar yağmurlarında bakteriyel yanıklık için bakır, yazın iç kurdu tuzaklarına göre ilaçlama yapın.",
            "Yeşil kabuk %70 çatladığında (Eylül-Ekim) mekanik sarsıcı ile hasat edip hemen kavlatıp kurutun."
        ),
    ),

    # ---------- MEVCUT 24 ÜRÜN (GÜNCELLENMİŞ 6D İKLİM & RAKIM PROFİLLERİYLE) ----------
    "Domates": dict(
        category="Sebze",
        winter_t=(0.0, 17.5), summer_t=(21.0, 32.0), elev=(0, 1450), t=(18, 27), rain=(400, 950), rh=(45, 75),
        ph=(6.0, 7.2), soils=["tinli", "kumlu"], season=(4, 9),
        grow_days=(90, 120), yield_kg=5500, price=21.0,
        seed=6800, fert=7200, irrig=4800, pesticide=5500, labor=28000, other=6500, fuel_l=7,
        spray_count=6, spray_details="Mildiyö, külleme ve Tuta absoluta (domates güvesi) için fide sonrası 15 gün arayla 6 uygulama.",
        water_week=3, water_m3=550, tolerant=False, rain_strict=False,
        guide=_g(
            "Sonbaharda 25-30 cm derin sürüm yapın, dekara 2-3 ton yanmış ahır gübresi karıştırıp dikim öncesi tırmık çekin.",
            "Don riski geçince (Nisan sonu-Mayıs) sıra arası 100 cm, sıra üzeri 40 cm olacak şekilde fide dikin.",
            "Damla sulama ile haftada 3 gün sabah 06:00-08:00 arası sulayın; yağışlı günlerde sulamayı iptal edin.",
            "Tabana 15-15-15 kompoze, çiçeklenme ve meyve tutumunda damladan potasyum ve kalsiyum nitrat verin.",
            "Dikimden 2-3 hafta sonra ipe/kazığa bağlayın; yaprak koltuklarından çıkan yan sürgünleri (koltuk alma) haftalık temizleyin.",
            "İlk gerçek yaprak sonrası bakırlı preparat, çiçeklenme sonrası Tuta absoluta ve mildiyöye karşı koruyucu ilaçlama yapın.",
            "Meyveler tam kırmızıya döndüğünde sabah serinliğinde kademeli olarak 4-6 seferde toplayın."
        ),
    ),
    "Biber": dict(
        category="Sebze",
        winter_t=(1.0, 17.5), summer_t=(21.5, 32.5), elev=(0, 1300), t=(18, 28), rain=(400, 950), rh=(45, 75),
        ph=(6.0, 7.2), soils=["tinli", "kumlu"], season=(4, 9),
        grow_days=(80, 110), yield_kg=3200, price=26.0,
        seed=6200, fert=6000, irrig=4400, pesticide=4800, labor=24000, other=5200, fuel_l=6,
        spray_count=5, spray_details="Külleme, yaprak biti, kırmızı örümcek ve trips için vejetatif dönemde 5 koruyucu uygulama.",
        water_week=3, water_m3=500, tolerant=False, rain_strict=False,
        guide=_g(
            "Toprağı 25 cm işleyip kesekleri kırın, organik madde düşükse yanmış kompost veya leonardit karıştırın.",
            "Toprak sıcaklığı 15°C'yi aşınca sıra arası 70 cm, sıra üzeri 35 cm mesafeyle şaşırtılmış fide dikin.",
            "Sığ köklüdür; sık ve az sulama ister. Haftada 3 kez damla sulama yapın, çiçekte aşırı su vermeyin.",
            "Dikimde fosforlu taban gübresi, meyve büyütme döneminde azot-potasyum dengeli damlama gübresi uygulayın.",
            "Ana gövde çatallanmasının altındaki ilk yaprakları ve sürgünleri temizleyin; rüzgar alan yerde herekle destekleyin.",
            "Yaprak biti ve trips takibi için sarı/mavi yapışkan tuzak asın; eşik aşılınca ruhsatlı ilaçlama yapın.",
            "Çeşide göre koyu yeşil veya kırmızı olumda sapından bıçak/makasla keserek hasat edin."
        ),
    ),
    "Patlıcan": dict(
        category="Sebze",
        winter_t=(1.5, 17.5), summer_t=(23.0, 34.0), elev=(0, 1100), t=(20, 30), rain=(400, 950), rh=(45, 75),
        ph=(5.8, 7.2), soils=["tinli", "kumlu"], season=(5, 9),
        grow_days=(95, 125), yield_kg=4200, price=21.0,
        seed=5600, fert=6200, irrig=4600, pesticide=5200, labor=24500, other=5000, fuel_l=6,
        spray_count=6, spray_details="Kırmızı örümcek, beyazsinek ve patlıcan güvesine karşı düzenli kontrol ve 6 ilaçlama.",
        water_week=3, water_m3=540, tolerant=False, rain_strict=False,
        guide=_g(
            "Derin sürüm sonrası toprağı tavında hazırlayın; drenajı zayıf killi topraklarda mutlaka sırt (masura) yapın.",
            "Mayıs ortasında sıra arası 90 cm, sıra üzeri 50 cm olacak şekilde tekli fide dikimi gerçekleştirin.",
            "Haftada 3 gün düzenli sulayın; su stresi meyvede acılaşmaya ve çiçek dökümüne yol açar.",
            "Meyve tutumu başladıktan sonra her 15 günde bir azot ve potasyum takviyesi yapın.",
            "İlk çatal altındaki sürgünleri ve yaşlı alt yaprakları alarak hava sirkülasyonunu artırın.",
            "Özellikle sıcak aylarda yaprak altlarını kırmızı örümcek açısından kontrol edip erken müdahale edin.",
            "Meyve kabuğu parlaklığını kaybetmeden, çekirdekler sertleşmeden makasla hasat edin."
        ),
    ),
    "Salatalık": dict(
        category="Sebze",
        winter_t=(0.5, 17.5), summer_t=(21.0, 31.5), elev=(0, 1300), t=(18, 28), rain=(400, 950), rh=(50, 78),
        ph=(6.0, 7.3), soils=["tinli", "kumlu"], season=(4, 8),
        grow_days=(55, 75), yield_kg=4500, price=20.0,
        seed=5800, fert=5800, irrig=4400, pesticide=4800, labor=25000, other=5000, fuel_l=5,
        spray_count=5, spray_details="Mildiyö, külleme ve kırmızı örümceğe karşı nemli dönemlerde 5 koruyucu uygulama.",
        water_week=4, water_m3=480, tolerant=False, rain_strict=False,
        guide=_g(
            "Humusça zengin, gevşek toprak hazırlayın; sıra yerlerine organik gübre serip karıştırın.",
            "Sıra arası 120 cm, sıra üzeri 40 cm olacak şekilde fide dikin veya ocak usulü 2-3 tohum ekin.",
            "Meyvelerin %95'i su olduğu için haftada 3-4 gün düzenli, yaprakları ıslatmadan kökten sulayın.",
            "Hızlı geliştiği için meyve döneminde haftalık azot-potasyum-magnezyum damlama gübresi verin.",
            "İlk 4-5 boğumdaki yan sürgün ve çiçekleri alarak kök ve ana gövdeyi güçlendirin; ipe sarın.",
            "Sabah çiği sonrası mildiyö belirtisi görülürse bakırlı/sistemik koruyucu uygulayın.",
            "Meyveler körpe ve tüylü iken 2-3 günde bir düzenli toplayarak yeni meyve tutumunu teşvik edin."
        ),
    ),
    "Patates": dict(
        category="Sebze",
        winter_t=(-6.5, 5.5), summer_t=(19.0, 26.5), elev=(500, 1750), t=(14, 22), rain=(380, 780), rh=(50, 72),
        ph=(5.2, 7.2), soils=["tinli", "kumlu"], season=(4, 9),
        grow_days=(100, 130), yield_kg=3500, price=17.5,
        seed=13500, fert=5600, irrig=3800, pesticide=4200, labor=9200, other=3800, fuel_l=11,
        spray_count=5, spray_details="Patates böceği (Leptinotarsa) ve mildiyöye karşı çıkıştan hasada 5 uygulama.",
        water_week=2, water_m3=460, tolerant=False, rain_strict=False,
        guide=_g(
            "Sonbaharda derin sürüm, ilkbaharda 20-25 cm derinlikte ince toprak işlemesi yapın; taşları temizleyin.",
            "Sertifikalı, gözleri uyanmış yumruları sıra arası 70 cm, sıra üzeri 30 cm, 8-10 cm derinliğe dikin.",
            "Yumru bağlama (çiçeklenme) döneminde su kesintisi yapmayın; hasattan 15 gün önce sulamayı kesin.",
            "Dikimde NPK kompoze gübre verin; boğaz doldurma öncesi üre veya amonyum sülfat ile üst gübreleme yapın.",
            "Bitki 15-20 cm boya ulaşınca sıra aralarından toprak çekerek boğaz doldurma (sırt yapma) işlemini yapın.",
            "Patates böceği larvaları görüldüğünde ve serin-nemli havalarda mildiyöye karşı ilaçlama yapın.",
            "Yeşil aksam kuruyup yumru kabuğu sertleşince patates söküm makinesiyle güneş görmeyecek şekilde hasat edin."
        ),
    ),
    "Soğan": dict(
        category="Sebze",
        winter_t=(-4.5, 7.0), summer_t=(20.0, 29.0), elev=(100, 1450), t=(13, 24), rain=(320, 680), rh=(45, 70),
        ph=(6.0, 7.8), soils=["tinli", "kumlu"], season=(3, 8),
        grow_days=(110, 140), yield_kg=3800, price=15.0,
        seed=5500, fert=4400, irrig=3200, pesticide=3600, labor=9800, other=3400, fuel_l=8,
        spray_count=4, spray_details="Soğan mildiyösü, thrips ve yabancı ot kontrolü için 4 uygulama.",
        water_week=2, water_m3=380, tolerant=False, rain_strict=False,
        guide=_g(
            "Keseksiz, düz ve ince işlenmiş tohum yatağı hazırlayın; taban suyunun birikmesini önleyin.",
            "İlkbahar başında 20-25 cm sıra arasına tohum veya arpacık dikimi yapıp hafifçe bastırın.",
            "Baş bağlama döneminde düzenli sulayın; yapraklar yatmaya başlayınca sulamayı tamamen durdurun.",
            "Çıkış sonrası azotlu, baş irileşme evresinde kükürtlü ve potasyumlu gübreleme uygulayın.",
            "Budama gerekmez; ancak yabancı ot temizliği soğan verimi için kritik önemdedir (çapa/herbisit).",
            "Soğan sineği ve thrips zararlısına karşı erken dönemde koruyucu ilaçlama yapın.",
            "Yaprakların %60-70'i sararıp boyundan yatınca sökün, tarlada 4-5 gün kurutup depolayın."
        ),
    ),
    "Karpuz": dict(
        category="Sebze",
        winter_t=(1.5, 16.0), summer_t=(24.5, 34.0), elev=(0, 950), t=(21, 32), rain=(350, 850), rh=(45, 72),
        ph=(6.0, 7.4), soils=["kumlu", "tinli"], season=(4, 8),
        grow_days=(80, 100), yield_kg=4800, price=11.5,
        seed=5200, fert=5400, irrig=4000, pesticide=3800, labor=9500, other=3600, fuel_l=7,
        spray_count=4, spray_details="Antraknoz, külleme ve kırmızı örümcek için 4 koruyucu uygulama.",
        water_week=2, water_m3=420, tolerant=False, rain_strict=False,
        guide=_g(
            "Gevşek, derin ve iyi ısınan toprak hazırlayın; mümkünse siyah malç naylonu ile sıra üzerini kaplayın.",
            "Nisan sonu-Mayıs'ta sıra arası 200-250 cm, sıra üzeri 80-100 cm mesafeyle aşılı veya normal fide dikin.",
            "Meyve yumruk iriliğine gelene dek kontrollü sulayın; olgunlaşmaya yakın şeker oranını artırmak için suyu azaltın.",
            "Kol atma evresinde azot, çiçeklenme ve meyve büyümesinde potasyum ağırlıklı gübre uygulayın.",
            "İlk oluşan şekilsiz meyveleri ve çok sıkışan zayıf kolları seyrelterek ana meyveleri irileştirin.",
            "Yaprak biti ve küllemeye karşı yaprak altı kontrolü yapıp gerekli durumlarda ilaçlayın.",
            "Meyve sapındaki bıyık (sülük) kuruduğunda ve tok ses verdiğinde sabah serinliğinde hasat edin."
        ),
    ),
    "Kavun": dict(
        category="Sebze",
        winter_t=(0.0, 15.0), summer_t=(23.5, 33.5), elev=(0, 1100), t=(20, 30), rain=(320, 750), rh=(45, 70),
        ph=(6.0, 7.6), soils=["tinli", "kumlu"], season=(4, 8),
        grow_days=(75, 100), yield_kg=3200, price=18.0,
        seed=4600, fert=4800, irrig=3600, pesticide=3600, labor=8800, other=3200, fuel_l=7,
        spray_count=4, spray_details="Külleme, mildiyö ve kavun sineğine karşı 4 uygulama.",
        water_week=2, water_m3=390, tolerant=False, rain_strict=False,
        guide=_g(
            "Derin sürülmüş, organik maddesi yüksek ve su tutmayan tınlı-kumlu toprak yatağı hazırlayın.",
            "Toprak 18°C olunca sıra arası 180 cm, sıra üzeri 60-70 cm mesafeyle ekim veya fide dikimi yapın.",
            "Kök boğazına su değdirmeden karık veya damla sulama yapın; hasattan 10 gün önce suyu kesin.",
            "Çiçeklenme öncesi dengeli NPK, meyve irileşirken potasyum ve bor mikro besini verin.",
            "Ana kolun 4-5. yaprağından uç alarak yan kolların (verimli sürgünlerin) erken gelişmesini sağlayın.",
            "Külleme için kükürt bazlı veya sistemik fungisitleri serin saatlerde uygulayın.",
            "Dip kısmında koku belirginleşip renk sarı-kreme dönünce sapıyla beraber hasat edin."
        ),
    ),
    "Fasulye": dict(
        category="Sebze",
        winter_t=(-3.5, 8.5), summer_t=(20.0, 27.5), elev=(150, 1500), t=(16, 26), rain=(380, 780), rh=(50, 72),
        ph=(6.0, 7.4), soils=["tinli", "kumlu"], season=(5, 8),
        grow_days=(60, 85), yield_kg=1600, price=42.0,
        seed=4800, fert=3200, irrig=3200, pesticide=2800, labor=17500, other=3000, fuel_l=6,
        spray_count=3, spray_details="Antraknoz, pas ve fasulye kapsül kurdu için 3 uygulama.",
        water_week=2, water_m3=340, tolerant=False, rain_strict=False,
        guide=_g(
            "İlkbaharda yüzlek işleme ile kabartılmış, kaymak tabakası tutmayan toprak yatağı hazırlayın.",
            "Don tehlikesi bitince (Mayıs) sıra arası 50-60 cm, sıra üzeri 10-15 cm, 4-5 cm derinliğe ekin.",
            "Çiçeklenme ve bakla dolum döneminde düzenli sulayın; aşırı sıcak ve kuraklıkta çiçek dökülür.",
            "Baklagil olduğu için azotu az verin; ekimde fosfor-potasyum ağırlıklı taban gübresi yeterlidir.",
            "Sırık çeşitlerde 25-30 cm boylanınca 2 metrelik sırık/ip sistemi kurarak tırmanmasını sağlayın.",
            "Kırmızı örümcek ve yaprak bitine karşı ilk belirtide biyolojik veya seçici ilaçlama yapın.",
            "Taze fasulyede baklalar gevrek iken haftada 2 kez; kuru fasulyede baklalar sararınca hasat edin."
        ),
    ),

    "Buğday": dict(
        category="Tahıl",
        winter_t=(-9.0, 5.5), summer_t=(20.5, 30.5), elev=(100, 1750), t=(10, 20), rain=(265, 650), rh=(40, 68),
        ph=(6.0, 8.0), soils=["tinli", "killi"], season=(10, 6),
        grow_days=(210, 240), yield_kg=540, price=16.5,
        seed=1050, fert=1850, irrig=1700, pesticide=520, labor=400, other=450, fuel_l=8,
        spray_count=2, spray_details="İlkbaharda yabancı ot (herbisit) ve pas/süne zararlısına karşı 2 uygulama.",
        water_week=0, water_m3=260, tolerant=True, rain_strict=False,
        guide=_g(
            "Hasat sonrası anız bozma ve sonbaharda 15-20 cm sürüm yapıp kazayağı/tırmık ile tohum yatağı hazırlayın.",
            "Ekim-Kasım aylarında mibzerle dekara 20-22 kg sertifikalı tohumu 3-5 cm derinliğe ekin.",
            "Genelde yağmura dayalıdır; kurak geçen sapa kalkma veya süt olum döneminde 1-2 destek sulama verimi %30 artırır.",
            "Ekimde DAP (18-46-0) taban gübresi; Şubat-Mart kardeşlenme döneminde ikiye bölerek üre/nitrat uygulayın.",
            "Budama gerekmez; ancak ilkbaharda yabancı ot mücadelesi erken dönemde tamamlanmalıdır.",
            "Kardeşlenme sonunda geniş/dar yapraklı ot ilacı, başaklanma döneminde sarı pas ve süne kontrolü yapın.",
            "Dane nemi %13-14'e düştüğünde (Haziran-Temmuz) biçerdöverle hasat edin."
        ),
    ),
    "Arpa": dict(
        category="Tahıl",
        winter_t=(-7.0, 4.0), summer_t=(19.5, 27.5), elev=(200, 1750), t=(9, 19), rain=(240, 560), rh=(42, 68),
        ph=(6.0, 8.2), soils=["tinli", "killi", "kumlu"], season=(10, 6),
        grow_days=(190, 220), yield_kg=490, price=14.8,
        seed=900, fert=1500, irrig=1200, pesticide=420, labor=350, other=400, fuel_l=7,
        spray_count=2, spray_details="Yabancı ot herbisiti ve yaprak lekesi hastalığına karşı 2 uygulama.",
        water_week=0, water_m3=220, tolerant=True, rain_strict=False,
        guide=_g(
            "Buğdaya göre daha hafif ve sığ toprak işlemesi yeterlidir; drenajı iyi tarlaları tercih edin.",
            "Ekim-Kasım döneminde dekara 18-20 kg tohumu mibzerle ekin; kış soğuklarına karşı kök gelişimini erkene alın.",
            "Kuraklığa dayanıklıdır, normal yağış rejiminde ek sulama istemez.",
            "Ekimde fosforlu taban gübresi, erken ilkbaharda azotlu üst gübre (yatma riskine karşı aşırıya kaçmadan) verin.",
            "Budama veya bağlama yapılmaz.",
            "Bahar başında yabancı ot mücadelesini bitirin; külleme ve arpa çizgili yaprak lekesini izleyin.",
            "Buğdaydan 10-15 gün önce (Haziran başı) taneler sertleşip sap sararınca biçerdöverle hasat edin."
        ),
    ),
    "Mısır": dict(
        category="Tahıl",
        winter_t=(-2.5, 13.0), summer_t=(23.0, 32.5), elev=(0, 1100), t=(20, 30), rain=(450, 950), rh=(50, 76),
        ph=(5.8, 7.4), soils=["tinli", "killi"], season=(4, 9),
        grow_days=(115, 145), yield_kg=1250, price=14.2,
        seed=1500, fert=2600, irrig=2200, pesticide=950, labor=700, other=750, fuel_l=9,
        spray_count=3, spray_details="Çıkış sonrası yabancı ot ve mısır kurduna karşı 3 uygulama.",
        water_week=2, water_m3=650, tolerant=False, rain_strict=False,
        guide=_g(
            "Sonbaharda derin pulluk sürümü, ilkbaharda diskaro ve rotovatörle keseksiz tohum yatağı hazırlayın.",
            "Toprak 12°C üzerine çıkınca (Nisan-Mayıs) pnömatik mibzerle 70 cm sıra arasına 16-18 cm arayla ekin.",
            "Püskül çıkarma ve süt olum dönemleri suya en hassas evredir; 10-12 günde bir damla/yağmurlama sulayın.",
            "Ekimde 20-20-0 veya 15-15-15 çinkolu taban gübresi, 6-8 yapraklıyken boğaz doldurma ile üre verin.",
            "Bitki 40-50 cm iken sıra arası çapa ve boğaz doldurma yaparak yatmayı önleyin.",
            "Koçan kurdu ve yeşilkurda karşı tepe püskülü döneminde kontrol ve gerekiyorsa biyolojik/kimyasal ilaçlama yapın.",
            "Dane nemi %20'nin altına (slajlık için %65 toplam nem) inince mısır tablalı biçerdöverle hasat edin."
        ),
    ),
    "Nohut": dict(
        category="Baklagil",
        winter_t=(-6.0, 5.5), summer_t=(21.5, 31.0), elev=(250, 1500), t=(15, 25), rain=(280, 560), rh=(40, 65),
        ph=(6.2, 8.2), soils=["tinli", "kumlu", "taşlı"], season=(3, 7),
        grow_days=(100, 125), yield_kg=180, price=48.0,
        seed=1100, fert=550, irrig=0, pesticide=650, labor=450, other=400, fuel_l=5,
        spray_count=2, spray_details="Antraknoz (yanıklık) hastalığı ve yeşilkurda karşı 2 koruyucu uygulama.",
        water_week=0, water_m3=0, tolerant=True, rain_strict=False,
        guide=_g(
            "Taşlı ve kıraç arazilerde dahi yetişir; sonbahar sürümü sonrası ilkbaharda yüzlek tırmık çekin.",
            "Mart-Nisan başında mibzerle 35-45 cm sıra arasına dekara 10-12 kg antraknoza dayanıklı tohum ekin.",
            "Kuru tarım bitkisidir; çiçeklenme öncesi aşırı yağış veya sulama antraknozu tetikleyebilir.",
            "Köklerinde azot bağladığı için ekimde az miktarda DAP gübresi yeterlidir.",
            "Budama gerekmez; hasat yüksekliğini artırmak için dik gelişen çeşitler seçilip taş kırma silindiri çekilir.",
            "Bahar yağışlarının hemen ardından antraknoza karşı koruyucu fungisit ve bakla delici kurda karşı ilaçlama yapın.",
            "Alt yapraklar dökülüp baklalar tamamen kuruyunca (Temmuz) sabah çiğiyle biçerdöverle hasat edin."
        ),
    ),
    "Mercimek": dict(
        category="Baklagil",
        winter_t=(-6.5, 6.0), summer_t=(22.0, 32.0), elev=(200, 1450), t=(14, 24), rain=(260, 540), rh=(38, 64),
        ph=(6.0, 8.2), soils=["tinli", "killi", "taşlı"], season=(3, 7),
        grow_days=(95, 120), yield_kg=160, price=44.0,
        seed=950, fert=450, irrig=0, pesticide=500, labor=400, other=350, fuel_l=5,
        spray_count=2, spray_details="Çıkış sonrası yabancı ot ve yaprak biti için 2 uygulama.",
        water_week=0, water_m3=0, tolerant=True, rain_strict=False,
        guide=_g(
            "Düz, taşsız ve su biriktirmeyen bir tohum yatağı hazırlayıp ekim sonrası mutlaka düz silindir geçin.",
            "Kırmızı mercimek sonbaharda, yeşil mercimek Mart başında dekara 8-10 kg mibzerle ekilir.",
            "Yağışa dayalıdır, sulama istemez; taban suyundan zarar görür.",
            "Ekimle birlikte dekara 10-12 kg DAP gübresi kök ve nodül gelişimi için yeterlidir.",
            "Budama yoktur; ot mücadelesi küçük yapılı bitkiyi boğmamak için kritik önemdedir.",
            "Mercimek hortumlu böceği ve bakla güvesine karşı çiçeklenme öncesi kontrol yapın.",
            "Bitkinin %70-80'i sararıp alt baklalar kahverengiye dönünce (dökülme başlamadan) hasat edin."
        ),
    ),

    "Elma": dict(
        category="Meyve",
        winter_t=(-6.5, 3.8), summer_t=(19.5, 26.5), elev=(650, 1650), t=(12, 22), rain=(400, 850), rh=(48, 72),
        ph=(6.0, 7.5), soils=["tinli", "killi"], season=(3, 10),
        grow_days=(150, 185), yield_kg=3800, price=26.0,
        seed=0, fert=5600, irrig=4200, pesticide=9500, labor=26000, other=7200, fuel_l=10,
        spray_count=9, spray_details="Karaleke, külleme, ateş yanıklığı ve elma iç kurduna karşı sezon boyu 8-10 uygulama.",
        water_week=2, water_m3=600, tolerant=False, rain_strict=False,
        guide=_g(
            "Yeni bahçe tesisinde derin krizozma sürüm yapın; toprak analizine göre kireç ve organik madde düzenleyin.",
            "Kış dinlenme döneminde (Kasım-Mart) yarı bodur M9/MM106 anaçlı fidanları telli terbiye sistemiyle dikin.",
            "Mayıs-Eylül arasında damla sulama ile haftada 2 kez sulayın; aşırı sıcaklarda su stresini önleyin.",
            "Erken ilkbaharda azot-fosfor, meyve büyümesinde potasyum, sonbaharda çinko-bor yaprak gübresi verin.",
            "Kışın şekil/mahsul budaması, Haziran'da obur sürgün temizliği ve meyve seyreltmesi (her salkımda 1-2 meyve) yapın.",
            "Gözler uyanırken bordo bulamacı, çiçek sonrası karaleke ve Mayıs'tan itibaren tuzaklara göre iç kurdu ilaçlaması yapın.",
            "Çekirdek evi kahverengileşip nişasta-şeker dönüşümü tamamlanınca (Eylül-Ekim) sapıyla burkmadan hasat edin."
        ),
    ),
    "Kiraz": dict(
        category="Meyve",
        winter_t=(-5.5, 4.0), summer_t=(20.0, 26.5), elev=(600, 1600), t=(13, 24), rain=(420, 850), rh=(48, 72),
        ph=(6.0, 7.6), soils=["tinli", "kumlu"], season=(3, 7),
        grow_days=(80, 110), yield_kg=1400, price=78.0,
        seed=0, fert=4500, irrig=3400, pesticide=7200, labor=34000, other=6500, fuel_l=8,
        spray_count=6, spray_details="Monilya (çiçek yanıklığı), kiraz sineği ve yaprak delen için 6 uygulama.",
        water_week=2, water_m3=480, tolerant=False, rain_strict=False,
        guide=_g(
            "Drenajı mükemmel, taban suyu derin tınlı toprak seçin; kiraz kökleri su birikintisinde hızla kurur.",
            "Sonbahar-kış aylarında (döllenme için mutlaka tozlayıcı çeşitlerle birlikte %15 oranında) fidan dikin.",
            "Çiçekten hasada düzenli sulayın; hasada yakın ani aşırı sulama meyvede çatlamaya yol açar.",
            "Hasat sonrası gelecek yılın gözlerini beslemek için azot ve mikro element (demir, çinko) takviyesi yapın.",
            "Kirazda sert kış budamasından kaçının; ana budamayı hasat sonrasında (yaz budaması) yapıp macun sürün.",
            "Çiçek başlangıcında monilyaya, meyveler ben düşme (kızarma) aşamasında kiraz sineğine karşı ilaçlayın.",
            "Sapı yeşil ve meyve çeşide özgü rengi alınca, sapıyla birlikte zedelemeden sabah erken toplayın."
        ),
    ),
    "Üzüm": dict(
        category="Meyve",
        winter_t=(-4.5, 7.5), summer_t=(22.5, 31.5), elev=(100, 1450), t=(15, 27), rain=(320, 880), rh=(42, 70),
        ph=(6.0, 8.0), soils=["tinli", "kumlu", "taşlı"], season=(3, 9),
        grow_days=(130, 165), yield_kg=2200, price=35.0,
        seed=0, fert=3800, irrig=2800, pesticide=6400, labor=21500, other=5000, fuel_l=8,
        spray_count=7, spray_details="Bağ küllemesi, mildiyö ve salkım güvesine karşı 7 uygulama.",
        water_week=1, water_m3=360, tolerant=True, rain_strict=False,
        guide=_g(
            "Derin sürüm sonrası telli terbiye (goblet veya Y-telli) direk sistemini dikim öncesi planlayın.",
            "Kış sonunda filokseraya dayanıklı Amerikan asma anacı üzerine aşılı fidanları 3x1.5 m aralıkla dikin.",
            "Ben düşme dönemine kadar 10-15 günde bir sulayın; olgunlaşma döneminde kalite için sulamayı kesin.",
            "Gözler uyanırken kompoze gübre, koruk döneminde potasyum ve magnezyum verin.",
            "Kışın 2-4 göz üzerinden kısa/yarı uzun budama; yazın ise uç alma, filiz alma ve salkım önü yaprak açma yapın.",
            "Sürgünler 10 cm iken külleme ve mildiyöye kükürt/bakır; koruk döneminde salkım güvesine karşı ilaçlayın.",
            "Şeker oranı (Brix) istenen seviyeye ulaşınca sabah serinliğinde salkım makasıyla kesin."
        ),
    ),
    "Zeytin": dict(
        category="Meyve",
        winter_t=(3.5, 14.5), summer_t=(24.5, 33.5), elev=(0, 750), t=(15, 26), rain=(400, 950), rh=(50, 74),
        ph=(6.2, 8.2), soils=["tinli", "taşlı", "kumlu"], season=(1, 12),
        grow_days=(200, 240), yield_kg=550, price=72.0,
        seed=0, fert=2600, irrig=1600, pesticide=3200, labor=12000, other=3200, fuel_l=5,
        spray_count=4, spray_details="Halkalı leke, zeytin güvesi ve zeytin sineğine karşı 4 uygulama.",
        water_week=1, water_m3=250, tolerant=True, rain_strict=False,
        guide=_g(
            "Kıraç, yamaç ve taşlı arazilerde dahi yetişir; dikim çukurlarını 60x60 cm açıp altını organik gübreyle zenginleştirin.",
            "Kış donları riski olmayan bölgelerde sonbahar veya erken ilkbaharda 6x6 veya 7x5 m aralıkla dikin.",
            "Yağışa çok dayanıklıdır; ancak çekirdek sertleşme ve yağ birikim döneminde 2-3 kez sulama verimi iki katına çıkarır.",
            "Şubat-Mart'ta azot-fosfor, ilkbaharda bor ve çinko yaprak gübresi uygulayarak meyve tutumunu artırın.",
            "Her yıl (özellikle periyodisiteyi kırmak için) hasat sonrası hafif, taç içini havalandırıcı budama yapın.",
            "İlkbaharda bordo bulamacı (halkalı leke), yaz sonunda tuzak takibiyle zeytin sineği ilaçlaması yapın.",
            "Sofralık için Eylül-Ekim'de, yağlık için Kasım-Aralık'ta meyveleri sıyırma/silkeleme ile zarar vermeden toplayın."
        ),
    ),
    "Kayısı": dict(
        category="Meyve",
        winter_t=(-5.5, 4.5), summer_t=(21.5, 30.0), elev=(500, 1500), t=(14, 26), rain=(300, 680), rh=(42, 68),
        ph=(6.2, 8.0), soils=["tinli", "kumlu"], season=(3, 7),
        grow_days=(95, 125), yield_kg=1600, price=48.0,
        seed=0, fert=4000, irrig=3000, pesticide=5600, labor=21000, other=4800, fuel_l=7,
        spray_count=5, spray_details="Monilya, yaprak delen (çil) ve şeftali güvesi için 5 uygulama.",
        water_week=1, water_m3=420, tolerant=False, rain_strict=False,
        guide=_g(
            "İlkbahar geç donlarının çökmediği hafif eğimli, havadar ve süzek toprakları tercih edin.",
            "Kış dinlenme devresinde 6x6 m mesafeyle dikip tepe kesimini 80 cm'den yapın.",
            "Çiçeklenme sonrası meyve büyüme döneminde 10-12 günde bir sulayın; ağaç dibinde su göllendirmeyin.",
            "İlkbahar başında organik gübre ve azot, meyve irileşirken potasyum takviyesi yapın.",
            "Kış sonunda kuruyan, birbirine sürten ve taç içini kapatan dalları budayarak güneşlenmeyi sağlayın.",
            "Yaprak dökümünde %2 bordo bulamacı, çiçek başlangıcında monilyaya karşı mutlaka ilaçlama yapın.",
            "Zemini sarıya dönüp hafif yumuşadığında (kurutmalık için tam olgunlukta) el ile toplayın."
        ),
    ),
    "Şeftali": dict(
        category="Meyve",
        winter_t=(-2.5, 6.5), summer_t=(22.5, 30.5), elev=(0, 950), t=(15, 27), rain=(450, 850), rh=(52, 74),
        ph=(6.0, 7.4), soils=["tinli", "kumlu"], season=(3, 8),
        grow_days=(100, 140), yield_kg=2800, price=35.0,
        seed=0, fert=4800, irrig=3600, pesticide=6800, labor=25000, other=5600, fuel_l=8,
        spray_count=6, spray_details="Şeftali yaprak kıvırcıklığı, külleme, doğu meyve güvesi ve Akdeniz sineği için 6 uygulama.",
        water_week=2, water_m3=490, tolerant=False, rain_strict=False,
        guide=_g(
            "Kireci yüksek olmayan, derin ve geçirgen toprak hazırlayın; su tutan ağır killerde demir klorozu görülür.",
            "Sonbahar-kış döneminde 5x4 m aralıkla Goble veya Palmet terbiye sistemine uygun dikin.",
            "Hızlı büyür; yaz boyunca haftada 1-2 kez düzenli sulama meyve iriliği için şarttır.",
            "Sürgün gelişimi için ilkbaharda azot, renk ve tat için hasattan 1 ay önce potasyum verin.",
            "Şeftali sadece 1 yaşlı dallarda meyve verir; her kış mutlaka kuvvetli yenileme budaması ve yazın meyve seyreltmesi yapın.",
            "Gözler kabarmadan hemen önce yaprak kıvırcıklığına (klok) karşı bordo bulamacı veya ziram uygulayın.",
            "Yeşil zemin rengi sarıya döndüğünde, meyve eti çok yumuşamadan 2-3 günde bir kademeli toplayın."
        ),
    ),
    "Çilek": dict(
        category="Meyve",
        winter_t=(-2.0, 15.0), summer_t=(21.0, 30.5), elev=(0, 1300), t=(15, 25), rain=(450, 1050), rh=(52, 78),
        ph=(5.5, 7.2), soils=["tinli", "kumlu"], season=(4, 10),
        grow_days=(60, 90), yield_kg=2500, price=90.0,
        seed=26000, fert=8500, irrig=5800, pesticide=6800, labor=48000, other=12000, fuel_l=6,
        spray_count=6, spray_details="Kurşuni küf (Botrytis), külleme ve kırmızı örümceğe karşı 6 koruyucu uygulama.",
        water_week=3, water_m3=520, tolerant=False, rain_strict=False,
        guide=_g(
            "25-30 cm yüksekliğinde seddeler (masuralar) hazırlayıp içine damla sulama borusu ve üzerine siyah malç çekin.",
            "Yaz veya taze fideleri malç üzerine açılan deliklere kök boğazı (taç) toprak seviyesinde kalacak şekilde dikin.",
            "Sık fakat az miktarda (haftada 3-4 kez) damladan sulayın; meyveleri ıslatmayın.",
            "Çiçeklenme öncesi dengeli NPK, meyve kızarırken yüksek potasyum ve kalsiyum fertirigasyonu uygulayın.",
            "İlk çıkan çiçekleri kopararak kökleri güçlendirin; meyve döneminde çıkan kolları (stolon) ve yaşlı yaprakları temizleyin.",
            "Yağışlı ve nemli günlerde kurşuni küfe karşı havalandırma ve çiçek dönemi koruyucu ilaçlama yapın.",
            "Meyveler %80-90 kızarınca sabah erken, sapı ve çanak yaprağıyla birlikte doğrudan satış kasalarına toplayın."
        ),
    ),

    "Ayçiçeği": dict(
        category="Endüstriyel",
        winter_t=(-5.5, 6.0), summer_t=(22.0, 30.0), elev=(0, 1250), t=(18, 27), rain=(350, 720), rh=(48, 75),
        ph=(6.0, 7.8), soils=["tinli", "killi", "kumlu"], season=(4, 9),
        grow_days=(105, 130), yield_kg=260, price=31.0,
        seed=850, fert=1100, irrig=0, pesticide=500, labor=350, other=400, fuel_l=6,
        spray_count=2, spray_details="Çıkış öncesi/sonrası yabancı ot herbisiti ve gerektiğinde tabla güvesi için 1-2 uygulama.",
        water_week=0, water_m3=0, tolerant=True, rain_strict=False,
        guide=_g(
            "Derin kazık köklüdür; sonbaharda 25 cm derin sürüm, ilkbaharda kazayağı ve tırmıkla nemi koruyan yatak hazırlayın.",
            "Nisan ayında toprak 10°C olunca pnömatik mibzerle 70 cm sıra arasına 25-30 cm sıra üzeri mesafeyle ekin.",
            "Kıraçta yetişebilir; imkân varsa tabla oluşumu ve çiçeklenme başında 1-2 sulama yağ oranını artırır.",
            "Ekimle birlikte 15-15-15 veya DAP gübresi, 4-6 yaprak döneminde boğaz doldurma ile azot takviyesi yapın.",
            "4-6 yapraklıyken sıra arası çapa yaparak yabancı otları yok edin ve yağmur suyunu kökte tutun.",
            "Orobanj (canavar otu) dayanıklı hibrit tohum seçin; yabancı ot için ruhsatlı herbisit uygulayın.",
            "Tabla arkası limon sarısından kahverengiye dönüp nem %10'a inince (Ağustos-Eylül) ayçiçeği tablasıyla biçin."
        ),
    ),
    "Lavanta": dict(
        category="Aromatik/Çiçek",
        winter_t=(-5.0, 4.5), summer_t=(20.0, 27.5), elev=(650, 1550), t=(14, 25), rain=(300, 620), rh=(45, 68),
        ph=(6.5, 8.2), soils=["kumlu", "taşlı", "tinli"], season=(4, 9),
        grow_days=(90, 120), yield_kg=400, price=68.0,
        seed=3500, fert=1100, irrig=700, pesticide=450, labor=6000, other=1500, fuel_l=4,
        spray_count=1, spray_details="Doğal direnci çok yüksektir; yalnızca fide yılında kök çürüklüğü kontrolü yapılır.",
        water_week=0, water_m3=100, tolerant=True, rain_strict=False,
        guide=_g(
            "Kireçli, taşlı, eğimli ve suyu tutmayan kıraç araziler lavanta için idealdir; taban suyu yüksek yerden kaçının.",
            "Sonbahar veya erken ilkbaharda sıra arası 120-140 cm, sıra üzeri 40-50 cm mesafeyle çelik fidan dikin.",
            "İlk yıl tutunma döneminde 3-4 kez can suyu verin; 2. yıldan itibaren kuraklığa çok dayanıklıdır, sulama istemez.",
            "Aşırı azot uçucu yağ kalitesini düşürür; dikim öncesi hafif organik gübre yeterlidir.",
            "İlk yıl çiçek saplarını kesip bitkiyi taçlandırın; her hasat sonrası bitkiyi yarım küre formunda şekil budaması yapın.",
            "Kokusundan dolayı böceklerin çoğu uzak durur; kimyasal ilaçlamaya neredeyse hiç ihtiyaç duymaz.",
            "Çiçeklerin %50-70'i açtığında (Temmuz) sıcak güneş altında saplarıyla biçip kuru veya yağlık değerlendirin."
        ),
    ),
    "Isparta Gülü": dict(
        category="Aromatik/Çiçek",
        tr_regional=True,
        winter_t=(-4.5, 3.8), summer_t=(19.5, 25.8), elev=(750, 1600), t=(12, 23), rain=(400, 750), rh=(50, 70),
        ph=(6.2, 7.8), soils=["tinli", "kumlu"], season=(3, 7),
        grow_days=(70, 95), yield_kg=550, price=120.0,
        seed=5000, fert=3000, irrig=1900, pesticide=2800, labor=26000, other=3800, fuel_l=5,
        spray_count=3, spray_details="Gül pası, külleme ve yaprak biti için erken ilkbaharda 3 uygulama.",
        water_week=1, water_m3=260, tolerant=True, rain_strict=False,
        guide=_g(
            "Kış soğuklama ihtiyacını karşılayan yarı kurak yüksek rakımlı bölgelerde 30 cm derin sürüm ve karık hazırlayın.",
            "Kasım-Aralık veya Şubat'ta köklü çelikleri sıra arası 200-250 cm hendeklere yatay/eğik yerleştirip toprakla örtün.",
            "Tomurcuklanma ve Mayıs çiçeklenme dönemindeki kurak günlerde 10-14 günde bir sulama yapın.",
            "Kış sonunda sıra aralarına yanmış çiftlik gübresi serin; Nisan başında azot-fosfor takviyesi yapın.",
            "Kış sonunda 3 yaşını aşmış kuru, hastalıklı ve yaşlı dalları dipten keserek gençleştirme budaması yapın.",
            "Yapraklar açılırken gül pasına ve gonca zararlılarına karşı hasat başlamadan koruyucu ilaçlamayı tamamlayın.",
            "Mayıs-Haziran'da çiçekler tam açıldığı günün sabah 05:00-09:00 arası (uçucu yağ en yüksekken) elle toplayın."
        ),
    ),
}

SOIL_FIX = {
    "killi": [
        "İnce dere kumu ve olgun kompost/torf karıştırarak drenajı ve havalanmayı artırın.",
        "Derin sürüm veya sonbahar krizozması yapıp keseklerin kış donuyla dağılmasını sağlayın.",
        "Hobi bahçelerinde 30 cm yüksekliğinde yükseltilmiş yatak (raised bed) veya mini sera kurun.",
        "Tarımsal alçı (jips) uygulaması ağır killi toprakların yapısını gevşetir."
    ],
    "kumlu": [
        "Olgun çiftlik gübresi, kompost veya yeşil gübre ile su tutma kapasitesini artırın.",
        "Toprak yüzeyini saman/malç ile örterek buharlaşmayı azaltın.",
        "Damla sulama ile sık ama azar azar sulayın; gübreyi bölünmüş dozlarda verin.",
        "Bentonit/zeolit kil minerali katkısı kumlu toprağın besin tutmasını iyileştirir."
    ],
    "taşlı": [
        "Yüzeydeki iri taşları toplayıp kenar duvarı/teraslama için değerlendirin.",
        "Hobi bahçelerinde taşlı zemin üzerine yükseltilmiş ahşap yatak veya tünel sera kurarak temiz toprak doldurun.",
        "Doğrudan tarımda zeytin, nohut, lavanta, badem ve arpa gibi taşlı/kıraç toprağa dayanıklı türleri seçin."
    ],
    "tinli": [
        "Tınlı toprak tarım için en dengeli yapıdadır; yıllık dekara 1-2 ton organik kompost takviyesi yeterlidir.",
        "Münavebe (tahıl-baklagil-sebze rotasyonu) uygulayarak toprak verimliliğini koruyun."
    ],
}
TOLERANT_ON_BAD_SOIL = ["Zeytin", "Lavanta", "Nohut", "Arpa", "Ayçiçeği", "Üzüm", "Badem", "Antep Fıstığı"]

CARE = {
    "default": [
        (0, "Toprak hazırlığı ve ekim/dikim", "ekim"),
        (2, "Çıkış kontrolü ve ilk çapa", "bakım"),
        (4, "İlk üst gübreleme", "gübre"),
        (6, "Koruyucu hastalık/zararlı ilaçlaması", "ilaç"),
        (9, "İkinci gübreleme ve yabancı ot kontrolü", "gübre"),
        (12, "Olgunlaşma öncesi son kontrol", "ilaç"),
        (15, "Hasat hazırlığı ve toplama", "hasat"),
    ],
    "Muz": [
        (0, "Doku kültürü veya dip sürgünü fide dikimi", "ekim"),
        (3, "İlk damlama NPK gübrelemesi", "gübre"),
        (6, "Yan piç temizliği (1 ana + 1 yedek piç)", "budama"),
        (10, "Kırmızı örümcek ve yaprak lekesi kontrolü", "ilaç"),
        (18, "Hevenk desteği ve çiçek püskülü kesimi", "bağlama"),
        (32, "Dolgun hevenk hasadı", "hasat"),
    ],
    "Avokado": [
        (0, "Sırt üzerine A+B grubu aşılı fidan dikimi", "ekim"),
        (4, "Gövde güneş koruması ve çinko-demir takviyesi", "bakım"),
        (8, "Kök boğazı drenaj ve Phytophthora kontrolü", "ilaç"),
        (14, "Trips ve kırmızı örümcek ilaçlaması", "ilaç"),
        (26, "Kuru madde testi ve makasla hasat", "hasat"),
    ],
    "Portakal": [
        (0, "İlkbahar azot-fosfor gübrelemesi", "gübre"),
        (4, "Çiçek sonrası yaprak galerigüvesi kontrolü", "ilaç"),
        (8, "Yaz potasyum ve çinko-demir takviyesi", "gübre"),
        (16, "Akdeniz meyve sineği tuzak ve zehirli yem", "ilaç"),
        (28, "Olgunluk testi ve makaslı hasat", "hasat"),
    ],
    "Yer Fıstığı": [
        (0, "Kumlu-tınlı toprağa Nisan-Mayıs ekimi", "ekim"),
        (3, "Çıkış sonrası yabancı ot mücadelesi ve çapa", "bakım"),
        (6, "Çiçeklenme dönemi kalsiyum (alçı/jips) uygulaması", "gübre"),
        (9, "Yaprak lekesi ve kırmızı örümcek kontrolü", "ilaç"),
        (19, "Söküm makinesiyle hasat ve kurutma", "hasat"),
    ],
    "Pamuk": [
        (0, "Düz ve tavlı tohum yatağına mibzer ekimi", "ekim"),
        (4, "İlk çapa ve yabancı ot kontrolü", "bakım"),
        (7, "Taraklanma dönemi üst azot gübrelemesi", "gübre"),
        (10, "Beyazsinek ve yeşilkurt eşik kontrolü / ilaçlama", "ilaç"),
        (22, "Yaprak döktürücü sonrası makineli hasat", "hasat"),
    ],
    "Antep Fıstığı": [
        (0, "Kış sonu kuru dal temizliği ve hafif budama", "budama"),
        (5, "Fıstık psillidi ve karagöz kurdu kontrolü", "ilaç"),
        (10, "İlkbahar azot-çinko-bor uygulaması", "gübre"),
        (20, "Kırmızı kabuk yumuşayınca silkeleme hasadı", "hasat"),
    ],
    "Fındık": [
        (0, "Ocak içi dip sürgünü (ışkın) temizliği", "budama"),
        (6, "Bahar azot gübrelemesi", "gübre"),
        (10, "Fındık kurdu ve kahverengi kokarca ilaçlaması", "ilaç"),
        (20, "Zuruflar sararınca toplama ve harman kurutma", "hasat"),
    ],
    "Çay": [
        (0, "Kış sonu asitli azot gübrelemesi", "gübre"),
        (6, "1. Sürgün (Mayıs) 2.5 yaprak + tomurcuk toplama", "hasat"),
        (14, "2. Sürgün (Temmuz) hasadı", "hasat"),
        (22, "3. Sürgün (Eylül) hasadı", "hasat"),
    ],
    "Şeker Pancarı": [
        (0, "Pnömatik mibzerle ilkbahar ekimi", "ekim"),
        (4, "Çıkış sonrası yabancı ot ve sıra arası çapa", "bakım"),
        (7, "Üst azot gübrelemesi", "gübre"),
        (13, "Cercospora yaprak lekesi koruyucu ilaçlama", "ilaç"),
        (24, "Makineli söküm ve şeker fabrikasına teslimat", "hasat"),
    ],
    "Domates": [
        (0, "Fide dikimi ve can suyu", "ekim"),
        (2, "Kazık/ipe ilk bağlama ve çapa", "bağlama"),
        (3, "İlk yan dal (koltuk) alma budaması", "budama"),
        (4, "Bakırlı koruyucu ilaçlama (mildiyö)", "ilaç"),
        (5, "Kazığa ikinci bağlama + kalsiyum takviyesi", "bağlama"),
        (6, "Yan dal alma + Tuta absoluta tuzak kontrolü", "budama"),
        (8, "Potasyum ağırlıklı gübreleme", "gübre"),
        (9, "Zararlı ve külleme ilaçlaması", "ilaç"),
        (11, "Üst uç alma ve dip yaprak temizliği", "budama"),
        (13, "Kademeli hasat başlangıcı", "hasat"),
    ],
    "Biber": [
        (0, "Fide dikimi ve can suyu", "ekim"),
        (2, "İlk çapa ve sarı yapışkan tuzak asımı", "bakım"),
        (3, "Ana gövde destek hereğine bağlama", "bağlama"),
        (4, "Çatal altı yaprak ve sürgün temizliği", "budama"),
        (5, "Yaprak biti/trips koruyucu ilaçlama", "ilaç"),
        (7, "Meyve tutumu azot-potasyum gübrelemesi", "gübre"),
        (9, "Külleme ve kırmızı örümcek kontrolü", "ilaç"),
        (11, "Hasat başlangıcı", "hasat"),
    ],
    "Patlıcan": [
        (0, "Fide dikimi", "ekim"),
        (2, "Sıra arası çapa ve boğaz doldurma", "bakım"),
        (3, "Çatal altı sürgün budaması", "budama"),
        (4, "Beyazsinek ve kırmızı örümcek ilaçlaması", "ilaç"),
        (6, "Hereğe destek bağlaması", "bağlama"),
        (8, "Damlama potasyum-magnezyum gübrelemesi", "gübre"),
        (10, "Yaşlı alt yaprak seyreltmesi", "budama"),
        (13, "Hasat başlangıcı", "hasat"),
    ],
    "Salatalık": [
        (0, "Fide dikimi veya tohum ekimi", "ekim"),
        (2, "İpe/fileye sardırma ve ilk 4 boğum temizliği", "bağlama"),
        (3, "Mildiyö koruyucu ilaçlama", "ilaç"),
        (4, "Haftalık potasyum-azot fertirigasyonu", "gübre"),
        (6, "Yan dal uç alma (budama)", "budama"),
        (8, "Hasat başlangıcı (2-3 günde bir)", "hasat"),
    ],
    "Patates": [
        (0, "Yumru dikimi (taban gübreli)", "ekim"),
        (3, "Çıkış sonrası ilk çapa", "bakım"),
        (5, "Boğaz doldurma (sırt yapma) + üst azot", "gübre"),
        (6, "Patates böceği ve mildiyö ilaçlaması", "ilaç"),
        (9, "Çiçeklenme dönemi mildiyö kontrolü", "ilaç"),
        (15, "Yeşil aksam kurutma ve söküm hasadı", "hasat"),
    ],
    "Buğday": [
        (0, "Mibzerle sonbahar ekimi (DAP taban gübreli)", "ekim"),
        (14, "Kardeşlenme dönemi 1. üst azot gübrelemesi", "gübre"),
        (18, "Yabancı ot mücadelesi (herbisit)", "ilaç"),
        (22, "Sapa kalkma dönemi 2. üst gübreleme", "gübre"),
        (26, "Başaklanma pas ve süne kontrol ilaçlaması", "ilaç"),
        (32, "Biçerdöverle hasat", "hasat"),
    ],
    "Arpa": [
        (0, "Mibzerle sonbahar ekimi", "ekim"),
        (14, "Erken ilkbahar üst gübreleme", "gübre"),
        (18, "Geniş yapraklı ot ve yaprak lekesi kontrolü", "ilaç"),
        (29, "Biçerdöverle hasat", "hasat"),
    ],
    "Mısır": [
        (0, "Pnömatik mibzerle ekim (çinkolu taban gübresi)", "ekim"),
        (3, "Çıkış sonrası yabancı ot ilaçlaması", "ilaç"),
        (5, "Sıra arası çapa, boğaz doldurma ve üre uygulaması", "gübre"),
        (9, "Tepe püskülü öncesi mısır kurdu kontrolü", "ilaç"),
        (17, "Dane nemi kontrolü ve biçerdöver hasadı", "hasat"),
    ],
    "Elma": [
        (0, "Kış şekil/mahsul budaması + bordo bulamacı", "budama"),
        (5, "Çiçeklenme öncesi karaleke ilaçlaması", "ilaç"),
        (8, "Taç içi gübreleme ve feromon tuzak kurulumu", "gübre"),
        (10, "Meyve seyreltmesi ve Haziran budaması", "budama"),
        (13, "Elma iç kurdu 1. döl ilaçlaması", "ilaç"),
        (18, "Elma iç kurdu 2. döl + potasyum/kalsiyum yaprak gübresi", "ilaç"),
        (26, "Hasat olgunluğu testi ve toplama", "hasat"),
    ],
    "Kiraz": [
        (0, "Göz uyanması öncesi bordo bulamacı", "ilaç"),
        (3, "Çiçek dönemi monilya koruyucu ilaçlama", "ilaç"),
        (6, "Azot-potasyum fertirigasyonu", "gübre"),
        (9, "Ben düşme döneminde kiraz sineği ilaçlaması", "ilaç"),
        (12, "Erken sabah saplı hasat", "hasat"),
        (15, "Hasat sonrası yaz budaması ve macunlama", "budama"),
    ],
    "Üzüm": [
        (0, "Kış budaması ve tellere bağlama", "budama"),
        (5, "Sürgün 10 cm iken ilk kükürt/bakır ilaçlaması", "ilaç"),
        (8, "Sürgün seyreltme (filiz alma) ve bağlama", "budama"),
        (11, "Çiçek sonrası salkım güvesi ve külleme kontrolü", "ilaç"),
        (15, "Salkım önü yaprak alma (güneşlendirme)", "budama"),
        (20, "Şeker (Brix) ölçümü ve bağ bozumu hasadı", "hasat"),
    ],
    "Zeytin": [
        (0, "Hasat sonrası taç havalandırma budaması", "budama"),
        (4, "Halkalı leke için bordo bulamacı", "ilaç"),
        (8, "Azot-fosfor ve bor-çinko gübrelemesi", "gübre"),
        (16, "Zeytin güvesi / sineği tuzak kontrolü ve ilaçlama", "ilaç"),
        (30, "Sofralık / yağlık hasat", "hasat"),
    ],
    "Çilek": [
        (0, "Malçlı masuraya fide dikimi", "ekim"),
        (2, "İlk çiçek alma ve kök güçlendirme", "budama"),
        (4, "Damlama gübreleme ve kurşuni küf koruması", "ilaç"),
        (6, "Stolon (kol) ve yaşlı yaprak temizliği", "budama"),
        (9, "Kademeli taze hasat", "hasat"),
    ],
    "Lavanta": [
        (0, "Çelik fidan dikimi ve can suyu", "ekim"),
        (4, "Sıra arası yabancı ot çapalaması", "bakım"),
        (8, "İlk yıl taç geliştirme uç kesimi", "budama"),
        (14, "Çiçek hasadı ve hasat sonrası form budaması", "hasat"),
    ],
    "Isparta Gülü": [
        (0, "Kış gençleştirme budaması ve sıra arası gübreleme", "budama"),
        (5, "Göz uyanmasında gül pası koruyucu ilaçlaması", "ilaç"),
        (8, "Sıra arası çapalama ve tomurcuk kontrolü", "bakım"),
        (11, "Mayıs-Haziran sabah 05:00-09:00 gül toplama", "hasat"),
    ],
}

EDUCATION_MODULES = [
    {
        "id": "usage",
        "title": "1. PARSELL Kullanım Kılavuzu (Adım Adım)",
        "badge": "Platform Rehberi",
        "summary": "Haritadan parsel çiziminden ürün seçimine, canlı akaryakıt maliyetinden erken uyarı ve tek sayfa PDF raporuna kadar PARSELL'in tüm özelliklerini en verimli şekilde kullanma rehberi.",
        "points": [
            "Üretim > Tarla / Arazi sekmesinde arama kutusuna Türkiye'den veya dünyadan herhangi bir il, ilçe ya da bölge yazın; harita o noktaya odaklanır.",
            "Tarlanızın köşelerine sırayla en az 3 kez tıklayarak poligon çizin. Dekar ve m² alanı küresel (jeodezik) formülle otomatik hesaplanır; ayrıca 'Örnek Tarla' kullanmanıza gerek yoktur.",
            "'Parseli Analiz Et' dediğinizde Sentinel-2 10 m uydu görüntüsü yapılaşma/su/kar alanlarını ayırır; Open-Meteo rakım ve eğim verisi dağlık/taşlık veya yamaç arazileri tespit eder.",
            "Toprak (SoilGrids), iklim (NASA POWER) ve rakım birleşimiyle 42 ana ürün + 1.400'ü aşkın FAO EcoCrop türü puanlanır. Liste dışındaki herhangi bir ürünü üstteki evrensel arama kutusundan sorgulayıp uygunluğunu ve tahmini kârını görebilirsiniz.",
            "Bir ürüne tıkladığınızda dekar başı şeffaf maliyet/kâr formülü, 7 aşamalı detaylı yetiştirme rehberi ve canlı 7 günlük hava verisine göre otomatik güncellenen sulama takvimi açılır.",
            "Erken Uyarı sekmesi çizdiğiniz parseli otomatik devralır: yerel para birimli akaryakıt ortalamasını, 7 günlük + 30 günlük görünümü, çok yıllık iklim özetini ve filtrelenmiş tarımsal haber risklerini tek ekranda sunar.",
            "Tek Sayfalık Çiftçi Raporu butonuna basarak tüm analiz, maliyet tablosu ve bakım takvimini sahada çıktısını alabileceğiniz sade bir PDF'e dönüştürebilirsiniz."
        ],
    },
    {
        "id": "soil",
        "title": "2. Toprak Analizi, pH Dengesi ve Bilimsel Gübreleme",
        "badge": "Temel Toprak Bilimi",
        "summary": "Killi, kumlu, tınlı ve taşlı toprakları tanıma; pH'nın besin alımına etkisi, organik madde yönetimi ve verimsiz toprakları kârlı üretime kazandırma yöntemleri.",
        "points": [
            "Tınlı toprak (yaklaşık %40 kum, %40 silt, %20 kil) hem kök havalanmasını hem de su tutmayı dengede tutan en verimli tarım bünyesidir.",
            "Ağır killi topraklar (>%35 kil) suyu hapsedip kök çürüklüğüne yol açar: sonbahar derin sürümü, ince dere kumu, yanmış çiftlik gübresi/kompost ve tarımsal alçı (jips) ile yapıyı gevşetin.",
            "Kumlu topraklar (>%58 kum) suyu ve azotu hızla yıkar: dekara 2–3 ton olgun organik madde, yüzey malçı ve tek seferde değil bölünmüş dozlarda damla fertirigasyon uygulayın.",
            "Toprak pH'ı 5.5–7.5 aralığından uzaklaştığında bitkiler toprakta gübre olsa bile fosfor, demir ve çinkoyu alamaz. Asidik topraklarda tarımsal kireç, aşırı kireçli/alkali topraklarda kükürt ve hümik asit kullanın.",
            "Azotu (N) tek seferde vermek yerine kardeşlenme/sürgün ve meyve büyüme evrelerine bölerek uygulamak hem yıkanmayı hem de aşırı yeşil aksam kaynaklı hastalıkları önler.",
            "Her sezon başında 0–30 cm ve 30–60 cm derinlikten laboratuvar toprak analizi yaptırmak, gereksiz gübre harcamasını %20–35 azaltır."
        ],
    },
    {
        "id": "irrigation",
        "title": "3. Modern Su Yönetimi ve Yağışa Duyarlı Sulama",
        "badge": "Su Yönetimi",
        "summary": "Evapotranspirasyon (ET0), yağış tahmini, rüzgar hızı ve toprak nemini birlikte değerlendirerek su israfını ve mantari hastalıkları önleyen sulama stratejileri.",
        "points": [
            "En verimli sulama penceresi buharlaşma kaybının ve yaprak yanıklığı riskinin en düşük olduğu sabah 05:30 – 08:30 saatleridir.",
            "Önümüzdeki 24–48 saat içinde 4 mm ve üzeri yağış veya %65+ yağış ihtimali varsa sulamayı mutlaka iptal edin; aşırı toprak nemi Phytophthora, kök çürüklüğü ve mildiyöyü hızla tetikler.",
            "Sıcaklığın 34°C üstüne ve günlük buharlaşmanın (ET0) 6 mm üzerine çıktığı günlerde damla sulama süresini %20–30 artırın; aksi halde çiçek/meyve dökümü görülür.",
            "Rüzgar hızı 25–30 km/sa üzerindeyken yağmurlama (fıskiye) sulama yapmayın; suyun yarısı buharlaşır ve homojen dağılım bozulur.",
            "Damla sulama, salma/karık sulamaya göre %45–60 su tasarrufu sağlar, sıra arası yabancı otları azaltır ve yaprakları ıslatmadığı için mantari hastalık riskini düşürür.",
            "Organik veya plastik malçlama kullanmak yaz aylarında toprak nemini 2–3 kat daha uzun süre korur."
        ],
    },
    {
        "id": "pruning",
        "title": "4. Budama, Bağlama, Toprak İşleme ve Kültürel Bakım",
        "badge": "Bitki Bakımı",
        "summary": "Sebzelerde koltuk alma ve ipe bağlamadan, meyve ağaçlarında şekil/mahsul budamasına ve münavebeye (ekim nöbeti) kadar verimi doğrudan belirleyen uygulamalar.",
        "points": [
            "Sırık domateslerde yaprak koltuğundan çıkan yan sürgünler küçükken (5–8 cm) temizlenmelidir; böylece bitki enerjisini gövdeye değil kaliteli meyve dolumuna aktarır.",
            "Fidanlar 20–25 cm boya ulaştığında kazığa, hereğe veya tele gevşek 'sekiz' düğümüyle bağlanarak rüzgar kırılmalarından ve meyve-toprak temasından korunur.",
            "Meyve ağaçlarında taç içini kapatan dik obur sürgünleri ve birbirine sürten dalları temizlemek güneşlenmeyi, renklenmeyi ve ilaç kaplamasını belirgin artırır.",
            "Kiraz ve sert çekirdeklilerde kışın sert budama zamklanmayı artırır; ana budamayı hasat sonrasında yapıp geniş kesim yüzeylerine aşı/budama macunu sürün.",
            "Aynı parselde üst üste aynı familya (ör. domates-patates-biber) ekmek toprak yorgunluğunu ve nematodları artırır; tahıl–baklagil–sebze münavebesi uygulayın.",
            "Çiçeklenme döneminde yabancı ot çapası ve hafif boğaz doldurma hem su rekabetini ortadan kaldırır hem de kök bölgesinde oksijen dolaşımını artırır."
        ],
    },
    {
        "id": "protection",
        "title": "5. Entegre Zararlı/Hastalık Yönetimi ve İklim Riskleri",
        "badge": "Risk Yönetimi",
        "summary": "Bölgesel hava tahminleri ve doğrulanmış tarım haberlerine göre ani don, dolu, fırtına, çekirge, Tuta absoluta ve mantar salgınlarına karşı bilimsel koruma yöntemleri.",
        "points": [
            "Gece sıcaklığının +2°C altına ineceği bildirildiğinde fideleri akşamdan agril don örtüsüyle kapatın; meyve bahçelerinde hafif yağmurlama/sisleme veya hava sirkülasyonu planlayın.",
            "Kimyasal ilaçlamadan önce mutlaka dekara 2–3 adet sarı/mavi yapışkan tuzak ve feromon tuzağı asarak zararlı yoğunluğunu ölçün; ekonomik zarar eşiği aşılmadan ilaç atmayın.",
            "İlaçlamaları rüzgarsız (<15 km/sa), serin sabah erken veya akşamüstü saatlerinde, arıların uçmadığı zamanda gerçekleştirin; etiket dozunu ve hasat öncesi bekleme süresini (PHI) kesinlikle aşmayın.",
            "Aynı etken maddeli ilacı üst üste kullanmak zararlılarda direnç geliştirir; her sezon farklı etki mekanizmalı (FRAC/IRAC grubu) ürünler arasında dönüşüm yapın.",
            "Yüksek bağıl nem (>%75) ve 18–26°C sıcaklık aralığı mildiyö, karaleke ve Botrytis (kurşuni küf) için kritik alarm dönemidir; hava sirkülasyonunu artırın.",
            "Bölgede çekirge, kahverengi kokarca veya virüs taşıyan beyazsinek uyarısı çıktığında tarla sınırlarındaki yabancı otları temizleyin ve İl/İlçe Tarım Müdürlüğü duyurularını takip edin."
        ],
    },
    {
        "id": "harvest",
        "title": "6. Hasat Kriterleri, Depolama ve Doğrudan Pazarlama",
        "badge": "Hasat & Satış",
        "summary": "Ürün kalitesini zirvede yakalayıp fireyi %5'in altına indiren hasat zamanlaması, soğuk zincir/depolama ve alıcıyla aracısız pazarlık yöntemleri.",
        "points": [
            "Hasat olgunluğu yalnızca renge göre değil; meyvede Brix (şeker), kuru madde (avokado), yağ oranı (zeytin) veya hububatta dane nemi (%12–14) ölçülerek belirlenmelidir.",
            "Taze sebze ve yumuşak meyveleri güneş tepeye çıkmadan sabah serinliğinde toplayın; tarla sıcaklığını hızla düşürmek raf ömrünü 2–3 kat uzatır.",
            "Hasat kasalarını aşırı doldurup ezmeyin; zedelenen meyveler depoda hızla çürüme başlatıp sağlam ürünlerin de bozulmasına neden olur.",
            "Tahıl ve baklagilleri nemli depoya koymayın; %13 üzeri nem küflenme ve mikotoksin (aflatoksin) riskini yükseltir.",
            "Pazarlamada yalnızca tek tüccara bağlı kalmak yerine PARSELL Satış modülündeki hal, fabrika ve kooperatif taleplerini karşılaştırarak fiyat pazarlık gücünüzü artırın."
        ],
    },
]

# ---------- 42 Ana Ürün Rehberlerini Otomatik Zenginleştirme ----------
def _enrich_all_guides():
    for name, c in CROPS.items():
        g = c["guide"]
        ph_lo, ph_hi = c["ph"]
        wt_lo, wt_hi = c["winter_t"]
        st_lo, st_hi = c["summer_t"]
        el_lo, el_hi = c["elev"]
        rn_lo, rn_hi = c["rain"]
        g_lo, g_hi = c["grow_days"]
        soils_str = ", ".join(c["soils"])
        w_wk = c["water_week"]
        w_m3 = c["water_m3"]
        sp_cnt = c["spray_count"]

        g["toprak_hazirligi"] = (
            f"{g['toprak_hazirligi']} "
            f"Teknik eşik: İdeal toprak pH aralığı {ph_lo}–{ph_hi}, uyumlu toprak dokuları ({soils_str}). "
            f"Analiz sonrası organik madde %2'nin altındaysa dekara 2–3 ton yanmış ahır gübresi veya kompost karıştırın."
        )
        g["ekim_dikim"] = (
            f"{g['ekim_dikim']} "
            f"İklim sınırları: En soğuk ay {wt_lo}–{wt_hi}°C, en sıcak ay {st_lo}–{st_hi}°C, ideal rakım {el_lo}–{el_hi} m. "
            f"Yıllık {rn_lo}–{rn_hi} mm yağış bandında en stabil çıkış ve köklenme sağlanır."
        )
        g["sulama_programi"] = (
            f"{g['sulama_programi']} "
            f"Referans su bütçesi: Sıcak dönemde haftada yaklaşık {w_wk} sulama, sezonluk toplam ~{w_m3} m³/dekar. "
            f"Yağış tahmini 4 mm üzeri olduğunda sulama ertelenmeli, 34°C üstü günlerde sabah erken saatlerde süre %20–25 artırılmalıdır."
        )
        g["gubreleme"] = (
            f"{g['gubreleme']} "
            f"Not: Toprak pH değeri {ph_hi} üstüne çıkarsa demir/çinko kilitlenmesine karşı şelatlı yaprak uygulaması ekleyin; azotu mutlaka 2–3 eşit doza bölün."
        )
        g["budama_baglama"] = (
            f"{g['budama_baglama']} "
            f"Hava sirkülasyonunu açık tutmak mantari hastalık baskısını %30'a kadar azaltır ve homojen olgunlaşma sağlar."
        )
        g["ilaclama_programi"] = (
            f"{g['ilaclama_programi']} "
            f"Sezonluk plan: Ortalama {sp_cnt} hedefli kontrol/uygulama ({c['spray_details']}). "
            f"İlaçlamayı rüzgarsız saatlerde ve arı uçuşu dışındaki zamanlarda yapıp hasat öncesi bekleme süresine uyun."
        )
        g["hasat"] = (
            f"{g['hasat']} "
            f"Ortalama gelişim süresi {g_lo}–{g_hi} gün, referans verim ~{c['yield_kg']:,} kg/dekar bandındadır. "
            f"Hasat sonrası sınıflandırma ve serin gölge bekleme fireyi önemli ölçüde düşürür."
        )


_enrich_all_guides()

REGIONS = {
    "Isparta": (37.76, 30.55), "Antalya": (36.89, 30.71), "Alanya": (36.54, 32.00),
    "Anamur": (36.08, 32.83), "Osmaniye": (37.07, 36.25), "Ankara": (39.93, 32.86),
    "İzmir": (38.42, 27.14), "Konya": (37.87, 32.48), "Bursa": (40.19, 29.06),
    "Adana": (37.00, 35.32), "Samsun": (41.29, 36.33), "Diyarbakır": (37.91, 40.24),
    "Erzurum": (39.90, 41.27), "Burdur": (37.72, 30.29), "Denizli": (37.78, 29.09),
    "İstanbul": (41.01, 28.98), "Mersin": (36.80, 34.63), "Hatay": (36.20, 36.16),
    "Gaziantep": (37.07, 37.38), "Şanlıurfa": (37.17, 38.79), "Manisa": (38.61, 27.43),
    "Aydın": (37.85, 27.84), "Muğla": (37.21, 28.36), "Balıkesir": (39.65, 27.88),
    "Çanakkale": (40.15, 26.41), "Edirne": (41.68, 26.56), "Tekirdağ": (40.98, 27.51),
    "Sakarya": (40.76, 30.39), "Eskişehir": (39.77, 30.52), "Afyonkarahisar": (38.76, 30.54),
    "Kayseri": (38.73, 35.48), "Sivas": (39.75, 37.01), "Malatya": (38.35, 38.31),
    "Elazığ": (38.67, 39.22), "Van": (38.50, 43.38), "Trabzon": (41.00, 39.72),
    "Ordu": (40.98, 37.88), "Giresun": (40.91, 38.39), "Rize": (41.02, 40.52),
    "Amasya": (40.65, 35.83), "Tokat": (40.31, 36.55), "Niğde": (37.97, 34.68),
    "Nevşehir": (38.62, 34.71), "Aksaray": (38.37, 34.03), "Karaman": (37.18, 33.22),
}

FALLBACK_NEWS = [
    dict(region="Isparta", title="[ÖRNEK / ÇEVRİMDIŞI] Elma bahçelerinde elma iç kurdu ve karaleke uyarısı", kind="Zararlı / Böcek", severity="orta"),
    dict(region="Antalya", title="[ÖRNEK / ÇEVRİMDIŞI] Seralarda Tuta absoluta popülasyonu takibi öneriliyor", kind="Zararlı / Böcek", severity="orta"),
    dict(region="Alanya", title="[ÖRNEK / ÇEVRİMDIŞI] Muz ve avokado bahçelerinde kırmızı örümcek kontrolü öneriliyor", kind="Zararlı / Böcek", severity="orta"),
    dict(region="Osmaniye", title="[ÖRNEK / ÇEVRİMDIŞI] Yer fıstığı ve pamuk tarlalarında beyazsinek takibi başlatıldı", kind="Zararlı / Böcek", severity="orta"),
    dict(region="Konya", title="[ÖRNEK / ÇEVRİMDIŞI] Hububat alanlarında çekirge ve süne izleme çalışması", kind="Çekirge / İstila", severity="yüksek"),
    dict(region="Ankara", title="[ÖRNEK / ÇEVRİMDIŞI] İç Anadolu yüksek kesimlerinde gece zirai don riski", kind="Zirai Don", severity="yüksek"),
    dict(region="İzmir", title="[ÖRNEK / ÇEVRİMDIŞI] Zeytin sineği için bölgesel ilaçlama takvimi duyuruldu", kind="Zararlı / Böcek", severity="bilgi"),
]
PEST_KEYWORDS = {
    "çekirge": "yüksek", "don": "yüksek", "dolu": "yüksek", "fırtına": "yüksek", "sel": "yüksek",
    "istila": "yüksek", "sürü": "yüksek", "kuraklık": "orta", "zararlı": "orta",
    "böcek": "orta", "hastalık": "orta", "kurdu": "orta", "kokarca": "yüksek",
}
