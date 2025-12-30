import requests, time, re, csv
from bs4 import BeautifulSoup
from requests.exceptions import RequestException

BASE_URLS = ["https://mahkeme.org", "https://www.mahkeme.org"]
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; mahkeme-scraper/1.0)"}

def robust_get(url, max_tries=3, backoff=1.5):
    """DNS/bağlantı hatalarında retry/backoff ile HTML getirir."""
    last_err = None
    for attempt in range(1, max_tries + 1):
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            r.raise_for_status()
            return r.text
        except RequestException as e:
            last_err = e
            if attempt < max_tries:
                time.sleep(backoff * attempt)
            else:
                raise last_err

def get_soup(url):
    html = robust_get(url)
    return BeautifulSoup(html, "html.parser")

def read_slugs_from_file(filename):
    with open(filename, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("\n", ",")
    parts = [p.strip() for p in text.split(",")]
    return [p for p in parts if p]

def parse_adliye_contact(adliye_url: str):
    soup = get_soup(adliye_url)
    h1 = soup.select_one("main.site-main h1")
    sehir = h1.get_text(strip=True) if h1 else None

    #düzeltme
    h2 = soup.select_one("div.mahkeme-right h2")
    raw_title = h2.get_text(strip=True) if h2 else None
    adliye_baslik = None
    if raw_title:
        adliye_baslik = re.sub(
            r'\s*[-–—:]?\s*ileti[sş]im(\s*bilgiler[iı])?\s*$',
            '',
            raw_title,
            flags=re.IGNORECASE
        ).strip()

    box = soup.select_one("div.mahkeme-right div.adliye-box")
    adres = telefon = email = site_url = None
    if box:
        for p in box.select("p"):
            i = p.find("i")
            if not i:
                continue
            classes = set(i.get("class", []))
            link = p.find("a")
            text = p.get_text(" ", strip=True)

            if "dashicons-location-alt" in classes:
                adres = text
            elif "dashicons-phone" in classes:
                telefon = text
            elif "dashicons-email" in classes:
                email = (link.get_text(strip=True) if link else text)
            elif "dashicons-admin-site" in classes:
                site_url = link["href"].strip() if link and link.has_attr("href") else text

    if not any([adliye_baslik, adres, telefon, email, site_url]):
        return None

    return {
        "sehir": sehir,
        "adliye_url": adliye_url,
        "adliye_baslik": adliye_baslik,
        "adres": adres,
        "telefon": telefon,
        "email": email,
        "site_url": site_url,
    }

def save_contacts_to_csv(rows, filename="adliyeler_iletisim.csv"):
    cols = ["sehir", "adliye_url", "adliye_baslik", "adres", "telefon", "email", "site_url"]
    with open(filename, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"[OK] {len(rows)} satır {filename} dosyasına yazıldı.")

if __name__ == "__main__":
    slugs = read_slugs_from_file("D:/pharmahan/venv/Scripts/illerveilceler.txt")
    print(f"{len(slugs)} adet slug bulundu.")

    results = []
    for i, slug in enumerate(slugs, start=1):
        print(f"[{i}/{len(slugs)}] slug='{slug}'")
        found = False

        # BASE_URL alternatifi (www’siz ve www’lü)
        for base in BASE_URLS:
            # Önce il, olmazsa ilçe
            for path in (f"/il/{slug}/", f"/ilce/{slug}/"):
                url = f"{base}{path}"
                try:
                    print(f"  -> dene: {url}")
                    row = parse_adliye_contact(url)
                    if row:
                        results.append(row)
                        print(f"     kaydedildi: {row.get('adliye_baslik') or '—'}")
                        found = True
                        break
                    else:
                        print("     (uygun içerik bulunamadı)")
                except requests.HTTPError as he:
                    # 404 vb. durumları sessiz geç
                    print(f"     !! HTTP hata: {he}")
                except Exception as e:
                    print(f"     !! Bağlantı/DNS hata: {e}")
            if found:
                break

        if not found:
            print("  -> bulunamadı, atlandı.")

        time.sleep(1.25)  # nazik ol

    if results:
        save_contacts_to_csv(results, "adliyeler_iletisim.csv")
    else:
        print("[WARN] Hiç satır üretilmedi.")
