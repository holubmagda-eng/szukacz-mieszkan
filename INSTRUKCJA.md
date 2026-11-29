# Szukacz mieszkań – jak to odpalić (ok. 15 minut, najlepiej z komputera)

## 1. Bot na Telegramie
1. W Telegramie wyszukaj **@BotFather** i napisz `/newbot`.
2. Podaj nazwę (np. `Szukacz Mieszkań`) i login kończący się na `bot` (np. `kubway_mieszkania_bot`).
3. Dostaniesz **token** w stylu `7123456789:AAH...`. Skopiuj go i nikomu nie pokazuj.
4. Wejdź do swojego nowego bota i napisz mu cokolwiek, np. `hej`.
5. W przeglądarce otwórz (wstaw swój token):
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
   Znajdź `"chat":{"id":123456789` – ta liczba to Twój **chat ID**.

**Żeby powiadomienia szły do Was obojga:** załóż grupę na Telegramie, dodaj do niej siebie, partnerkę i bota, napisz coś w grupie i znowu otwórz link `getUpdates`. ID grupy zaczyna się od minusa, np. `-1001234567890`.

## 2. Repozytorium na GitHubie
1. Zaloguj się na github.com, kliknij **New repository**, nadaj mu nazwę, np. `szukacz-mieszkan`.
2. Ustaw je jako **Public**. W publicznym repo automat działa za darmo bez limitu. W prywatnym darmowe minuty skończą się przy sprawdzaniu co 15 min. Jeśli wolisz prywatne, zmień w pliku `.github/workflows/szukacz.yml` `*/15` na `*/30`.
   Token i chat ID i tak są ukryte (krok 3). Widać tylko, czego szukacie.
3. Kliknij **uploading an existing file** i przeciągnij wszystkie rozpakowane pliki **razem z folderem `.github`**, potem **Commit changes**.
   - Jeśli folder `.github` się nie wgrał (czasem jest ukryty): **Add file → Create new file**, w nazwie wpisz `.github/workflows/szukacz.yml`, wklej zawartość tego pliku i zatwierdź.

## 3. Sekrety (token i chat ID)
W repo wejdź w **Settings → Secrets and variables → Actions → New repository secret** i dodaj dwa:
- `TELEGRAM_TOKEN` – token od BotFathera
- `TELEGRAM_CHAT_ID` – Twój chat ID albo ID grupy (kilka można rozdzielić przecinkiem)

## 4. Start
1. Zakładka **Actions**. Jeśli GitHub pyta, kliknij zielony przycisk włączający workflow.
2. Po lewej wybierz **Szukacz mieszkań → Run workflow**.
3. Po ok. minucie na Telegramie powinno przyjść „✅ Szukacz mieszkań wystartował!” i najtańsze aktualne oferty.
4. Od teraz sprawdza sam co ok. 15 minut i pisze tylko o **nowych** ofertach i **obniżkach cen**.

## Zmiana kryteriów
Edytuj plik `config.py` (na GitHubie ikonka ołówka): budżet, tolerancja, dzielnice, miejscowości, metraż. Zmiany działają od następnego sprawdzenia.

## Co oznaczają ikonki
- 🔥 mieści się w budżecie razem z czynszem
- 🤏 lekko powyżej budżetu – warto negocjować
- 📉 obniżka ceny ogłoszenia, które już widziałeś
- ❓ / „+ czynsz?” – czynsz nie podany, dopytaj
- 🚇 w ogłoszeniu jest mowa o metrze
- 🐕 / 🚫🐕 zwierzęta OK / bez zwierząt (tylko OLX, na podstawie opisu)

## Gdy coś nie działa
- Zakładka **Actions** → kliknij ostatnie uruchomienie → zobaczysz log (ile pobrano, ile pasuje).
- Jeśli któryś portal nie odpowiada przez ok. 2 godziny, bot sam przyśle ⚠️. Najczęściej oznacza to, że portal zmienił stronę albo blokuje serwery GitHuba (zdarza się to Otodomowi). Wtedy wyślij mi log, a poprawię skrypt.
- Opłaty za media (prąd, gaz, internet) zwykle są osobno – skrypt liczy tylko najem + czynsz administracyjny.
