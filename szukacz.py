"""Szukacz mieszkań na wynajem: OLX + Otodom -> powiadomienia na Telegram.

Uruchamiany co kilkanaście minut przez GitHub Actions.
Zmienne środowiskowe:
  TELEGRAM_TOKEN    – token bota od @BotFather
  TELEGRAM_CHAT_ID  – id czatu (Twoje albo grupy), może być kilka po przecinku
  DRY_RUN=1         – zamiast wysyłać, wypisuje wiadomości w konsoli
"""

import html
import json
import os
import re
import sys
import time
from datetime import datetime, timezone

import requests

import config as C

STAN_PLIK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seen.json")
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept-Language": "pl-PL,pl;q=0.9",
}
OLX_API = "https://www.olx.pl/api/v1/offers/"
OLX_WARSZAWA_ID = 17871
OLX_MAZOWIECKIE_ID = 2
OLX_KATEGORIA_WYNAJEM = 15

sesja = requests.Session()
sesja.headers.update(HEADERS)


# ------------------------------------------------------------ pomocnicze
def liczba(tekst):
    """'2 900 zł' / '39,2' / 600 -> float albo None."""
    if tekst is None:
        return None
    if isinstance(tekst, (int, float)):
        return float(tekst)
    t = str(tekst).replace("\xa0", "").replace(" ", "").replace(",", ".")
    m = re.search(r"\d+(?:\.\d+)?", t)
    return float(m.group()) if m else None


def bez_html(t):
    return re.sub(r"<[^>]+>", " ", t or "")


def czynsz_w_cenie(opis):
    o = (opis or "").lower()
    return bool(re.search(r"czynsz\w* (jest )?(w cenie|wliczon)|z czynszem|w tym czynsz|cena zawiera czynsz|wszystko w cenie", o))


def tag_zwierzeta(opis):
    o = (opis or "").lower()
    if re.search(r"bez zwierz|zwierz\w* nie|nie akceptuj\w* zwierz|zakaz zwierz", o):
        return "🚫🐕 bez zwierząt"
    if re.search(r"zwierz\w* (mile widzian|akceptow|dozwolon|ok)|akceptuj\w* zwierz|przyjazn\w* zwierz", o):
        return "🐕 zwierzęta OK"
    return ""


# ------------------------------------------------------------ OLX
def olx_param(oferta, klucz):
    for p in oferta.get("params", []):
        if p.get("key") == klucz:
            return p.get("value") or {}
    return {}


def olx_na_ogloszenie(o):
    cena = olx_param(o, "price").get("value")
    czynsz_raw = olx_param(o, "rent").get("key")
    opis = bez_html(o.get("description", ""))
    loc = o.get("location") or {}
    miasto = (loc.get("city") or {}).get("name", "")
    dzielnica = (loc.get("district") or {}).get("name", "")
    return {
        "id": f"olx-{o.get('id')}",
        "zrodlo": "OLX",
        "tytul": o.get("title", ""),
        "url": o.get("url", ""),
        "cena": liczba(cena),
        "czynsz": liczba(czynsz_raw),
        "czynsz_w_cenie": czynsz_w_cenie(opis),
        "metraz": liczba(olx_param(o, "m").get("key")),
        "pokoje": olx_param(o, "rooms").get("label", ""),
        "miasto": miasto,
        "dzielnica": dzielnica,
        "prywatne": not o.get("business", False),
        "opis": opis,
    }


def olx_pobierz(parametry, strony=4):
    wyniki = []
    for nr in range(strony):
        p = {
            "offset": nr * 50,
            "limit": 50,
            "category_id": OLX_KATEGORIA_WYNAJEM,
            "sort_by": "created_at:desc",
            "filter_float_price:to": C.MAX_RAZEM + C.TOLERANCJA,
        }
        for i, r in enumerate(C.POKOJE_OLX):
            p[f"filter_enum_rooms[{i}]"] = r
        if C.TYLKO_PRYWATNE:
            p["owner_type"] = "private"
        p.update(parametry)
        r = sesja.get(OLX_API, params=p, timeout=30)
        r.raise_for_status()
        dane = r.json().get("data", [])
        wyniki += dane
        if len(dane) < 50:
            break
        time.sleep(1.5)
    return wyniki


