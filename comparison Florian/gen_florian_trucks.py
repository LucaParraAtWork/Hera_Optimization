import pandas as pd
from datetime import datetime, timedelta

def gen_trucks():
    base_date = datetime(2025, 9, 22, 0, 0, 0)
    trucks = []
    
    # Flags based on image (1-indexed slot IDs)
    # format: (drop_off, pick_up)
    flags = {
        2: (1, 0),
        3: (1, 0),
        5: (1, 1),
        8: (1, 1),
        13: (1, 1),
        18: (1, 1),
        28: (1, 1),
        39: (1, 1),
        48: (1, 1),
        63: (1, 1),
        64: (1, 1),
        71: (0, 1),
    }
    
    current_start = base_date
    
    for i in range(1, 75):
        arrival = current_start
        departure = arrival + timedelta(hours=1, minutes=30)
        
        drop_off, pick_up = flags.get(i, (0, 0))
        
        # If it's a truck (has at least one flag), we add it to the CSV
        # Actually, let's add ALL slots as trucks but with 0 energy if no flags?
        # Or only slots with flags? Usually simple_trucks.csv only has active trucks.
        # Given "simple truck is the following", I'll include all to be safe but set energy=0 for empty ones.
        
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
        
        # Next slot starts 45 min after current ends
        current_start = departure + timedelta(minutes=45)

    df = pd.DataFrame(trucks)
    df.to_csv("simple_trucks.csv", index=False)
    print("Generated simple_trucks.csv with 74 slots.")

if __name__ == "__main__":
    gen_trucks()
