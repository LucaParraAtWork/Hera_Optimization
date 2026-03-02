"""
Script to scrape Hera web profile data and convert to optimization results format.

This script:
1. Scrapes profile data from Hera web (15-minute intervals)
2. Converts to 1-minute granularity
3. Formats to match optimization_results.csv structure
4. Week 13 of 2026 is used (7 days of data)
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
import json

# Configuration
HERA_URL = "https://herawebdev.azurewebsites.net/schedules/profiles"
WEEK_NUMBER = 13
YEAR = 2026

# Constants for file matching
ELEC_PRICE = 100.0  # From existing file
GAS_PRICE = 30.0    # From existing file


def get_week_start_date(year, week):
    """Get the start date (Monday) of a given week."""
    # Week 13 of 2026
    jan_1 = datetime(year, 1, 1)
    # Find the first Monday
    days_to_monday = (7 - jan_1.weekday()) % 7
    first_monday = jan_1 + timedelta(days=days_to_monday)
    if jan_1.weekday() <= 3:  # If Jan 1 is Mon-Thu, it's part of week 1
        week_start = first_monday + timedelta(weeks=week - 1)
    else:  # If Jan 1 is Fri-Sun, first_monday is start of week 1
        week_start = first_monday + timedelta(weeks=week)
    return week_start


def interpolate_15min_to_1min(data_15min):
    """
    Convert 15-minute interval data to 1-minute interval data.
    
    Args:
        data_15min: List of values at 15-minute intervals
        
    Returns:
        List of values at 1-minute intervals
    """
    data_1min = []
    for i, value in enumerate(data_15min):
        # Each 15-minute value is repeated for 15 minutes
        data_1min.extend([value] * 15)
    return data_1min


def scrape_hera_profiles():
    """
    Scrape profile data from Hera web page.
    
    Returns:
        dict: Dictionary containing profile data for each loading bay and gas
    """
    # TODO: Implement actual web scraping
    # This is a placeholder - actual implementation depends on page structure
    
    # For now, return dummy data structure
    # In reality, you would parse the HTML/JSON from the webpage
    
    profiles = {
        'loading_bay_1': [],  # 15-minute intervals
        'loading_bay_2': [],
        'loading_bay_3': [],
        'loading_bay_4': [],
        'p_gas_total': []
    }
    
    # TODO: Add actual scraping logic here
    # Example with requests and BeautifulSoup:
    # response = requests.get(HERA_URL)
    # soup = BeautifulSoup(response.content, 'html.parser')
    # Parse the graphs/data from the page
    
    return profiles


def create_optimization_results(profiles_15min):
    """
    Create optimization results CSV from scraped profiles.
    
    Args:
        profiles_15min: Dictionary of profile data at 15-minute intervals
        
    Returns:
        pd.DataFrame: Dataframe in optimization_results.csv format
    """
    # Convert 15-minute data to 1-minute data
    bay_1_1min = interpolate_15min_to_1min(profiles_15min['loading_bay_1'])
    bay_2_1min = interpolate_15min_to_1min(profiles_15min['loading_bay_2'])
    bay_3_1min = interpolate_15min_to_1min(profiles_15min['loading_bay_3'])
    bay_4_1min = interpolate_15min_to_1min(profiles_15min['loading_bay_4'])
    p_gas_total_1min = interpolate_15min_to_1min(profiles_15min['p_gas_total'])
    
    # Calculate derived values
    # P_truck_L1 = Loading Bay 2 + Loading Bay 4
    p_truck_l1 = [b2 + b4 for b2, b4 in zip(bay_2_1min, bay_4_1min)]
    
    # P_truck_L2 = Loading Bay 1 + Loading Bay 3
    p_truck_l2 = [b1 + b3 for b1, b3 in zip(bay_1_1min, bay_3_1min)]
    
    # P_Truck_Total = P_truck_L1 + P_truck_L2
    p_truck_total = [l1 + l2 for l1, l2 in zip(p_truck_l1, p_truck_l2)]
    
    # P_gas_Conditional_Bidding and P_gas_MSOL_Coverage
    # When P_gas_total > 0, it should be MSOL coverage
    p_gas_conditional = [max(0, -pg) for pg in p_gas_total_1min]  # Negative part
    p_gas_msol = [max(0, pg) for pg in p_gas_total_1min]  # Positive part
    
    # P_Physical = P_truck_Total + P_gas_Global
    p_physical = [pt + pg for pt, pg in zip(p_truck_total, p_gas_total_1min)]
    
    # Create dataframe
    num_minutes = len(p_truck_l1)
    
    df = pd.DataFrame({
        'Time': list(range(num_minutes)),
        'Price_Elec': [ELEC_PRICE] * num_minutes,
        'Price_Gas': [GAS_PRICE] * num_minutes,
        'P_gas_Global': p_gas_total_1min,
        'P_truck_L1': p_truck_l1,
        'P_truck_L2': p_truck_l2,
        'P_Truck_Total': p_truck_total,
        'P_Physical': p_physical,
        'P_aFRR_Reserved': [0.0] * num_minutes,  # Placeholder
        'P_Total_Used_Cap': [0.0] * num_minutes,  # Placeholder
        'P_gas_Conditional_Bidding': p_gas_conditional,
        'P_gas_MSOL_Coverage': p_gas_msol,
        'Regime': ['Conditional_Bidding'] * num_minutes  # Default regime
    })
    
    return df


def main():
    """Main execution function."""
    print(f"Scraping profiles for Week {WEEK_NUMBER} of {YEAR}")
    
    # Get week start date
    week_start = get_week_start_date(YEAR, WEEK_NUMBER)
    print(f"Week starts on: {week_start.strftime('%Y-%m-%d')}")
    
    # Scrape profiles from Hera
    print("Scraping Hera web profiles...")
    profiles = scrape_hera_profiles()
    
    # Create optimization results
    print("Creating optimization results...")
    df = create_optimization_results(profiles)
    
    # Save to CSV
    output_file = "cost_tests/scenarios/scenario_8_custom/optimization_results_hera.csv"
    df.to_csv(output_file, index=False)
    print(f"Saved to: {output_file}")
    
    # Display summary
    print(f"\nData summary:")
    print(f"Total minutes: {len(df)}")
    print(f"Total days: {len(df) / 1440:.1f}")
    print(f"\nFirst few rows:")
    print(df.head(10))
    print(f"\nLast few rows:")
    print(df.tail(10))


if __name__ == "__main__":
    main()
