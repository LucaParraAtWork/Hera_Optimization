import pandas as pd
from datetime import datetime, timedelta
import sys
from pathlib import Path
import pytz

# Add database montel to path
montel_path = Path(__file__).parent.parent / "database montel"
sys.path.insert(0, str(montel_path))

from montel_data_extractor import extract_montel_prices

def gen_data():
    # 1. GENERATE TRUCKS
    print("--- Generating Trucks ---")
    base_date = datetime(2025, 9, 22, 0, 0, 0)
    trucks = []
    
    # Flags based on image (1-indexed slot IDs)
    flags = {
        2: (1, 0), 3: (1, 0), 5: (1, 1), 8: (1, 1), 
        13: (1, 1), 18: (1, 1), 28: (1, 1), 39: (1, 1), 
        48: (1, 1), 63: (1, 1), 64: (1, 1), 71: (0, 1),
    }
    
    current_start = base_date
    for i in range(1, 75):
        arrival = current_start
        departure = arrival + timedelta(hours=1, minutes=30)
        drop_off, pick_up = flags.get(i, (0, 0))
        energy = 56.5 if (drop_off or pick_up) else 0.0
        
        trucks.append({
            "TruckID": f"Slot_{i}",
            "Arrival_Time": arrival.strftime("%Y-%m-%d %H:%M:%S"),
            "Departure_Time": departure.strftime("%Y-%m-%d %H:%M:%S"),
            "Offtaker": "Virya Energy NV",
            "Energy_Required": energy,
            "Trailer_Type": "type 1",
            "Bay_ID": ""
        })
        current_start = departure + timedelta(minutes=45)

    df_trucks = pd.DataFrame(trucks)
    df_trucks.to_csv("simple_trucks.csv", index=False)
    print(f"Generated simple_trucks.csv with {len(df_trucks)} slots.")

    # 2. GENERATE PRICES
    print("\n--- Generating Prices ---")
    launch_dt = datetime(2025, 9, 21, 8, 0, 0, tzinfo=pytz.UTC)
    optim_start = datetime(2025, 9, 22, 0, 0, 0, tzinfo=pytz.UTC)
    
    # Cover the entire 74 slots horizon
    # 74 slots * 2.25 hours = 166.5 hours = 9990 minutes
    # Let's take 10800 minutes (7.5 days)
    horizon = 10800 
    
    extract_montel_prices(
        launch_datetime=launch_dt,
        optimization_start=optim_start,
        horizon_minutes=horizon,
        output_path="simple_prices.csv"
    )

if __name__ == "__main__":
    gen_data()
