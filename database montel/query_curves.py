"""
Script rapide pour interroger les courbes disponibles dans la base de données Montel.
"""

import psycopg2
import pandas as pd

# Configuration de la connexion
DB_CONFIG = {
    'host': 'metro.proxy.rlwy.net',
    'port': 54971,
    'database': 'railway',
    'user': 'postgres',
    'password': 'VdTblDajAFbQWRLokayLqQXvbpUahpFN'
}

def connect_db():
    """Établit une connexion à la base de données PostgreSQL."""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"✗ Erreur de connexion: {e}")
        return None

def query_curves():
    """Interroge les courbes disponibles."""
    conn = connect_db()
    if not conn:
        return
    
    # Query all curves
    query = """
    SELECT 
        curve_id,
        provider,
        name,
        commodity,
        market_area,
        product,
        granularity
    FROM public.curve
    ORDER BY curve_id;
    """
    
    df = pd.read_sql(query, conn)
    print("="*80)
    print("COURBES DISPONIBLES DANS LA BASE DE DONNÉES MONTEL")
    print("="*80)
    print(df.to_string(index=False))
    print("\n")
    
    # For each curve, check date range and count
    for idx, row in df.iterrows():
        curve_id = row['curve_id']
        
        query_stats = f"""
        SELECT 
            COUNT(*) as num_instances,
            MIN(issue_datetime) as first_issue,
            MAX(issue_datetime) as last_issue
        FROM public.curve_instance
        WHERE curve_id = {curve_id};
        """
        
        stats = pd.read_sql(query_stats, conn)
        print(f"Curve {curve_id} ({row['name']}):")
        print(f"  - Instances: {stats['num_instances'].iloc[0]}")
        print(f"  - First: {stats['first_issue'].iloc[0]}")
        print(f"  - Last: {stats['last_issue'].iloc[0]}")
        print()
    
    conn.close()

if __name__ == "__main__":
    query_curves()
