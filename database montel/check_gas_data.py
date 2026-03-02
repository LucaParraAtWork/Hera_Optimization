"""
Script pour vérifier TOUTES les courbes et leurs données.
"""

import psycopg2
import pandas as pd
from config import DB_CONFIG

def connect_db():
    return psycopg2.connect(**DB_CONFIG)

conn = connect_db()

print("="*80)
print("TOUTES LES COURBES DISPONIBLES")
print("="*80)

# Lister toutes les courbes
query_all = """
SELECT 
    c.curve_id,
    c.provider,
    c.name,
    c.commodity,
    c.market_area,
    c.product,
    c.granularity,
    COUNT(ci.curve_instance_id) as num_instances
FROM public.curve c
LEFT JOIN public.curve_instance ci ON c.curve_id = ci.curve_id
GROUP BY c.curve_id, c.provider, c.name, c.commodity, c.market_area, c.product, c.granularity
ORDER BY c.curve_id;
"""

all_curves = pd.read_sql(query_all, conn)
print("\n" + all_curves.to_string(index=False))

# Vérifier spécifiquement les courbes gaz
print("\n" + "="*80)
print("COURBES GAZ (commodity='gas')")
print("="*80)
gas_curves = all_curves[all_curves['commodity'] == 'gas']
if not gas_curves.empty:
    print("\n" + gas_curves.to_string(index=False))
    
    # Pour chaque courbe gaz, vérifier les instances
    for idx, row in gas_curves.iterrows():
        curve_id = row['curve_id']
        print(f"\n--- Courbe ID {curve_id}: {row['name']} ---")
        
        if row['num_instances'] > 0:
            # Vérifier la dernière instance
            query_last = f"""
            SELECT 
                ci.curve_instance_id,
                ci.issue_datetime,
                MIN(cp.delivery_datetime) as first_delivery,
                MAX(cp.delivery_datetime) as last_delivery,
                COUNT(cp.*) as num_points
            FROM public.curve_instance ci
            JOIN public.curve_point cp ON ci.curve_instance_id = cp.curve_instance_id
            WHERE ci.curve_id = {curve_id}
            GROUP BY ci.curve_instance_id, ci.issue_datetime
            ORDER BY ci.issue_datetime DESC
            LIMIT 5;
            """
            last_instances = pd.read_sql(query_last, conn)
            print("Dernières instances:")
            print(last_instances.to_string(index=False))
        else:
            print("  → Aucune instance disponible")
else:
    print("Aucune courbe gaz trouvée")

conn.close()
