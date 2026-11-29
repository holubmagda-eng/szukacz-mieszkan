# ============================================================
#  USTAWIENIA SZUKACZA – tu zmieniasz wszystko, czego szukasz
# ============================================================

# Które portale sprawdzać (OLX blokuje serwery GitHuba, więc na GitHubie wyłączony)
WLACZ_OLX = False
WLACZ_OTODOM = True

# Maksymalnie ile płacisz miesięcznie RAZEM (najem + czynsz administracyjny)
MAX_RAZEM = 3000

# Ogłoszenia trochę powyżej budżetu (np. do 3200) też przysyłać,
# oznaczone jako "do negocjacji". Ustaw 0, żeby wyłączyć.
TOLERANCJA = 200

# Liczba pokoi (OLX: "one", "two", "three"; Otodom: "ONE", "TWO", "THREE")
POKOJE_OLX = ["two"]
POKOJE_OTODOM = ["ONE", "TWO"]

# Mieszkania 1-pokojowe tylko od takiego metrażu (często mają sypialnię
# oddzieloną drzwiami przesuwnymi, więc w praktyce są jak 2 pokoje)
MIN_METRAZ_1POK = 30

# Minimalny metraż (0 = bez znaczenia)
MIN_METRAZ = 0

# Tylko od właściciela (bez biur nieruchomości)
TYLKO_PRYWATNE = True

# --- Warszawa: dzielnice, które Cię interesują (nazwy jak na OLX) ---
DZIELNICE_WARSZAWY = [
    "Ursynów",
    "Mokotów",
    "Wilanów",
    "Włochy",
    "Ursus",
    "Bemowo",
]

# --- Otodom: te same dzielnice jako fragment adresu strony ---
OTODOM_LOKALIZACJE = [
    "mazowieckie/warszawa/warszawa/warszawa/ursynow",
    "mazowieckie/warszawa/warszawa/warszawa/mokotow",
    "mazowieckie/warszawa/warszawa/warszawa/wilanow",
    "mazowieckie/warszawa/warszawa/warszawa/wlochy",
    "mazowieckie/warszawa/warszawa/warszawa/ursus",
    "mazowieckie/warszawa/warszawa/warszawa/bemowo",
    "mazowieckie/piaseczynski/piaseczno",            # cała gmina Piaseczno
    "mazowieckie/piaseczynski/konstancin--jeziorna",
    "mazowieckie/piaseczynski/lesznowola",
]

# --- Miejscowości pod Warszawą (OLX) ---
MIEJSCOWOSCI = [
    "Piaseczno",
    "Józefosław",
    "Julianów",
    "Mysiadło",
    "Stara Iwiczna",
    "Nowa Iwiczna",
    "Zalesie Dolne",
    "Konstancin-Jeziorna",
    "Lesznowola",
]

# Słowa, które dają plusik w powiadomieniu (np. blisko metra)
SLOWA_PLUS = ["metro", "metra", "koncertowa"]

# Przy pierwszym uruchomieniu: ile najtańszych aktualnych ofert wysłać
# (reszta zostanie tylko zapamiętana, żeby nie zasypać Cię wiadomościami)
PIERWSZE_URUCHOMIENIE_MAX = 50

# Powiadamiać o obniżce ceny ogłoszenia, które już widziałeś
POWIADAMIAJ_O_OBNIZKACH = True