def szukaj_olx():
    ogloszenia = []
    dzielnice = {d.lower() for d in C.DZIELNICE_WARSZAWY}
    for o in olx_pobierz({"city_id": OLX_WARSZAWA_ID}):
        g = olx_na_ogloszenie(o)
        tytul = g["tytul"].lower()
        if g["dzielnica"].lower() in dzielnice or (
            not g["dzielnica"] and any(d in tytul for d in dzielnice)
        ):
            ogloszenia.append(g)
    miasta = {m.lower() for m in C.MIEJSCOWOSCI}
    for miejscowosc in C.MIEJSCOWOSCI:
        time.sleep(1.5)
        for o in olx_pobierz({"region_id": OLX_MAZOWIECKIE_ID, "query": miejscowosc}, strony=2):
            g = olx_na_ogloszenie(o)
            if g["miasto"].lower() in miasta:
                ogloszenia.append(g)
    return ogloszenia


# ------------------------------------------------------------ Otodom
def znajdz_liste_ogloszen(obj):
    """Szuka w JSON-ie listy ogłoszeń (słowniki z 'slug' i 'id')."""
    if isinstance(obj, dict):
        items = obj.get("items")
        if isinstance(items, list) and items and isinstance(items[0], dict) and "slug" in items[0]:
            return items
        for v in obj.values():
            w = znajdz_liste_ogloszen(v)
            if w:
                return w
    elif isinstance(obj, list):
        for v in obj:
            w = znajdz_liste_ogloszen(v)
            if w:
                return w
    return None


def wartosc(x):
    if isinstance(x, dict):
        return x.get("value")
    return x


def otodom_na_ogloszenie(a):
    adres = ((a.get("location") or {}).get("address") or {})
    miasto = (adres.get("city") or {}).get("name", "")
    ulica = (adres.get("street") or {}).get("name", "")
    dzielnica = ""
    for l in ((a.get("location") or {}).get("reverseGeocoding") or {}).get("locations", []) or []:
        if l.get("locationLevel") in ("district", "residential"):
            dzielnica = l.get("fullName", "").split(",")[0]
    prywatne = a.get("isPrivateOwner")
    if prywatne is None:
        prywatne = (a.get("agency") is None)
    pokoje = {"ONE": "1 pokój", "TWO": "2 pokoje", "THREE": "3 pokoje"}.get(str(a.get("roomsNumber")), str(a.get("roomsNumber") or ""))
    return {
        "id": f"otodom-{a.get('id')}",
        "zrodlo": "Otodom",
        "tytul": a.get("title", ""),
        "url": f"https://www.otodom.pl/pl/oferta/{a.get('slug')}",
        "cena": liczba(wartosc(a.get("totalPrice"))),
        "czynsz": liczba(wartosc(a.get("rentPrice"))),
        "czynsz_w_cenie": False,
        "metraz": liczba(a.get("areaInSquareMeters")),
        "pokoje": pokoje,
        "miasto": miasto,
        "dzielnica": dzielnica or ulica,
        "prywatne": bool(prywatne),
        "opis": "",
    }


def szukaj_otodom():
    ogloszenia = []
    for lok in C.OTODOM_LOKALIZACJE:
        url = f"https://www.otodom.pl/pl/wyniki/wynajem/mieszkanie/{lok}"
        tu = []
        for strona in range(1, 6):
            p = {
                "limit": 72,
                "page": strona,
                "priceMax": C.MAX_RAZEM + C.TOLERANCJA,
                "roomsNumber": "[" + ",".join(C.POKOJE_OTODOM) + "]",
                "by": "LATEST",
                "direction": "DESC",
                "viewType": "listing",
            }
            if C.TYLKO_PRYWATNE:
                p["ownerTypeSingleSelect"] = "PRIVATE"
            r = sesja.get(url, params=p, timeout=30)
            r.raise_for_status()
            m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S)
            if not m:
                raise RuntimeError("Otodom: brak danych na stronie (zmiana strony albo blokada)")
            lista = znajdz_liste_ogloszen(json.loads(m.group(1))) or []
            nowe = [otodom_na_ogloszenie(a) for a in lista]
            ids = {g["id"] for g in tu}
            nowe = [g for g in nowe if g["id"] not in ids]
            tu += nowe
            time.sleep(2)
            if len(lista) < 60 or not nowe:
                break
        print(f"  Otodom {lok.split('/')[-1]}: {len(tu)} ogł., pasuje {sum(pasuje(g) for g in tu)}")
        ogloszenia += tu
    return ogloszenia


