import pandas as pd
import os

files = ['input_planning.csv', 'simple_trucks.csv', 'allocated_trucks.csv']
mapping = {1: 'Virya Energy NV', 2: 'Messer Belgium NV', '1': 'Virya Energy NV', '2': 'Messer Belgium NV'}

for f in files:
    if os.path.exists(f):
        print(f"Processing {f}...")
        try:
            df = pd.read_csv(f)
            if 'Offtaker' in df.columns:
                # Check current type
                print(f"Current Offtaker values in {f}: {df['Offtaker'].unique()}")
                df['Offtaker'] = df['Offtaker'].replace(mapping)
                print(f"New Offtaker values in {f}: {df['Offtaker'].unique()}")
                df.to_csv(f, index=False)
                print(f"Updated {f}")
            else:
                print(f"No Offtaker column in {f}")
        except Exception as e:
            print(f"Error processing {f}: {e}")
