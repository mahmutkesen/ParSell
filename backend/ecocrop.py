"""FAO EcoCrop (veri/EcoCrop_DB.csv) tabanlı genişletilmiş bitki uygunluk, arama ve rehber motoru.
1.400+ gerçek kültür bitkisi, meyve, sebze, tahıl, baklagil, tıbbi/aromatik ve süs bitkisi içerir."""
import datetime
import os
import numpy as np
import pandas as pd

MONTH_FULL_TR = [
    "", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]

CSV = os.path.join(os.path.dirname(__file__), "..", "veri", "EcoCrop_DB.csv")
_df = None
NUM = ["TOPMN", "TOPMX", "TMIN", "TMAX", "ROPMN", "ROPMX", "RMIN", "RMAX",
       "PHOPMN", "PHOPMX", "PHMIN", "PHMAX", "GMIN", "GMAX"]

CAT_TR = {
    "cereals & pseudocereals": "Tahıl",
    "vegetables": "Sebze",
    "fruits & nuts": "Meyve/Kuruyemiş",
    "ornamentals/turf": "Süs bitkisi/Çiçek",
    "medicinals & aromatic": "Tıbbi/Aromatik",
    "roots & tubers": "Kök/Yumru",
    "roots/tubers": "Kök/Yumru",
    "pulses": "Baklagil",
    "pulses (grain legumes)": "Baklagil",
    "oil & fibre": "Yağ/Lif",
    "forage/pasture": "Yem bitkisi",
    "beverage & spice": "İçecek/Baharat",
    "sugar": "Şeker",
    "industrial": "Endüstriyel",
    "materials": "Endüstriyel/Hammadde",
    "stimulants": "Uyarıcı/Tıbbi",
    "environmental": "Çevre/Koruma",
    "forest/wood": "Orman/Ağaç",
}

CAT_PRIORITY = [
    "fruits & nuts", "vegetables", "cereals & pseudocereals", "pulses", "pulses (grain legumes)",
    "roots/tubers", "roots & tubers", "ornamentals/turf", "medicinals & aromatic",
    "oil & fibre", "beverage & spice", "sugar", "forage/pasture", "industrial", "materials", "stimulants"
]

# Kategori bazlı tahmini dekar maliyet/gelir referansları (2026 TRY, tarla çıkış & gerçek girdi standardı)
CAT_ECON_EST = {
    "Tahıl":               dict(yield_kg=480,  price=15.5, seed=950,  fert=1450, irrig=0,    pest=450,  labor=450,  other=450,  fuel_l=7,  water_week=0, water_m3=0,   spray_count=2),
    "Baklagil":            dict(yield_kg=220,  price=46.0, seed=1400, fert=950,  irrig=900,  pest=650,  labor=1400, other=550,  fuel_l=6,  water_week=1, water_m3=260, spray_count=2),
    "Sebze":               dict(yield_kg=3400, price=21.0, seed=5200, fert=5600, irrig=4200, pest=4400, labor=19000,other=4200, fuel_l=7,  water_week=3, water_m3=520, spray_count=4),
    "Kök/Yumru":           dict(yield_kg=2800, price=17.5, seed=8500, fert=4600, irrig=3600, pest=3200, labor=10500,other=3000, fuel_l=9,  water_week=2, water_m3=480, spray_count=3),
    "Meyve/Kuruyemiş":     dict(yield_kg=1600, price=52.0, seed=0,    fert=4600, irrig=3400, pest=5200, labor=22000,other=5200, fuel_l=7,  water_week=2, water_m3=460, spray_count=4),
    "Tıbbi/Aromatik":      dict(yield_kg=380,  price=75.0, seed=3200, fert=1400, irrig=1300, pest=650,  labor=7500, other=1600, fuel_l=5,  water_week=1, water_m3=220, spray_count=1),
    "Süs bitkisi/Çiçek":   dict(yield_kg=900,  price=65.0, seed=7200, fert=3000, irrig=2800, pest=2600, labor=17500,other=4500, fuel_l=5,  water_week=2, water_m3=340, spray_count=3),
    "Yağ/Lif":             dict(yield_kg=320,  price=32.0, seed=1200, fert=1650, irrig=1300, pest=950,  labor=1300, other=700,  fuel_l=8,  water_week=1, water_m3=300, spray_count=2),
    "İçecek/Baharat":      dict(yield_kg=450,  price=72.0, seed=3600, fert=2500, irrig=2200, pest=1800, labor=13000,other=2400, fuel_l=5,  water_week=2, water_m3=360, spray_count=2),
    "Şeker":               dict(yield_kg=5500, price=3.4,  seed=1450, fert=3200, irrig=3600, pest=1800, labor=2600, other=1500, fuel_l=11, water_week=2, water_m3=620, spray_count=3),
    "Yem bitkisi":         dict(yield_kg=1400, price=9.5,  seed=1100, fert=1500, irrig=1900, pest=400,  labor=1500, other=750,  fuel_l=8,  water_week=2, water_m3=450, spray_count=1),
    "Endüstriyel":         dict(yield_kg=500,  price=30.0, seed=1500, fert=2200, irrig=2000, pest=1500, labor=3400, other=1200, fuel_l=8,  water_week=1, water_m3=380, spray_count=2),
}

