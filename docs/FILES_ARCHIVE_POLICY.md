# Archiwum materiałów `files/ignored/`

**Reguła trwała:** żaden plik z `files/ignored/` ani jego podkatalogów nie może być wyświetlany na stronie `/files/`, generować adresu skróconego PDF ani trafić do artefaktu GitHub Pages.

Archiwum istnieje **wyłącznie w repozytorium i jego historii**. Ponieważ GitHub może udostępniać zawartość publicznego repozytorium, nie należy umieszczać tam materiałów poufnych.

## Przeniesione źródła i nowe publikacje

| Źródła archiwalne | Aktualne pliki publiczne |
| --- | --- |
| `files/ignored/inne/analizy/Synteza modeli multimodalnych.docx`; `Zautomatyzowana_analiza_afektywna.pdf` | `files/robocze/analizy/Analiza_afektu.docx` oraz `.pdf` (wersja 1.4.0) |
| `files/ignored/inne/analizy/Isaac_Lab.docx`, `Isaac_Lab.pdf`, `Isaac Lab i bliźniaki cyfrowe.pdf` | `files/robocze/analizy/Isaac_lab.docx` oraz `.pdf` (wersja 1.1.0) |

Archiwalne źródła są historycznymi wersjami. Aktualne pliki DOCX/PDF są utrzymywane bezpośrednio w `files/robocze/analizy/`; repozytorium nie prowadzi już równoległych źródeł Markdown ani katalogu `docs/consolidated/`. Pliki `Isaac_sim.docx` i `Isaac_sim.pdf` pozostają osobnymi materiałami źródłowymi.

## Implementacja

- `scripts/sync_materials.py`: katalog `ignored` nie jest częścią publicznego inwentarza.
- `scripts/build_short_links.py`: PDF-y z `ignored` nie generują widoków ani aliasów.
- `scripts/preflight_materials.py`: archiwalne pliki nie są rozważane jako aktywne materiały.
- `tests/test_materials.py` i testy regresyjne: archiwum nie jest wymagane w wykazie publicznych plików.
- `.github/workflows/restore-original-pages.yml`: po skopiowaniu katalogu `files` do `_site` katalog `_site/files/ignored` jest usuwany **przed** tworzeniem krótkich linków i wdrożeniem.
- Wsteczne audyty nadal mogą czytać oryginały z `files/ignored/inne/analizy/`, lecz nie mogą publikować ich w indeksie.

Zmiana starych adresów źródłowych oznacza brak bezpośredniego pobierania archiwalnych PDF/DOCX z Pages; nowe publiczne adresy są oparte na ścieżkach wyżej. Archiwalne bloby pozostają dostępne poprzez historię Git.
