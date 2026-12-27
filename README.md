# self

Osobista strona naukowa i dydaktyczna publikowana przez GitHub Pages.

**Strona:** [matpom.pl](https://matpom.pl/) · [English](https://matpom.pl/?lang=en) · [Pliki dla studentów](https://matpom.pl/files/)

## Struktura

| Ścieżka | Przeznaczenie |
| --- | --- |
| `index.html` | Strona główna (PL/EN, motyw jasny/ciemny) |
| `files/` | Publiczne materiały: wykłady, laboratoria, prezentacje i dane demonstracyjne |
| `files/index.html` | Katalog materiałów; indeks uzupełniany w CI |
| `docs/assets/` | Style i skrypty strony |
| `docs/data/` | Dane badań, projektów i publikacji oraz `papers.md` |
| `docs/images/` | Grafiki i portret |
| `scripts/` | Przygotowanie i kontrola materiałów |
| `tests/` | Testy regresyjne Python/JavaScript |
| `.github/workflows/restore-original-pages.yml` | Walidacja i publikacja GitHub Pages |

Opis katalogów i mechanizmu indeksowania: [docs/STRUCTURE.md](docs/STRUCTURE.md).


## Logotypy i szczegóły projektów

- Logotypy umieszczaj w `docs/assets/images/projects/` (SVG, PNG lub WebP, zalecany wariant 1:1, najlepiej przezroczyste tło).
- Szczegóły i logo edytuj w `docs/data/project-details.json`, pod kluczem identycznym z polskim `title` w `docs/data/projects.json`.
- Główne tytuły, daty i opisy: `docs/data/projects.json`; tłumaczenia tych pól: `docs/data/projects.en.json`.
- Bez istniejącego lub poprawnego pliku logo interfejs wyświetli znak typograficzny. CI zgłosi błąd przy nieistniejącej ścieżce zapisanej w JSON.
- Metadane nie są instrukcjami wewnętrznych agentów. Wszystkie wpisy trafią na **publiczną** stronę.

[Instrukcja redakcyjna projektów](docs/PROJECTS.md).

## Krótkie adresy PDF

Materiały PDF mają czytelne adresy do udostępniania. Przykłady:

- [`/files/ndp/lab04/`](https://matpom.pl/files/ndp/lab04/) – laboratorium 4 z Narzędzi dla programistów.
- [`/files/wirr/w07/`](https://matpom.pl/files/wirr/w07/) – wykład 7 z Wirtualnej i rozszerzonej rzeczywistości.
- `/files/pi/w03/` – wykład 3 z psychoinformatyki.

Adres z końcowym `/` otwiera stronę podglądu PDF z przyciskiem pobrania, dzięki czemu adres pozostaje krótki. Oryginalny PDF jest dostępny pod dotychczasową ścieżką. Skrypt `scripts/build_short_links.py` tworzy strony podglądu **w artefakcie GitHub Pages** i zamienia główne odnośniki PDF w katalogu na krótkie adresy. Nie kopiuje plików binarnych ani nie zmienia ich nazw. Powiązane wersje edytowalne są nadal dostępne w przyciskach formatów.

```bash
python scripts/build_short_links.py --site . --check
```

Po przygotowaniu katalogu `_site/`:

```bash
python scripts/build_short_links.py --site _site
```

## Publikacja

Po zmianie gałęzi `main` workflow **Publish original self website**:

1. sprawdza lokalne linki oraz integralność PDF, DOCX, PPTX i ODP;
2. uzgadnia indeks `files/index.html`, rozpoznaje formaty dokumentów i weryfikuje krótkie adresy PDF;
3. uruchamia testy Python i JavaScript;
4. buduje strony podglądu PDF w artefakcie i publikuje go do GitHub Pages (bez ponownego budowania w zadaniu deploy).

Weryfikacja lokalna (Python 3.12+, Node.js):

```bash
python -m pip install "pypdf>=5,<7"
python scripts/preflight_materials.py --check
python scripts/sync_materials.py --check
python scripts/classify_materials.py --check
python scripts/build_short_links.py --site . --check
python -m unittest discover -s tests -v
node tests/test_language.js
node tests/test_materials_view.js
node tests/test_project_preview.js
node tests/test_materials_layout.js
bash tests/theme_switcher_static_check.sh
```

Przed sprawdzeniem na świeżym checkout można odtworzyć indeks i klasyfikację:

```bash
python scripts/sync_materials.py --write
python scripts/classify_materials.py --write
```

## Dashboard decyzji artykułów (/a)

Sekcja „Decyzje właściciela” oraz wiersze artykułów pokazują decyzje z `a/status.json` (`ownerDecisions`).
Każdy wybór otwiera formularz nowego Issue w tym repozytorium z dokładnym ID artykułu, wersją decyzji i jej zakresem.
Zaloguj się jako `MatPomGit` i zatwierdź formularz. Po powrocie użyj przycisku „Odśwież zapisy”.
Panel odczytuje publiczne Issues właściciela, także zamknięte. Najnowszy zgodny zapis danej wersji zastępuje wcześniejszy w widoku.
Inne konta, PR-y, zapisy rozpoznane jako utworzone przez aplikację GitHub, zmienione warunki lub zakres oraz nieaktualne wersje nie są uznawane za zapisy. Atrybucja do konta MatPomGit nie jest dowodem osobistego zatwierdzenia przez właściciela.
Brak dostępu do GitHub API oznacza nieznany stan, a nie brak decyzji.

- Rejestr jest publiczny. Umieszczaj w nim tylko publiczne metadane oraz uzasadnienia.
- Dodawaj decyzje na podstawie zweryfikowanego wymagania właściciela, nie słów kluczowych o blokadach.
- Używaj stabilnego klucza `MSC-...-ZAKRES:v1`. Zmień wersję przy każdej zmianie warunków, zakresu lub opcji.
- Podaj źródło, warunki i co najmniej dwie odrębne opcje. Zapis obejmuje warunki decyzji. Osobno weryfikuj każdą bramkę.
- CI wymaga poprawności wszystkich pozycji. Jeśli katalog artykułów i rejestr są niespójne w opublikowanych danych, panel pomija niepoprawne pozycje i wyświetla ostrzeżenie.
- Zapis decyzji to deklaracja kierunku. Nie zmienia automatycznie manuskryptu, stanu T/E, zgody etycznej, PR ani kolejki Autopilota.
- Agent rozliczający decyzję sprawdza aktualny stan, graf zależności i właściwe uprawnienia źródłowego projektu, a następnie odnotowuje Issue jako dowód.

Testy: `node tests/test_article_decisions.js`.

### Powiadomienia na Androidzie

Panel /a obsługuje Web Push, bez osobnej aplikacji i serwera. Workflow wysyła
jeden poranny skrót niezałatwionych decyzji oraz zadań P0/P1, jeżeli są
otwarte. Harmonogram: 08:17 czasu polskiego; GitHub może go opóźnić
lub wyłączyć po 60 dniach braku aktywności repozytorium. Kliknięcie powiadomienia otwiera dashboard.

1. Po opublikowaniu strony otwórz https://matpom.pl/a/ w Chrome na telefonie.
2. Rozwiń „Powiadomienia na telefon”, wybierz „Włącz na tym urządzeniu”
   i zezwól na powiadomienia.
3. Skopiuj konfigurację. Wybierz „Zapisz sekret” na GitHub jako właściciel.
   Nazwa sekretu: `ARTICLES_PUSH_CONFIG`. Wklej skopiowany JSON i zapisz.
4. Wybierz „Uruchom test wysyłki”, następnie Run workflow z opcją test.
   Potwierdź komunikat na telefonie, również przy zamkniętej stronie.

Obsługiwane jest jedno urządzenie (Chrome lub Firefox, jeżeli obsługuje Web
Push). Ponowne powiązanie wymaga zastąpienia sekretu, nie nowej instalacji.
Sekret zawiera adres subskrypcji i klucz prywatny; nigdy nie zapisuj go w
repozytorium, Issue, czacie ani logach. Przeglądarka generuje go lokalnie.
Wyłączenie subskrypcji na telefonie oraz usunięcie sekretu zatrzymuje dostawy.
Zapis subskrypcji nie jest dowodem dostawy; potrzebny jest test telefonu.
Przy niedostępnym rejestrze decyzji workflow nie wysyła mylącego skrótu.
Dane pochodzą z bieżącego `a/status.json` i publicznego rejestru Issues, nie
z prywatnych danych ani heurystycznie wykrytych blokad. Powiadomienia zawierają
tylko liczniki i maksymalnie trzy publiczne ID spraw. Nie wykonują decyzji i nie zmieniają artykułów.

Testy: `npm ci --prefix scripts/notifications --ignore-scripts`,
`node tests/test_article_notifications.js`.


## Dane i uprawnienia

**Uwaga:** `files/` jest katalogiem publicznym. Udostępnione w nim dokumenty, pliki CSV i XLSX są dostępne bez uwierzytelnienia. Zawiera także przykładowe nagrania EEG pochodzące z pomiarów autora. Przed dodaniem nowych plików należy sprawdzić ich zawartość, prywatność i prawa do rozpowszechniania.

## Migracja adresów

Katalog `materials/` zastąpiono `files/`. Katalog `materials/` nie istnieje ani w repozytorium, ani w artefakcie publikacji. Zarówno dawny adres `/materials/`, jak i starsze bezpośrednie adresy dokumentów `/materials/...` obsługuje przekierowanie przeglądarkowe z `404.html`, nie odpowiedź HTTP 301; zewnętrzne linki warto zaktualizować na `https://matpom.pl/files/...`.

Domena i HTTPS są skonfigurowane w **Settings → Pages** repozytorium, a rekordy DNS u rejestratora. Do wdrożenia nie jest potrzebny hosting WWW.
