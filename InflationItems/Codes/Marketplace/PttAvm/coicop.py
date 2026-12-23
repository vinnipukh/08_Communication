"""PTT AVM product -> TÜİK 2026 COICOP division (1-13) and 7-digit item code.

The site's own category path (``Giyim & Aksesuar > Kadın > Giyim > Pantolon``) carries almost all
of the signal, so the item is chosen from the path with ordered keyword rules, one rule list per
top-level site category. Only the electronics branches look at the product name, through the
shared 08 rules (``tuik08.classify``), exactly as before the whole-site split.

``classify(name, leaf, path)`` returns ``(division, code)``. ``code`` is ``"0"`` when the product
belongs to the division but matches no item of the 2026 basket; it is never empty.

Codes and Turkish item names: 2026 TÜFE basket (``docs/InflationResearchStudy.xlsx``).
"""

from __future__ import annotations

import re
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "08_Communication"))
import tuik08  # noqa: E402

NOT_IN_BASKET = tuik08.NOT_IN_BASKET

DIVISION_FOLDERS = {
    1: "01_Food",
    2: "02_Alcohol_Tobacco",
    3: "03_Clothing",
    4: "04_Housing",
    5: "05_Furnishings",
    6: "06_Health",
    7: "07_Transport",
    8: "08_Communication",
    9: "09_Recreation",
    10: "10_Education",
    11: "11_Restaurants",
    12: "12_Insurance",
    13: "13_Personal_Care",
}

norm = tuik08._norm  # " lowercase ascii words "


def _rules(pairs):
    return [(target, re.compile(rx)) for target, rx in pairs]


# A target is a 7-digit item code, or a 2-digit division ("05") meaning that division with code "0".

FOOD = _rules([
    ("0119212", r" devam sut| bebek sut| formul"),
    ("01", r" bebek mama| ek gida"),
    ("0111121", r" pirinc"),
    ("0111192", r" bulgur"),
    ("0111211", r" un | unlar "),
    ("0111393", r" biskuvi"),
    ("0111394", r" kraker"),
    ("0111396", r" gofret"),
    ("0111401", r" gevrek| musli| granola| yulaf"),
    ("0111501", r" makarna"),
    ("0111502", r" sehriye"),
    ("0111311", r" ekmek"),
    ("0111392", r" unlu mamul| pasta | kek "),
    ("0112311", r" sucuk"),
    ("0112312", r" salam"),
    ("0112511", r" sosis"),
    ("0113315", r" ton balig| konserve balik"),
    ("0114331", r" krema| kaymak"),
    ("0114501", r" beyaz peynir"),
    ("0114502", r" kasar"),
    ("0114505", r" peynir"),
    ("0114601", r" yogurt"),
    ("0114605", r" ayran"),
    ("0114811", r" yumurta"),
    ("0115131", r" zeytinyag| zeytin yag"),
    ("0115211", r" tereyag"),
    ("0115301", r" margarin"),
    ("0115112", r" sivi yag| aycicek yag"),
    ("0118401", r" findik ezme| findik kremas"),
    ("0118593", r" krem cikolata| surulebilir"),
    ("0118512", r" cikolata"),
    ("0116791", r" hurma"),
    ("0116793", r" kayisi"),
    ("0116711", r" kuru uzum| kuru meyve"),
    ("0116811", r" badem"),
    ("0116854", r" antep fistig"),
    ("0116886", r" yer fistig"),
    ("0116862", r" ceviz"),
    ("0116843", r" findik"),
    ("0116897", r" leblebi"),
    ("0116898", r" kuruyemis| cekirdek| cerez"),
    ("0117476", r" zeytin"),
    ("0117992", r" tursu"),
    ("0117995", r" salca"),
    ("0117998", r" cips"),
    ("0117923", r" konserve"),
    ("0117632", r" nohut"),
    ("0117643", r" mercimek"),
    ("0117611", r" fasulye| bakliyat"),
    ("0118313", r" bal | ballar"),
    ("0118391", r" recel| marmelat"),
    ("0118397", r" pekmez"),
    ("0118916", r" helva"),
    ("0118408", r" tahin"),
    ("0118991", r" lokum"),
    ("0118994", r" sakiz"),
    ("0118601", r" dondurma"),
    ("0119161", r" corba| bulyon"),
    ("0119195", r" hazir yemek"),
    ("0119311", r" tuz "),
    ("0119393", r" sirke"),
    ("0119396", r" ketcap"),
    ("0119397", r" mayonez"),
    ("0119402", r" baharat| cesni| aktar"),
    ("0119902", r" kabartma| maya | katki madde| aroma"),
    ("0119904", r" puding| toz tatli| tatli "),
    ("0118995", r" seker(leme)? | sekerler| jelibon| atistirmalik"),
    ("0121001", r" meyve suyu| gazsiz icecek"),
    ("0122012", r" hazir kahve| granul| 3u1"),
    ("0122011", r" kahve"),
    ("0123034", r" soguk cay| ice tea"),
    ("0123021", r" cay | caylar| bitki cay"),
    ("0125002", r" maden suyu| soda"),
    ("0125001", r" su "),
    ("0126003", r" kola "),
    ("0126002", r" gazoz| gazli icecek"),
    ("0211001", r" raki "),
    ("0211002", r" votka"),
    ("0211006", r" viski"),
    ("0212101", r" sarap "),
    ("0213001", r" bira "),
    ("0230101", r" sigara | tutun"),
])