# ------------------------------------------------------------ ocena
def razem(g):
    if g["cena"] is None:
        return None
    if g["czynsz_w_cenie"] or not g["czynsz"]:
        return g["cena"]
    return g["cena"] + g["czynsz"]


def pasuje(g):
    r = razem(g)
    if r is None or r > C.MAX_RAZEM + C.TOLERANCJA:
        return False
    if C.TYLKO_PRYWATNE and not g["prywatne"]:
        return False
    if C.MIN_METRAZ and g["metraz"] and g["metraz"] < C.MIN_METRAZ:
        return False
    if g["pokoje"].startswith("1") and (g["metraz"] or 0) < getattr(C, "MIN_METRAZ_1POK", 30):
        return False
    return True


def wiadomosc(g, obnizka_z=None):
    r = razem(g)
    e = html.escape
    if obnizka_z:
        naglowek = f"📉 <b>OBNIŻKA</b> {obnizka_z:.0f} → {r:.0f} zł"
    elif not g["czynsz"] and not g["czynsz_w_cenie"]:
        naglowek = f"🔥 <b>{r:.0f} zł</b> + czynsz?"
    elif r <= C.MAX_RAZEM:
        naglowek = f"🔥 <b>{r:.0f} zł razem</b>"
    else:
        naglowek = f"🤏 <b>{r:.0f} zł razem</b> (lekko ponad, do negocjacji)"

    if g["czynsz_w_cenie"]:
        rozbicie = f"{g['cena']:.0f} zł (czynsz w cenie)"
    elif g["czynsz"]:
        rozbicie = f"{g['cena']:.0f} zł + czynsz {g['czynsz']:.0f} zł"
    else:
        rozbicie = f"{g['cena']:.0f} zł ❓ czynsz nie podany – dopytaj"

    miejsce = ", ".join(x for x in [g["dzielnica"], g["miasto"]] if x)
    linie = [naglowek, e(g["tytul"]), f"💰 {rozbicie}"]
    info = []
    if g["metraz"]:
        info.append(f"{g['metraz']:g} m²")
        info.append(f"{r / g['metraz']:.0f} zł/m²")
    if g["pokoje"]:
        info.append(e(g["pokoje"]) + (" (sprawdź układ – może mieć oddzielną sypialnię)" if g["pokoje"].startswith("1") else ""))
    if info:
        linie.append("📐 " + " · ".join(info))
    if miejsce:
        linie.append(f"📍 {e(miejsce)}")
    tekst = (g["tytul"] + " " + g["opis"]).lower()
    plusy = [s for s in C.SLOWA_PLUS if s.lower() in tekst]
    dodatki = []
    if any(s.startswith("metr") for s in plusy):
        dodatki.append("🚇 metro w opisie")
    zw = tag_zwierzeta(g["opis"])
    if zw:
        dodatki.append(zw)
    if dodatki:
        linie.append(" · ".join(dodatki))
    linie.append(f'🔗 <a href="{e(g["url"])}">{g["zrodlo"]} – otwórz ogłoszenie</a>')
    return "\n".join(linie)


# ------------------------------------------------------------ Telegram
CZATY = []  # uzupełniane w main()


def znajdz_czaty(stan):
    """Chat ID z sekretu albo automatycznie: kto napisał do bota, ten dostaje powiadomienia."""
    z_env = [c.strip() for c in os.environ.get("TELEGRAM_CHAT_ID", "").split(",") if c.strip()]
    if z_env:
        return z_env
    czaty = set(stan.get("czaty", []))
    token = os.environ.get("TELEGRAM_TOKEN")
    if token:
        try:
            r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=30).json()
            for u in r.get("result", []):
                msg = u.get("message") or u.get("my_chat_member") or u.get("channel_post") or {}
                chat = msg.get("chat") or {}
                if chat.get("id"):
                    czaty.add(str(chat["id"]))
        except Exception as ex:
            print("Telegram getUpdates błąd:", ex, file=sys.stderr)
    stan["czaty"] = sorted(czaty)
    return stan["czaty"]


