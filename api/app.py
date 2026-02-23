from flask import Flask, jsonify, request
import pandas as pd
import os
from datetime import datetime

app = Flask(__name__)

# Chemin absolu pour le fichier CSV
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_FILE = os.path.join(BASE_DIR, 'tunisie_annonce.csv')

def load_data():
    """Charge les données depuis le CSV"""
    if os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
        df = df.fillna('N/A')
        return df
    else:
        return pd.DataFrame(columns=['title', 'price', 'property_type', 'location', 'publication_date', 'link'])

@app.route('/', methods=['GET'])
def home():
    df = load_data()
    return jsonify({
        "api_name": "API Annonces Immobilières Tunisie",
        "version": "1.0",
        "status": "active",
        "endpoints": {
            "/": "GET - Cette page d'information",
            "/annonces": "GET - Récupérer toutes les annonces",
            "/annonces/<int:index>": "GET - Récupérer une annonce par son index",
            "/stats": "GET - Obtenir des statistiques sur les annonces",
            "/scrape": "POST - Lancer un nouveau scraping"
        },
        "nombre_annonces": len(df),
        "fichier_donnees": CSV_FILE
    })

@app.route('/annonces', methods=['GET'])
def get_annonces():
    df = load_data()
    return jsonify({
        "total": len(df),
        "annonces": df.to_dict(orient='records')
    })

@app.route('/annonces/<int:index>', methods=['GET'])
def get_annonce(index):
    df = load_data()
    try:
        annonce = df.iloc[index].to_dict()
        return jsonify(annonce)
    except IndexError:
        return jsonify({"error": f"Annonce avec l'index {index} non trouvée"}), 404

@app.route('/stats', methods=['GET'])
def get_stats():
    df = load_data()
    
    if len(df) == 0:
        return jsonify({"message": "Aucune donnée disponible", "total": 0})
    
    # Calculer le prix moyen si possible
    prix_moyen = "N/A"
    if 'price' in df.columns:
        try:
            # Convertir en numérique pour la moyenne
            prix_numerique = pd.to_numeric(df['price'], errors='coerce')
            if not prix_numerique.isna().all():
                prix_moyen = f"{prix_numerique.mean():,.0f} DT"
        except:
            pass
    
    stats = {
        "total_annonces": len(df),
        "par_type": df['property_type'].value_counts().to_dict(),
        "par_localisation": df['location'].value_counts().head(10).to_dict(),
        "prix_moyen": prix_moyen,
        "date_derniere_maj": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    return jsonify(stats)

@app.route('/scrape', methods=['POST'])
def scrape():
    """
    Endpoint to trigger a new scraping session.
    """
    try:
        # Ajouter le chemin pour importer le scraper
        import sys
        sys.path.append(BASE_DIR)
        from scraper.scraper import scrape_all_pages, save_to_postgres
        
        # URL de base
        base_url = "http://www.tunisie-annonce.com/AnnoncesImmobilier.asp?rech_cod_rub=101&rech_cod_typ=10102"
        
        # Lancer le scraping (limité à 5 pages pour le test)
        listings_data = scrape_all_pages(base_url, max_pages=5)
        
        # Sauvegarder dans PostgreSQL
        save_to_postgres(listings_data)
        
        # Mettre à jour le CSV
        df = pd.DataFrame(listings_data)
        df.to_csv(CSV_FILE, index=False)
        
        return jsonify({
            "message": "Scraping terminé avec succès",
            "status": "completed",
            "nombre_annonces": len(listings_data),
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            "message": f"Erreur lors du scraping: {str(e)}",
            "status": "error",
            "timestamp": datetime.now().isoformat()
        }), 500

if __name__ == '__main__':
    print(f"🚀 API démarrée sur http://127.0.0.1:5000")
    print(f"📊 Fichier de données : {CSV_FILE}")
    print(f"📝 Endpoints disponibles :")
    print(f"   - GET  /")
    print(f"   - GET  /annonces")
    print(f"   - GET  /annonces/<index>")
    print(f"   - GET  /stats")
    print(f"   - POST /scrape")
    app.run(debug=True)