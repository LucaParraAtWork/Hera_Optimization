"""
Script d'extraction des données Montel pour l'optimisation Google.

Ce script extrait les prix d'électricité et de gaz de la base de données Montel
et les formate au format attendu par l'optimisation (simple_prices.csv).

Contraintes:
- Utilise uniquement les prévisions disponibles au moment du lancement
- Interpole de 15min → 1min (électricité) par réplication
- Interpole de 1jour → 1min (gaz) par réplication
- Extrapole avec la dernière valeur si l'horizon n'est pas couvert
"""

import psycopg2
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import sys
from config import DB_CONFIG, CURVE_IDS, DEFAULT_CONFIG, GRANULARITY


def connect_db():
    """Établit une connexion à la base de données PostgreSQL Montel."""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"✗ Erreur de connexion à la base de données: {e}")
        sys.exit(1)


def get_latest_instance_for_gas(conn, curve_id, optimization_start, optimization_end):
    """
    Récupère l'instance de courbe gaz la plus récente qui couvre la période d'optimisation.
    SANS contrainte temporelle sur issue_datetime (utilise les "actuals" disponibles).
    
    Args:
        conn: Connexion PostgreSQL
        curve_id: ID de la courbe gaz
        optimization_start: Début de la période d'optimisation
        optimization_end: Fin de la période d'optimisation
        
    Returns:
        curve_instance_id de l'instance la plus récente, ou None si aucune
    """
    # Chercher les instances qui ont des points dans la période d'optimisation
    query = """
    SELECT DISTINCT ci.curve_instance_id, ci.issue_datetime
    FROM public.curve_instance ci
    JOIN public.curve_point cp ON ci.curve_instance_id = cp.curve_instance_id
    WHERE ci.curve_id = %s
      AND cp.delivery_datetime >= %s
      AND cp.delivery_datetime <= %s
    ORDER BY ci.issue_datetime DESC
    LIMIT 1;
    """
    
    cursor = conn.cursor()
    cursor.execute(query, (curve_id, optimization_start, optimization_end))
    result = cursor.fetchone()
    cursor.close()
    
    if result:
        instance_id, issue_dt = result
        print(f"✓ Instance gaz trouvée (mode Actual): ID={instance_id}, publiée le {issue_dt}")
        print(f"  ⚠️  Note: Utilisation des données actuals (pas de contrainte temporelle)")
        return instance_id
    else:
        print(f"✗ Aucune instance gaz trouvée couvrant la période d'optimisation")
        return None


def get_latest_instance_before(conn, curve_id, launch_datetime):
    """
    Récupère l'instance de courbe la plus récente publiée avant launch_datetime.
    
    Args:
        conn: Connexion PostgreSQL
        curve_id: ID de la courbe
        launch_datetime: Datetime du lancement de l'optimisation
        
    Returns:
        curve_instance_id de l'instance la plus récente, ou None si aucune
    """
    query = """
    SELECT curve_instance_id, issue_datetime
    FROM public.curve_instance
    WHERE curve_id = %s
      AND issue_datetime <= %s
    ORDER BY issue_datetime DESC
    LIMIT 1;
    """
    
    cursor = conn.cursor()
    cursor.execute(query, (curve_id, launch_datetime))
    result = cursor.fetchone()
    cursor.close()
    
    if result:
        instance_id, issue_dt = result
        print(f"✓ Instance trouvée: ID={instance_id}, publiée le {issue_dt}")
        return instance_id
    else:
        print(f"✗ Aucune instance trouvée pour curve_id={curve_id} avant {launch_datetime}")
        return None


def get_curve_points(conn, instance_id, start_datetime, end_datetime):
    """
    Récupère les points de courbe pour une instance et une période données.
    
    Args:
        conn: Connexion PostgreSQL
        instance_id: ID de l'instance de courbe
        start_datetime: Début de la période
        end_datetime: Fin de la période
        
    Returns:
        DataFrame avec colonnes: delivery_datetime, value
    """
    query = """
    SELECT delivery_datetime, value
    FROM public.curve_point
    WHERE curve_instance_id = %s
      AND delivery_datetime >= %s
      AND delivery_datetime <= %s
    ORDER BY delivery_datetime ASC;
    """
    
    df = pd.read_sql(query, conn, params=(instance_id, start_datetime, end_datetime))
    
    if df.empty:
        print(f"⚠ Aucune donnée trouvée pour l'instance {instance_id} entre {start_datetime} et {end_datetime}")
    else:
        print(f"✓ {len(df)} points de données extraits")
    
    return df


