import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import sys
from datetime import timedelta
from ortools.linear_solver import pywraplp

# Parameters - Loaded from CSV
def load_config(file_path="parameters.csv"):
    try:
        df = pd.read_csv(file_path)
        params = dict(zip(df['Parameter'], df['Value']))
        # Ensure parameters are present
        required = ['HORIZON', 'P_MAX', 'ETA', 'R_LIMIT', 'M_SOL', 'LAMBDA_SWITCH', 'P_FLUXYS', 'LAMBDA_BAY', 'BLOCK_SIZE', 'PI_AFRR']
        for r in required:
            if r not in params:
                print(f"Warning: Missing parameter {r} in {file_path}")
        return params
    except FileNotFoundError:
        print(f"Error: {file_path} not found.")
        sys.exit(1)

def load_initial_states(file_path="initial_states.csv"):
    """Loads starting power levels (t=-1) for Line 1, Line 2, and Global Gas."""
    init_states = {"Line_1": 0.0, "Line_2": 0.0, "Gas": 0.0}
    try:
        df = pd.read_csv(file_path)
        # Clean potential whitespace and normalize names
        df['Entity'] = df['Entity'].str.strip()
        data = dict(zip(df['Entity'], df['Value']))
        
        for key in init_states:
            if key in data:
                init_states[key] = float(data[key])
        print(f"Loaded initial states from CSV: {init_states}")
    except FileNotFoundError:
        print(f"Warning: {file_path} not found. Starting with all zeros.")
    except Exception as e:
        print(f"Warning: Could not parse {file_path} ({e}). Starting with all zeros.")
    return init_states

PARAMS = load_config()

# Accessing parameters
prices_for_horizon = pd.read_csv("simple_prices.csv")
HORIZON = len(prices_for_horizon)
print(f"Using dynamic HORIZON from simple_prices.csv: {HORIZON} minutes")
P_MAX = float(PARAMS.get('P_MAX', 25.0))
ETA = float(PARAMS.get('ETA', 0.59))
R_LIMIT = float(PARAMS.get('R_LIMIT', 0.86))
M_SOL = float(PARAMS.get('M_SOL', 5.0))
LAMBDA_SWITCH = float(PARAMS.get('LAMBDA_SWITCH', 10.0))
P_FLUXYS = float(PARAMS.get('P_FLUXYS', 25.0))
LAMBDA_BAY = float(PARAMS.get('LAMBDA_BAY', 10.0))
BLOCK_SIZE = int(PARAMS.get('BLOCK_SIZE', 240))
PI_AFRR = float(PARAMS.get('PI_AFRR', 1000))
NUM_BLOCKS = (HORIZON + BLOCK_SIZE - 1) // BLOCK_SIZE

def load_data():
    # Placeholder for data loading - ensure these files exist in your path
    # Prioritize allocated trucks (from bay_allocator.py)
    truck_file = "allocated_trucks.csv"
    try:
        prices = pd.read_csv("simple_prices.csv")
        try:
            trucks = pd.read_csv(truck_file)
            print(f"Loaded {truck_file}")
        except FileNotFoundError:
            print(f"{truck_file} not found. Falling back to simple_trucks.csv")
            trucks = pd.read_csv("simple_trucks.csv")
            print("Loaded simple_trucks.csv")
    except FileNotFoundError:
        print("Error: simple_prices.csv or truck data not found.")
        sys.exit(1)
    
    # Parse dates
    prices['Timestamp'] = pd.to_datetime(prices['Timestamp'])
    trucks['Arrival_Time'] = pd.to_datetime(trucks['Arrival_Time'])
    trucks['Departure_Time'] = pd.to_datetime(trucks['Departure_Time'])
    
    base_time = prices['Timestamp'].iloc[0]
    return prices, trucks, base_time

