import requests
from bs4 import BeautifulSoup
import pandas as pd
import psycopg2
from time import sleep

def scrape_tunisie_annonce(url):
    """
    Scrape a single page of listings.
    """
    try:
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            print(f"Failed to retrieve page. Status code: {response.status_code}")
            return []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        listings = soup.find_all('tr', class_='Tableau1')  # Plus précis

        data = []
        for listing in listings:
            cols = listing.find_all('td')
            if len(cols) >= 10 and cols[1].find('a'):  # Vérification plus robuste
                
                # Titre
                title = cols[5].find('a').text.strip() if cols[5].find('a') else "N/A"
                
                # Prix avec nettoyage
                price_raw = cols[7].text.strip() if cols[7].text else "N/A"
                price = price_raw.replace('\xa0', '').replace(' ', '').replace('DT', '').replace('TND', '').strip()
                
                # Type de bien
                property_type = cols[3].text.strip() if cols[3].text else "N/A"
                
                # Localisation
                location = cols[1].find('a').text.strip() if cols[1].find('a') else "N/A"
                
                # Date
                publication_date = cols[9].text.strip() if len(cols) > 9 and cols[9].text else "N/A"
                
                # Lien
                link_tag = cols[5].find('a')
                if link_tag and link_tag.get('href'):
                    link = "http://www.tunisie-annonce.com/" + link_tag['href']
                else:
                    link = "N/A"

                data.append({
                    'title': title,
                    'price': price,
                    'property_type': property_type,
                    'location': location,
                    'publication_date': publication_date,
                    'link': link
                })

        return data
    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return []

def scrape_all_pages(base_url, max_pages=None):
    """
    Scrape all pages dynamically until no more listings are found.
    """
    all_data = []
    page = 1
    while True:
        url = f"{base_url}&rech_page_num={page}"
        print(f"Scraping page {page}...")
        page_data = scrape_tunisie_annonce(url)
        
        if not page_data:
            print(f"No more listings found on page {page}. Stopping.")
            break
            
        if max_pages and page >= max_pages:
            print(f"Reached maximum pages ({max_pages}). Stopping.")
            break
        
        all_data.extend(page_data)
        page += 1
        sleep(1)

    return all_data

def save_to_postgres(data):
    """
    Save scraped data to PostgreSQL.
    """
    try:
        conn = psycopg2.connect(
            dbname="tunisie_annonce_db",
            user="postgres",
            password="admin",
            host="localhost",
            port="5432"
        )
        cursor = conn.cursor()

        # Create table if it doesn't exist avec UNIQUE sur link
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS annonces (
                id SERIAL PRIMARY KEY,
                title TEXT,
                price TEXT,
                property_type TEXT,
                location TEXT,
                publication_date TEXT,
                link TEXT UNIQUE,
                scraped_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Insert data avec gestion des doublons
        for item in data:
            cursor.execute("""
                INSERT INTO annonces (title, price, property_type, location, publication_date, link)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (link) DO NOTHING
            """, (
                item['title'],
                item['price'],
                item['property_type'],
                item['location'],
                item['publication_date'],
                item['link']
            ))

        conn.commit()
        print(f"✅ {len(data)} annonces sauvegardées dans PostgreSQL")
        
    except Exception as e:
        print(f"❌ Error saving to PostgreSQL: {e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

# Base URL
base_url = "http://www.tunisie-annonce.com/AnnoncesImmobilier.asp?rech_cod_rub=101&rech_cod_typ=10102"

if __name__ == "__main__":
    # Scrape all pages dynamically
    listings_data = scrape_all_pages(base_url)
    
    # Save to PostgreSQL
    save_to_postgres(listings_data)
    
    # Save to CSV
    df = pd.DataFrame(listings_data)
    df.to_csv('tunisie_annonce.csv', index=False)
    print(f"✅ Data saved to tunisie_annonce.csv ({len(df)} annonces)")