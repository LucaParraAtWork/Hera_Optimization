import pandas as pd
import numpy as np

import sys

# Load parameters
def load_config(file_path="parameters.csv"):
    try:
        df = pd.read_csv(file_path)
        params = dict(zip(df['Parameter'], df['Value']))
        return params
    except FileNotFoundError:
        print(f"Error: {file_path} not found.")
        return None

PARAMS = load_config()
if PARAMS is None:
    sys.exit(1)

P_MAX = float(PARAMS['P_MAX'])
M_SOL = float(PARAMS['M_SOL'])
ETA = float(PARAMS['ETA'])
P_FLUXYS = float(PARAMS['P_FLUXYS'])
PI_AFRR = float(PARAMS['PI_AFRR'])

def calculate_alphas():
    print("Loading Optimization Results...")
    try:
        df = pd.read_csv("optimization_results.csv")
    except FileNotFoundError:
        print("Error: optimization_results.csv not found. Run optimisation.py first.")
        return

    # Ensure columns exist
    required_cols = ['Time', 'Price_Elec', 'Price_Gas', 'P_gas_Global', 'P_truck_Virya Energy NV', 'P_truck_Messer Belgium NV']
    for col in required_cols:
        if col not in df.columns:
            print(f"Error: Missing column {col} in results.")
            return

    # Results lists
    alpha_gas_l1_list = []
    alpha_gas_l2_list = []
    gas_case_list = [] 

    alpha_afrr_l1_list = []
    alpha_afrr_l2_list = []
    afrr_case_list = []

    print("Calculating Alphas...")

    for index, row in df.iterrows():
        # --- Common Data ---
        p_gas = row['P_gas_Global']
        p_truck_l1 = row['P_truck_Virya Energy NV']
        p_truck_l2 = row['P_truck_Messer Belgium NV']
        p_truck_total = p_truck_l1 + p_truck_l2
        
        # --- Gas Alpha Logic ---
        c_truck = row['Price_Elec'] 
        # R_gas: In optimisation.py, opp_cost = pe - ETA * pg. 
        # If we stick to user notation: C^truck - eta * R^gas.
        # Here R^gas seems to be the Gas Price (as it is "Price of PPA resale" or similar). 
        # In optimisation.py logic: revenue from gas is (ETA * P_gas).
        # Let's assume R^gas = Price_Gas.
        r_gas = row['Price_Gas']
        
        delta_price = c_truck - ETA * r_gas
        
        # Default Gas alphas
        g_alpha_l1 = 0.0
        g_alpha_l2 = 0.0
        g_case = "A"
        
        # --- NEW LOGIC START ---
        
        # 1. Retrieve the Regime from the Optimization Results
        # (These columns are now mutually exclusive per your optimization rule)
        p_cb = row.get('P_gas_Conditional_Bidding', 0.0)
        p_cov = row.get('P_gas_MSOL_Coverage', 0.0)
        
        # Safety fallback: If columns are missing or zero but P_gas exists (e.g. older csv)
        if p_gas > 1e-6 and p_cb == 0 and p_cov == 0:
            if (p_truck_l1 + p_truck_l2 + p_gas) > (M_SOL + 1e-4):
                p_cb = p_gas
            else:
                p_cov = p_gas

        # 2. Allocation Logic
        
        # CASE A: No Gas
        if p_gas <= 1e-6:
            g_alpha_l1 = 0.0
            g_alpha_l2 = 0.0
            g_case = "No_Gas"

        # CASE B: Conditional Bidding (P_cb > 0)
        # Use FLEXIBILITY Logic (Allocation based on Available Capacity)
        # This applies regardless of whether spread is Positive (Loss) or Negative (Profit).
        elif p_cb > 0:
            g_case = "Conditional_Bidding"
            
            # Limit per offtaker (Half of system limit)
            limit_per_offtaker = min(P_MAX, P_FLUXYS) / 2.0
            
            # Flexibility = Headroom (Max Limit - Actual Truck Load)
            f_1 = max(0, limit_per_offtaker - p_truck_l1)
            f_2 = max(0, limit_per_offtaker - p_truck_l2)
            total_f = f_1 + f_2
            
            if total_f > 0:
                g_alpha_l1 = f_1 / total_f
                g_alpha_l2 = f_2 / total_f
            else:
                # If both are fully saturated (rare), split 50/50
                g_alpha_l1 = 0.5
                g_alpha_l2 = 0.5

        # CASE C: MSOL Coverage (P_cov > 0)
        # Use SHORTFALL Logic (Allocation based on Load Deficit)
        elif p_cov > 0:
            g_case = "MSOL_Coverage"
            
            # Deficit = How far below their 2.5 MW obligation are they?
            shortfall_1 = min(0, p_truck_l1 - M_SOL/2.0)
            shortfall_2 = min(0, p_truck_l2 - M_SOL/2.0)
            total_shortfall = shortfall_1 + shortfall_2
            
            if total_shortfall < 0:
                # Allocation proportional to the deficit caused
                g_alpha_l1 = shortfall_1 / total_shortfall
                g_alpha_l2 = shortfall_2 / total_shortfall
            else:
                # If total load < MSOL but individual loads > MSOL/2 (unlikely math but safe to handle)
                # Or if both exactly 0 consumption
                g_alpha_l1 = 0.5
                g_alpha_l2 = 0.5
                
        # --- NEW LOGIC END ---
        
        alpha_gas_l1_list.append(g_alpha_l1)
        alpha_gas_l2_list.append(g_alpha_l2)
        gas_case_list.append(g_case)

        # --- aFRR Alpha Logic ---
        # Baseline Flexibility per off-taker: (P_max - MSOL)/2 (Note: Prompt says P_max-MSOL, but logic uses min(Pmax, Pfluxys)?)
        # Prompt 3.2.2 says: F_i = (min(P^max, P^gas_allowed) - MSOL)/2
        
        limit_cap = min(P_MAX, P_FLUXYS)
        base_flex = (limit_cap - M_SOL) / 2.0
        
        a_alpha_l1 = 0.5 # Default
        a_alpha_l2 = 0.5
        a_case = "A"
        
        # Scenario A: Low Load
        if p_truck_total <= M_SOL:
            a_case = "A"
            a_alpha_l1 = 0.5
            a_alpha_l2 = 0.5
            
        # Scenario B: High Load
        else:
            # Sub-case B1: Mixed Usage (One <= MSOL/2, One > MSOL/2)
            l1_low = p_truck_l1 <= M_SOL/2.0
            l2_low = p_truck_l2 <= M_SOL/2.0
            
            if l1_low and not l2_low:
                a_case = "B1 (L2 High)"
                # L2 is high user (j)
                # C_j = (P_total - MSOL) * (P_j / P_total)
                c_2 = (p_truck_total - M_SOL) * (p_truck_l2 / p_truck_total)
                f_2 = max(0, base_flex - c_2)
                f_1 = base_flex
                
                tot_f = f_1 + f_2
                a_alpha_l1 = f_1 / tot_f if tot_f > 0 else 0.5
                a_alpha_l2 = 1.0 - a_alpha_l1
                
            elif l2_low and not l1_low:
                a_case = "B1 (L1 High)"
                # L1 is high user (j)
                c_1 = (p_truck_total - M_SOL) * (p_truck_l1 / p_truck_total)
                f_1 = max(0, base_flex - c_1)
                f_2 = base_flex
                
                tot_f = f_1 + f_2
                a_alpha_l1 = f_1 / tot_f if tot_f > 0 else 0.5
                a_alpha_l2 = 1.0 - a_alpha_l1
                
            # Sub-case B2: High Usage (Both > MSOL/2)
            elif not l1_low and not l2_low:
                a_case = "B2"
                # F_i = max(0, limit_per_offtaker - P_i) 
                # Wait, prompt says: F_i=max(0,(min(P^max,P^(gas allowed)))/2-P_i^truck)
                # This logic is same as Voluntary Gas Case B flex calc.
                
                limit_half = limit_cap / 2.0
                f_1 = max(0, limit_half - p_truck_l1)
                f_2 = max(0, limit_half - p_truck_l2)
                
                tot_f = f_1 + f_2
                if tot_f > 0:
                    a_alpha_l1 = f_1 / tot_f
                    a_alpha_l2 = f_2 / tot_f
                else:
                    # Both exhausted flex? No aFRR possible technically, or split 0/0 -> 0.5?
                    a_alpha_l1 = 0.5
                    a_alpha_l2 = 0.5
            else:
                # Should not reach here (both <= MSOL/2 is Case A)
                a_case = "Error"
        
        alpha_afrr_l1_list.append(a_alpha_l1)
        alpha_afrr_l2_list.append(a_alpha_l2)
        afrr_case_list.append(a_case)

    # Add columns to DF
    df['Alpha_Gas_L1'] = alpha_gas_l1_list
    df['Alpha_Gas_L2'] = alpha_gas_l2_list
    df['Case_Gas'] = gas_case_list
    
    df['Alpha_aFRR_L1'] = alpha_afrr_l1_list
    df['Alpha_aFRR_L2'] = alpha_afrr_l2_list
    df['Case_aFRR'] = afrr_case_list

    # --- Financial Calculations ---
    # Variables from inputs:
    # P_truck_L1, P_truck_L2, P_gas_Global, P_aFRR_Reserved
    # Price_Elec (Cost), Price_Gas (Revenue for Gas)
    # PI_AFRR (Revenue for aFRR) is now loaded from parameters.csv

    
    # --- Financial Calculations (Trapezoidal Rule) ---
    # Energy in Interval t (MWh) = (P_t + P_{t+1}) / 2 * (1h / 60min)
    dt = 1.0 / 60.0

    # 1. Trucks Cost
    # P_truck is sum of L1 and L2 for price, but we have individual columns
    # We need P_next for trapezoidal
    p_truck_l1 = df['P_truck_Virya Energy NV']
    p_truck_l2 = df['P_truck_Messer Belgium NV']
    
    # Shifted values (t+1)
    p_truck_l1_next = p_truck_l1.shift(-1)
    p_truck_l2_next = p_truck_l2.shift(-1)
    
    # Energy MWh
    e_truck_l1 = (p_truck_l1 + p_truck_l1_next) / 2.0 * dt
    e_truck_l2 = (p_truck_l2 + p_truck_l2_next) / 2.0 * dt
    
    df['Cost_Truck_L1'] = e_truck_l1 * df['Price_Elec']
    df['Cost_Truck_L2'] = e_truck_l2 * df['Price_Elec']

    # 2. Gas Injection Cost (Electricity)
    p_gas = df['P_gas_Global']
    p_gas_next = p_gas.shift(-1)
    e_gas = (p_gas + p_gas_next) / 2.0 * dt
    
    df['Cost_Gas_Total'] = e_gas * df['Price_Elec']
    df['Cost_Gas_L1'] = df['Cost_Gas_Total'] * df['Alpha_Gas_L1']
    df['Cost_Gas_L2'] = df['Cost_Gas_Total'] * df['Alpha_Gas_L2']
    
    # 3. Gas Revenue (Trapezoidal)
    # Revenue = Energy_Gas * ETA * Price_Gas
    # Note: Using Energy calculated from P_Gas (Injection Power)
    # Revenue equation in optimization was P_gas * ETA * Price_Gas.
    # So we use the same E_gas calculated above (MWh input) * ETA => MWh Gas Output?
    # Or is P_gas the output? In optimization: "revenue from gas is (ETA * P_gas)".
    # Usually P_gas_global is the electrical power consumed. ETA * P_gas is the gas power produced.
    # So (Energy_Elec * ETA) * Price_Gas
    
    df['Rev_Gas_Total'] = e_gas * ETA * df['Price_Gas']
    df['Rev_Gas_L1'] = df['Rev_Gas_Total'] * df['Alpha_Gas_L1']
    df['Rev_Gas_L2'] = df['Rev_Gas_Total'] * df['Alpha_Gas_L2']
    
    # 4. aFRR Revenue
    # P_aFRR is capacity (MW). "Price" is EUR/MW/h.
    # We can treat this as "Energy" of reservation: (Cap_t + Cap_{t+1})/2 * dt
    p_afrr = df['P_aFRR_Reserved']
    p_afrr_next = p_afrr.shift(-1)
    e_afrr_cap = (p_afrr + p_afrr_next) / 2.0 * dt
    
    df['Rev_aFRR_Total'] = e_afrr_cap * PI_AFRR
    df['Rev_aFRR_L1'] = df['Rev_aFRR_Total'] * df['Alpha_aFRR_L1']
    df['Rev_aFRR_L2'] = df['Rev_aFRR_Total'] * df['Alpha_aFRR_L2']
    
    # Net Financial Position (Cost - Revenue)
    df['Net_L1'] = (df['Cost_Truck_L1'] + df['Cost_Gas_L1']) - (df['Rev_Gas_L1'] + df['Rev_aFRR_L1'])
    df['Net_L2'] = (df['Cost_Truck_L2'] + df['Cost_Gas_L2']) - (df['Rev_Gas_L2'] + df['Rev_aFRR_L2'])
    
    # Drop the last row as it contains NaNs from shift(-1) and represents a point not an interval
    df = df.dropna().copy()
    
    # Save
    output_file = "cost_results.csv"
    # Round float columns for readability (as requested)
    df.round(2).to_csv(output_file, index=False)
    print(f"Results saved to {output_file} (Values rounded to 2 decimals)")
    
    # Validation / Preview
    print("\nSample Financials (First 5 rows):")
    cols = ['Time', 'Net_L1', 'Net_L2', 'Cost_Truck_L1', 'Cost_Gas_L1', 'Rev_Gas_L1']
    print(df[cols].head(5))

if __name__ == "__main__":
    calculate_alphas()