# Türkiye'de sık ekilen 40 özel EcoCrop türü için türe özgü 2026 tarla çıkış & maliyet kalibrasyonu
SPECIES_ECON_OVERRIDES = {
    "Safran":              dict(yield_kg=0.75, price=240000.0, seed=38000, fert=2200, irrig=1200, pest=800,  labor=36000, other=8000, fuel_l=4, water_week=1, water_m3=140, spray_count=1),
    "Sarımsak":            dict(yield_kg=950,  price=105.0,    seed=24000, fert=4800, irrig=3200, pest=3600, labor=18000, other=4000, fuel_l=8, water_week=2, water_m3=380, spray_count=3),
    "Enginar":             dict(yield_kg=2200, price=38.0,     seed=6500,  fert=4600, irrig=3600, pest=3400, labor=18500, other=4200, fuel_l=6, water_week=2, water_m3=460, spray_count=3),
    "Kuşkonmaz":           dict(yield_kg=750,  price=155.0,    seed=12000, fert=4800, irrig=3800, pest=2600, labor=32000, other=6500, fuel_l=5, water_week=2, water_m3=420, spray_count=2),
    "Marul":               dict(yield_kg=3200, price=18.5,     seed=5400,  fert=3600, irrig=2800, pest=2400, labor=14500, other=3200, fuel_l=6, water_week=3, water_m3=380, spray_count=3),
    "Ispanak":             dict(yield_kg=1800, price=24.0,     seed=2600,  fert=2800, irrig=2000, pest=1600, labor=11500, other=2400, fuel_l=6, water_week=2, water_m3=300, spray_count=2),
    "Havuç":               dict(yield_kg=4500, price=14.5,     seed=5200,  fert=4600, irrig=3800, pest=3200, labor=14500, other=3800, fuel_l=10,water_week=2, water_m3=500, spray_count=3),
    "Brokoli":             dict(yield_kg=1900, price=34.0,     seed=5800,  fert=4400, irrig=3400, pest=3200, labor=15000, other=3400, fuel_l=7, water_week=2, water_m3=420, spray_count=3),
    "Karnabahar":          dict(yield_kg=2600, price=23.0,     seed=5200,  fert=4400, irrig=3400, pest=3000, labor=14000, other=3200, fuel_l=7, water_week=2, water_m3=440, spray_count=3),
    "Baş Lahana":          dict(yield_kg=4800, price=12.5,     seed=4400,  fert=4600, irrig=3600, pest=3200, labor=14000, other=3200, fuel_l=7, water_week=2, water_m3=480, spray_count=3),
    "Bamya":               dict(yield_kg=950,  price=78.0,     seed=3400,  fert=3200, irrig=2800, pest=2600, labor=29000, other=3200, fuel_l=6, water_week=2, water_m3=400, spray_count=3),
    "Sakız Kabağı":        dict(yield_kg=3800, price=19.0,     seed=4800,  fert=4600, irrig=3600, pest=3400, labor=19500, other=3600, fuel_l=6, water_week=3, water_m3=480, spray_count=3),
    "Bal Kabağı":          dict(yield_kg=3400, price=14.5,     seed=2800,  fert=3600, irrig=2600, pest=2200, labor=9500,  other=2600, fuel_l=7, water_week=2, water_m3=400, spray_count=2),
    "Pırasa":              dict(yield_kg=3400, price=19.0,     seed=4800,  fert=4200, irrig=3200, pest=2600, labor=16500, other=3200, fuel_l=7, water_week=2, water_m3=440, spray_count=3),
    "Turp":                dict(yield_kg=3200, price=13.5,     seed=2800,  fert=3200, irrig=2600, pest=1800, labor=11500, other=2400, fuel_l=8, water_week=2, water_m3=360, spray_count=2),
    "Bezelye":             dict(yield_kg=950,  price=36.0,     seed=3600,  fert=2200, irrig=1800, pest=1600, labor=9500,  other=1800, fuel_l=6, water_week=1, water_m3=260, spray_count=2),
    "Bakla":               dict(yield_kg=1100, price=30.0,     seed=2800,  fert=1800, irrig=1400, pest=1400, labor=9000,  other=1600, fuel_l=6, water_week=1, water_m3=220, spray_count=2),
    "Armut":               dict(yield_kg=2800, price=32.0,     seed=0,     fert=5200, irrig=3800, pest=7800, labor=24000, other=6200, fuel_l=8, water_week=2, water_m3=520, spray_count=6),
    "Ayva":                dict(yield_kg=2600, price=28.0,     seed=0,     fert=4600, irrig=3400, pest=5800, labor=20000, other=5000, fuel_l=7, water_week=2, water_m3=480, spray_count=5),
    "Erik":                dict(yield_kg=2200, price=42.0,     seed=0,     fert=4600, irrig=3400, pest=6000, labor=26000, other=5500, fuel_l=7, water_week=2, water_m3=480, spray_count=5),
    "Vişne":               dict(yield_kg=1350, price=58.0,     seed=0,     fert=3800, irrig=2600, pest=5400, labor=24000, other=4800, fuel_l=7, water_week=2, water_m3=400, spray_count=4),
    "Kestane":             dict(yield_kg=420,  price=165.0,    seed=0,     fert=2800, irrig=1200, pest=4200, labor=22000, other=4500, fuel_l=5, water_week=1, water_m3=220, spray_count=3),
    "Trabzon Hurması":     dict(yield_kg=2400, price=36.0,     seed=0,     fert=4400, irrig=3200, pest=3800, labor=22000, other=5200, fuel_l=6, water_week=2, water_m3=460, spray_count=3),
    "Yaban Mersini":       dict(yield_kg=1100, price=185.0,    seed=18000, fert=8500, irrig=5800, pest=4200, labor=48000, other=14000,fuel_l=4, water_week=3, water_m3=450, spray_count=3),
    "Ahududu":             dict(yield_kg=1050, price=165.0,    seed=12000, fert=6500, irrig=4800, pest=3800, labor=45000, other=11000,fuel_l=4, water_week=3, water_m3=440, spray_count=3),
    "Böğürtlen":           dict(yield_kg=1200, price=135.0,    seed=9000,  fert=5600, irrig=4400, pest=3400, labor=40000, other=9500, fuel_l=4, water_week=3, water_m3=440, spray_count=3),
    "Ejder Meyvesi":       dict(yield_kg=2400, price=115.0,    seed=22000, fert=11000,irrig=6800, pest=4500, labor=48000, other=24000,fuel_l=4, water_week=2, water_m3=400, spray_count=3),
    "Kanola (Kolza)":      dict(yield_kg=360,  price=31.0,     seed=1250,  fert=2200, irrig=0,    pest=950,  labor=450,   other=600,  fuel_l=8, water_week=0, water_m3=0,   spray_count=2),
    "Susam":               dict(yield_kg=110,  price=115.0,    seed=900,   fert=1200, irrig=1400, pest=650,  labor=2400,  other=650,  fuel_l=6, water_week=1, water_m3=240, spray_count=1),
    "Kimyon":              dict(yield_kg=95,   price=145.0,    seed=1100,  fert=950,  irrig=0,    pest=700,  labor=2200,  other=650,  fuel_l=5, water_week=0, water_m3=0,   spray_count=2),
    "Çörek Otu":           dict(yield_kg=120,  price=125.0,    seed=1200,  fert=1100, irrig=0,    pest=650,  labor=1400,  other=650,  fuel_l=6, water_week=0, water_m3=0,   spray_count=1),
    "Kekik":               dict(yield_kg=260,  price=95.0,     seed=2600,  fert=950,  irrig=0,    pest=400,  labor=5500,  other=1400, fuel_l=4, water_week=0, water_m3=0,   spray_count=1),
    "Adaçayı":             dict(yield_kg=320,  price=85.0,     seed=2800,  fert=1000, irrig=600,  pest=400,  labor=6500,  other=1500, fuel_l=4, water_week=1, water_m3=160, spray_count=1),
    "Biberiye":            dict(yield_kg=350,  price=80.0,     seed=3000,  fert=950,  irrig=500,  pest=350,  labor=6500,  other=1500, fuel_l=4, water_week=1, water_m3=150, spray_count=1),
    "Anason":              dict(yield_kg=105,  price=140.0,    seed=1200,  fert=1050, irrig=0,    pest=650,  labor=2600,  other=700,  fuel_l=6, water_week=0, water_m3=0,   spray_count=2),
    "Yonca":               dict(yield_kg=1600, price=10.5,     seed=1200,  fert=1800, irrig=2600, pest=450,  labor=1800,  other=950,  fuel_l=10,water_week=2, water_m3=650, spray_count=1),
    "Fiğ":                 dict(yield_kg=650,  price=11.5,     seed=1050,  fert=900,  irrig=0,    pest=350,  labor=550,   other=450,  fuel_l=6, water_week=0, water_m3=0,   spray_count=1),
    "Kinoa":               dict(yield_kg=260,  price=62.0,     seed=1400,  fert=1450, irrig=1200, pest=700,  labor=1800,  other=750,  fuel_l=6, water_week=1, water_m3=220, spray_count=2),
    "Yulaf":               dict(yield_kg=440,  price=13.5,     seed=850,   fert=1250, irrig=0,    pest=380,  labor=350,   other=380,  fuel_l=6, water_week=0, water_m3=0,   spray_count=1),
    "Çavdar":              dict(yield_kg=400,  price=14.0,     seed=850,   fert=1150, irrig=0,    pest=350,  labor=350,   other=380,  fuel_l=6, water_week=0, water_m3=0,   spray_count=1),
}

