import pandas as pd
import numpy as np
import os
from datetime import datetime, timedelta
import io
import sys

# Add database montel dir to access extractor
montel_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "database montel")
sys.path.append(montel_dir)
from montel_data_extractor import extract_montel_prices
# ---------------------------------------------------------
# Helper function to create the dummy input file you provided
# ---------------------------------------------------------
def create_dummy_input_file():
    csv_data = """PickUpSlotID,Start Time,End Time,Drop-Off Trailer,Pick-Up Trailer,State,Offtaker
0,22/12/2025 02:45,22/12/2025 04:15,type 1,type 2,,Virya Energy NV
1,22/12/2025 05:00,22/12/2025 06:30,,,,
2,22/12/2025 07:15,22/12/2025 08:45,type 3,type 1,,Virya Energy NV
3,22/12/2025 09:30,22/12/2025 11:00,,,,
4,22/12/2025 11:45,22/12/2025 13:15,,type 3,,Virya Energy NV
5,22/12/2025 14:00,22/12/2025 15:30,,,,
6,22/12/2025 16:15,22/12/2025 17:45,,,,
7,22/12/2025 18:30,22/12/2025 20:00,type 1,,,Messer Belgium NV
8,22/12/2025 20:45,22/12/2025 22:15,,,,
9,22/12/2025 23:00,23/12/2025 00:30,type 2,type 1,,Messer Belgium NV
10,23/12/2025 01:15,23/12/2025 02:45,,,,
11,23/12/2025 03:30,23/12/2025 05:00,,,,
12,23/12/2025 05:45,23/12/2025 07:15,,,,
13,23/12/2025 08:00,23/12/2025 09:30,,type 2,,Messer Belgium NV"""
    
    # Save this to a file so pandas can read it normally
    with open("input_planning.csv", "w") as f:
        f.write(csv_data)
    print("-> input_planning.csv created based on your example.")

# ---------------------------------------------------------
# Main Logic
# ---------------------------------------------------------
def generate_planning_from_csv():
    # 1. Load Data
    try:
        # Prevent using old allocations with new raw data
        if os.path.exists("allocated_trucks.csv"):
            os.remove("allocated_trucks.csv")
            print("-> Deleted old allocated_trucks.csv to ensure fresh synchronization.")
            
        df = pd.read_csv("input_planning.csv")
    except FileNotFoundError:
        print("Error: input_planning.csv not found. Creating it now...")
        create_dummy_input_file()
        df = pd.read_csv("input_planning.csv")

    # 2. Preprocessing Dates
    # Using dayfirst=True because your format is DD/MM/YYYY
    df['Start Time'] = pd.to_datetime(df['Start Time'], dayfirst=True)
    df['End Time'] = pd.to_datetime(df['End Time'], dayfirst=True)
    
    # Ensure data is sorted by time to make logic works
    df = df.sort_values(by='Start Time')

    loading_sessions = []
    
    print(f"--- Processing Input CSV ---")

    # 3. Identify Loading Sessions per Offtaker
    # We iterate through each unique Offtaker separately
    unique_offtakers = df['Offtaker'].dropna().unique()

    for offtaker in unique_offtakers:
        # Filter for this offtaker and make a copy to avoid SettingWithCopy warnings
        offtaker_df = df[df['Offtaker'] == offtaker].copy()
        
        # Iterate through rows to find Drop-Offs
        for idx, row in offtaker_df.iterrows():
            drop_trailer = row['Drop-Off Trailer']
            
            # Check if this row has a drop-off (not NaN and not empty)
            if pd.notna(drop_trailer) and str(drop_trailer).strip() != "":
                
                # LOGIC:
                # Start of loading = End Time of the Drop-Off slot + 15 minutes
                load_start = row['End Time'] + timedelta(minutes=15)
                
                # Find the NEXT Pick-Up for this specific trailer type
                # We look at rows *after* the current one (chronologically)
                future_rows = offtaker_df[offtaker_df['Start Time'] >= row['End Time']]
                
                # Find the first row where Pick-Up Trailer matches the Drop-Off Trailer
                match = future_rows[future_rows['Pick-Up Trailer'] == drop_trailer]
                
                if not match.empty:
                    # Take the first match
                    pickup_row = match.iloc[0]
                    
                    # End of loading = Start Time of the Pick-Up slot
                    load_end = pickup_row['Start Time']
                    
                    # Create the session entry
                    loading_sessions.append({
                        "TruckID": f"Load_{len(loading_sessions)+1}", # Generic ID
                        "Arrival_Time": load_start,
                        "Departure_Time": load_end,
                        "Offtaker": offtaker,
                        "Energy_Required": 56.5, # Fixed as per previous script
                        "Trailer_Type": drop_trailer
                    })
                    
                    print(f"Matched {offtaker}: {drop_trailer} | Loading: {load_start} -> {load_end}")
                else:
                    print(f"Warning: No matching pick-up found for {drop_trailer} dropped by {offtaker} at {load_start}")

    # Create the DataFrame for trucks
    trucks_df = pd.DataFrame(loading_sessions)
    
    # Sort by arrival time for cleanliness
    if not trucks_df.empty:
        trucks_df = trucks_df.sort_values(by="Arrival_Time")
        trucks_df.to_csv("simple_trucks.csv", index=False)
        print(f"\n-> simple_trucks.csv generated with {len(trucks_df)} loading sessions.")
    else:
        print("\n-> No loading sessions found. Check input logic.")
        return

    # ---------------------------------------------------------
    # 4. Generate Market Prices (Fetching from Montel Database)
    # ---------------------------------------------------------
    print(f"--- Fetching Market Prices from Montel ---")
    
    # Determine the time horizon based on the trucking data
    min_date = trucks_df['Arrival_Time'].min()
    max_date = trucks_df['Departure_Time'].max()
    
    # Add a buffer (start 2 hours before, end 2 hours after)
    start_gen = min_date.replace(minute=0, second=0, microsecond=0) - timedelta(hours=2)
    end_gen = max_date.replace(minute=0, second=0, microsecond=0) + timedelta(hours=2)
    
    # Calculate total minutes needed 
    total_minutes = max(2880, int((end_gen - start_gen).total_seconds() / 60))
    
    # Launch datetime is assumed to be slightly before optimization start
    launch_dt = start_gen - timedelta(hours=1)
    
    prices = extract_montel_prices(
        launch_datetime=launch_dt,
        optimization_start=start_gen,
        horizon_minutes=total_minutes,
        output_path="simple_prices.csv"
    )
    
    print(f"-> simple_prices.csv successfully generated from database starting at {start_gen} ({total_minutes} minutes)")

if __name__ == "__main__":
    # Create the input file first (so the script is standalone)
    #create_dummy_input_file()
    
    # Run the processing
    generate_planning_from_csv()
    
    print("\n" + "="*50)
    print("STEP COMPLETE: simple_trucks.csv and simple_prices.csv created.")
    print("NEXT STEP: Run 'python main_runner.py' to process the full pipeline.")
    print("="*50)