# Paper, cleaning, kitchen consumables (Süpermarket and elsewhere).
HOUSEHOLD = _rules([
    ("1312026", r" tuvalet kagid"),
    ("0561903", r" kagit havlu| pecete"),
    ("1312027", r" kagit mendil| klozet ortu"),
    ("0561198", r" islak mendil| islak havlu"),
    ("1329129", r" bebek bez| kulot bez| mayo bez| bantli"),
    ("0561102", r" bulasik"),
    ("0561101", r" camasir deterjan| camasir yumusat| camasir suyu| camasir"),
    ("0561106", r" temizlik bez| sunger| mop | temizlik gerec"),
    ("0561103", r" genel temizlik| yuzey| zemin| deterjan"),
    ("0561902", r" folyo| strec| buzdolabi poset| cop torba| pisirme kagid| alisveris torba| kuruyemis torba"),
    ("0561915", r" kullan at"),
])

PERSONAL_CARE = _rules([
    ("1311101", r" tiras makine| sakal makine| sac sakal"),
    ("1311103", r" sac kurutma| fon makine| sac duzlestir| sac masas| sac sekil| bigudi"),
    ("1311104", r" epilasyon| epilator| ipl | agda makine| masaj alet| elektrikli dis| agiz dusu"),
    ("1312001", r" jilet| tiras bicag| tiras"),
    ("1312002", r" dis fircas"),
    ("1312016", r" dis macun| agiz bakim| dis bakim"),
    ("1312017", r" sivi sabun| el sabun"),
    ("1312018", r" sabun"),
    ("1312023", r" pudra| makyaj"),
    ("1312019", r" parfum"),
    ("1312020", r" deodorant| roll on"),
    ("1312021", r" kolonya"),
    ("1312024", r" gunes"),
    ("1312023", r" makyaj| ruj | rujlar| maskara| fondoten| oje| far | allik| kapatici| eyeliner| dudak"),
    ("1312025", r" sac "),
    ("1312030", r" hijyenik ped| ped | tampon"),
    ("1312026", r" tuvalet kagid"),
    ("1329129", r" bebek bez"),
    ("06", r" besin takviye| saglik urun| oksimetre| tansiyon| ates olcer| medikal"),
    ("1312022", r" kisisel bakim| cilt bakim| vucut| banyo| dus | krem| losyon| bakim"),
])

HOME = _rules([
    ("0533001", r" beyaz esya yedek| yedek parca"),
    ("0531101", r" buzdolab"),
    ("0531103", r" derin dondurucu"),
    ("0531106", r" bulasik makine"),
    ("0531202", r" kurutma makine"),
    ("0531201", r" camasir makine"),
    ("0531108", r" firin| ocak| ankastre| aspirator| davlumbaz| mikrodalga"),
    ("0531301", r" klima"),
    ("0531306", r" kombi"),
    ("0531303", r" soba| isitici| somine"),
    ("0531401", r" supurge"),
    ("0532901", r" utu "),
    ("0532201", r" cay makine| kettle| su isitici| semaver"),
    ("0532101", r" blender| dograyici| mutfak robot| mikser| rondo"),
    ("0532102", r" elektrikli mutfak| kahve makine| tost| airfryer| fritoz| vantilator| fan | hava temizle| nem "),
    ("0511102", r" mutfak masa| yemek masa"),
    ("0511105", r" sandalye"),
    ("0511108", r" yatak odasi takim"),
    ("0511114", r" baza"),
    ("0511111", r" yatak | yataklar"),
    ("0511115", r" genc ve cocuk odasi| genc odasi"),
    ("0511117", r" yemek odasi"),
    ("0511116", r" oturma odasi| koltuk| kanepe"),
    ("0511401", r" hali | halilar| kilim"),
    ("0521102", r" stor perde"),
    ("0521103", r" tul "),
    ("0521101", r" perde"),
    ("0521201", r" yatak ortu"),
    ("0521204", r" yorgan"),
    ("0521206", r" battaniye"),
    ("0521207", r" pike "),
    ("0521208", r" nevresim| carsaf"),
    ("0521209", r" yastik"),
    ("0521904", r" paspas"),
    ("0521307", r" havlu| bornoz| banyo tekstil"),
    ("0521905", r" ev tekstil| masa ortu| mutfak tekstil| uyku set"),
    ("0540316", r" termos"),
    ("0540314", r" tava | tavalar"),
    ("0540301", r" tencere| celik"),
    ("0540201", r" catal| kasik| bicak"),
    ("0540104", r" porselen| yemek takim| tabak| kase | kahvalti takim| servis"),
    ("0540102", r" bardak| surahi| cam "),
    ("0552201", r" pil | piller"),
    ("0552203", r" ampul"),
    ("05", r" mobilya| aydinlatma| dekorasyon| mutfak| ev gerec| banyo"),
])