TR_NAME = {
    "Lycopersicon esculentum": "Domates", "Solanum lycopersicum": "Domates",
    "Capsicum annuum": "Biber", "Capsicum frutescens": "Acı Biber",
    "Triticum aestivum": "Ekmeklik Buğday", "Triticum durum": "Makarnalık Buğday",
    "Hordeum vulgare": "Arpa", "Zea mays": "Mısır", "Oryza sativa": "Çeltik (Pirinç)",
    "Secale cereale": "Çavdar", "Avena sativa": "Yulaf", "Sorghum bicolor": "Sorgum",
    "Fagopyrum esculentum": "Karabuğday", "Chenopodium quinoa": "Kinoa", "Salvia hispanica": "Chia",
    "Panicum miliaceum": "Darı", "Triticum spelta": "Kavılca / Spelt Buğdayı",
    "Solanum tuberosum": "Patates", "Solanum melongena": "Patlıcan", "Ipomoea batatas": "Tatlı Patates",
    "Cicer arietinum": "Nohut", "Lens culinaris": "Mercimek", "Phaseolus vulgaris": "Fasulye",
    "Vicia faba": "Bakla", "Pisum sativum": "Bezelye", "Vigna unguiculata": "Börülce",
    "Glycine max": "Soya", "Arachis hypogaea": "Yer Fıstığı", "Lupinus albus": "Acı Bakla (Termiye)",
    "Olea europaea": "Zeytin", "Malus domestica": "Elma", "Helianthus annuus": "Ayçiçeği",
    "Cucumis sativus": "Salatalık", "Cucumis melo": "Kavun", "Citrullus lanatus": "Karpuz",
    "Cucurbita pepo": "Sakız Kabağı", "Cucurbita maxima": "Bal Kabağı", "Cucurbita moschata": "Misk Kabağı",
    "Allium cepa": "Soğan", "Allium sativum": "Sarımsak", "Allium porrum": "Pırasa", "Allium fistulosum": "Taze Soğan",
    "Prunus persica": "Şeftali", "Prunus armeniaca": "Kayısı", "Prunus avium": "Kiraz",
    "Prunus cerasus": "Vişne", "Prunus domestica": "Erik", "Prunus dulcis": "Badem", "Prunus amygdalus": "Badem",
    "Pyrus communis": "Armut", "Cydonia oblonga": "Ayva", "Juglans regia": "Ceviz",
    "Corylus avellana": "Fındık", "Pistacia vera": "Antep Fıstığı", "Castanea sativa": "Kestane",
    "Vitis vinifera": "Üzüm (Asma)", "Ficus carica": "İncir", "Punica granatum": "Nar",
    "Fragaria x ananassa": "Çilek", "Rubus idaeus": "Ahududu", "Rubus fruticosus": "Böğürtlen",
    "Vaccinium corymbosum": "Yaban Mersini", "Ribes nigrum": "Siyah Frenk Üzümü", "Ribes rubrum": "Kırmızı Frenk Üzümü",
    "Morus nigra": "Karadut", "Morus alba": "Akdut", "Mespilus germanica": "Muşmula",
    "Cornus mas": "Kızılcık", "Rosa canina": "Kuşburnu", "Elaeagnus angustifolia": "İğde",
    "Crataegus azarolus": "Alıç", "Ceratonia siliqua": "Keçiboynuzu (Harnup)", "Eriobotrya japonica": "Yenidünya (Malta Eriği)",
    "Citrus sinensis": "Portakal", "Citrus limon": "Limon", "Citrus reticulata": "Mandalina", "Citrus paradisi": "Greyfurt",
    "Citrus aurantium": "Turunç", "Fortunella margarita": "Kamkat",
    "Musa acuminata": "Muz", "Persea americana": "Avokado", "Mangifera indica": "Mango",
    "Carica papaya": "Papaya", "Actinidia deliciosa": "Kivi", "Diospyros kaki": "Trabzon Hurması",
    "Phoenix dactylifera": "Hurma", "Passiflora edulis": "Çarkıfelek (Passion Fruit)",
    "Opuntia ficus-indica": "Dikenli İncir (Frenk İnciri)", "Hylocereus undatus": "Ejder Meyvesi",
    "Litchi chinensis": "Liçi", "Psidium guajava": "Guava", "Annona cherimola": "Çerimoya",
    "Ananas comosus": "Ananas", "Macadamia integrifolia": "Makadamya Fındığı", "Carya illinoinensis": "Pekan Cevizi",
    "Gossypium hirsutum": "Pamuk", "Beta vulgaris": "Şeker Pancarı", "Nicotiana tabacum": "Tütün",
    "Brassica napus": "Kanola (Kolza)", "Carthamus tinctorius": "Aspir", "Linum usitatissimum": "Keten",
    "Cannabis sativa": "Kenevir", "Ricinus communis": "Hint Yağı Bitkisi",
    "Spinacia oleracea": "Ispanak", "Lactuca sativa": "Marul", "Daucus carota": "Havuç",
    "Brassica oleracea": "Lahana", "Brassica oleracea var. capitata": "Baş Lahana",
    "Brassica oleracea var. botrytis": "Karnabahar", "Brassica oleracea var. italica": "Brokoli",
    "Brassica oleracea var. gemmifera": "Brüksel Lahanası", "Brassica rapa": "Şalgam",
    "Raphanus sativus": "Turp", "Cynara scolymus": "Enginar", "Asparagus officinalis": "Kuşkonmaz",
    "Apium graveolens": "Kereviz", "Abelmoschus esculentus": "Bamya", "Eruca sativa": "Roka",
    "Lepidium sativum": "Tere", "Portulaca oleracea": "Semizotu", "Beta vulgaris var. cicla": "Pazı",
    "Rheum rhabarbarum": "Işgın / Ravent", "Cichorium intybus": "Hindiba", "Cichorium endivia": "Endivyen",
    "Sesamum indicum": "Susam", "Cuminum cyminum": "Kimyon", "Anethum graveolens": "Dereotu",
    "Petroselinum crispum": "Maydanoz", "Coriandrum sativum": "Kişniş", "Foeniculum vulgare": "Rezene",
    "Pimpinella anisum": "Anason", "Trigonella foenum-graecum": "Çemen", "Nigella sativa": "Çörek Otu",
    "Origanum vulgare": "Kekik", "Origanum onites": "İzmir Kekiği", "Thymus vulgaris": "Bahçe Kekiği",
    "Mentha piperita": "Nane", "Ocimum basilicum": "Fesleğen / Reyhan", "Salvia officinalis": "Adaçayı",
    "Rosmarinus officinalis": "Biberiye", "Lavandula angustifolia": "Lavanta", "Lavandula hybrida": "Lavandin",
    "Melissa officinalis": "Oğul Otu (Melisa)", "Matricaria recutita": "Papatya", "Calendula officinalis": "Aynısafa",
    "Hypericum perforatum": "Sarı Kantaron", "Valeriana officinalis": "Kediotu", "Silybum marianum": "Devedikeni",
    "Laurus nobilis": "Defne", "Rhus coriaria": "Sumak", "Capparis spinosa": "Kapari",
    "Crocus sativus": "Safran", "Zingiber officinale": "Zencefil", "Curcuma longa": "Zerdeçal",
    "Camellia sinensis": "Çay", "Coffea arabica": "Kahve", "Theobroma cacao": "Kakao",
    "Tulipa gesneriana": "Lale", "Rosa damascena": "Isparta Gülü", "Dianthus caryophyllus": "Karanfil",
    "Chrysanthemum morifolium": "Krizantem", "Hyacinthus orientalis": "Sümbül", "Narcissus poeticus": "Nergis",
    "Viola tricolor": "Menekşe", "Pelargonium zonale": "Sardunya", "Hydrangea macrophylla": "Ortanca",
    "Jasminum officinale": "Yasemin", "Gladiolus x hortulanus": "Glayöl", "Lilium candidum": "Zambak",
    "Medicago sativa": "Yonca", "Trifolium pratense": "Üçgül (Kırmızı)", "Trifolium repens": "Ak Üçgül",
    "Vicia sativa": "Fiğ", "Onobrychis viciifolia": "Korunga", "Lolium perenne": "İngiliz Çimi",
    "Pinus pinea": "Fıstık Çamı", "Tilia cordata": "Ihlamur", "Eucalyptus globulus": "Okaliptüs",
}

