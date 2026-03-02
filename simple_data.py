import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_simple_data():
    # 1. Configuration des Dates
    # On utilise la date demandée comme base (17 Mars 2025)
    base_date = datetime(2025, 3, 17)
    
    # Génération des prix sur 2 jours pour couvrir l'horizon
    HORIZON_GEN = 2880 
    prices = pd.DataFrame({
        "Timestamp": [base_date + timedelta(minutes=i) for i in range(HORIZON_GEN)],
        "Elec_Price": [50 + 20 * np.sin(i/60) for i in range(HORIZON_GEN)], # Prix fictifs
        "Gas_Price": 72
    })
    prices.to_csv("simple_prices.csv", index=False)
    
    # 2. Configuration des Horaires Spécifiques
    # Analyse de votre demande :
    # Slot 1: 01:45 -> 04:30 (Durée = 2h45 = 165 min)
    # Slot 2: 04:00 -> 06:45 (Arrivée à 01:45 + 2h15 = 135 min)
    # Conclusion : Durée fixe de 165 min, Intervalle d'arrivée de 135 min.
    
    duration_min = 165
    interval_min = 136 # 135 min
    
    # Premier créneau à 01:45
    start_hour = 1
    start_minute = 45
    first_arrival = base_date + timedelta(hours=start_hour, minutes=start_minute)
    
    trucks = []
    
    # Séquence des Offtakers : Line 1 -> Line 2 -> Line 1 ...
    offtaker_sequence = [1, 2] # Line 1, Line 2
    
    # On génère les 6 créneaux demandés (et on peut continuer la boucle si besoin)
    num_trucks = 6
    
    print(f"--- Génération du Planning Spécifique ---")
    
    for i in range(num_trucks):
        # Calcul des temps
        arrival = first_arrival + timedelta(minutes=i * interval_min)
        departure = arrival + timedelta(minutes=duration_min)
        
        # Attribution de l'Offtaker
        offtaker_id = offtaker_sequence[i % 2]
        
        trucks.append({
            "TruckID": f"T{i+1}",
            "Arrival_Time": arrival,
            "Departure_Time": departure,
            "Offtaker": offtaker_id,
            "Energy_Required": 56.5
        })
        
        # Log pour vérification
        print(f"T{i+1} (Offtaker {offtaker_id}): {arrival.strftime('%H:%M:%S')} -> {departure.strftime('%H:%M:%S')}")

    # Sauvegarde
    pd.DataFrame(trucks).to_csv("simple_trucks.csv", index=False)
    print("\nFichier simple_trucks.csv généré avec succès.")

if __name__ == "__main__":
    generate_simple_data()