CLOTHING_GARMENTS = [  # (key, regex); key + gender -> code below
    ("ayakkabi_spor", r" spor ayakkabi| sneaker"),
    ("bot", r" bot | botlar| cizme| bot ve cizme"),
    ("terlik", r" terlik| sandalet| panduf"),
    ("ayakkabi", r" ayakkabi"),
    ("kaban", r" kaban| palto| trenckot"),
    ("mont", r" mont | montlar| parka| yagmurluk| sisme"),
    ("takim", r" takim elbise"),
    ("ceket", r" ceket| blazer"),
    ("elbise", r" elbise"),
    ("etek", r" etek"),
    ("esofman", r" esofman"),
    ("tayt", r" tayt"),
    ("pantolon", r" pantolon| jean| kot | sort | bermuda"),
    ("hirka", r" hirka"),
    ("kazak", r" kazak| triko| suveter"),
    ("gomlek", r" gomlek| bluz"),
    ("sweatshirt", r" sweatshirt| sweat "),
    ("tisort", r" tisort| t shirt| polo yaka"),
    ("pijama", r" pijama| gecelik| sabahlik"),
    ("corap", r" corap| kulotlu"),
    ("ic", r" ic giyim| ic camasir| boxer| kulot| sutyen| slip| fanila| korse| atlet"),
    ("tulum", r" tulum| zibin| body "),
    ("kemer", r" kemer"),
    ("esarp", r" esarp| sal | fular| bone | atki"),
    ("forma", r" okul forma"),
]
_GARMENTS = [(key, re.compile(rx)) for key, rx in CLOTHING_GARMENTS]

CLOTHING_CODES = {
    "erkek": {"kaban": "0312104", "mont": "0312105", "takim": "0312108", "ceket": "0312109", "pantolon": "0312110",
              "kazak": "0312112", "hirka": "0312112", "gomlek": "0312115", "sweatshirt": "0312116", "tisort": "0312117",
              "esofman": "0312120", "pijama": "0312122", "ic": "0312126", "corap": "0312131", "kemer": "0313108",
              "ayakkabi": "0321101", "bot": "0321102", "ayakkabi_spor": "0321104"},
    "kadin": {"kaban": "0312204", "mont": "0312205", "elbise": "0312213", "ceket": "0312214", "etek": "0312215",
              "pantolon": "0312216", "tayt": "0312216", "hirka": "0312217", "kazak": "0312219", "gomlek": "0312222",
              "sweatshirt": "0312223", "tisort": "0312224", "esofman": "0312230", "pijama": "0312235", "ic": "0312238",
              "corap": "0312243", "esarp": "0313110", "ayakkabi": "0321201", "bot": "0321202",
              "ayakkabi_spor": "0321204", "terlik": "0321206"},
    "erkek_cocuk": {"mont": "0312143", "kaban": "0312143", "pantolon": "0312152", "sweatshirt": "0312158",
                    "tisort": "0312159", "esofman": "0312164", "pijama": "0312165", "ic": "0312168",
                    "corap": "0312172", "bot": "0321302", "ayakkabi_spor": "0321304", "forma": "0312401"},
    "kiz_cocuk": {"mont": "0312252", "kaban": "0312252", "pantolon": "0312262", "sweatshirt": "0312269",
                  "tisort": "0312270", "tayt": "0312273", "esofman": "0312275", "pijama": "0312276",
                  "corap": "0312284", "bot": "0321302", "ayakkabi_spor": "0321304", "forma": "0312401"},
    "bebek": {"tulum": "0312304", "pijama": "0312309", "ic": "0312310", "elbise": "0312316"},
}