TEXT_TR = {
    "light": "kumlu / hafif bünyeli",
    "medium": "tınlı / orta bünyeli",
    "heavy": "killi / ağır bünyeli",
    "organic": "organik maddece zengin",
}

DRA_TR = {
    "well": "drenajı yüksek (su tutmayan)",
    "excessively": "çok hızlı süzülen",
    "imperfectly": "hafif nem tutabilen",
    "poorly": "nemli / ağır drenajlı",
}

DEP_TR = {
    "shallow": "sığ toprak (<50 cm)",
    "medium": "orta derin toprak (50–150 cm)",
    "deep": "derin toprak (>150 cm)",
}


def _tr_lower(text):
    return (text or "").replace("İ", "i").replace("I", "ı").lower()


def load():
    global _df
    if _df is None:
        d = pd.read_csv(CSV, encoding="cp1252", encoding_errors="replace", na_values=["NA", ""])
        for c in NUM:
            d[c] = pd.to_numeric(d[c], errors="coerce")
        d = d.dropna(subset=["TOPMN", "TOPMX", "TMIN", "TMAX", "ROPMN", "ROPMX", "RMIN", "RMAX"]).copy()
        cat = d["CAT"].fillna("").str.lower()
        # Yalnızca yabancı ot/saf kereste ormanı olmayan gerçek tarımsal, meyve, sebze, baharat, tıbbi ve süs bitkilerini tut
        agri = ("cereal", "pulse", "vegetable", "fruit", "root", "tuber", "medicinal",
                "ornamental", "oil", "fibre", "beverage", "spice", "sugar", "stimul", "forage", "industrial", "material")
        strong = ("cereal", "pulse", "vegetable", "fruit", "root", "tuber", "medicinal", "ornamental", "spice", "oil")
        keep = cat.apply(lambda c: any(a in c for a in agri) and (
            any(s in c for s in strong) or ("weed" not in c and "purely" not in c)))
        d = d[keep].copy()
        d = d.drop_duplicates(subset=["ScientificName"]).copy()
        d["ph_ok"] = d[["PHOPMN", "PHOPMX", "PHMIN", "PHMAX"]].notna().all(axis=1)
        _df = d.reset_index(drop=True)
    return _df


def _trap(v, mn, opmn, opmx, mx):
    if v < mn or v > mx:
        return 0.0
    if opmn <= v <= opmx:
        mid = (opmn + opmx) / 2.0
        half = max((opmx - opmn) / 2.0, 1e-6)
        rel = abs(v - mid) / half
        return round(0.94 - 0.16 * (rel ** 1.35), 4)
    if v < opmn:
        return round(0.76 * ((v - mn) / max(opmn - mn, 1e-6)), 4)
    return round(0.76 * ((mx - v) / max(mx - opmx, 1e-6)), 4)


