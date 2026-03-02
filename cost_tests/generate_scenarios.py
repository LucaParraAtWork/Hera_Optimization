"""
Generate 1440-row optimization_results.csv files for all scenarios.
Each scenario has constant values throughout the full day.
"""

import csv
import os

# Output directory
scenarios_dir = "scenarios"

# Define each scenario with constant values for the full day
scenarios = {
    "scenario_1_high_load_cb": {
        "Price_Elec": 50.0,
        "Price_Gas": 80.0,
        "P_gas_Global": 2.5,
        "P_truck_L1": 10.5,
        "P_truck_L2": 9.8,
        "P_Truck_Total": 20.3,
        "P_Physical": 22.8,
        "P_aFRR_Reserved": 1.2,
        "P_Total_Used_Cap": 24.0,
        "P_gas_Conditional_Bidding": 2.5,
        "P_gas_MSOL_Coverage": 0.0,
        "Regime": "Conditional_Bidding"
    },
    "scenario_2_msol_coverage": {
        "Price_Elec": 50.0,
        "Price_Gas": 80.0,
        "P_gas_Global": 3.8,
        "P_truck_L1": 0.6,
        "P_truck_L2": 0.6,
        "P_Truck_Total": 1.2,
        "P_Physical": 5.0,
        "P_aFRR_Reserved": 2.0,
        "P_Total_Used_Cap": 7.0,
        "P_gas_Conditional_Bidding": 0.0,
        "P_gas_MSOL_Coverage": 3.8,
        "Regime": "MSOL_Coverage"
    },
    "scenario_3_mixed_usage": {
        "Price_Elec": 50.0,
        "Price_Gas": 80.0,
        "P_gas_Global": 2.2,
        "P_truck_L1": 12.5,
        "P_truck_L2": 1.8,
        "P_Truck_Total": 14.3,
        "P_Physical": 16.5,
        "P_aFRR_Reserved": 3.5,
        "P_Total_Used_Cap": 20.0,
        "P_gas_Conditional_Bidding": 2.2,
        "P_gas_MSOL_Coverage": 0.0,
        "Regime": "Conditional_Bidding"
    },
    "scenario_4_balanced_load": {
        "Price_Elec": 50.0,
        "Price_Gas": 80.0,
        "P_gas_Global": 2.0,
        "P_truck_L1": 9.0,
        "P_truck_L2": 9.0,
        "P_Truck_Total": 18.0,
        "P_Physical": 20.0,
        "P_aFRR_Reserved": 2.5,
        "P_Total_Used_Cap": 22.5,
        "P_gas_Conditional_Bidding": 2.0,
        "P_gas_MSOL_Coverage": 0.0,
        "Regime": "Conditional_Bidding"
    },
    "scenario_5_price_arbitrage": {
        "Price_Elec": 25.0,  # Very profitable gas injection
        "Price_Gas": 80.0,
        "P_gas_Global": 3.5,
        "P_truck_L1": 8.0,
        "P_truck_L2": 7.5,
        "P_Truck_Total": 15.5,
        "P_Physical": 19.0,
        "P_aFRR_Reserved": 3.0,
        "P_Total_Used_Cap": 22.0,
        "P_gas_Conditional_Bidding": 3.5,
        "P_gas_MSOL_Coverage": 0.0,
        "Regime": "Conditional_Bidding"
    },
    "scenario_6_no_trucks": {
        "Price_Elec": 50.0,
        "Price_Gas": 80.0,
        "P_gas_Global": 5.0,
        "P_truck_L1": 0.0,
        "P_truck_L2": 0.0,
        "P_Truck_Total": 0.0,
        "P_Physical": 5.0,
        "P_aFRR_Reserved": 5.0,
        "P_Total_Used_Cap": 10.0,
        "P_gas_Conditional_Bidding": 0.0,
        "P_gas_MSOL_Coverage": 5.0,
        "Regime": "MSOL_Coverage"
    },
    "scenario_7_peak_capacity": {
        "Price_Elec": 50.0,
        "Price_Gas": 80.0,
        "P_gas_Global": 1.2,
        "P_truck_L1": 11.9,
        "P_truck_L2": 11.9,
        "P_Truck_Total": 23.8,
        "P_Physical": 25.0,
        "P_aFRR_Reserved": 0.0,
        "P_Total_Used_Cap": 25.0,
        "P_gas_Conditional_Bidding": 1.2,
        "P_gas_MSOL_Coverage": 0.0,
        "Regime": "Conditional_Bidding"
    }
}

# Column headers
headers = ["Time", "Price_Elec", "Price_Gas", "P_gas_Global", "P_truck_L1", "P_truck_L2",
           "P_Truck_Total", "P_Physical", "P_aFRR_Reserved", "P_Total_Used_Cap",
           "P_gas_Conditional_Bidding", "P_gas_MSOL_Coverage", "Regime"]

# Generate files
for scenario_name, values in scenarios.items():
    filepath = os.path.join(scenarios_dir, scenario_name, "optimization_results.csv")
    
    with open(filepath, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        
        # Write 1440 rows (one full day)
        for t in range(1440):
            row = {"Time": t}
            row.update(values)
            writer.writerow(row)
    
    print(f"✓ Created {scenario_name} with 1440 rows")

print("\n✅ All scenarios updated to 24 hours with constant values!")