ACCESSORIES = _rules([
    ("1329101", r" valiz| bavul| seyahat"),
    ("1329106", r" okul canta| sirt canta"),
    ("1329104", r" canta| cuzdan"),
    ("1329111", r" gunes gozlu"),
    ("0613101", r" numarali| optik cerceve| gozluk cerceve"),
    ("0613102", r" lens"),
    ("1321105", r" kol saat| saat | saatler"),
    ("1321101", r" altin| ziynet| mucevher| pirlanta| elmas"),
    ("13", r" taki| gumus| bijuteri| aksesuar| gozluk"),
])


def _gender(path: str) -> str:
    if re.search(r" bebek", path):
        return "bebek"
    if re.search(r" erkek cocuk| erkek bebek| erkek genc", path):
        return "erkek_cocuk"
    if re.search(r" kiz cocuk| kiz bebek| kiz genc", path):
        return "kiz_cocuk"
    if re.search(r" cocuk", path):
        return "erkek_cocuk"  # unisex kids' wear: the boys' item is the closest basket match
    if re.search(r" kadin| tesettur| hamile", path):
        return "kadin"
    if re.search(r" erkek", path):
        return "erkek"
    return "kadin"


def clothing(path: str, name: str = "") -> str | None:
    """Clothing/shoe item code from the path (``None`` when no garment keyword matches)."""
    for text in (path, norm(name)):
        for key, rx in _GARMENTS:
            if rx.search(text):
                return CLOTHING_CODES[_gender(path)].get(key, "03")
    return None


TOYS_HOBBY = _rules([
    ("0921104", r" oyun konsol| konsol| playstation| xbox| nintendo| video oyun"),
    ("0921207", r" akulu| pedalli| scooter| kaykay| paten| cocuk bisiklet"),
    ("0921204", r" oyuncak| puzzle| yapboz| kutu oyun| pelus| figur| lego| hobi| oyun"),
])

SPORT = _rules([
    ("0713001", r" bisiklet "),
    ("0922102", r" fitness| kondisyon| kosu band| dambil| agirlik| vucut gelistirme| pilates| yoga"),
    ("0922107", r" spor giyim| outdoor giyim| mayo| dalis elbise"),
    ("01", r" sporcu besin"),
    ("0922103", r" spor | kamp| outdoor| av malzeme| balik| tekne| kis spor| doga spor| su aktivite| durbun| teleskop"),
])

BOOKS = _rules([
    ("0971102", r" sinavlara hazirlik| test | soru bankas| deneme"),
    ("0971103", r" ders ve egitim| ders kitab"),
    ("0971901", r" cocuk ve genclik| cocuk kitap"),
    ("0971902", r" kitap"),
])

STATIONERY = _rules([
    ("0552201", r" pil | piller"),
    ("0813209", r" yazici| toner| kartus| drum | tarayici"),
    ("0814001", r" projeksiyon| sunum kumanda"),
    ("05", r" ofis mobilya"),
    ("0974001", r" defter"),
    ("0974003", r" kalem"),
    ("0974004", r" sanatsal| resim| boya | boyalar| tuval"),
    ("0974005", r" kagit"),
    ("0974009", r" kirtasiye| ofis| dosya| bant | yapistirici| masa arac"),
])

PET = _rules([
    ("0932201", r" mama| odul| kuru gida| yas gida"),
    ("0932204", r""),
])

AUTO = _rules([
    ("0723001", r" montaj hizmet"),
    ("0721101", r" lastik| jant"),
    ("0722401", r" motor yag| madeni yag| yag "),
    ("0721302", r" aksesuar| modifiye| tuning| ses ve goruntu| 4x4| off road"),
    ("0721201", r" yedek parca| parca| grenaj| egzoz"),
    ("0712001", r" motosikletler | elektrikli motosiklet| scooter"),
    ("0721201", r" motosiklet"),
])

