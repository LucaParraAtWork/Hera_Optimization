"""
Generate optimization_results.csv for scenario_8_custom with user-specified values.
"""

import csv

# User-specified values from image
values = {
    "Price_Elec": 100.0,        # €/MWh
    "Price_Gas": 35.0,          # €/MWh
    "P_truck_L1": 2.0,          # MW
    "P_truck_L2": 1.0,          # MW
    "P_gas_Global": 5.0,        # MW (Voluntary Gas Injection)
    "P_Truck_Total": 3.0,       # 2 + 1 MW
    "P_Physical": 8.0,          # 3 + 5 MW
    "P_aFRR_Reserved": 2.0,     # Some aFRR reservation (12.5 - 8 = 4.5 available)
    "P_Total_Used_Cap": 10.0,   # 8 + 2 MW
    "P_gas_Conditional_Bidding": 5.0,  # Total > M_SOL, so conditional bidding
    "P_gas_MSOL_Coverage": 0.0,
    "Regime": "Conditional_Bidding"
}

# Column headers
headers = ["Time", "Price_Elec", "Price_Gas", "P_gas_Global", "P_truck_L1", "P_truck_L2",
           "P_Truck_Total", "P_Physical", "P_aFRR_Reserved", "P_Total_Used_Cap",
           "P_gas_Conditional_Bidding", "P_gas_MSOL_Coverage", "Regime"]

# Generate file
filepath = "scenarios/scenario_8_custom/optimization_results.csv"

with open(filepath, 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=headers)
    writer.writeheader()
    
    # Write 1440 rows (one full day) with constant values
    for t in range(1440):
        row = {"Time": t}
        row.update(values)
        writer.writerow(row)

print(f"✓ Created scenario_8_custom with 1440 rows")
print(f"  - P_MAX: 12.5 MW, ETA: 0.5")
print(f"  - Offtaker 1: 2 MW, Offtaker 2: 1 MW")
print(f"  - Gas Injection: 5 MW")
print(f"  - Elec Price: 100 €/MWh, Gas Price: 35 €/MWh")
