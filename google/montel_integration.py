"""
Wrapper pour générer les données à partir de Montel au lieu des valeurs sinusoïdales.

Ce module peut être importé et utilisé dans simple_data.py ou data_from_input.py
"""

import sys
from pathlib import Path
from datetime import datetime

# Ajouter le dossier database montel au path
montel_path = Path(__file__).parent.parent / "database montel"
sys.path.insert(0, str(montel_path))

from montel_data_extractor import extract_montel_prices


def generate_montel_prices(
    launch_datetime=None,
    optimization_start=None, 
    horizon_minutes=3500,
    output_path="simple_prices.csv"
):
    """
    Génère le fichier simple_prices.csv en utilisant les données Montel.
    
    Args:
        launch_datetime: DateTime de lancement (défaut: maintenant en UTC)
        optimization_start: DateTime de début d'optimisation (défaut: maintenant en UTC)
        horizon_minutes: Horizon en minutes (défaut: 3500)
        output_path: Chemin de sortie (défaut: simple_prices.csv)
        
    Returns:
        DataFrame des prix
    """
    if launch_datetime is None:
        import pytz
        launch_datetime = datetime.now(pytz.UTC)
    
    if optimization_start is None:
        import pytz
        optimization_start = datetime.now(pytz.UTC)
    
    print("="*80)
    print("GÉNÉRATION DES PRIX AVEC DONNÉES MONTEL")
    print("="*80)
    
    result = extract_montel_prices(
        launch_datetime=launch_datetime,
        optimization_start=optimization_start,
        horizon_minutes=horizon_minutes,
        output_path=output_path
    )
    
    return result


if __name__ == "__main__":
    # Exemple: génération pour l'optimisation de demain
    from datetime import timedelta
    import pytz
    
    now = datetime.now(pytz.UTC)
    tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    
    print(f"Génération des prix pour optimisation de demain ({tomorrow})")
    generate_montel_prices(
        launch_datetime=now,
        optimization_start=tomorrow,
        horizon_minutes=24*60,  # 24 heures
        output_path="simple_prices.csv"
    )
