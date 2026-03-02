"""
Configuration centralisée pour l'extraction des données Montel.
"""

# Configuration de connexion PostgreSQL Montel
DB_CONFIG = {
    'host': 'metro.proxy.rlwy.net',
    'port': 54971,
    'database': 'railway',
    'user': 'postgres',
    'password': 'VdTblDajAFbQWRLokayLqQXvbpUahpFN'
}

# IDs des courbes Montel
CURVE_IDS = {
    'electricity_actual': 2,      # BE Price Spot EUR/MWh EPEX 15min Actual
    'electricity_forecast': 6,    # BE Price Spot EUR/MWh 15min Forecast
    'gas': 3,                     # BE Gas Price Spot Index EUR/MWh EGSI D Actual (prev was 5)
}

# Configuration par défaut
DEFAULT_CONFIG = {
    'elec_curve_id': CURVE_IDS['electricity_forecast'],  # Par défaut: forecast
    'gas_curve_id': CURVE_IDS['gas'],
    'horizon_minutes': 3500,  # ~2.4 jours
}

# Granularités
GRANULARITY = {
    'electricity': 15,  # minutes
    'gas': 1440,        # minutes (1 jour)
}
