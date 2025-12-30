import requests
from bs4 import BeautifulSoup
import re
import time


headers = {
    "User-Agent": "Mozilla/5.0 (compatible; mahkeme-scraper/1.0)"
}

def get_soup(url):
    r = requests.get(url, headers=headers, timeout=10)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")

def parse_courts_from_adliye(adliye_url):
    soup = get_soup(adliye_url)

    # Şehir adı: <main class="site-main"><h1>Adana</h1>
    h1 = soup.select_one("main.site-main h1")
    sehir = h1.get_text(strip=True) if h1 else None

    courts = []

    for grup in soup.select("div.mahkeme-grup"):
        # Örn: "Adana Ağır Ceza Mahkemesi İletişim Bilgileri"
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

if __name__ == "__main__":
    url = "https://mahkeme.org/ilce/suhut/"
    data = parse_courts_from_adliye(url)
    for row in data:
        print(row)