BUILD = _rules([
    ("0552201", r" pil | piller"),
    ("0431101", r" boya"),
    ("0431102", r" parke| seramik| fayans| duvar kagid| zemin kaplama"),
    ("0431106", r" pvc| kapi | pencere"),
    ("0431108", r" vitrifiye| tesisat| musluk| batarya| lavabo| klozet| sifon| banyo"),
    ("0431109", r" insaat malzeme| hirdavat| ahsap| yapistirici| silikon| izolasyon"),
    ("0552203", r" ampul"),
    ("0531303", r" soba| somine"),
    ("0454101", r" komur"),
    ("0454201", r" odun "),
    ("09", r" bahce| cicek| bitki| tohum| saksi| sulama| havuz| mangal| barbeku| kovucu| hayvancilik"),
    ("05", r" el alet| elektrikli el| olcum| aydinlatma| guvenlik| jenerator| endustriyel| reklam"),
])

# Non-08 branches inside the Elektronik / Fotoğraf roots (checked before the 08 name rules).
ELECTRONICS_OTHER = _rules([
    ("0921104", r" oyun konsol"),
    ("05", r" dikis makine"),
    ("05", r" beyaz esya| elektrikli ev| isitma| sogutma| supurge| utu "),
    ("13", r" kisisel bakim"),
])


def _first(rules, text: str) -> str | None:
    for target, rx in rules:
        if rx.search(text):
            return target
    return None


def _split(target: str) -> tuple[int, str]:
    if len(target) == 2:
        return int(target), NOT_IN_BASKET
    return int(target[:2]), target


@lru_cache(maxsize=None)
def classify_path(path: str, leaf: str) -> tuple[int, str] | None:
    """Division and code from the category path alone; ``None`` means "ask the 08 name rules"."""
    full = f"{path} > {leaf}" if leaf and not path.endswith(leaf) else path
    root_label, _, below = full.partition(">")
    root = norm(root_label)
    # Rules read the path *below* the root: root names such as "Yapı Market & Bahçe" or
    # "Takı & Gözlük & Saat" would otherwise trip the bahçe / saat rule for every product.
    p = norm(below or root_label)

    if " elektronik " in root or " fotograf " in root:
        target = _first(ELECTRONICS_OTHER, p)
        if target and len(target) == 2 and target != "13":
            # use the specific home-appliance / personal-care item when the path names one
            target = _first(HOME, p) or target
        elif target == "13":
            target = _first(PERSONAL_CARE, p) or target
        return _split(target) if target else None
    if " giyim " in root:
        if re.search(r" ayakkabi bakim| tabanlik", p):
            return _split("03")
        target = _first(ACCESSORIES, p)
        if target == "13":  # only the generic "aksesuar/taki" rule: a garment word (kemer, esarp) wins
            target = clothing(p) or target
        return _split(target or clothing(p) or "03")
    if " taki " in root:
        return _split(_first(ACCESSORIES, p) or "13")
    if " kozmetik " in root:
        return _split(_first(PERSONAL_CARE, p) or "13")
    if " anne " in root:
        if re.search(r" mama", p):
            return _split(_first(FOOD, p) or "01")
        if re.search(r" giyim| kiyafet", p):
            return _split(clothing(p) or "03")
        if re.search(r" oyuncak", p):
            return _split("0921204")
        if re.search(r" bebek araba| puset", p):
            return _split("1329114")
        if re.search(r" bebek odasi| mobilya", p):
            return _split(_first(HOME, p) or "05")
        return _split(_first(PERSONAL_CARE, p) or _first(HOUSEHOLD, p) or "13")
    if " hobi " in root:
        return _split(_first(TOYS_HOBBY, p) or "0921204")
    if " ev dekorasyon " in root:
        return _split(_first(HOME, p) or "05")
    if " spor " in root:
        if re.search(r" aksiyon kamera", p):
            return None
        return _split(_first(SPORT, p) or "09")
    if " supermarket " in root:
        if re.search(r" gida| icecek| kuru gida", p):
            return _split(_first(FOOD, p) or "01")
        return _split(_first(HOUSEHOLD, p) or "05")
    if " yapi market " in root:
        return _split(_first(BUILD, p) or "05")
    if " otomobil " in root:
        return _split(_first(AUTO, p) or "07")
    if " pet shop " in root:
        return _split(_first(PET, p) or "09")
    if " ofis " in root:
        return _split(_first(STATIONERY, p) or "09")
    if " kitap " in root:
        return _split(_first(BOOKS, p) or "0971902")
    if " film " in root:
        return _split(_first(TOYS_HOBBY, p) or "09")
    return None


def classify(name: str, leaf: str, path: str) -> tuple[int, str]:
    """``(division, code)`` for one product; code ``"0"`` = no basket item in that division."""
    by_path = classify_path(path or leaf, leaf)
    if by_path is not None:
        return by_path
    return 8, tuik08.classify(name, leaf)


def folder(division: int) -> str:
    return DIVISION_FOLDERS[division]
