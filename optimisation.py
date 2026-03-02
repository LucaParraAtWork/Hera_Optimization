import pulp
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import sys
from datetime import timedelta

# Parameters - Loaded from CSV
def load_config(file_path="parameters.csv"):
    try:
        df = pd.read_csv(file_path)
        params = dict(zip(df['Parameter'], df['Value']))
        return params
    except FileNotFoundError:
        print(f"Error: {file_path} not found.")
        sys.exit(1)

PARAMS = load_config()

# Accessing parameters
HORIZON = int(PARAMS['HORIZON'])
P_MAX = float(PARAMS['P_MAX'])
ETA = float(PARAMS['ETA'])
R_LIMIT = float(PARAMS['R_LIMIT'])
M_SOL = float(PARAMS['M_SOL'])
LAMBDA_SWITCH = float(PARAMS['LAMBDA_SWITCH'])
P_FLUXYS = float(PARAMS['P_FLUXYS'])
LAMBDA_BAY = float(PARAMS['LAMBDA_BAY'])
BLOCK_SIZE = int(PARAMS['BLOCK_SIZE'])
PI_AFRR = float(PARAMS['PI_AFRR'])
NUM_BLOCKS = HORIZON // BLOCK_SIZE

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
    print("Initializing Model: Global Gas Injection + aFRR + Switching Penalty...")
    prices, trucks, base_time = load_data()
    
    # Calculate Simulation End Time
    sim_end_time = base_time + timedelta(minutes=HORIZON)
    print(f"Simulation Horizon: {base_time} to {sim_end_time}")
    
    prob = pulp.LpProblem("Hydrogen_Station_Switching", pulp.LpMinimize)
    
    # --- Sets ---
    T = range(HORIZON)
    LINES = [1, 2]
    BLOCKS = range(NUM_BLOCKS)
    
    # --- Pre-process Truck Data ---
    truck_windows = {} 
    truck_demands = [] 
    
    bay_to_line = {1: 1, 3: 1, 2: 2, 4: 2}
    
    for i in LINES:
        for t in T:
            truck_windows[(i, t)] = False
            
    for _, row in trucks.iterrows():
        # Fallback if Bay_ID is missing (e.g. if bay_allocator wasn't run)
        if 'Bay_ID' in row:
            line = bay_to_line.get(row['Bay_ID'], 1)
        elif 'Offtaker' in row:
            line = int(row['Offtaker'])
        else:
            line = 1
            
        start_t = int((row['Arrival_Time'] - base_time).total_seconds() / 60)
        end_t = int((row['Departure_Time'] - base_time).total_seconds() / 60)
        
        # Validation and Warnings
        if row['Departure_Time'] <= base_time or row['Arrival_Time'] >= sim_end_time:
            print(f"Warning: Truck {row['TruckID']} is entirely outside simulation horizon. Skipping.")
            continue
            
        if start_t < 0 or end_t > HORIZON:
            print(f"Warning: Truck {row['TruckID']} is partially cut off by horizon. ({row['Arrival_Time']} - {row['Departure_Time']})")
            
        start_t = max(0, start_t)
        end_t = min(HORIZON - 1, end_t)
        
        if start_t >= end_t: continue
            
        duration = end_t - start_t
        if duration <= 0: continue
        
        truck_demands.append({
            "id": row['TruckID'], "line": line, "start": start_t, "end": end_t,
            "energy": row['Energy_Required']
        })
        for t in range(start_t, end_t + 1):
            truck_windows[(line, t)] = True

    if not truck_demands:
        print("Warning: NO TRUCKS LOADED for optimization. Check dates and files!")
    else:
        print(f"Successfully scheduled {len(truck_demands)} trucks within horizon.")

    # --- Variables ---
    
    # 1. P_truck (per Line)
    p_truck = pulp.LpVariable.dicts("P_truck", ((i, t) for i in LINES for t in T), lowBound=0, cat='Continuous')
    
    # 2. P_gas Global (Gas Injection Power)
    p_gas_global = pulp.LpVariable.dicts("P_gas_Global", T, lowBound=0, cat='Continuous')
    
    # 3. Delta diff (Stabilité Temporelle)
    delta_diff = pulp.LpVariable.dicts("Delta_diff", range(HORIZON - 1), lowBound=0, cat='Continuous')
    
    # 4. [NEW] Delta Bay Diff (Stabilité Spatiale / Switching)
    # Sert à linéariser | P_line1 - P_line2 |
    delta_bay_diff = pulp.LpVariable.dicts("Delta_Bay_Diff", T, lowBound=0, cat='Continuous')

    # 5. aFRR Capacity Reservation (par Bloc de 4h)
    p_afrr = pulp.LpVariable.dicts("P_aFRR", BLOCKS, lowBound=0, cat='Continuous')
    
    # --- Constraints ---
    
    # Contrainte aFRR Max théorique
    for b in BLOCKS:
        prob += p_afrr[b] <= P_MAX - M_SOL, f"aFRR_Max_Cap_B{b}"

    for t in T:
        current_block = t // BLOCK_SIZE

        # 1. Logistics Availability
        for i in LINES:
            if not truck_windows[(i, t)]:
                prob += p_truck[(i, t)] == 0, f"Window_L{i}_t{t}"

        # Sum of Truck Power
        p_truck_sum = pulp.lpSum([p_truck[(i, t)] for i in LINES])
        
        # Physical Power
        p_physical_t = p_truck_sum + p_gas_global[t]
        
        # 2. Capacity & Security (Including aFRR)
        prob += p_physical_t + p_afrr[current_block] <= P_MAX, f"Cap_Max_Incl_aFRR_t{t}"
        prob += p_physical_t >= M_SOL, f"Cap_Min_t{t}"

        # 3. Ramping (Inertia)
        if t < HORIZON - 1:
            p_truck_sum_next = pulp.lpSum([p_truck[(i, t+1)] for i in LINES])
            p_physical_next = p_truck_sum_next + p_gas_global[t+1]
            
            # 3.1 Global Inertia
            prob += p_physical_t - p_physical_next <= R_LIMIT, f"RampGlob_Down_t{t}"
            prob += p_physical_next - p_physical_t <= R_LIMIT, f"RampGlob_Up_t{t}"
            
            # 3.2 Component Inertia
            for i in LINES:
                prob += p_truck[(i, t)] - p_truck[(i, t+1)] <= R_LIMIT, f"RampTrk_Down_L{i}_t{t}"
                prob += p_truck[(i, t+1)] - p_truck[(i, t)] <= R_LIMIT, f"RampTrk_Up_L{i}_t{t}"
                
            prob += p_gas_global[t] - p_gas_global[t+1] <= R_LIMIT, f"RampGas_Down_t{t}"
            prob += p_gas_global[t+1] - p_gas_global[t] <= R_LIMIT, f"RampGas_Up_t{t}"
            
            # 4. Stability (Temporel)
            truck_diff = p_truck_sum_next - p_truck_sum
            gas_diff = p_gas_global[t+1] - p_gas_global[t]
            vt = truck_diff - gas_diff
            prob += delta_diff[t] >= vt, f"Stab_Pos_t{t}"
            prob += delta_diff[t] >= -vt, f"Stab_Neg_t{t}"

        # [NEW] 5. Fluxys Injection Limit
        prob += p_gas_global[t] <= P_FLUXYS, f"Max_Gas_Injection_t{t}"


        # [NEW] 6. Contrainte de Switching (Linéarisation Valeur Absolue Spatiale)
        # delta_bay_diff[t] >= | P_line1 - P_line2 |
        # Ceci force les puissances des deux lignes à être proches (favorise le partage de charge 50/50 vs le Bang-Bang)
        diff_bay = p_truck[(1, t)] - p_truck[(2, t)]
        prob += delta_bay_diff[t] >= diff_bay, f"Switch_Pos_t{t}"
        prob += delta_bay_diff[t] >= -diff_bay, f"Switch_Neg_t{t}"

    # 5. Logistics Demand
    for k in truck_demands:
        terms = []
        for t in range(k['start'], k['end']):
            terms.append(0.5 * (p_truck[(k['line'], t)] + p_truck[(k['line'], t+1)]) / 60.0)
        prob += pulp.lpSum(terms) == k['energy'], f"Demand_{k['id']}"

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
        
    prob += pulp.lpSum(obj_terms)

    # --- Solve ---
    print("Solving with aFRR + Switching constraints...")
    solver = pulp.PULP_CBC_CMD(msg=True, timeLimit=300)
    prob.solve(solver)
    print(f"Status: {pulp.LpStatus[prob.status]}")

    if pulp.LpStatus[prob.status] != 'Optimal':
        return

    # --- Results & Plotting ---
    results = []
    for t in T:
        b = t // BLOCK_SIZE
        afrr_val = p_afrr[b].varValue
        
        res = {
            "Time": t,
            "Price_Elec": prices.loc[t, 'Elec_Price'],
            "Price_Gas": prices.loc[t, 'Gas_Price'], # Ajout pour plot économique
            "P_gas_Global": p_gas_global[t].varValue,
            "P_aFRR_Reserved": afrr_val
        }
        
        p_trk_sum = 0
        for i in LINES:
            val = p_truck[(i, t)].varValue
            res[f"P_truck_L{i}"] = val
            p_trk_sum += val
            
        res["P_Truck_Total"] = p_trk_sum
        res["P_Physical"] = p_trk_sum + res["P_gas_Global"]
        res["P_Total_Used_Cap"] = res["P_Physical"] + afrr_val
        
        # Récupération des valeurs
        p_truck_total = res["P_Truck_Total"]
        current_p_gas = res["P_gas_Global"]
        p_physical = res["P_Physical"] # = Trucks + Gas

        # Tolérance pour éviter les erreurs d'arrondi (float)
        epsilon = 1e-4

        # RÈGLE STRICTE UTILISATEUR :
        # Si on est physiquement au-dessus du MSOL (même de peu, à cause du ramping),
        # c'est considéré comme une action volontaire de l'optimiseur -> Conditional Bidding.
        # Sinon, c'est du remplissage de sécurité -> MSOL Coverage.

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

        # Note : Le spread n'entre plus en compte ici pour la classification Pcov vs Pcb.
        # Il servira uniquement à savoir si ce Pcb est "Profitable" ou "Coûteux (Ramping)".
        
        results.append(res)
        
    df = pd.DataFrame(results)
    
    # --- Visualisation Updated (4 Subplots, Lines only) ---
    plt.style.use('seaborn-v0_8-whitegrid') # Style plus propre
    fig, axes = plt.subplots(4, 1, figsize=(12, 16), sharex=True)
    
    # Plot 1: Logistique (Lignes Offtakers)
    ax1 = axes[0]
    for i in LINES:
        ax1.plot(df["Time"], df[f"P_truck_L{i}"], label=f"Offtaker L{i}", linewidth=2)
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
    plt.savefig("detailed_visuals_v2.png")
    print("Saved detailed_visuals_v2.png")
    
    # Export results for cost determination
    df.to_csv("optimization_results.csv", index=False)
    print("Saved optimization_results.csv")

if __name__ == "__main__":
    solve_optimization()