def _soil_ok(text_val, texture):
    if not isinstance(text_val, str):
        return 0.8
    want = {"killi": "heavy", "tinli": "medium", "kumlu": "light", "taşlı": "light"}.get(texture, "medium")
    return 1.0 if want in text_val.lower() else 0.52


def _pick_category(cat_str):
    if not isinstance(cat_str, str) or not cat_str.strip():
        return "Diğer"
    parts = [p.strip().lower() for p in cat_str.split(",") if p.strip()]
    for prio in CAT_PRIORITY:
        if prio in parts:
            return CAT_TR.get(prio, prio)
    first = parts[0]
    return CAT_TR.get(first, first)


def _display_name(row_or_sci, comname=""):
    sci = str(row_or_sci)
    if sci in TR_NAME:
        return TR_NAME[sci]
    cn = str(comname or "").strip()
    if cn and cn.lower() != "nan":
        first = cn.split(",")[0].strip().capitalize()
        return f"{first} ({sci})"
    return sci


def _translate_multi(val, mapping, fallback):
    if not isinstance(val, str) or not val.strip():
        return fallback
    parts = [mapping.get(p.strip().lower(), p.strip().lower()) for p in val.split(",") if p.strip()]
    return ", ".join(dict.fromkeys(parts)) if parts else fallback


def build_detailed_guide(r, display_name, cat_tr):
    """FAO EcoCrop parametrelerinden her ürün için kapsamlı 7 aşamalı yetiştirme rehberi üretir."""
    topmn = round(float(r.TOPMN), 1)
    topmx = round(float(r.TOPMX), 1)
    tmin = round(float(r.TMIN), 1)
    tmax = round(float(r.TMAX), 1)
    ropmn = round(float(r.ROPMN))
    ropmx = round(float(r.ROPMX))
    rmin = round(float(r.RMIN))
    rmax = round(float(r.RMAX))
    ph_str = f"{float(r.PHOPMN):.1f}–{float(r.PHOPMX):.1f} (tolerans {float(r.PHMIN):.1f}–{float(r.PHMAX):.1f})" if getattr(r, "ph_ok", False) else "6.0–7.5 (nötre yakın dengeli)"
    gmin = int(r.GMIN) if pd.notna(r.GMIN) else 90
    gmax = int(r.GMAX) if pd.notna(r.GMAX) else max(gmin + 30, 120)
    life = str(r.LIFO) if isinstance(r.LIFO, str) else "tek/çok yıllık"
    perennial = ("perennial" in life.lower()) or ("tree" in life.lower()) or ("shrub" in life.lower())

    tex_tr = _translate_multi(getattr(r, "TEXT", ""), TEXT_TR, "tınlı / orta bünyeli")
    dra_tr = _translate_multi(getattr(r, "DRA", ""), DRA_TR, "drenajı iyi")
    dep_tr = _translate_multi(getattr(r, "DEP", ""), DEP_TR, "orta derin (50–150 cm)")
    sal = str(getattr(r, "SAL", "") or "").lower()
    sal_note = "Tuzluluğa hassastır; sulama suyunun EC değerini kontrol edin." if "low" in sal else ("Orta düzey tuzluluğa toleranslıdır." if "medium" in sal else "Tuzluluk birikimine karşı drenajı açık tutun.")
    fer = str(getattr(r, "FER", "") or "").lower()
    fer_note = "Yüksek organik madde ve düzenli besin takviyesi ister." if "high" in fer else ("Orta düzey toprak verimliliği yeterlidir." if "moderate" in fer else "Düşük verimli ve kıraç topraklara dahi uyum sağlayabilir.")

    spacing_note = (
        "Ağaç/çok yıllık formunda olduğundan türün taç genişliğine göre 4×4 m ile 7×6 m arasında fidan çukurları (60×60 cm) açın."
        if perennial
        else "Tek yıllık yetiştiricilikte sıra arası havalanmayı ve çapayı kolaylaştıracak şekilde mibzer veya fide dikim aralıkları belirleyin."
    )
    harvest_note = (
        f"Çok yıllık bir tür olan {display_name}, tesis döneminden sonra mevsimsel olgunluk indeksine (renk, sertlik veya şeker/yağ oranı) ulaştığında sap ve dokuya zarar vermeden kademeli toplanmalıdır."
        if perennial
        else f"İklim ve çeşit erkenciliğine göre yaklaşık {gmin}–{gmax} günlük vejetasyon süresini tamamladığında, kuru ve serin sabah saatlerinde hasat edin."
    )

    return {
        "toprak_hazirligi": (
            f"{display_name} ({cat_tr}) için en ideal toprak yapısı: {tex_tr}, {dep_tr} ve {dra_tr}. "
            f"İdeal pH aralığı {ph_str} olup {sal_note} Ekim/dikim öncesinde 25–35 cm derin sürüm yaparak "
            f"kesekleri kırın, yabancı ot köklerini temizleyin ve toprak analizine göre yanmış organik gübre karıştırın."
        ),
        "ekim_dikim": (
            f"Optimum gelişim sıcaklığı {topmn}–{topmx}°C, mutlak tolerans sınırı {tmin}–{tmax}°C'dir. "
            f"Son ilkbahar don riski geçtikten veya bölge sıcaklığı {topmn}°C bandına yaklaştığında ekim/dikim planlayın. "
            f"{spacing_note} Can suyunu dikimden hemen sonra kök bölgesini boğmayacak şekilde verin."
        ),
        "sulama_programi": (
            f"FAO EcoCrop verisine göre yıllık optimum yağış/su ihtiyacı {ropmn}–{ropmx} mm (minimum {rmin} mm, maksimum {rmax} mm) aralığındadır. "
            f"Yağışın yetersiz kaldığı sıcak aylarda sabah 05:30–08:30 arasında damla sulama ile kök bölgesini düzenli nemli tutun. "
            f"Önümüzdeki 24–48 saatte 4 mm üzeri yağış öngörülüyorsa sulamayı iptal ederek kök çürüklüğü ve mantar riskini önleyin."
        ),
        "gubreleme": (
            f"{fer_note} Ekim veya uyanma öncesinde toprak analizine dayalı fosfor-potasyum ağırlıklı taban gübresi uygulayın; "
            f"aktif vejetatif büyüme döneminde azotu bölünmüş dozlarda, çiçeklenme ve meyve/dane dolum evresinde ise potasyum, kalsiyum ve mikro element (çinko, bor, demir) takviyesini damlama veya yaprak yoluyla verin."
        ),
        "budama_baglama": (
            f"Yaşam formu ({life}) gereği düzenli kültürel bakım verimi belirgin artırır. "
            f"Çok yıllık/ağaç formlarında kış sonunda kuruyan, birbirine sürten ve taç içini gölgeleyen dalları temizleyin; "
            f"sebze ve otsu türlerde ise yabancı ot çapası, gerekiyorsa boğaz doldurma ve gövdeyi rüzgardan koruyacak destek/herek bağlaması yapın."
        ),
        "ilaclama_programi": (
            f"Entegre zararlı yönetimi (IPM) uygulayın: yüksek nem ve {topmn}–{topmx}°C bandı mantari hastalıklar (mildiyö, külleme, yaprak lekesi) ile emici zararlıları (yaprak biti, trips, kırmızı örümcek) tetikleyebilir. "
            f"Sarı/mavi yapışkan tuzaklarla haftalık gözlem yapın; ekonomik zarar eşiği aşılmadan kimyasal kullanmayın, gerektiğinde rüzgarsız sabah veya akşamüstü saatlerinde arıların uçmadığı zamanda ruhsatlı preparat uygulayın."
        ),
        "hasat": (
            f"{harvest_note} Hasat sonrası ürünü doğrudan güneş altında bırakmayın; türüne uygun serin, havalandırılmış ortamda sınıflandırarak depolama veya doğrudan pazarlama (hal/fabrika) aşamasına geçin."
        ),
    }


