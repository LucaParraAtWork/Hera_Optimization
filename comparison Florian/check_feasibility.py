import pandas as pd
import numpy as np

def validate_scenario():
    print("=== Feasibility & Consistency Check ===")
    
    # Load Params
    try:
        pdf = pd.read_csv("parameters.csv")
        params = dict(zip(pdf['Parameter'], pdf['Value']))
    except:
        print("Error: Could not load parameters.csv")
        return

    P_MAX = params.get('P_MAX', 25.0)
    R_LIMIT = params.get('R_LIMIT', 0.86)
    
    # Load Initial States
    try:
        idf = pd.read_csv("initial_states.csv")
        init_states = dict(zip(idf['Entity'], idf['Value']))
    except:
        init_states = {"Line_1": 0.0, "Line_2": 0.0, "Gas": 0.0}

    # Load Trucks
    try:
        tdf = pd.read_csv("allocated_trucks.csv")
        tdf['Arrival_Time'] = pd.to_datetime(tdf['Arrival_Time'])
        tdf['Departure_Time'] = pd.to_datetime(tdf['Departure_Time'])
    except:
        print("Note: Using simple_trucks.csv as allocated_trucks.csv not found.")
        tdf = pd.read_csv("simple_trucks.csv")
        tdf['Arrival_Time'] = pd.to_datetime(tdf['Arrival_Time'])
        tdf['Departure_Time'] = pd.to_datetime(tdf['Departure_Time'])

    base_time = pd.Timestamp("2025-12-22 02:00:00") # Hardcoded for this session context
    
    for _, row in tdf.iterrows():
        tid = row['TruckID']
        offtaker = row.get('Offtaker', "Virya Energy NV")
        
        # Map Offtaker string to Initial State Key (Line_1 / Line_2)
        if str(offtaker).strip() == "Messer Belgium NV":
             line_key = "Line_2"
        else:
             line_key = "Line_1"

        energy = row['Energy_Required']
        
        # Duration inside horizon
        start = max(base_time, row['Arrival_Time'])
        end = row['Departure_Time']
        duration_min = (end - start).total_seconds() / 60
        
        if duration_min <= 0:
            continue
            
        print(f"\nChecking Truck: {tid} (Offtaker {offtaker})")
        print(f"  Available Time: {duration_min:.1f} mins")
        print(f"  Energy Needed: {energy:.2f} MWh")
        
        # 1. Capacity Check
        max_possible_energy = (P_MAX * duration_min) / 60
        if energy > max_possible_energy:
            print(f"  [FAIL] Energy ({energy}) > Max Capacity ({max_possible_energy:.2f}) for this duration.")
        else:
            print(f"  [OK] Capacity check passed.")

        # 2. Bi-directional Ramp Check
        # A truck starting at p_init and needing to finish at p_end=0 
        # has a 'triangular' or 'trapezoidal' max energy profile.
        p_init = init_states.get(line_key, 0.0)
        p_end = 0.0 # Must be 0 because the next minute no truck is there
        
        # Max Power profile p(t) is limited by:
        # p(t) <= p_init + R_LIMIT * t
        # p(t) <= p_end + R_LIMIT * (duration_min - t)
        # p(t) <= P_MAX
        
        # We can integrate this min(3 lines)
        t_steps = np.arange(0, duration_min + 1)
        p_max_profile = np.minimum(P_MAX, 
                           np.minimum(p_init + R_LIMIT * t_steps, 
                                      p_end + R_LIMIT * (duration_min - t_steps)))
        
        max_feasible_energy = np.trapz(p_max_profile, t_steps) / 60.0
        
        if energy > max_feasible_energy + 0.01:
            print(f"  [FAIL] Ramping Conflict!")
            print(f"         Starting at {p_init}MW and ending at {p_end}MW in {duration_min} mins")
            print(f"         allows at most {max_feasible_energy:.2f} MWh.")
            print(f"         Your target is {energy} MWh.")
        else:
            print(f"  [OK] Ramping constraints passed (Max possible: {max_feasible_energy:.2f} MWh).")

        # 3. 165 Minutes rule check (as requested by user)
        if duration_min > 165 and energy > 50:
            print(f"  [NOTE] Stay exceeds 165 mins. Usually 165 mins is sufficient for 56.5 MWh.")

if __name__ == "__main__":
    validate_scenario()
