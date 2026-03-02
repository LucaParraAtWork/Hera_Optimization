import sys
from pathlib import Path
from datetime import datetime
import pytz

# Add database montel to path
montel_path = Path(__file__).parent.parent / "database montel"
sys.path.insert(0, str(montel_path))

from montel_data_extractor import extract_montel_prices

def get_real_prices():
    launch_dt = datetime(2025, 9, 21, 8, 0, 0, tzinfo=pytz.UTC)
    optim_start = datetime(2025, 9, 22, 0, 0, 0, tzinfo=pytz.UTC)
    horizon = 10800 # 7.5 days
    
    extract_montel_prices(
        launch_datetime=launch_dt,
        optimization_start=optim_start,
        horizon_minutes=horizon,
        output_path="simple_prices.csv"
    )

if __name__ == "__main__":
    get_real_prices()