def _find_best_row(query):
    d = load()
    q = _tr_lower(query).strip()
    if not q:
        return []
    hits = []
    for r in d.itertuples(index=False):
        sci = str(r.ScientificName)
        tr = TR_NAME.get(sci, "")
        cn = str(getattr(r, "COMNAME", "") or "")
        disp = _display_name(sci, cn)
        hay = _tr_lower(f"{tr} {cn} {sci}")
        if q in hay:
            rank = 0 if _tr_lower(tr) == q else (1 if _tr_lower(tr).startswith(q) else (2 if _tr_lower(sci).startswith(q) else 3))
            hits.append((rank, tr != "", r, disp))
    hits.sort(key=lambda x: (x[0], not x[1], x[3]))
    return hits


def get_species_by_name(name):
    """Hem Türkçe görünen adla hem bilimsel adla EcoCrop satırı ve rehberi döndürür."""
    hits = _find_best_row(name)
    if not hits:
        return None
    _, _, r, disp = hits[0]
    cat_tr = _pick_category(r.CAT)
    gmin = int(r.GMIN) if pd.notna(r.GMIN) else 90
    gmax = int(r.GMAX) if pd.notna(r.GMAX) else max(gmin + 30, 120)
    est = CAT_ECON_EST.get(cat_tr, CAT_ECON_EST["Sebze"])
    return {
        "name": disp,
        "scientific": str(r.ScientificName),
        "category": cat_tr,
        "grow_days": (gmin, gmax),
        "water_week": est["water_week"],
        "spray_count": est["spray_count"],
        "spray_details": f"{cat_tr} grubu için iklim/nem takibine bağlı tahmini {est['spray_count']} koruyucu gözlem ve gerekirse ruhsatlı uygulama.",
        "guide": build_detailed_guide(r, disp, cat_tr),
        "row": r,
    }


def _score_row(r, clim, soil):
    temp, rain = clim["temp"], clim["rain"]
    life = str(r.LIFO) if isinstance(r.LIFO, str) else ""
    perennial = "perennial" in life.lower() or "tree" in life.lower() or "shrub" in life.lower()
    gmin = r.GMIN if pd.notna(r.GMIN) else 90
    gmax = r.GMAX if pd.notna(r.GMAX) else gmin
    months = max(1, int(round(((gmin + gmax) / 2) / 30)))
    months = 12 if perennial else min(months, 12)

    ktmp = getattr(r, "KTMP", None)
    try:
        ktmp_val = float(ktmp) if pd.notna(ktmp) else None
    except Exception:
        ktmp_val = None

    annual_rain = float(sum(rain))
    best, best_start, best_irr, best_parts = 0.0, 0, False, (0.0, 0.0, 0.0, 0.0)
    for s in range(12):
        idx = [(s + k) % 12 for k in range(months)]
        t = float(np.mean([temp[i] for i in idx]))
        st = _trap(t, r.TMIN, r.TOPMN, r.TOPMX, r.TMAX)
        if perennial:
            cold = min(temp)
            # Gerçekçi don kapısı: tropik/subtropik çok yıllıklar soğuk kışlarda elensin
            if ktmp_val is not None and (cold - 4.0) <= ktmp_val:
                st *= 0.12 if (cold - 2.0) > ktmp_val else 0.0
            if cold <= r.TMIN - 3.5:
                st = 0.0
            elif cold < r.TMIN:
                st *= max(0.08, 1.0 - (r.TMIN - cold) / 3.5)
        # FAO EcoCrop RMIN/ROPMN/ROPMX/RMAX yıllık yağış (mm/yıl) eşiğidir
        sr_raw = _trap(annual_rain, r.RMIN, r.ROPMN, r.ROPMX, r.RMAX)
        sr = max(sr_raw, 0.55)
        needs_irr = sr_raw < 0.55
        sp = _trap(soil["ph"], r.PHMIN, r.PHOPMN, r.PHOPMX, r.PHMAX) if r.ph_ok else 0.8
        ss = _soil_ok(r.TEXT, soil["texture"])
        sc = (max(st, 0) ** 0.42) * (max(sr, 0) ** 0.24) * (max(sp, 0) ** 0.19) * (ss ** 0.15)
        if sc > best:
            best, best_start, best_irr = sc, s, needs_irr
            best_parts = (round(st * 100), round(sr_raw * 100), round(sp * 100), round(ss * 100))

    return best, best_start, best_irr, perennial, life, best_parts


def suitability(clim, soil, top=40):
    """clim: {'temp':[12], 'rain':[12 mm]} ; soil: {'ph','texture'} -> uygunluk listesi (0-100)."""
    d = load()
    rows = []
    for r in d.itertuples(index=False):
        best, best_start, best_irr, perennial, life, _ = _score_row(r, clim, soil)
        if best > 0.18:
            sci = str(r.ScientificName)
            cat_tr = _pick_category(r.CAT)
            disp = _display_name(sci, getattr(r, "COMNAME", ""))
            rows.append(dict(
                scientific=sci,
                name=disp,
                category=cat_tr,
                success=min(89, round(best * 95)),
                best_start_month=best_start + 1,
                perennial=perennial,
                needs_irrigation=best_irr,
                life=life,
            ))
    rows.sort(key=lambda x: (-(1 if x["scientific"] in TR_NAME else 0), -x["success"]))
    return rows[:top] if top else rows