def solve_optimization():
    print("Initializing Model (OR-Tools): Global Gas Injection + aFRR + Switching Penalty...")
    prices, trucks, base_time = load_data()
    init_states = load_initial_states()
    
    # Calculate Simulation End Time
    sim_end_time = base_time + timedelta(minutes=HORIZON)
    print(f"Simulation Horizon: {base_time} to {sim_end_time}")
    
    # --- OR-TOOLS SOLVER INITIALIZATION ---
    # using GLOP (Google Linear Optimization Package) for continuous LP
    solver = pywraplp.Solver.CreateSolver('GLOP')
    if not solver:
        print("Could not create solver GLOP")
        return

    infinity = solver.infinity()

    # --- Sets ---
    T = range(HORIZON)
    OFFTAKER_1_NAME = "Virya Energy NV"
    OFFTAKER_2_NAME = "Messer Belgium NV"
    LINES = [OFFTAKER_1_NAME, OFFTAKER_2_NAME]
    BLOCKS = range(NUM_BLOCKS)
    
    # --- Pre-process Truck Data ---
    truck_windows = {} 
    truck_demands = [] 
    
    bay_to_line = {1: OFFTAKER_1_NAME, 3: OFFTAKER_1_NAME, 2: OFFTAKER_2_NAME, 4: OFFTAKER_2_NAME}
    
    for i in LINES:
        for t in T:
            truck_windows[(i, t)] = False
            
    for _, row in trucks.iterrows():
        # Fallback if Bay_ID is missing (e.g. if bay_allocator wasn't run)
        if 'Bay_ID' in row:
            line = bay_to_line.get(row['Bay_ID'], OFFTAKER_1_NAME)
        elif 'Offtaker' in row:
            line = row['Offtaker']
        else:
            line = OFFTAKER_1_NAME
            
        start_t = int((row['Arrival_Time'] - base_time).total_seconds() / 60)
        end_t = int((row['Departure_Time'] - base_time).total_seconds() / 60)
        
        # Validation and Warnings
        if row['Departure_Time'] <= base_time or row['Arrival_Time'] >= sim_end_time:
            print(f"Warning: Truck {row['TruckID']} is entirely outside simulation horizon. Skipping.")
            continue
            
        is_ongoing = False
        if start_t < 0:
            print(f"Ongoing Truck: {row['TruckID']} arrived at {row['Arrival_Time']}. Power {row['Energy_Required']}MW is treated as REMAINING energy from {base_time}.")
            is_ongoing = True
        elif end_t > HORIZON:
            print(f"Warning: Truck {row['TruckID']} is partially cut off by horizon. ({row['Arrival_Time']} - {row['Departure_Time']})")
            
        start_t = max(0, start_t)
        end_t = min(HORIZON - 1, end_t)
        
        if start_t >= end_t: continue
            
        duration = end_t - start_t
        if duration <= 0: continue
        
        truck_demands.append({
            "id": row['TruckID'], "line": line, "start": start_t, "end": end_t,
            "energy": row['Energy_Required'], "is_ongoing": is_ongoing
        })
        for t in range(start_t, end_t + 1):
            truck_windows[(line, t)] = True

    if not truck_demands:
        print("Warning: NO TRUCKS LOADED for optimization. Check dates and files!")
    else:
        print(f"Successfully scheduled {len(truck_demands)} trucks within horizon.")

    # --- Variables (OR-Tools) ---
    
    # 1. P_truck (per Line)
    # Replicating pulp.LpVariable.dicts logic manually for OR-Tools
    p_truck = {}
    for i in LINES:
        for t in T:
            p_truck[(i, t)] = solver.NumVar(0, infinity, f"P_truck_{i}_{t}")

    # 2. P_gas Global (Gas Injection Power)
    p_gas_global = {}
    for t in T:
        p_gas_global[t] = solver.NumVar(0, infinity, f"P_gas_Global_{t}")

    # 3. Delta diff (Stabilité Temporelle)
    delta_diff = {}
    for t in T: # Extended to HORIZON to include t=0 ramping penalty
        delta_diff[t] = solver.NumVar(0, infinity, f"Delta_diff_{t}")

    # 4. [NEW] Delta Bay Diff (Stabilité Spatiale / Switching)
    delta_bay_diff = {}
    for t in T:
        delta_bay_diff[t] = solver.NumVar(0, infinity, f"Delta_Bay_Diff_{t}")

    # 5. aFRR Capacity Reservation (par Bloc de 4h)
    p_afrr = {}
    for b in BLOCKS:
        p_afrr[b] = solver.NumVar(0, infinity, f"P_aFRR_{b}")
    
    # --- Constraints ---
    
    # Contrainte aFRR Max théorique
    for b in BLOCKS:
        solver.Add(p_afrr[b] <= P_MAX - M_SOL)

    # Initial States (t = -1)
    p_truck_L1_init = init_states["Line_1"]
    p_truck_L2_init = init_states["Line_2"]
    p_gas_init = init_states["Gas"]
    p_physical_init = p_truck_L1_init + p_truck_L2_init + p_gas_init

    for t in T:
        current_block = t // BLOCK_SIZE

        # 1. Logistics Availability
        for i in LINES:
            if not truck_windows[(i, t)]:
                solver.Add(p_truck[(i, t)] == 0)

        # Sum of Truck Power
        # Note: sum() works with OR-Tools variables in Python
        p_truck_sum = sum([p_truck[(i, t)] for i in LINES])
        
        # Physical Power
        p_physical_t = p_truck_sum + p_gas_global[t]
        
        # 2. Capacity & Security (Including aFRR)
        solver.Add(p_physical_t + p_afrr[current_block] <= P_MAX)
        
        # [REFINED] M_SOL Constraint: Allow ramping up from below M_SOL
        # If the initial state is below M_SOL, we can't reach M_SOL at t=0 due to R_LIMIT.
        # We define a 'mandatory' minimum that respects the physical ramp-up limit from init.
        # If p_physical_init < M_SOL, we allow p_physical_t to be as low as (p_physical_init - (t+1)*R_LIMIT) 
        # but effectively we just want to ensure it's not strictly >= 5 if that's impossible.
        # However, we still want it to reach M_SOL as soon as possible if it's "on".
        # For simplicity in this LP, we'll allow it to be below M_SOL for the first few minutes 
        # ONLY if the initial state + total possible ramp is still below M_SOL.
        
        effective_min = min(M_SOL, p_physical_init + (t+1)*R_LIMIT)
        solver.Add(p_physical_t >= effective_min)

        # 3. Ramping (Inertia)
        if t == 0:
            # Ramping from Initial State (t=-1)
            # Global
            solver.Add(p_physical_init - p_physical_t <= R_LIMIT)
            solver.Add(p_physical_t - p_physical_init <= R_LIMIT)
            
            # Components
            solver.Add(p_truck_L1_init - p_truck[(OFFTAKER_1_NAME, 0)] <= R_LIMIT)
            solver.Add(p_truck[(OFFTAKER_1_NAME, 0)] - p_truck_L1_init <= R_LIMIT)
            solver.Add(p_truck_L2_init - p_truck[(OFFTAKER_2_NAME, 0)] <= R_LIMIT)
            solver.Add(p_truck[(OFFTAKER_2_NAME, 0)] - p_truck_L2_init <= R_LIMIT)
            solver.Add(p_gas_init - p_gas_global[0] <= R_LIMIT)
            solver.Add(p_gas_global[0] - p_gas_init <= R_LIMIT)

            # 4. Stability (t=0 vs init)
            truck_diff_0 = p_truck_sum - (p_truck_L1_init + p_truck_L2_init)
            gas_diff_0 = p_gas_global[0] - p_gas_init
            vt_0 = truck_diff_0 - gas_diff_0
            solver.Add(delta_diff[0] >= vt_0)
            solver.Add(delta_diff[0] >= -vt_0)

        if t < HORIZON - 1:
            p_truck_sum_next = sum([p_truck[(i, t+1)] for i in LINES])
            p_physical_next = p_truck_sum_next + p_gas_global[t+1]
            
            # 3.1 Global Inertia
            solver.Add(p_physical_t - p_physical_next <= R_LIMIT)
            solver.Add(p_physical_next - p_physical_t <= R_LIMIT)
            
            # 3.2 Component Inertia
            for i in LINES:
                solver.Add(p_truck[(i, t)] - p_truck[(i, t+1)] <= R_LIMIT)
                solver.Add(p_truck[(i, t+1)] - p_truck[(i, t)] <= R_LIMIT)
                
            solver.Add(p_gas_global[t] - p_gas_global[t+1] <= R_LIMIT)
            solver.Add(p_gas_global[t+1] - p_gas_global[t] <= R_LIMIT)
            
            # 4. Stability (Temporel)
            truck_diff = p_truck_sum_next - p_truck_sum
            gas_diff = p_gas_global[t+1] - p_gas_global[t]
            vt = truck_diff - gas_diff
            solver.Add(delta_diff[t+1] >= vt)
            solver.Add(delta_diff[t+1] >= -vt)

        # [NEW] 5. Fluxys Injection Limit
        solver.Add(p_gas_global[t] <= P_FLUXYS)

        # [NEW] 6. Contrainte de Switching (Linéarisation Valeur Absolue Spatiale)
        diff_bay = p_truck[(OFFTAKER_1_NAME, t)] - p_truck[(OFFTAKER_2_NAME, t)]
        solver.Add(delta_bay_diff[t] >= diff_bay)
        solver.Add(delta_bay_diff[t] >= -diff_bay)

    # 5. Logistics Demand
    for k in truck_demands:
        terms = []
        for t in range(k['start'], k['end']):
            terms.append(0.5 * (p_truck[(k['line'], t)] + p_truck[(k['line'], t+1)]) / 60.0)
        solver.Add(sum(terms) == k['energy'])

    # --- Objective Function ---
    obj_terms = []
    
    # Cost over time
    for t in T:
        pe = prices.loc[t, 'Elec_Price']
        pg = prices.loc[t, 'Gas_Price']
        opp_cost = pe - ETA * pg
        
        for i in LINES:
            obj_terms.append(p_truck[(i, t)] * pe)
        
        obj_terms.append(p_gas_global[t] * opp_cost)
        
        # [NEW] Penalité de Switching (Cout de déséquilibre entre les lignes)
        obj_terms.append(delta_bay_diff[t] * LAMBDA_BAY)
            
    # Stability Penalty
    for t in range(HORIZON - 1):
        obj_terms.append(delta_diff[t] * LAMBDA_SWITCH)
        
    # aFRR Revenue
    for b in BLOCKS:
        obj_terms.append(-1 * p_afrr[b] * PI_AFRR)
        
    solver.Minimize(solver.Sum(obj_terms))

    # --- Solve ---
    print("Solving with aFRR + Switching constraints (OR-Tools GLOP)...")
    # Time limits in OR-Tools are set in milliseconds
    solver.SetTimeLimit(300 * 1000) 
    
    status = solver.Solve()
    
    if status == pywraplp.Solver.OPTIMAL:
        print("Status: Optimal")
    elif status == pywraplp.Solver.FEASIBLE:
        print("Status: Feasible")
    else:
        print("Status: Infeasible or Error")
        return

    # --- Results & Plotting ---
    results = []
    for t in T:
        b = t // BLOCK_SIZE
        # OR-Tools access value via .solution_value()
        afrr_val = p_afrr[b].solution_value()
        
        res = {
            "Time": t,
            "Price_Elec": prices.loc[t, 'Elec_Price'],
            "Price_Gas": prices.loc[t, 'Gas_Price'], # Ajout pour plot économique
            "P_gas_Global": p_gas_global[t].solution_value(),
            "P_aFRR_Reserved": afrr_val
        }
        
        p_trk_sum = 0
        for i in LINES:
            val = p_truck[(i, t)].solution_value()
            res[f"P_truck_{i}"] = val
            p_trk_sum += val
            
        res["P_Truck_Total"] = p_trk_sum
        res["P_Physical"] = p_trk_sum + res["P_gas_Global"]
        res["P_Total_Used_Cap"] = res["P_Physical"] + afrr_val
        
        # Récupération des valeurs
        current_p_gas = res["P_gas_Global"]
        p_physical = res["P_Physical"] # = Trucks + Gas

        # Tolérance pour éviter les erreurs d'arrondi (float)
        epsilon = 1e-4

        # RÈGLE STRICTE UTILISATEUR :
        if p_physical > (M_SOL + epsilon):
            # Cas 1 : Régime Conditional Bidding (Totalité du gaz)
            res["P_gas_Conditional_Bidding"] = current_p_gas
            res["P_gas_MSOL_Coverage"] = 0.0
            res["Regime"] = "Conditional_Bidding"
        else:
            # Cas 2 : Régime MSOL Coverage (Totalité du gaz)
            res["P_gas_Conditional_Bidding"] = 0.0
            res["P_gas_MSOL_Coverage"] = current_p_gas
            res["Regime"] = "MSOL_Coverage"

        results.append(res)
        
    df = pd.DataFrame(results)
    
    # --- Visualisation Updated (4 Subplots, Lines only) ---
    plt.style.use('seaborn-v0_8-whitegrid') # Style plus propre
    fig, axes = plt.subplots(4, 1, figsize=(12, 16), sharex=True)
    
    # Plot 1: Logistique (Lignes Offtakers)
    ax1 = axes[0]
    for i in LINES:
        ax1.plot(df["Time"], df[f"P_truck_{i}"], label=f"Offtaker {i}", linewidth=2)
    ax1.set_ylabel("Power (MW)")
    ax1.set_title("1. Logistics: Individual Offtaker Loads (No Switching Check)")
    ax1.legend(loc="upper right")
    
    # Plot 2: Signaux Économiques (Spread)
    ax2 = axes[1]
    # Seuil de rentabilité: Prix Elec < Efficiency * Prix Gaz
    ax2.plot(df["Time"], df["Price_Elec"], color='tab:blue', label="Elec Price", linewidth=1.5)
    ax2.plot(df["Time"], df["Price_Gas"] * ETA, color='tab:orange', linestyle='--', label="Gas Value (Pg * eta)", linewidth=1.5)
    ax2.set_ylabel("Price (€/MWh)")
    ax2.set_title("2. Economics: Arbitrage Signal (Spread)")
    ax2.legend(loc="upper right")
    
    # Plot 3: Flexibilité (Réponse au signal)
    ax3 = axes[2]
    ax3.plot(df["Time"], df["P_gas_Global"], color='green', label="Gas Injection Power", linewidth=2)
    ax3.plot(df["Time"], df["P_aFRR_Reserved"], color='purple', linestyle='-.', label="aFRR Reserved", linewidth=2)
    ax3.set_ylabel("Power (MW)")
    ax3.set_title("3. Flexibility Services (Gas Injection & aFRR)")
    ax3.legend(loc="upper right")
    
    # Plot 4: Contraintes Système (Headroom & Limites)
    ax4 = axes[3]
    ax4.plot(df["Time"], df["P_Physical"], color='blue', label="Physical Load (Truck+Gas)", linewidth=2)
    ax4.plot(df["Time"], df["P_Total_Used_Cap"], color='red', linestyle='--', label="Total Cap Used (Phys + aFRR)", linewidth=2)
    
    # Limites fixes
    ax4.axhline(P_MAX, color='black', linewidth=2, linestyle='-', label="P_MAX (25 MW)")
    ax4.axhline(P_FLUXYS, color='brown', linewidth=2, linestyle='--', label=f"P_FLUXYS ({P_FLUXYS} MW)")
    ax4.axhline(M_SOL, color='gray', linewidth=1.5, linestyle=':', label="Min Safe Op (5 MW)")
    
    # Affichage des Blocs aFRR
    for b in BLOCKS:
        ax4.axvline(b * BLOCK_SIZE, color='gray', linestyle=':', alpha=0.5)

    ax4.set_ylabel("Power (MW)")
    ax4.set_xlabel("Time (minutes)")
    ax4.set_title("4. System Constraints & Capacity Check")
    ax4.legend(loc="lower right")

    plt.tight_layout()
    plt.savefig("detailed_visuals_ortools.png")
    print("Saved detailed_visuals_ortools.png")
    
    # Export results for cost determination
    df.to_csv("optimization_results.csv", index=False)
    print("Saved optimization_results.csv")

if __name__ == "__main__":
    solve_optimization()