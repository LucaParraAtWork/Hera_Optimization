import os
import sys

# Add the database montel directory to path so it can import config
script_dir = os.path.dirname(os.path.abspath(__file__))
montel_dir = os.path.join(script_dir, "..", "database montel")
sys.path.append(montel_dir)

from datetime import datetime, timedelta
from montel_data_extractor import extract_montel_prices

def run_extraction_for_dec_22():
    # We want to optimize from Monday Dec 22, 2025
    # So we pretend we launch the optimization on Dec 21
    launch_dt = datetime(2025, 12, 21, 8, 0, 0)        
    optim_start = datetime(2025, 12, 22, 0, 0, 0)      
    
    # 7 full days of optimization
    horizon = 7 * 24 * 60                             
    
    output_target = "simple_prices.csv"
    
    print(f"Running Montel Extraction for Optimization starting on {optim_start}")
    
    result = extract_montel_prices(
        launch_datetime=launch_dt,
        optimization_start=optim_start,
        horizon_minutes=horizon,
        output_path=output_target
    )
    
    print(f"Extraction successful! Data saved to {os.path.abspath(output_target)}")

if __name__ == "__main__":
    run_extraction_for_dec_22()
