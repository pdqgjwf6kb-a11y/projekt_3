# Election Scraper – Plzeň-město

## Popis projektu

Program automaticky získává výsledky parlamentních voleb z roku 2017 pro územní celek Plzeň-město z webu [volby.cz](https://www.volby.cz/).

Získaná data ukládá do CSV souboru.

**Scrapovaná data:**
- Kód a název obce
- Počet voličů v seznamu
- Počet vydaných obálek
- Počet platných hlasů
- Počet hlasů pro jednotlivé kandidující strany

## Instalace

Vytvoření virtuálního prostředí:

```bash
python3 -m venv venv
source venv/bin/activate
```

Instalace knihoven:

```bash
python -m pip install -r requirements.txt
```

## Spuštění programu

Program vyžaduje dva argumenty: URL územního celku a název výstupního CSV souboru.

```bash
python main.py "https://www.volby.cz/pls/ps2017nss/ps32?xjazyk=CZ&xkraj=4&xnumnuts=3203" vysledky_plzen_mesto.csv
```

Výsledky se uloží do souboru `vysledky_plzen_mesto.csv` v aktuální pracovní složce.

## Zdroj dat

[ČSÚ – Výsledky parlamentních voleb 2017, Plzeň-město](https://www.volby.cz/pls/ps2017nss/ps32?xjazyk=CZ&xkraj=4&xnumnuts=3203)

## Použité knihovny

- requests
- beautifulsoup4
