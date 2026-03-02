import pandas as pd
import json
import numpy as np
import sys

# Load parameters to get ETA
def load_config(file_path="parameters.csv"):
    try:
        df = pd.read_csv(file_path)
        params = dict(zip(df['Parameter'], df['Value']))
        return params
    except FileNotFoundError:
        print(f"Error: {file_path} not found.")
        return {}

def calculate_metrics(input_file="cost_results.csv", output_file="dashboard_metrics.json"):
    try:
        df = pd.read_csv(input_file)
    except FileNotFoundError:
        print(f"Error: {input_file} not found.")
        return

    params = load_config()
    ETA = float(params.get('ETA', 0.59)) # Default to 0.59 if missing

    # Load truck data for mapping
    try:
        trucks_df = pd.read_csv("allocated_trucks.csv")
        prices_df = pd.read_csv("simple_prices.csv")
        base_time = pd.to_datetime(prices_df['Timestamp'].iloc[0])
    except Exception as e:
        print(f"Warning: Could not load truck simulation data ({e}).")
        trucks_df = pd.DataFrame()
        base_time = None

    # Ensure required columns exist
    required_cols = [
        'Cost_Truck_L1', 'Cost_Truck_L2', 
        'Cost_Gas_L1', 'Cost_Gas_L2', 
        'Rev_aFRR_L1', 'Rev_aFRR_L2',
        'Rev_Gas_L1', 'Rev_Gas_L2',
        'P_truck_Virya Energy NV', 'P_truck_Messer Belgium NV',
        'Alpha_Gas_L1', 'Alpha_Gas_L2',
        'P_gas_Global'
    ]
    
    # Check for missing columns
    for c in required_cols:
        if c not in df.columns:
            print(f"Warning: {c} not found in {input_file}. Treating as 0.")
            df[c] = 0.0

    # --- Energy Calculations (Trapezoidal Rule) ---
    def calc_energy_trapezoidal(series):
        p_t = series.iloc[:-1].values
        p_t_plus_1 = series.shift(-1).iloc[:-1].values
        # Energy = Avg Power * Time (1/60)
        energy_mwh = np.sum(0.5 * (p_t + p_t_plus_1) * (1/60.0))
        return energy_mwh
    
    # 1. Create series for allocated gas power
    p_gas_total = df['P_gas_Global']
    p_gas_l1 = p_gas_total * df['Alpha_Gas_L1']
    p_gas_l2 = p_gas_total * df['Alpha_Gas_L2']
    
    # 2. Calculate Energies
    e_truck_l1 = calc_energy_trapezoidal(df['P_truck_Virya Energy NV'])
    e_truck_l2 = calc_energy_trapezoidal(df['P_truck_Messer Belgium NV'])
    
    e_gas_l1 = calc_energy_trapezoidal(p_gas_l1)
    e_gas_l2 = calc_energy_trapezoidal(p_gas_l2)
    
    # 3. H2 Produced (MWh) = (Gas Energy + Truck Energy) * ETA
    # This ensures all electricity consumed (Trucks + Gas Injection) is converted to H2
    h2_l1 = (e_gas_l1 + e_truck_l1) * ETA
    h2_l2 = (e_gas_l2 + e_truck_l2) * ETA

    # --- Per-Truck Calculation ---
    truck_filling_results = []
    if not trucks_df.empty and base_time is not None:
        for _, truck in trucks_df.iterrows():
            offtaker = truck['Offtaker']
            req_energy = truck['Energy_Required']
            truck_id = truck['TruckID']
            
            # Map column
            col = f"P_truck_{offtaker}"
            if col not in df.columns:
                continue
                
            # Time window
            start_t = int((pd.to_datetime(truck['Arrival_Time']) - base_time).total_seconds() / 60)
            end_t = int((pd.to_datetime(truck['Departure_Time']) - base_time).total_seconds() / 60)
            
            # Slice results
            truck_slice = df[(df['Time'] >= start_t) & (df['Time'] < end_t)].copy()
            
            if not truck_slice.empty:
                # Use trapezoidal rule on this specific slice
                p_t = truck_slice[col].iloc[:-1].values
                p_t_plus_1 = truck_slice[col].shift(-1).iloc[:-1].values
                actual_energy = np.sum(0.5 * (p_t + p_t_plus_1) * (1/60.0))
            else:
                actual_energy = 0.0
                
            truck_filling_results.append({
                "TruckID": truck_id,
                "Offtaker": offtaker,
                "Required": req_energy,
                "Actual": actual_energy,
                "Progress": (actual_energy / req_energy * 100) if req_energy > 0 else 0
            })

    # --- Financial Sums ---
    cost_truck_l1 = df['Cost_Truck_L1'].sum()
    cost_truck_l2 = df['Cost_Truck_L2'].sum()
    cost_gas_l1 = df['Cost_Gas_L1'].sum()
    cost_gas_l2 = df['Cost_Gas_L2'].sum()
    rev_afrr_l1 = df['Rev_aFRR_L1'].sum()
    rev_afrr_l2 = df['Rev_aFRR_L2'].sum()
    rev_gas_l1 = df['Rev_Gas_L1'].sum()
    rev_gas_l2 = df['Rev_Gas_L2'].sum()
    
    # Total Objective = (Costs) - (Revenues)
    obj_l1 = (cost_truck_l1 + cost_gas_l1) - (rev_afrr_l1 + rev_gas_l1)
    obj_l2 = (cost_truck_l2 + cost_gas_l2) - (rev_afrr_l2 + rev_gas_l2)

    metrics = {
        "L1": {
            "Name": "Offtaker 1 (Bays 1 & 2)",
            "Total_Objective": obj_l1,
            "Cost": {"Truck_Filling": cost_truck_l1, "MSOL_Penalty": cost_gas_l1},
            "Revenue": {"aFRR": rev_afrr_l1, "Gas_Injection": rev_gas_l1},
            "Energy": {"Truck_Filling": e_truck_l1, "MSOL_Coverage": e_gas_l1, "H2_Produced": h2_l1}
        },
        "L2": {
            "Name": "Offtaker 2 (Bays 3 & 4)",
            "Total_Objective": obj_l2,
            "Cost": {"Truck_Filling": cost_truck_l2, "MSOL_Penalty": cost_gas_l2},
            "Revenue": {"aFRR": rev_afrr_l2, "Gas_Injection": rev_gas_l2},
            "Energy": {"Truck_Filling": e_truck_l2, "MSOL_Coverage": e_gas_l2, "H2_Produced": h2_l2}
        },
        "Plant": {
            "Name": "Plant Summary (Total)",
            "Total_Objective": obj_l1 + obj_l2,
            "Cost": {"Truck_Filling": cost_truck_l1 + cost_truck_l2, "MSOL_Penalty": cost_gas_l1 + cost_gas_l2},
            "Revenue": {"aFRR": rev_afrr_l1 + rev_afrr_l2, "Gas_Injection": rev_gas_l1 + rev_gas_l2},
            "Energy": {"Truck_Filling": e_truck_l1 + e_truck_l2, "MSOL_Coverage": e_gas_l1 + e_gas_l2, "H2_Produced": h2_l1 + h2_l2}
        },
        "Trucks": truck_filling_results
    }

    # Rounding
    def round_nested(obj):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, (dict, list)): round_nested(v)
                elif isinstance(v, float): obj[k] = round(v, 2)
        elif isinstance(obj, list):
            for i in range(len(obj)):
                if isinstance(obj[i], (dict, list)): round_nested(obj[i])
                elif isinstance(obj[i], float): obj[i] = round(obj[i], 2)
    
    round_nested(metrics)

    with open(output_file, 'w') as f:
        json.dump(metrics, f, indent=4)
    
    print(f"Metrics calculated and saved to {output_file}")

if __name__ == "__main__":
    calculate_metrics()
