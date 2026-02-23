import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
from dash import Dash, html, dcc, Input, Output, callback
import dash
import numpy as np
from datetime import datetime

# ============================================
# INITIALISATION DE L'APPLICATION
# ============================================
app = Dash(__name__, title="AnalysImmo Tunisie")

# Configuration API
API_BASE_URL = "http://localhost:5000"

# ============================================
# FONCTIONS DE RÉCUPÉRATION DES DONNÉES
# ============================================
def fetch_data():
    """Récupère les données depuis l'API Flask"""
    try:
        response = requests.get(f"{API_BASE_URL}/annonces", timeout=10)
        response.raise_for_status()
        data = response.json()
        if data and 'annonces' in data:
            df = pd.DataFrame(data['annonces'])
            print(f"✅ Données récupérées: {len(df)} annonces")
            return df
        return pd.DataFrame()
    except Exception as e:
        print(f"❌ Erreur de récupération: {e}")
        return pd.DataFrame()

def preprocess_data(df):
    """Nettoie et prépare les données pour la visualisation"""
    if df.empty:
        return df
    
    # Nettoyage du prix
    if 'price' in df.columns:
        df['price_clean'] = (
            df['price']
            .astype(str)
            .str.replace(r'[^\d]', '', regex=True)
            .pipe(pd.to_numeric, errors='coerce')
        )
        df['price_display'] = df['price_clean'].apply(
            lambda x: f"{x:,.0f} DT" if pd.notna(x) else "N/A"
        )
    
    # Traitement des dates
    if 'publication_date' in df.columns:
        df['date_clean'] = pd.to_datetime(
            df['publication_date'],
            dayfirst=True,
            errors='coerce'
        )
        df['mois'] = df['date_clean'].dt.strftime('%B %Y')
        df['annee'] = df['date_clean'].dt.year
    
    # Suppression des outliers extrêmes
    if 'price_clean' in df.columns and not df.empty:
        Q1 = df['price_clean'].quantile(0.25)
        Q3 = df['price_clean'].quantile(0.75)
        IQR = Q3 - Q1
        df = df[
            (df['price_clean'] >= Q1 - 1.5 * IQR) & 
            (df['price_clean'] <= Q3 + 1.5 * IQR)
        ]
    
    return df

# Chargement initial des données
df = preprocess_data(fetch_data())

# ============================================
# FONCTIONS POUR LES OPTIONS DES FILTRES
# ============================================
def get_location_options(df):
    """Options de localisation"""
    if df.empty or 'location' not in df.columns:
        return [{'label': '🌍 Toutes les régions', 'value': 'all'}]
    
    locations = df['location'].dropna().unique()
    sorted_locs = sorted(locations)
    options = [{'label': '🌍 Toutes les régions', 'value': 'all'}]
    options.extend([{'label': f"📍 {loc}", 'value': loc} for loc in sorted_locs])
    return options

def get_property_type_options(df):
    """Options de type de bien"""
    if df.empty or 'property_type' not in df.columns:
        return [{'label': '🏠 Tous les types', 'value': 'all'}]
    
    types = df['property_type'].dropna().unique()
    sorted_types = sorted(types)
    type_icons = {
        'Appartement': '🏢',
        'Villa': '🏡',
        'Duplex': '🏠',
        'Magasin': '🏪',
        'Terrain': '🌳',
        'Bureau': '🏢'
    }
    options = [{'label': '🏠 Tous les types', 'value': 'all'}]
    for t in sorted_types:
        icon = type_icons.get(t, '🏠')
        options.append({'label': f"{icon} {t}", 'value': t})
    return options

def get_price_range_options(df):
    """Options de fourchette de prix"""
    if df.empty or 'price_clean' not in df.columns:
        return [{'label': '💰 Tous les prix', 'value': 'all'}]
    
    return [
        {'label': '💰 Tous les prix', 'value': 'all'},
        {'label': '💵 Moins de 200k DT', 'value': 'low'},
        {'label': '💶 200k - 400k DT', 'value': 'medium'},
        {'label': '💷 400k - 600k DT', 'value': 'high'},
        {'label': '💎 Plus de 600k DT', 'value': 'premium'}
    ]