def _build_evaluated_card(r, disp, clim, soil, area_da, fuel_info):
    d_rng = fuel_info["diesel"]
    d_avg, d_low, d_high = d_rng["avg"], d_rng["low"], d_rng["high"]
    best, best_start, best_irr, perennial, life, (st_p, sr_p, sp_p, ss_p) = _score_row(r, clim, soil)
    cat_tr = _pick_category(r.CAT)
    has_species_override = disp in SPECIES_ECON_OVERRIDES
    est = SPECIES_ECON_OVERRIDES[disp] if has_species_override else CAT_ECON_EST.get(cat_tr, CAT_ECON_EST["Sebze"])
    pct = min(89, round(best * 95))
    gmin = int(r.GMIN) if pd.notna(r.GMIN) else 90
    gmax = int(r.GMAX) if pd.notna(r.GMAX) else max(gmin + 30, 120)

    reasons = []
    if st_p < 30:
        reasons.append("Sıcaklık rejimi bu tür için uygun değil")
    elif st_p >= 75:
        reasons.append("Sıcaklık uyumu yüksek")
    if sr_p < 40:
        reasons.append("Doğal yağış yetersiz (sulama şart)")
    if sp_p < 45:
        reasons.append(f"Toprak pH ({soil['ph']}) ideal aralığın dışında")
    if ss_p < 70:
        reasons.append(f"Toprak dokusu ({soil['texture']}) ideal değil")
    note = " · ".join(reasons) if reasons else ("İklim ve toprak ile uyumlu" if pct >= 60 else "Sınırda / riskli uyum")

    sc_f = pct / 100.0
    scale_factor = min(1.0, 0.55 + 0.50 * sc_f) if sc_f >= 0.50 else max(0.35, 0.30 + sc_f)
    raw_y = est["yield_kg"] * scale_factor
    yield_per_da = round(raw_y, 2) if est["yield_kg"] < 10 else round(raw_y)
    total_yield_kg = round(yield_per_da * area_da, 2) if est["yield_kg"] < 10 else round(yield_per_da * area_da)
    labor_eff = round(est["labor"] * (0.40 + 0.60 * min(1.0, raw_y / max(0.01, est["yield_kg"]))))
    fuel_l_da = est["fuel_l"]
    fuel_l_total = round(fuel_l_da * area_da, 1)
    fuel_da_avg = round(fuel_l_da * d_avg)
    non_fuel_da = est["seed"] + est["fert"] + est["irrig"] + est["pest"] + labor_eff + est["other"]
    cost_da_avg = non_fuel_da + fuel_da_avg
    cost_da_low = non_fuel_da + round(fuel_l_da * d_low)
    cost_da_high = non_fuel_da + round(fuel_l_da * d_high)
    income_da = yield_per_da * est["price"]
    total_income = round(income_da * area_da)
    total_cost_avg = round(cost_da_avg * area_da)
    total_cost_low = round(cost_da_low * area_da)
    total_cost_high = round(cost_da_high * area_da)
    avg_profit = round(total_income - total_cost_avg)

    # EcoCrop'un gerçek iklim penceresinden en uygun ekim/dikim ayını hesapla
    today = datetime.date.today()
    cur_m = today.month
    if perennial:
        sow_months = [11, 2, 3, 4]
        p_season = "Sonbahar (Kasım) veya İlkbahar Dikimi (Şubat – Nisan)"
    else:
        bm = int(best_start) + 1
        bm2 = (bm % 12) + 1
        sow_months = [bm, bm2]
        p_season = f"{MONTH_FULL_TR[bm]} – {MONTH_FULL_TR[bm2]} Ekimi"
    in_now = cur_m in sow_months
    if in_now:
        rec_start = today.isoformat()
        s_alert = ""
    else:
        next_m = next((m for m in sorted(sow_months) if m > cur_m), sorted(sow_months)[0])
        next_yr = today.year + (1 if next_m < cur_m else 0)
        rec_start = datetime.date(next_yr, next_m, 10).isoformat()
        s_alert = f"Şu an ({MONTH_FULL_TR[cur_m]}) {disp} için açık tarla ekim dönemi değil. En uygun dönem: {p_season} (sıradaki ideal başlangıç: {MONTH_FULL_TR[next_m]} {next_yr})."

    return dict(
        crop=disp,
        sci_name=str(r.ScientificName),
        category=cat_tr,
        success=pct,
        recommended=(pct >= 60),
        is_flagship=False,
        planting_season=p_season,
        in_planting_window_now=in_now,
        recommended_start_date=rec_start,
        season_alert=s_alert,
        suitability_note=note,
        eco_breakdown={"sıcaklık": st_p, "yağış": sr_p, "pH": sp_p, "toprak": ss_p},
        ml_confidence=pct,
        confidence=(
            "TR 2026 Türe Özel Referans (FAO EcoCrop + yerel fiyat/maliyet; kendi verilerini düzenleyebilirsin)"
            if has_species_override
            else "Kategori Bazlı 2026 Tahmini (FAO EcoCrop · yerel satış fiyatı ve giderleri aşağıdan düzenleyebilirsin)"
        ),
        mean_temp=round(float(clim.get("mean_t", np.mean(clim["temp"]))), 1),
        yield_per_da_kg=yield_per_da,
        total_yield_kg=total_yield_kg,
        total_yield_ton=round(total_yield_kg / 1000.0, 2),
        unit_price=est["price"],
        grow_days_min=gmin,
        grow_days_max=gmax,
        grow_days_label=f"{gmin} – {gmax} gün",
        spray_count=est["spray_count"],
        spray_details=f"{cat_tr} grubu tahmini {est['spray_count']} koruyucu gözlem/ilaçlama.",
        pesticide_cost_total=round(est["pest"] * area_da),
        water_week=est["water_week"],
        water_m3_total=round(est["water_m3"] * area_da),
        fuel_liters_per_da=fuel_l_da,
        fuel_liters_total=fuel_l_total,
        fuel_cost={"low": round(fuel_l_total * d_low), "avg": round(fuel_l_total * d_avg), "high": round(fuel_l_total * d_high)},
        cost_per_da={
            "tohum_fide": est["seed"], "gübre": est["fert"], "sulama": est["irrig"],
            "ilaçlama": est["pest"], "işçilik": labor_eff, "mazot": fuel_da_avg,
            "diğer": est["other"], "toplam": round(cost_da_avg),
        },
        per_da_income=round(income_da),
        per_da_cost=round(cost_da_avg),
        per_da_profit=round(income_da - cost_da_avg),
        profit_formula=f"({yield_per_da:,} kg/da × {est['price']} ₺/kg) − {round(cost_da_avg):,} ₺/da maliyet = {round(income_da - cost_da_avg):,} ₺/da",
        total_cost={"low": total_cost_low, "avg": total_cost_avg, "high": total_cost_high},
        income=total_income,
        profit=avg_profit,
        min_profit=round(total_income - total_cost_high),
        avg_profit=avg_profit,
        max_profit=round(total_income - total_cost_low),
        tolerant=False,
        best_start_month=best_start + 1,
        needs_irrigation=best_irr,
        guide=build_detailed_guide(r, disp, cat_tr),
    )


