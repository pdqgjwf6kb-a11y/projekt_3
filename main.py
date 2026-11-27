import argparse
import csv
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

def get_soup(url: str) -> BeautifulSoup:
    """Stáhne HTML stránku a převede ji na objekt BeautifulSoup."""
    response = requests.get(url, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")

def get_municipalities(soup: BeautifulSoup, base_url: str) -> list[dict]:
    """Získá kódy, názvy a odkazy na výsledky všech obcí."""
    municipalities = []

    for table in soup.find_all("table"):
        for row in table.find_all("tr"):
            cells = row.find_all("td")

            if len(cells) < 2:
                continue

            code = cells[0].get_text(strip=True)
            name = cells[1].get_text(strip=True)

            if not code.isdigit():
                continue

            link = row.find("a", href=lambda h: h and "ps311?" in h)

            if link is None:
                continue

            municipalities.append({
                "code": code,
                "name": name,
                "url": urljoin(base_url, link["href"])
            })

    return municipalities

def clean_number(value: str) -> int:
    """Převede text s číslem na celé číslo."""
    return int(value.replace("\xa0", "").replace(" ", "").strip())

def get_summary(table: BeautifulSoup) -> dict[str, int]:
    """Získá počet voličů, vydané obálky a platné hlasy."""
    for row in table.find_all("tr"):
        cells = row.find_all("td")
        values = [cell.get_text(" ", strip=True) for cell in cells]

        if len(values) < 9:
            continue

        try:
            return {
                "registered_voters": clean_number(values[3]),
                "issued_envelopes": clean_number(values[4]),
                "valid_votes": clean_number(values[7])
            }
        except ValueError:
            continue

    raise ValueError("Nepodařilo se najít souhrnné výsledky obce.")

def get_party_votes(soup: BeautifulSoup) -> dict[str, int]:
    """Získá počty platných hlasů pro jednotlivé kandidující strany."""
    parties = {}

    for table in soup.find_all("table"):
        for row in table.find_all("tr"):
            cells = row.find_all("td")

            if len(cells) < 4:
                continue

            values = [cell.get_text(" ", strip=True) for cell in cells]

            if not values[0].isdigit():
                continue

            party_name = values[1]
            if not party_name:
                continue

            try:
                votes = clean_number(values[2])
            except ValueError:
                continue

            parties[party_name] = votes

    if not parties:
        raise ValueError("Nepodařilo se najít výsledky kandidujících stran.")

    return parties

def get_election_results(municipality: dict) -> dict:
    """Získá kompletní volební výsledky jedné obce."""
    soup = get_soup(municipality["url"])

    summary_table = None

    for table in soup.find_all("table"):
        text = table.get_text(" ", strip=True)

        if all(label in text for label in (
            "Voliči v seznamu", "Vydané obálky", "Platné hlasy"
        )):
            summary_table = table
            break

    if summary_table is None:
        raise ValueError("Souhrnná tabulka nebyla nalezena.")

    results = {
        "Kód obce": municipality["code"],
        "Název obce": municipality["name"]
    }

    results.update(get_summary(summary_table))
    results.update(get_party_votes(soup))

    return results

def save_to_csv(results: list[dict], filename: str) -> None:
    """Uloží výsledky všech obcí do CSV souboru."""
    fixed_columns = [
        "Kód obce", "Název obce",
        "registered_voters", "issued_envelopes", "valid_votes"
    ]

    party_columns = sorted({
        key for row in results
        for key in row if key not in fixed_columns
    })

    columns = fixed_columns + party_columns

    with open(filename, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(results)

def validate_url(url: str) -> bool:
    """Ověří, zda URL odkazuje na přehled územního celku."""
    parsed = urlparse(url)

    return (
        parsed.scheme in ("http", "https")
        and parsed.hostname in (
            "www.volby.cz", "volby.cz",
            "volby.gov.cz", "www.volby.gov.cz"
        )
        and parsed.path.endswith("/ps32")
    )

def main() -> None:
    """Zpracuje argumenty a spustí scrapování volebních výsledků."""
    parser = argparse.ArgumentParser(
        description="Scraper výsledků parlamentních voleb 2017."
    )
    parser.add_argument("url", help="URL územního celku")
    parser.add_argument("filename", help="Název výstupního CSV souboru")
    args = parser.parse_args()

    if not validate_url(args.url):
        parser.error("Neplatný odkaz. Zadej URL stránky ps32 na volby.cz.")

    if not args.filename.lower().endswith(".csv"):
        parser.error("Výstupní soubor musí mít příponu .csv.")
    try:
        soup = get_soup(args.url)
        municipalities = get_municipalities(soup, args.url)
        if not municipalities:
            raise ValueError("Na stránce nebyly nalezeny žádné obce.")
        all_results = []
        for municipality in municipalities:
            print(f"Zpracovávám: {municipality['name']}")
            try:
                result = get_election_results(municipality)
                all_results.append(result)
            except (ValueError, requests.RequestException) as error:
                print(f"Chyba u obce {municipality['name']}: {error}")

        if not all_results:
            raise ValueError("Nepodařilo se získat výsledky žádné obce.")

        save_to_csv(all_results, args.filename)

        print(f"\nHotovo! Zpracováno obcí: {len(all_results)}")
        print(f"Výsledky uloženy do: {args.filename}")

    except (requests.RequestException, ValueError) as error:
        parser.error(str(error))

if __name__ == "__main__":
    main()