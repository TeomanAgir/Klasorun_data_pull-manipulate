import requests
from bs4 import BeautifulSoup
import re
import time
import csv

BASE_URL = "https://mahkeme.org"

headers = {
    "User-Agent": "Mozilla/5.0 (compatible; mahkeme-scraper/1.0)"
}

def get_soup(url):
    r = requests.get(url, headers=headers, timeout=10)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")

def parse_courts_from_adliye(adliye_url):
    soup = get_soup(adliye_url)

    h1 = soup.select_one("main.site-main h1")
    sehir = h1.get_text(strip=True) if h1 else None

    courts = []

    # Her mahkeme türü grubu
    for grup in soup.select("div.mahkeme-grup"):

        h2 = grup.find("h2")
        grup_baslik = h2.get_text(strip=True) if h2 else None


        for kutu in grup.select("div.mahkeme-kutu"):
            h3 = kutu.find("h3")
            if not h3:
                continue

            tam_ad = h3.get_text(strip=True)   # "Adana 1. Ağır Ceza Mahkemesi"


            info = {}
            table = kutu.find("table")
            if table:
                for tr in table.find_all("tr"):
                    tds = [td.get_text(strip=True) for td in tr.find_all("td")]
                    if len(tds) == 2:
                        key, val = tds
                        info[key] = val

            telefon = info.get("Telefon")
            adres   = info.get("Adres")

            # "Adana 1. Ağır Ceza Mahkemesi" → numara + tür
            normalized = tam_ad
            if sehir and normalized.startswith(sehir):
                normalized = normalized[len(sehir):].strip()

            # "1. Ağır Ceza Mahkemesi"
            m = re.match(r"^(\d+)\.\s*(.+)$", normalized)
            if m:
                numara = int(m.group(1))
                tur = m.group(2)
            else:
                numara = None
                tur = normalized

            courts.append({
                "sehir": sehir,
                "adliye_url": adliye_url,
                "grup_baslik": grup_baslik,  # Ağır Ceza Mahkemesi İletişim...
                "tam_ad": tam_ad,            # Adana 1. Ağır Ceza Mahkemesi
                "tur": tur,                  # Ağır Ceza Mahkemesi
                "numara": numara,            # 1
                "telefon": telefon,
                "adres": adres,
            })

    return courts

def read_slugs_from_file(filename="illerveilceler.txt"):
    with open(filename, "r", encoding="utf-8") as f:
        text = f.read()

    # Hem virgül, hem satır sonu ile ayrılmış olabilir diye
    text = text.replace("\n", ",")
    parts = [p.strip() for p in text.split(",")]
    slugs = [p for p in parts if p]

    return slugs


def save_to_csv(rows, filename="mahkemeler_ilceler.csv"):
    fieldnames = ["sehir", "adliye_url", "grup_baslik",
                  "tam_ad", "tur", "numara", "telefon", "adres"]

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"[OK] Toplam {len(rows)} satır {filename} dosyasına yazıldı.")



if __name__ == "__main__":
    slugs = read_slugs_from_file("D:/pharmahan/venv/Scripts/illerveilceler.txt")
    print(f"{len(slugs)} adet ilce/slug bulundu.")

    all_courts = []

    for i, slug in enumerate(slugs, start=1):
        url = f"{BASE_URL}/il/{slug}/"
        print(f"[{i}/{len(slugs)}] {url} taranıyor...")

        try:
            data = parse_courts_from_adliye(url)
            print(f"  -> {len(data)} mahkeme bulundu.")
            all_courts.extend(data)
        except Exception as e:
            print(f"  !! Hata: {e}")


        time.sleep(1.5)

    save_to_csv(all_courts, "ilkparti_il.csv")