def interpolate_to_minutely(df, start_datetime, end_datetime, granularity_minutes):
    """
    Interpole des données de granularité X minutes vers 1 minute par réplication.
    
    Args:
        df: DataFrame avec colonnes delivery_datetime, value
        start_datetime: Début de la période cible
        end_datetime: Fin de la période cible
        granularity_minutes: Granularité des données sources (15 ou 1440)
        
    Returns:
        DataFrame avec une ligne par minute
    """
    # S'assurer que start/end sont timezone-aware (UTC)
    if start_datetime.tzinfo is None:
        start_datetime = start_datetime.replace(tzinfo=pd.Timestamp.now('UTC').tzinfo)
    if end_datetime.tzinfo is None:
        end_datetime = end_datetime.replace(tzinfo=pd.Timestamp.now('UTC').tzinfo)
    
    # Créer un index minutely complet
    minutely_range = pd.date_range(start=start_datetime, end=end_datetime, freq='1min')
    result_df = pd.DataFrame({'Timestamp': minutely_range})
    
    if df.empty:
        # Pas de données, on retournera NaN qui sera géré après
        result_df['value'] = np.nan
        return result_df
    
    # Convertir les timestamps en datetime si nécessaire
    df['delivery_datetime'] = pd.to_datetime(df['delivery_datetime'], utc=True)
    
    # Méthode: forward fill (réplication)
    # On va créer un mapping où chaque minute prend la valeur du bloc correspondant
    
    result_df['value'] = np.nan
    
    for idx, row in df.iterrows():
        delivery_dt = row['delivery_datetime']
        value = row['value']
        
        # Calculer la plage de ce bloc (granularity_minutes)
        block_start = delivery_dt
        block_end = delivery_dt + timedelta(minutes=granularity_minutes - 1)
        
        # Assigner la valeur à toutes les minutes de ce bloc
        mask = (result_df['Timestamp'] >= block_start) & (result_df['Timestamp'] <= block_end)
        result_df.loc[mask, 'value'] = value
    
    return result_df


def extrapolate_missing(df):
    """
    Extrapole les valeurs manquantes en utilisant la dernière valeur connue.
    
    Args:
        df: DataFrame avec colonne 'value' contenant potentiellement des NaN
        
    Returns:
        DataFrame avec NaN remplacés
    """
    # Forward fill: propage la dernière valeur connue
    df['value'] = df['value'].ffill()
    
    # Si des NaN restent au début (aucune valeur disponible), backfill
    df['value'] = df['value'].bfill()
    
    # Si toujours des NaN (pas de données du tout), mettre une valeur par défaut
    if df['value'].isna().any():
        print("⚠ Aucune donnée disponible, utilisation de valeurs par défaut (50 EUR/MWh)")
        df['value'] = df['value'].fillna(50.0)
    
    return df


