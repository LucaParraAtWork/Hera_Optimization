import pulp
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def solve_simple():
    # Load Data
    trucks = pd.read_csv("simple_trucks.csv")
    base_time = pd.to_datetime(trucks['Arrival_Time'].iloc[0]).replace(hour=0, minute=0, second=0)
    
    HORIZON = 1440
    P_MAX = 25.0
    M_SOL = 5.0
    R_LIMIT = 0.86
    
    prob = pulp.LpProblem("Simple_Debug", pulp.LpMinimize)
    
    # Vars
    # We treat the station as a whole for now to simplify
    # Or split P_truck (total) and P_cov?
    # Let's stick to P_truck_total and P_cov.
    
    p_truck = pulp.LpVariable.dicts("P_truck", range(HORIZON), lowBound=0)
    p_cov = pulp.LpVariable.dicts("P_cov", range(HORIZON), lowBound=0)
    p_gas = pulp.LpVariable.dicts("P_gas", range(HORIZON), lowBound=0)
    
    # Constraints
    
    # 1. Total Power
    p_total = {t: p_truck[t] + p_cov[t] + p_gas[t] for t in range(HORIZON)}
    
    for t in range(HORIZON):
        # Max Cap
        prob += p_total[t] <= P_MAX, f"Max_{t}"
        
        # Min Cap (Msol)
        prob += p_total[t] >= M_SOL, f"Min_{t}"
        
        # Ramping - Total
        if t < HORIZON - 1:
            prob += p_total[t+1] - p_total[t] <= R_LIMIT, f"RampUp_{t}"
            prob += p_total[t] - p_total[t+1] <= R_LIMIT, f"RampDown_{t}"
            
            # Ramping - Components (New Requirement)
            prob += p_truck[t+1] - p_truck[t] <= R_LIMIT, f"RampTruckUp_{t}"
            prob += p_truck[t] - p_truck[t+1] <= R_LIMIT, f"RampTruckDown_{t}"
            
            prob += p_cov[t+1] - p_cov[t] <= R_LIMIT, f"RampCovUp_{t}"
            prob += p_cov[t] - p_cov[t+1] <= R_LIMIT, f"RampCovDown_{t}"
            
    # 2. Demand
    # Process trucks
    trucks['Arrival_Time'] = pd.to_datetime(trucks['Arrival_Time'])
    trucks['Departure_Time'] = pd.to_datetime(trucks['Departure_Time'])
    
    # Create mask for truck activity to force 0 elsewhere
    active_mask = [False] * HORIZON

    for idx, row in trucks.iterrows():
        start = int((row['Arrival_Time'] - base_time).total_seconds() / 60)
        end = int((row['Departure_Time'] - base_time).total_seconds() / 60)
        
        term_sum = []
        for t in range(start, end):
            # Trapezoid rule
            term_sum.append(0.5 * (p_truck[t] + p_truck[t+1]) / 60.0)
            active_mask[t] = True
            
        prob += pulp.lpSum(term_sum) == row['Energy_Required'], f"Demand_{idx}"
        # Ensure mask covers the whole range involved in power variables (start to end inclusive)
        active_mask[start] = True
        active_mask[end] = True
            
    for t in range(HORIZON):
        if not active_mask[t]:
            prob += p_truck[t] == 0, f"NoTruck_{t}"

    # Objective: Minimize Total Energy + Smoothness Penalty
    # Note: With P_gas added, if we minimize Energy, P_gas will just be 0 (as it's optional).
    # But we include it in the model structure as requested.
    
    abs_diffs = []
    for t in range(HORIZON - 1):
        # Define aux variable for |P_{t+1} - P_t|
        diff = pulp.LpVariable(f"AbsDiff_{t}", lowBound=0)
        prob += diff >= p_total[t+1] - p_total[t]
        prob += diff >= p_total[t] - p_total[t+1]
        abs_diffs.append(diff)
        
    # Main Objective: Energy + 0.1 * Smoothness
    prob += pulp.lpSum([p_total[t] for t in range(HORIZON)]) + 0.1 * pulp.lpSum(abs_diffs)

    print("Solving Simple Model (Smoothed + P_gas)...")
    solver = pulp.PULP_CBC_CMD(msg=True)
    prob.solve(solver)
    print(f"Status: {pulp.LpStatus[prob.status]}")
    
    if pulp.LpStatus[prob.status] == 'Optimal':
        # Plot
        res_total = [p_total[t].value() for t in range(HORIZON)]
        res_truck = [p_truck[t].value() for t in range(HORIZON)]
        res_cov = [p_cov[t].value() for t in range(HORIZON)]
        res_gas = [p_gas[t].value() for t in range(HORIZON)]
        
        plt.figure(figsize=(10, 5))
        # Stackplot
        plt.stackplot(range(HORIZON), res_truck, res_gas, res_cov, labels=['Truck', 'Gas Injection', 'Coverage'], colors=['tab:orange', 'tab:blue', 'tab:green'], alpha=0.7)
        plt.plot(res_total, 'k-', linewidth=1, label='Total P')
        
        plt.axhline(P_MAX, color='r', linestyle='--')
        plt.axhline(M_SOL, color='b', linestyle='--') # M_SOL line
        plt.legend(loc='upper right')
        plt.title("Simplified Optimization Result (Stacked)")
        plt.ylabel("Power (MW)")
        plt.xlabel("Time (min)")
        plt.savefig("simple_result.png")
        print("Saved simple_result.png")
    else:
        print("Still Infeasible")

if __name__ == "__main__":
    solve_simple()
