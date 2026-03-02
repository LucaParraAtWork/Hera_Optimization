"""
Script to scrape Here web profile data using Selenium and convert to optimization results format.

This script handles:
1. Scraping profile data from Hera web (15-minute intervals)
2. Converting to 1-minute granularity  
3. Formatting to match optimization_results.csv structure
4. Week 13 of 2026
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import json
import sys

try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    HAS_SELENIUM = True
except ImportError:
    HAS_SELENIUM = False
    print("Selenium not installed. Install with: pip install selenium")

# Configuration
HERA_URL = "https://herawebdev.azurewebsites.net/schedules/profiles"
WEEK_NUMBER = 13
YEAR = 2026

# Constants for file matching
ELEC_PRICE = 100.0
GAS_PRICE = 30.0


def interpolate_15min_to_1min(data_15min):
    """
    Convert 15-minute interval data to 1-minute interval data.
    Each 15-minute value is repeated for all 15 minutes in that interval.
    
    Args:
        data_15min: List or array of values at 15-minute intervals
        
    Returns:
        List of values at 1-minute intervals
    """
    data_1min = []
    for value in data_15min:
        # Repeat each value for 15 minutes
        data_1min.extend([float(value)] * 15)
    return data_1min


def scrape_with_selenium():
    """
    Scrape data from Hera using Selenium WebDriver.
    
    Returns:
        dict: Profile data for each loading bay and gas
    """
    if not HAS_SELENIUM:
        raise ImportError("Selenium is required for web scraping")
    
    # Setup Chrome options
    chrome_options = Options()
    chrome_options.add_argument('--headless')  # Run in background
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    
    driver = webdriver.Chrome(options=chrome_options)
    
    try:
        print(f"Loading {HERA_URL}...")
        driver.get(HERA_URL)
        
        # Wait for page to load (adjust timeout as needed)
        time.sleep(5)
        
        # TODO: Add specific selectors for your graphs
        # This is a placeholder - you need to inspect the actual page
        # to find the correct selectors for the data
        
        # Example: Look for canvas elements or data attributes
        # graphs = driver.find_elements(By.TAG_NAME, "canvas")
        # Or look for script tags with data
        # scripts = driver.find_elements(By.TAG_NAME, "script")
        
        # For now, try to extract any JSON data from the page
        page_source = driver.page_source
        
        # Save page source for debugging
        with open("hera_page_source.html", "w", encoding="utf-8") as f:
            f.write(page_source)
        print("Saved page source to hera_page_source.html for inspection")
        
        # Try to find data in window object or scripts
        data_script = driver.execute_script("""
            // Try to extract data from Angular or other frameworks
            return {
                windowKeys: Object.keys(window),
                angularData: window.ng ? 'Angular detected' : 'No Angular'
            };
        """)
        print(f"Page data: {data_script}")
        
        profiles = {
            'loading_bay_1': [],
            'loading_bay_2': [],
            'loading_bay_3': [],
            'loading_bay_4': [],
            'p_gas_total': []
        }
        
        return profiles
        
    finally:
        driver.quit()


def load_from_csv(filepath):
    """
    Load profile data from a CSV file (if you export it manually).
    
    Expected CSV format:
    Time,LoadingBay1,LoadingBay2,LoadingBay3,LoadingBay4,PGasTotal
    00:00,10.5,12.3,8.7,15.2,25.0
    00:15,11.2,...
    
    Args:
        filepath: Path to CSV file with exported data
        
    Returns:
        dict: Profile data for each loading bay and gas
    """
    df = pd.read_csv(filepath)
    
    profiles = {
        'loading_bay_1': df['LoadingBay1'].tolist(),
        'loading_bay_2': df['LoadingBay2'].tolist(),
        'loading_bay_3': df['LoadingBay3'].tolist(),
        'loading_bay_4': df['LoadingBay4'].tolist(),
        'p_gas_total': df['PGasTotal'].tolist()
    }
    
    return profiles


def load_from_json(filepath):
    """
    Load profile data from a JSON file.
    
    Expected JSON format:
    {
        "loading_bay_1": [10.5, 11.2, ...],
        "loading_bay_2": [12.3, ...],
        ...
    }
    
    Args:
        filepath: Path to JSON file with exported data
        
    Returns:
        dict: Profile data
    """
    with open(filepath, 'r') as f:
        profiles = json.load(f)
    return profiles


def create_optimization_results(profiles_15min):
    """
    Create optimization results CSV from scraped profiles.
    
    Args:
        profiles_15min: Dictionary of profile data at 15-minute intervals
        
    Returns:
        pd.DataFrame: Dataframe in optimization_results.csv format
    """
    print("Converting 15-minute data to 1-minute intervals...")
    
    # Convert 15-minute data to 1-minute data
    bay_1_1min = interpolate_15min_to_1min(profiles_15min['loading_bay_1'])
    bay_2_1min = interpolate_15min_to_1min(profiles_15min['loading_bay_2'])
    bay_3_1min = interpolate_15min_to_1min(profiles_15min['loading_bay_3'])
    bay_4_1min = interpolate_15min_to_1min(profiles_15min['loading_bay_4'])
    p_gas_total_1min = interpolate_15min_to_1min(profiles_15min['p_gas_total'])
    
    print("Calculating derived values...")
    
    # P_truck_L1 = Loading Bay 2 + Loading Bay 4
    p_truck_l1 = [b2 + b4 for b2, b4 in zip(bay_2_1min, bay_4_1min)]
    
    # P_truck_L2 = Loading Bay 1 + Loading Bay 3
    p_truck_l2 = [b1 + b3 for b1, b3 in zip(bay_1_1min, bay_3_1min)]
    
    # P_Truck_Total = P_truck_L1 + P_truck_L2
    p_truck_total = [l1 + l2 for l1, l2 in zip(p_truck_l1, p_truck_l2)]
    
    # P_gas_Conditional_Bidding and P_gas_MSOL_Coverage
    # When P_gas_total > 0, it should be MSOL coverage
    # Based on user description: when P_gas_total is positive, use as MSOL coverage
    p_gas_conditional = []
    p_gas_msol = []
    
    for pg in p_gas_total_1min:
        if pg > 0:
            # Positive: MSOL coverage
            p_gas_conditional.append(0.0)
            p_gas_msol.append(pg)
        else:
            # Negative or zero: conditional bidding
            p_gas_conditional.append(abs(pg))
            p_gas_msol.append(0.0)
    
    # P_Physical = P_truck_Total + P_gas_Global
    p_physical = [pt + pg for pt, pg in zip(p_truck_total, p_gas_total_1min)]
    
    # P_Total_Used_Cap - placeholder (could be sum of truck and gas if available)
    p_total_used_cap = [pt + max(0, pg) for pt, pg in zip(p_truck_total, p_gas_total_1min)]
    
    # Create dataframe
    num_minutes = len(p_truck_l1)
    
    # Determine regime based on gas usage
    regime = []
    for pg_cond, pg_msol in zip(p_gas_conditional, p_gas_msol):
        if pg_msol > 0:
            regime.append('MSOL_Coverage')
        elif pg_cond > 0:
            regime.append('Conditional_Bidding')
        else:
            regime.append('Physical')
    
    df = pd.DataFrame({
        'Time': list(range(num_minutes)),
        'Price_Elec': [ELEC_PRICE] * num_minutes,
        'Price_Gas': [GAS_PRICE] * num_minutes,
        'P_gas_Global': p_gas_total_1min,
        'P_truck_L1': p_truck_l1,
        'P_truck_L2': p_truck_l2,
        'P_Truck_Total': p_truck_total,
        'P_Physical': p_physical,
        'P_aFRR_Reserved': [0.0] * num_minutes,
        'P_Total_Used_Cap': p_total_used_cap,
        'P_gas_Conditional_Bidding': p_gas_conditional,
        'P_gas_MSOL_Coverage': p_gas_msol,
        'Regime': regime
    })
    
    return df


def main():
    """Main execution function."""
    print(f"\n{'='*60}")
    print(f"Hera Profile Scraper - Week {WEEK_NUMBER} of {YEAR}")
    print(f"{'='*60}\n")
    
    # Check if user provided a data file
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
        print(f"Loading data from: {input_file}")
        
        if input_file.endswith('.csv'):
            profiles = load_from_csv(input_file)
        elif input_file.endswith('.json'):
            profiles = load_from_json(input_file)
        else:
            print("Error: File must be CSV or JSON")
            return
    else:
        # Try to scrape with Selenium
        print("No input file provided. Attempting to scrape...")
        if HAS_SELENIUM:
            profiles = scrape_with_selenium()
        else:
            print("\nError: No data source available!")
            print("\nOptions:")
            print("1. Install Selenium: pip install selenium")
            print("2. Provide a CSV file: python scrape_hera_selenium.py data.csv")
            print("3. Provide a JSON file: python scrape_hera_selenium.py data.json")
            return
    
    # Validate data
    if not profiles['loading_bay_1']:
        print("\nError: No data was loaded!")
        print("\nTo manually export data:")
        print("1. Go to the Hera profiles page")
        print("2. Select Week 13 of 2026")
        print("3. Export the data for:")
        print("   - Loading Bay 1, 2, 3, 4 (from first graph)")
        print("   - P Gas Total (from second graph)")
        print("4. Save as CSV or JSON and run this script with the file")
        return
    
    # Create optimization results
    print("\nCreating optimization results...")
    df = create_optimization_results(profiles)
    
    # Save to CSV
    output_file = "cost_tests/scenarios/scenario_8_custom/optimization_results_hera.csv"
    df.to_csv(output_file, index=False)
    print(f"\n✓ Saved to: {output_file}")
    
    # Display summary
    print(f"\n{'='*60}")
    print("DATA SUMMARY")
    print(f"{'='*60}")
    print(f"Total minutes: {len(df)}")
    print(f"Total days: {len(df) / 1440:.2f}")
    print(f"Total hours: {len(df) / 60:.1f}")
    
    print(f"\nValue ranges:")
    for col in ['P_truck_L1', 'P_truck_L2', 'P_gas_Global']:
        print(f"  {col:20s}: {df[col].min():8.2f} to {df[col].max():8.2f}")
    
    print(f"\nFirst 5 rows:")
    print(df.head().to_string())
    
    print(f"\n{'='*60}")
    print("To validate with cost analysis, run:")
    print("python cost_determination.py cost_tests/scenarios/scenario_8_custom")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