# ============================================
# LAYOUT DE L'APPLICATION
# ============================================
app.layout = html.Div([
    # Style CSS personnalisé
    html.Div(style={
        'fontFamily': '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
        'backgroundColor': '#f5f7fa',
        'minHeight': '100vh',
        'padding': '20px'
    }, children=[
        
        # ========== EN-TÊTE ==========
        html.Div([
            html.Div([
                html.H1("📊 AnalysImmo Tunisie", 
                       style={
                           'color': '#1e293b',
                           'fontSize': '42px',
                           'fontWeight': '600',
                           'margin': '0',
                           'letterSpacing': '-0.5px'
                       }),
                html.P("Tableau de bord intelligent des annonces immobilières",
                      style={
                          'color': '#64748b',
                          'fontSize': '18px',
                          'margin': '5px 0 0 0'
                      }),
            ], style={'textAlign': 'center', 'padding': '30px 0'}),
            
            # Message d'erreur
            html.Div(id='error-message', 
                    style={'textAlign': 'center', 'fontWeight': '500', 'padding': '10px'}),
        ]),
        
        # ========== FILTRES AVANCÉS ==========
        html.Div([
            html.Div([
                html.Div("🔍 Filtres d'analyse", style={
                    'fontSize': '20px',
                    'fontWeight': '600',
                    'color': '#1e293b',
                    'marginBottom': '20px'
                }),
                
                # Première ligne de filtres
                html.Div([
                    html.Div([
                        html.Label("📍 Localisation", 
                                 style={'fontWeight': '600', 'color': '#475569'}),
                        dcc.Dropdown(
                            id='location-filter',
                            options=get_location_options(df),
                            value='all',
                            clearable=False,
                            style={'marginTop': '5px'}
                        )
                    ], style={'width': '30%', 'display': 'inline-block', 'padding': '0 10px'}),
                    
                    html.Div([
                        html.Label("🏷️ Type de bien", 
                                 style={'fontWeight': '600', 'color': '#475569'}),
                        dcc.Dropdown(
                            id='property-type-filter',
                            options=get_property_type_options(df),
                            value='all',
                            clearable=False,
                            style={'marginTop': '5px'}
                        )
                    ], style={'width': '30%', 'display': 'inline-block', 'padding': '0 10px'}),
                    
                    html.Div([
                        html.Label("💰 Fourchette de prix", 
                                 style={'fontWeight': '600', 'color': '#475569'}),
                        dcc.Dropdown(
                            id='price-range-filter',
                            options=get_price_range_options(df),
                            value='all',
                            clearable=False,
                            style={'marginTop': '5px'}
                        )
                    ], style={'width': '30%', 'display': 'inline-block', 'padding': '0 10px'}),
                ]),
                
                # Deuxième ligne de filtres
                html.Div([
                    html.Div([
                        html.Label("📅 Période", 
                                 style={'fontWeight': '600', 'color': '#475569'}),
                        dcc.Dropdown(
                            id='period-filter',
                            options=[
                                {'label': '📆 Toutes les dates', 'value': 'all'},
                                {'label': '📅 Cette année', 'value': '2026'},
                                {'label': '📅 Année 2025', 'value': '2025'},
                                {'label': '📅 Année 2024', 'value': '2024'},
                            ],
                            value='all',
                            clearable=False,
                            style={'marginTop': '5px'}
                        )
                    ], style={'width': '30%', 'display': 'inline-block', 'padding': '0 10px'}),
                    
                    html.Div([
                        html.Label("📊 Tri", 
                                 style={'fontWeight': '600', 'color': '#475569'}),
                        dcc.Dropdown(
                            id='sort-filter',
                            options=[
                                {'label': '🔄 Par défaut', 'value': 'default'},
                                {'label': '💰 Prix croissant', 'value': 'price_asc'},
                                {'label': '💰 Prix décroissant', 'value': 'price_desc'},
                                {'label': '📅 Plus récentes', 'value': 'date_desc'},
                                {'label': '📅 Plus anciennes', 'value': 'date_asc'},
                            ],
                            value='default',
                            clearable=False,
                            style={'marginTop': '5px'}
                        )
                    ], style={'width': '30%', 'display': 'inline-block', 'padding': '0 10px'}),
                    
                    html.Div([
                        html.Label("🔄 Action", style={'fontWeight': '600', 'color': '#475569'}),
                        html.Button(
                            "🔄 Actualiser les données",
                            id='refresh-button',
                            style={
                                'width': '100%',
                                'marginTop': '5px',
                                'padding': '10px',
                                'backgroundColor': '#3b82f6',
                                'color': 'white',
                                'border': 'none',
                                'borderRadius': '8px',
                                'fontWeight': '600',
                                'cursor': 'pointer',
                                'fontSize': '14px'
                            }
                        )
                    ], style={'width': '30%', 'display': 'inline-block', 'padding': '0 10px'})
                ], style={'marginTop': '20px'})
            ], style={
                'backgroundColor': 'white',
                'padding': '25px',
                'borderRadius': '16px',
                'boxShadow': '0 4px 6px rgba(0,0,0,0.05)',
                'marginBottom': '25px'
            })
        ]),
        
        # ========== KPI CARDS ==========
        html.Div([
            html.Div([
                html.Div("📊", style={'fontSize': '32px'}),
                html.Div("Annonces", style={'color': '#64748b', 'marginTop': '5px'}),
                html.Div(id='kpi-total', children="0", 
                        style={'fontSize': '32px', 'fontWeight': '700', 'color': '#1e293b'})
            ], style={
                'backgroundColor': 'white',
                'padding': '20px',
                'borderRadius': '16px',
                'boxShadow': '0 4px 6px rgba(0,0,0,0.05)',
                'textAlign': 'center',
                'width': '22%',
                'display': 'inline-block',
                'margin': '0 1%'
            }),
            
            html.Div([
                html.Div("💰", style={'fontSize': '32px'}),
                html.Div("Prix moyen", style={'color': '#64748b', 'marginTop': '5px'}),
                html.Div(id='kpi-prix-moyen', children="N/A", 
                        style={'fontSize': '32px', 'fontWeight': '700', 'color': '#1e293b'})
            ], style={
                'backgroundColor': 'white',
                'padding': '20px',
                'borderRadius': '16px',
                'boxShadow': '0 4px 6px rgba(0,0,0,0.05)',
                'textAlign': 'center',
                'width': '22%',
                'display': 'inline-block',
                'margin': '0 1%'
            }),
            
            html.Div([
                html.Div("🏠", style={'fontSize': '32px'}),
                html.Div("Type principal", style={'color': '#64748b', 'marginTop': '5px'}),
                html.Div(id='kpi-type-principal', children="N/A", 
                        style={'fontSize': '20px', 'fontWeight': '700', 'color': '#1e293b'})
            ], style={
                'backgroundColor': 'white',
                'padding': '20px',
                'borderRadius': '16px',
                'boxShadow': '0 4px 6px rgba(0,0,0,0.05)',
                'textAlign': 'center',
                'width': '22%',
                'display': 'inline-block',
                'margin': '0 1%'
            }),
            
            html.Div([
                html.Div("📍", style={'fontSize': '32px'}),
                html.Div("Localisation top", style={'color': '#64748b', 'marginTop': '5px'}),
                html.Div(id='kpi-location-top', children="N/A", 
                        style={'fontSize': '20px', 'fontWeight': '700', 'color': '#1e293b'})
            ], style={
                'backgroundColor': 'white',
                'padding': '20px',
                'borderRadius': '16px',
                'boxShadow': '0 4px 6px rgba(0,0,0,0.05)',
                'textAlign': 'center',
                'width': '22%',
                'display': 'inline-block',
                'margin': '0 1%'
            })
        ], style={'marginBottom': '25px'}),
        
        # ========== GRAPHIQUES PRINCIPAUX ==========
        html.Div([
            # Graphique 1: Distribution des prix
            html.Div([
                html.H3("📈 Distribution des prix", 
                       style={'color': '#1e293b', 'marginBottom': '15px', 'fontSize': '20px'}),
                dcc.Graph(id='chart-distribution-prix')
            ], style={
                'backgroundColor': 'white',
                'padding': '20px',
                'borderRadius': '16px',
                'boxShadow': '0 4px 6px rgba(0,0,0,0.05)',
                'width': '48%',
                'display': 'inline-block',
                'marginRight': '2%'
            }),
            
            # Graphique 2: Répartition par type
            html.Div([
                html.H3("🥧 Types de biens", 
                       style={'color': '#1e293b', 'marginBottom': '15px', 'fontSize': '20px'}),
                dcc.Graph(id='chart-types-biens')
            ], style={
                'backgroundColor': 'white',
                'padding': '20px',
                'borderRadius': '16px',
                'boxShadow': '0 4px 6px rgba(0,0,0,0.05)',
                'width': '48%',
                'display': 'inline-block'
            })
        ], style={'marginBottom': '25px'}),
        
        # ========== GRAPHIQUES SECONDAIRES ==========
        html.Div([
            # Graphique 3: Prix par localisation
            html.Div([
                html.H3("📊 Prix par localisation (Top 10)", 
                       style={'color': '#1e293b', 'marginBottom': '15px', 'fontSize': '20px'}),
                dcc.Graph(id='chart-prix-localisation')
            ], style={
                'backgroundColor': 'white',
                'padding': '20px',
                'borderRadius': '16px',
                'boxShadow': '0 4px 6px rgba(0,0,0,0.05)',
                'width': '48%',
                'display': 'inline-block',
                'marginRight': '2%'
            }),
            
            # Graphique 4: Évolution temporelle
            html.Div([
                html.H3("📅 Évolution mensuelle", 
                       style={'color': '#1e293b', 'marginBottom': '15px', 'fontSize': '20px'}),
                dcc.Graph(id='chart-evolution-temporelle')
            ], style={
                'backgroundColor': 'white',
                'padding': '20px',
                'borderRadius': '16px',
                'boxShadow': '0 4px 6px rgba(0,0,0,0.05)',
                'width': '48%',
                'display': 'inline-block'
            })
        ], style={'marginBottom': '25px'}),
        
        # ========== TABLEAU DES DONNÉES ==========
        html.Div([
            html.H3("📋 Aperçu des annonces récentes", 
                   style={'color': '#1e293b', 'marginBottom': '15px', 'fontSize': '20px'}),
            html.Div(id='tableau-annonces')
        ], style={
            'backgroundColor': 'white',
            'padding': '20px',
            'borderRadius': '16px',
            'boxShadow': '0 4px 6px rgba(0,0,0,0.05)'
        }),
        
        # Stockage des données
        dcc.Store(id='data-store', data=df.to_dict('records') if not df.empty else [])
    ])
])