def wyslij(tekst):
    if os.environ.get("DRY_RUN"):
        print("----- TELEGRAM -----\n" + tekst + "\n")
        return
    token = os.environ["TELEGRAM_TOKEN"]
    if not CZATY:
        print("Brak czatu – napisz coś do bota na Telegramie.", file=sys.stderr)
        return
    for chat in CZATY:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat.strip(), "text": tekst, "parse_mode": "HTML",
                  "disable_web_page_preview": "false"},
            timeout=30,
        )
        if r.status_code == 429:  # za szybko – Telegram każe poczekać
            time.sleep(r.json().get("parameters", {}).get("retry_after", 5))
            requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          data={"chat_id": chat.strip(), "text": tekst, "parse_mode": "HTML"}, timeout=30)
        elif not r.ok:
            print("Telegram błąd:", r.status_code, r.text, file=sys.stderr)
        time.sleep(1.1)


# ------------------------------------------------------------ stan
def wczytaj_stan():
    try:
        with open(STAN_PLIK, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"widziane": {}, "bledy": {}}
    except json.JSONDecodeError:
        return {"widziane": {}, "bledy": {}}


def zapisz_stan(stan):
    # sprzątanie: zapominamy ogłoszenia niewidziane od 60 dni
    teraz = time.time()
    stan["widziane"] = {k: v for k, v in stan["widziane"].items() if teraz - v.get("t", teraz) < 60 * 86400}
    with open(STAN_PLIK, "w", encoding="utf-8") as f:
        json.dump(stan, f, ensure_ascii=False, indent=0, sort_keys=True)


# ------------------------------------------------------------ główne
def main():
    stan = wczytaj_stan()
    pierwsze = not stan.get("uruchomiono")
    stan.setdefault("bledy", {})
    if not os.environ.get("DRY_RUN"):
        CZATY[:] = znajdz_czaty(stan)
        if not CZATY:
            print("Nikt jeszcze nie napisał do bota – czekam (nic nie zapamiętuję).")
            return

    znalezione = []
    zrodla = []
    if getattr(C, "WLACZ_OLX", True):
        zrodla.append(("OLX", szukaj_olx))
    if getattr(C, "WLACZ_OTODOM", True):
        zrodla.append(("Otodom", szukaj_otodom))
    for nazwa, funkcja in zrodla:
        try:
            wynik = funkcja()
            print(f"{nazwa}: pobrano {len(wynik)} ogłoszeń")
            znalezione += wynik
            stan["bledy"][nazwa] = 0
        except Exception as ex:  # jeden portal padł – drugi dalej działa
            n = stan["bledy"].get(nazwa, 0) + 1
            stan["bledy"][nazwa] = n
            print(f"{nazwa}: BŁĄD {ex}", file=sys.stderr)
            if n == 8:  # ok. 2 godziny z rzędu nie działa – daj znać raz
                wyslij(f"⚠️ {nazwa} nie odpowiada od ~2 godzin ({html.escape(str(ex))[:200]}). "
                       f"Pozostałe portale działają dalej.")

    # usuń duplikaty (to samo ogłoszenie z kilku wyszukiwań)
    unikalne = {g["id"]: g for g in znalezione}
    pasujace = [g for g in unikalne.values() if pasuje(g)]
    print(f"Pasuje do filtrów: {len(pasujace)}")

    teraz = time.time()
    do_wyslania = []
    for g in pasujace:
        r = razem(g)
        stary = stan["widziane"].get(g["id"])
        if stary is None:
            do_wyslania.append((g, None))
        elif C.POWIADAMIAJ_O_OBNIZKACH and stary.get("r") and r < stary["r"] - 1:
            do_wyslania.append((g, stary["r"]))
        stan["widziane"][g["id"]] = {"r": r, "t": teraz}

    if pierwsze:
        do_wyslania.sort(key=lambda x: razem(x[0]))
        wyslij(f"✅ Szukacz mieszkań wystartował! Pasujących ofert: {len(do_wyslania)}. "
               f"Wysyłam {min(len(do_wyslania), C.PIERWSZE_URUCHOMIENIE_MAX)} najtańszych, "
               f"a potem już tylko nowe.")
        do_wyslania = do_wyslania[: C.PIERWSZE_URUCHOMIENIE_MAX]
    else:
        do_wyslania.sort(key=lambda x: razem(x[0]))

    for g, obnizka in do_wyslania:
        wyslij(wiadomosc(g, obnizka))

    if znalezione:
        stan["uruchomiono"] = True
    print(f"Wysłano: {len(do_wyslania)}  ({datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC)")
    zapisz_stan(stan)


if __name__ == "__main__":
    main()