def evaluate_species(query, clim, soil, area_da, fuel_info, top=12):
    """Kullanıcının arattığı herhangi bir bitki/sebze/meyve/ağaç/çiçek için uygunluk,
    tahmini maliyet/kâr ve 7 aşamalı detaylı rehber üretir."""
    hits = _find_best_row(query)[:top]
    out = [_build_evaluated_card(r, disp, clim, soil, area_da, fuel_info) for _, _, r, disp in hits]
    out.sort(key=lambda x: -x["success"])
    return out


def top_named_recommendations(clim, soil, area_da, fuel_info, exclude_names=None, min_score=65, limit=30):
    """42 ana üründe bulunmayan ama Türkçe adıyla bilinen (TR_NAME) ve bölgeye yüksek uyumlu
    FAO EcoCrop türlerini (Armut, Ayva, Erik, Enginar, Kekik, Brokoli vb.) ana öneri listesi için üretir."""
    d = load()
    excl = {_tr_lower(n) for n in (exclude_names or [])}
    # Ana ürünlerle eş anlamlı tekrarlardan kaçın
    aliases = {"ekmeklik buğday", "makarnalık buğday", "üzüm (asma)", "acı biber", "taze soğan", "isparta gülü"}
    excl |= aliases

    cards = []
    seen = set()
    for r in d.itertuples(index=False):
        sci = str(r.ScientificName)
        if sci not in TR_NAME:
            continue
        disp = TR_NAME[sci]
        dl = _tr_lower(disp)
        if dl in excl or dl in seen or any(dl == e or (len(e) >= 4 and e in dl) for e in excl):
            continue
        card = _build_evaluated_card(r, disp, clim, soil, area_da, fuel_info)
        if card["success"] >= min_score:
            cards.append(card)
            seen.add(dl)
    cards.sort(key=lambda x: -x["success"])
    return cards[:limit]


def search_names(q="", limit=18):
    """Hobi Bahçesi anlık arama çubuğu için 1.676 FAO EcoCrop türünde hızlı (~2ms) isim araması."""
    d = load()
    ql = _tr_lower(q).strip()
    if not ql:
        return []
    hits = []
    seen = set()
    for r in d.itertuples(index=False):
        sci = str(r.ScientificName)
        tr = TR_NAME.get(sci, "")
        cn = str(getattr(r, "COMNAME", "") or "")
        cat_tr = _pick_category(r.CAT)
        disp = _display_name(sci, cn)
        dl = _tr_lower(disp)
        if dl in seen:
            continue
        hay = _tr_lower(f"{tr} {cn} {sci} {cat_tr}")
        if ql not in hay:
            continue
        # Öncelik: Türkçe tam/başlangıç eşleşmesi > Türkçe içerme > genel EcoCrop eşleşmesi
        if tr and _tr_lower(tr).startswith(ql):
            rank = 0
        elif tr and ql in _tr_lower(tr):
            rank = 1
        elif dl.startswith(ql):
            rank = 2
        else:
            rank = 3
        seen.add(dl)
        hits.append({
            "rank": rank,
            "name": disp,
            "scientific": sci,
            "category": cat_tr,
            "sun": "full",
            "sun_label": "Güneş / İklime Göre",
            "m2_unit": 0.45,
            "source": "FAO EcoCrop",
        })
    hits.sort(key=lambda x: (x["rank"], len(x["name"]), x["name"]))
    for h in hits:
        h.pop("rank", None)
    return hits[:limit]


def catalog_stats():
    d = load()
    cats = sorted({_pick_category(c) for c in d["CAT"].fillna("")})
    return {"total_species": int(len(d)), "categories": cats}


def list_catalog(q="", cat="", limit=48, offset=0):
    """Eğitim ansiklopedisi için 1.400+ FAO EcoCrop türünü filtreler ve detaylı 7 bölümlü rehberle döndürür."""
    d = load()
    ql = _tr_lower(q).strip()
    items = []
    for r in d.itertuples(index=False):
        sci = str(r.ScientificName)
        cat_tr = _pick_category(r.CAT)
        if cat and cat_tr != cat:
            continue
        tr = TR_NAME.get(sci, "")
        cn = str(getattr(r, "COMNAME", "") or "")
        disp = _display_name(sci, cn)
        if ql and ql not in _tr_lower(f"{tr} {cn} {sci} {cat_tr}"):
            continue
        gmin = int(r.GMIN) if pd.notna(r.GMIN) else 90
        gmax = int(r.GMAX) if pd.notna(r.GMAX) else max(gmin + 30, 120)
        est = CAT_ECON_EST.get(cat_tr, CAT_ECON_EST["Sebze"])
        items.append({
            "rank": 0 if sci in TR_NAME else 1,
            "crop": disp,
            "scientific": sci,
            "category": cat_tr,
            "grow_days": f"{gmin}–{gmax} gün",
            "water_week": est["water_week"],
            "spray_count": est["spray_count"],
            "source": "FAO EcoCrop Veritabanı",
            "row": r,
        })
    items.sort(key=lambda x: (x["rank"], x["crop"]))
    total_matched = len(items)
    sliced = items[offset: offset + limit]
    out = []
    for it in sliced:
        r = it.pop("row")
        it.pop("rank", None)
        it["guide"] = build_detailed_guide(r, it["crop"], it["category"])
        out.append(it)
    return {"total_matched": total_matched, "items": out}