# ============================================
# CALLBACKS
# ============================================

@callback(
    Output('data-store', 'data'),
    Output('error-message', 'children'),
    Input('refresh-button', 'n_clicks'),
    prevent_initial_call=True
)
def refresh_data(n_clicks):
    """Actualise les données depuis l'API"""
    new_df = fetch_data()
    processed_df = preprocess_data(new_df)
    if processed_df.empty:
        return [], html.Div(
            "⚠️ Aucune donnée disponible. Veuillez lancer le scraping d'abord.",
            style={'color': '#dc2626', 'backgroundColor': '#fee2e2', 'padding': '10px', 'borderRadius': '8px'}
        )
    return processed_df.to_dict('records'), ""

def apply_filters(df, location, property_type, price_range, period, sort):
    """Applique tous les filtres au DataFrame"""
    if df.empty:
        return df
    
    filtered_df = df.copy()
    
    # Filtre localisation
    if location != 'all' and 'location' in filtered_df.columns:
        filtered_df = filtered_df[filtered_df['location'] == location]
    
    # Filtre type de bien
    if property_type != 'all' and 'property_type' in filtered_df.columns:
        filtered_df = filtered_df[filtered_df['property_type'] == property_type]
    
    # Filtre fourchette de prix
    if price_range != 'all' and 'price_clean' in filtered_df.columns:
        if price_range == 'low':
            filtered_df = filtered_df[filtered_df['price_clean'] < 200000]
        elif price_range == 'medium':
            filtered_df = filtered_df[(filtered_df['price_clean'] >= 200000) & (filtered_df['price_clean'] < 400000)]
        elif price_range == 'high':
            filtered_df = filtered_df[(filtered_df['price_clean'] >= 400000) & (filtered_df['price_clean'] < 600000)]
        elif price_range == 'premium':
            filtered_df = filtered_df[filtered_df['price_clean'] >= 600000]
    
    # Filtre période
    if period != 'all' and 'annee' in filtered_df.columns:
        filtered_df = filtered_df[filtered_df['annee'].astype(str) == period]
    
    # Tri
    if sort != 'default' and not filtered_df.empty:
        if sort == 'price_asc':
            filtered_df = filtered_df.sort_values('price_clean', ascending=True)
        elif sort == 'price_desc':
            filtered_df = filtered_df.sort_values('price_clean', ascending=False)
        elif sort == 'date_desc':
            filtered_df = filtered_df.sort_values('date_clean', ascending=False)
        elif sort == 'date_asc':
            filtered_df = filtered_df.sort_values('date_clean', ascending=True)
    
    return filtered_df

