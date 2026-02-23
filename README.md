# Projet d'Extraction et d'Analyse des Annonces Immobilières Tunisiennes

## 📋 Description du Projet

Ce projet a été développé dans le cadre d'un stage pour automatiser la collecte et l'analyse des annonces immobilières publiées sur le site Tunisie Annonce. Il permet d'extraire automatiquement les données des annonces, de les stocker dans une base de données PostgreSQL, et de les exposer via une API REST pour enfin les visualiser dans un dashboard interactif.

L'objectif principal est de faciliter l'analyse du marché immobilier tunisien en centralisant les données et en offrant des outils d'analyse visuelle.

## 🎯 Objectifs du Projet

- **Automatisation** : Remplacer la collecte manuelle des annonces par un processus automatisé
- **Centralisation** : Stocker toutes les annonces dans une base de données structurée
- **Accessibilité** : Exposer les données via une API pour permettre leur réutilisation
- **Visualisation** : Créer un dashboard interactif pour analyser les tendances du marché

## 🏗️ Architecture du Projet
tunisia-annonce-scraper/
│
├── scraper/ # Module de scraping
│ └── scraper.py # Script principal d'extraction des données
│
├── api/ # API Flask
│ └── app.py # Application Flask avec les endpoints REST
│
├── dashboard.py # Dashboard Dash (à la racine)
│
├── requirements.txt # Dépendances du projet
├── tunisie_annonce.csv # Fichier CSV généré (data)
└── README.md # Documentation du projet


## ✨ Fonctionnalités Principales

### 1. Module de Scraping (`scraper/scraper.py`)
- Extraction automatique des annonces immobilières
- Navigation à travers toutes les pages de résultats
- Collecte des informations suivantes :
  - Titre de l'annonce
  - Prix du bien
  - Type de propriété (appartement, villa, duplex, etc.)
  - Localisation (gouvernorat, délégation, localité)
  - Date de publication
  - Lien vers l'annonce originale
- Gestion des erreurs et timeouts
- Pause automatique entre les requêtes pour respecter le serveur

### 2. Base de Données PostgreSQL
- Table `annonces` avec structure optimisée
- Contrainte d'unicité sur le lien pour éviter les doublons
- Stockage structuré pour des requêtes analytiques

### 3. API REST Flask (`api/app.py`)
Expose les données via plusieurs endpoints :

| Endpoint | Méthode | Description |
|----------|---------|-------------|
| `/` | GET | Page d'accueil de l'API |
| `/annonces` | GET | Récupère toutes les annonces |
| `/annonces/<index>` | GET | Récupère une annonce par son index |
| `/stats` | GET | Statistiques globales sur les annonces |
| `/scrape` | POST | Déclenche une nouvelle session de scraping |

### 4. Dashboard Interactif (`dashboard.py`)
Interface utilisateur développée avec Dash et Plotly :

- **Filtres interactifs** : Sélection par localisation et type de bien
- **Bouton d'actualisation** : Met à jour les données en temps réel
- **Statistiques en temps réel** :
  - Nombre total d'annonces
  - Prix moyen
  - Type de bien le plus fréquent
  - Localisation la plus représentée
- **Graphiques dynamiques** :
  - Distribution des prix (histogramme)
  - Répartition par type de bien (camembert)
  - Prix par localisation (boîtes à moustaches)
  - Types de biens par localisation (diagramme en barres empilées)

## 🛠️ Technologies Utilisées

| Technologie | Version | Utilisation |
|-------------|---------|-------------|
| Python | 3.9+ | Langage principal |
| BeautifulSoup4 | 4.12+ | Parsing HTML |
| Requests | 2.31+ | Requêtes HTTP |
| Flask | 3.0+ | API REST |
| Dash | 2.14+ | Dashboard interactif |
| Plotly | 5.18+ | Visualisations |
| Pandas | 2.1+ | Manipulation des données |
| PostgreSQL | 15+ | Base de données |
| psycopg2 | 2.9+ | Connexion PostgreSQL |
