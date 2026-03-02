import pandas as pd
import numpy as np

# Create a dummy DataFrame with 10080 rows (7 days * 1440 mins)
data = {
    'Time': np.arange(10080),
    'P_truck_L1': np.arange(10080) / 10080  # Varying values
}
df = pd.DataFrame(data)

# Filtering logic from generate_dashboard.py
if len(df) >= 2880:
    day_2_df = df.iloc[1440:2880].copy()
    print(f"Filtered DF length: {len(day_2_df)}")
    print(f"Start index: {day_2_df.index[0]}")
    print(f"End index: {day_2_df.index[-1]}")
    print(f"Start Time value: {day_2_df.iloc[0]['Time']}")
    print(f"End Time value: {day_2_df.iloc[-1]['Time']}")
    
    # Assertions
    assert len(day_2_df) == 1440
    assert day_2_df.iloc[0]['Time'] == 1440
    assert day_2_df.iloc[-1]['Time'] == 2879
    print("[SUCCESS] Filtering logic verified.")
else:
    print("[ERROR] DataFrame too small for test.")