@callback(
    Output('kpi-total', 'children'),
    Output('kpi-prix-moyen', 'children'),
    Output('kpi-type-principal', 'children'),
    Output('kpi-location-top', 'children'),
    Output('chart-distribution-prix', 'figure'),
    Output('chart-types-biens', 'figure'),
    Output('chart-prix-localisation', 'figure'),
    Output('chart-evolution-temporelle', 'figure'),
    Output('tableau-annonces', 'children'),
    Input('data-store', 'data'),
    Input('location-filter', 'value'),
    Input('property-type-filter', 'value'),
    Input('price-range-filter', 'value'),
    Input('period-filter', 'value'),
    Input('sort-filter', 'value')
)
def update_dashboard(data, location, property_type, price_range, period, sort):
    """Met à jour tous les composants du dashboard"""
    
    df = pd.DataFrame(data) if data else pd.DataFrame()
    
    # Appliquer les filtres
    filtered_df = apply_filters(df, location, property_type, price_range, period, sort)
    
    # Si pas de données, afficher des graphiques vides
    if filtered_df.empty:
        empty_fig = px.scatter(title="Aucune donnée").update_layout(
            xaxis={'visible': False},
            yaxis={'visible': False},
            plot_bgcolor='white',
            paper_bgcolor='white'
        )
        empty_table = html.Div("Aucune donnée disponible", style={'textAlign': 'center', 'padding': '20px'})
        return "0", "N/A", "N/A", "N/A", empty_fig, empty_fig, empty_fig, empty_fig, empty_table
    
    # === KPI ===
    total = len(filtered_df)
    
    # Prix moyen
    if 'price_clean' in filtered_df.columns and filtered_df['price_clean'].notna().any():
        prix_moyen = f"{filtered_df['price_clean'].mean():,.0f} DT"
    else:
        prix_moyen = "N/A"
    
    # Type principal
    if 'property_type' in filtered_df.columns:
        type_principal = filtered_df['property_type'].mode()[0] if not filtered_df['property_type'].mode().empty else "N/A"
    else:
        type_principal = "N/A"
    
    # Localisation top
    if 'location' in filtered_df.columns:
        location_top = filtered_df['location'].mode()[0] if not filtered_df['location'].mode().empty else "N/A"
    else:
        location_top = "N/A"
    
    # === GRAPHIQUE 1: Distribution des prix ===
    if 'price_clean' in filtered_df.columns and filtered_df['price_clean'].notna().any():
        fig1 = px.histogram(
            filtered_df, 
            x='price_clean',
            nbins=30,
            title=f"Distribution des prix ({total} annonces)",
            color_discrete_sequence=['#3b82f6'],
            labels={'price_clean': 'Prix (DT)', 'count': 'Nombre d\'annonces'}
        )
        fig1.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            showlegend=False,
            xaxis=dict(gridcolor='#e2e8f0'),
            yaxis=dict(gridcolor='#e2e8f0')
        )
    else:
        fig1 = px.scatter(title="Données de prix non disponibles")
    
    # === GRAPHIQUE 2: Types de biens ===
    if 'property_type' in filtered_df.columns:
        type_counts = filtered_df['property_type'].value_counts()
        if not type_counts.empty:
            colors = px.colors.qualitative.Set3
            fig2 = px.pie(
                values=type_counts.values,
                names=type_counts.index,
                title="Répartition par type de bien",
                color_discrete_sequence=colors,
                hole=0.3
            )
            fig2.update_layout(
                plot_bgcolor='white',
                paper_bgcolor='white'
            )
        else:
            fig2 = px.scatter(title="Données de type non disponibles")
    else:
        fig2 = px.scatter(title="Données de type non disponibles")
    
    # === GRAPHIQUE 3: Prix par localisation ===
    if all(col in filtered_df.columns for col in ['location', 'price_clean']):
        top_locations = filtered_df['location'].value_counts().nlargest(10).index
        df_loc = filtered_df[filtered_df['location'].isin(top_locations)]
        
        if not df_loc.empty:
            fig3 = px.box(
                df_loc,
                x='location',
                y='price_clean',
                title="Distribution des prix par localisation (Top 10)",
                color='location',
                labels={'price_clean': 'Prix (DT)', 'location': 'Localisation'}
            )
            fig3.update_layout(
                plot_bgcolor='white',
                paper_bgcolor='white',
                showlegend=False,
                xaxis_tickangle=-45
            )
        else:
            fig3 = px.scatter(title="Données insuffisantes pour ce graphique")
    else:
        fig3 = px.scatter(title="Données de localisation non disponibles")
    
    # === GRAPHIQUE 4: Évolution temporelle ===
    if 'mois' in filtered_df.columns and not filtered_df.empty:
        monthly_counts = filtered_df.groupby('mois').size().reset_index(name='count')
        if not monthly_counts.empty:
            fig4 = px.line(
                monthly_counts,
                x='mois',
                y='count',
                title="Évolution du nombre d'annonces",
                markers=True,
                color_discrete_sequence=['#10b981'],
                labels={'count': "Nombre d'annonces", 'mois': 'Mois'}
            )
            fig4.update_layout(
                plot_bgcolor='white',
                paper_bgcolor='white',
                xaxis_tickangle=-45
            )
        else:
            fig4 = px.scatter(title="Données temporelles insuffisantes")
    else:
        fig4 = px.scatter(title="Données temporelles non disponibles")
    
    # === TABLEAU DES ANNONCES RÉCENTES ===
    recent_df = filtered_df.head(10)
    if not recent_df.empty:
        table_rows = []
        for _, row in recent_df.iterrows():
            table_rows.append(html.Tr([
                html.Td(str(row.get('title', 'N/A'))[:50] + "..." if len(str(row.get('title', ''))) > 50 else str(row.get('title', 'N/A'))),
                html.Td(row.get('price_display', 'N/A')),
                html.Td(row.get('location', 'N/A')),
                html.Td(row.get('property_type', 'N/A')),
                html.Td(str(row.get('publication_date', 'N/A')))
            ]))
        
        table = html.Table([
            html.Thead(html.Tr([
                html.Th("Titre", style={'padding': '12px', 'textAlign': 'left', 'backgroundColor': '#f8fafc'}),
                html.Th("Prix", style={'padding': '12px', 'textAlign': 'left', 'backgroundColor': '#f8fafc'}),
                html.Th("Localisation", style={'padding': '12px', 'textAlign': 'left', 'backgroundColor': '#f8fafc'}),
                html.Th("Type", style={'padding': '12px', 'textAlign': 'left', 'backgroundColor': '#f8fafc'}),
                html.Th("Date", style={'padding': '12px', 'textAlign': 'left', 'backgroundColor': '#f8fafc'})
            ])),
            html.Tbody(table_rows)
        ], style={
            'width': '100%',
            'borderCollapse': 'collapse',
            'border': '1px solid #e2e8f0'
        })
    else:
        table = html.Div("Aucune annonce à afficher", style={'textAlign': 'center', 'padding': '20px'})
    
    return (
        str(total),
        prix_moyen,
        type_principal,
        location_top,
        fig1,
        fig2,
        fig3,
        fig4,
        table
    )

# ============================================
# LANCEMENT DE L'APPLICATION
# ============================================
if __name__ == '__main__':
    print("=" * 50)
    print("🚀 Démarrage du Dashboard AnalysImmo Tunisie")
    print("=" * 50)
    print(f"📊 Données initiales: {len(df)} annonces chargées")
    if not df.empty:
        print(f"📋 Colonnes disponibles: {', '.join(df.columns.tolist())}")
    print(f"🌐 Accès dashboard: http://127.0.0.1:8050")
    print("=" * 50)
    app.run(debug=True, port=8050)