def extract_montel_prices(
    launch_datetime,
    optimization_start,
    horizon_minutes=None,
    elec_curve_id=None,
    gas_curve_id=None,
    output_path=None
):
    """
    Fonction principale: extrait les prix Montel et les formate pour l'optimisation.
    
    Args:
        launch_datetime: DateTime de lancement de l'optimisation (détermine données disponibles)
        optimization_start: DateTime de début de la période d'optimisation
        horizon_minutes: Durée de l'horizon en minutes (défaut: 3500)
        elec_curve_id: ID de la courbe électricité (défaut: 8 = Forecast)
        gas_curve_id: ID de la courbe gaz (défaut: 5 = TTF BE)
        output_path: Chemin du fichier de sortie (défaut: simple_prices.csv)
        
    Returns:
        DataFrame des prix formatés
    """
    # Paramètres par défaut
    if horizon_minutes is None:
        horizon_minutes = DEFAULT_CONFIG['horizon_minutes']
    if elec_curve_id is None:
        elec_curve_id = DEFAULT_CONFIG['elec_curve_id']
    if gas_curve_id is None:
        gas_curve_id = DEFAULT_CONFIG['gas_curve_id']
    if output_path is None:
        output_path = "simple_prices.csv"
    
    # S'assurer que les datetimes sont timezone-aware (UTC)
    import pytz
    utc = pytz.UTC
    
    if launch_datetime.tzinfo is None:
        launch_datetime = utc.localize(launch_datetime)
    if optimization_start.tzinfo is None:
        optimization_start = utc.localize(optimization_start)
    
    optimization_end = optimization_start + timedelta(minutes=horizon_minutes - 1)
    
    print("="*80)
    print("EXTRACTION DES DONNÉES MONTEL POUR L'OPTIMISATION")
    print("="*80)
    print(f"Lancement: {launch_datetime}")
    print(f"Période d'optimisation: {optimization_start} → {optimization_end}")
    print(f"Horizon: {horizon_minutes} minutes ({horizon_minutes/60:.1f} heures)")
    print(f"Courbe électricité: {elec_curve_id}")
    print(f"Courbe gaz: {gas_curve_id}")
    print()
    
    # Connexion
    conn = connect_db()
    
    # --- ÉLECTRICITÉ ---
    print("📊 Extraction des prix d'électricité...")
    elec_instance_id = get_latest_instance_before(conn, elec_curve_id, launch_datetime)
    
    if elec_instance_id:
        elec_data = get_curve_points(conn, elec_instance_id, optimization_start, optimization_end)
        elec_minutely = interpolate_to_minutely(
            elec_data, 
            optimization_start, 
            optimization_end,
            GRANULARITY['electricity']
        )
        elec_minutely = extrapolate_missing(elec_minutely)
    else:
        print("⚠ Pas de données électricité disponibles, utilisation de valeur par défaut")
        minutely_range = pd.date_range(start=optimization_start, end=optimization_end, freq='1min')
        elec_minutely = pd.DataFrame({
            'Timestamp': minutely_range,
            'value': 50.0  # Valeur par défaut
        })
    
    print()
    
    # --- GAZ ---
    print("⛽ Extraction des prix de gaz...")
    # SPECIAL: Pour le gaz, pas de forecast disponible → utiliser les actuals
    # On ignore la contrainte temporelle et on prend la dernière instance disponible
    gas_instance_id = get_latest_instance_for_gas(
        conn, 
        gas_curve_id, 
        optimization_start, 
        optimization_end
    )
    
    if gas_instance_id:
        gas_data = get_curve_points(conn, gas_instance_id, optimization_start, optimization_end)
        gas_minutely = interpolate_to_minutely(
            gas_data,
            optimization_start,
            optimization_end,
            GRANULARITY['gas']
        )
        gas_minutely = extrapolate_missing(gas_minutely)
    else:
        print("⚠ Pas de données gaz disponibles, utilisation de valeur par défaut")
        minutely_range = pd.date_range(start=optimization_start, end=optimization_end, freq='1min')
        gas_minutely = pd.DataFrame({
            'Timestamp': minutely_range,
            'value': 72.0  # Valeur par défaut
        })
    
    conn.close()
    print()
    
    # --- FUSION ET FORMATAGE ---
    print("🔗 Fusion et formatage des données...")
    
    # S'assurer que les timestamps correspondent
    result_df = pd.DataFrame({
        'Timestamp': elec_minutely['Timestamp'],
        'Elec_Price': elec_minutely['value'],
        'Gas_Price': gas_minutely['value']
    })
    
    # IMPORTANT: Convertir en timezone-naive pour compatibilité avec optimisation_google.py
    # L'optimisation attend des timestamps sans timezone
    result_df['Timestamp'] = result_df['Timestamp'].dt.tz_localize(None)
    
    # Sauvegarder
    result_df.to_csv(output_path, index=False)
    
    print(f"✓ Fichier créé: {output_path}")
    print(f"  - {len(result_df)} lignes")
    print(f"  - Prix électricité: {result_df['Elec_Price'].min():.2f} - {result_df['Elec_Price'].max():.2f} EUR/MWh")
    print(f"  - Prix gaz:         {result_df['Gas_Price'].min():.2f} - {result_df['Gas_Price'].max():.2f} EUR/MWh")
    print("="*80)
    
    return result_df


def test_connection():
    """Teste la connexion à la base de données."""
    print("Test de connexion à la base de données Montel...")
    conn = connect_db()
    if conn:
        print("✓ Connexion réussie!")
        conn.close()
        return True
    return False


if __name__ == "__main__":
    # Exemple d'utilisation
    # Simulation: On est dimanche 2 février 2026 à 11h
    # On va optimiser pour la semaine suivante (lundi 3 au vendredi 7 février)
    
    launch_dt = datetime(2025, 9, 21, 8, 0, 0)        # Maintenant
    optim_start = datetime(2025, 9, 22, 0, 0, 0)      # Lundi 00h00
    horizon = 7 * 24 * 60                             # 5 jours en minutes
    
    print("EXEMPLE D'EXTRACTION")
    print(f"Scénario: On est le {launch_dt}")
    print(f"On optimise du {optim_start} pour {horizon/60/24:.0f} jours")
    print()
    
    result = extract_montel_prices(
        launch_datetime=launch_dt,
        optimization_start=optim_start,
        horizon_minutes=horizon,
        output_path="simple_prices.csv"
    )
    
    print("\nAperçu des premières lignes:")
    print(result.head(20))
