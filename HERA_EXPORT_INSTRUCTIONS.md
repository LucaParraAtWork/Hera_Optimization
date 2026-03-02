# Manual Data Export Instructions for Hera Profiles

## Option 1: Manual Browser Export (Recommended)

1. Open https://herawebdev.azurewebsites.net/schedules/profiles in your browser
2. Select **Week 13 of 2026**
3. Look for the two graphs on the page
4. Export or copy the data for:
   - **Graph 1** - Loading Bay profiles:
     - Loading Bay 1
     - Loading Bay 2
     - Loading Bay 3
     - Loading Bay 4
   - **Graph 2** - Gas profiles:
     - P Gas Total

5. Create a CSV file named `hera_week13_data.csv` with this format:

```csv
Time,LoadingBay1,LoadingBay2,LoadingBay3,LoadingBay4,PGasTotal
00:00,value1,value2,value3,value4,value5
00:15,value1,value2,value3,value4,value5
00:30,value1,value2,value3,value4,value5
...
```

6. Save the file to this directory and run:
```bash
python scrape_hera_selenium.py hera_week13_data.csv
```

## Option 2: Use Browser DevTools to Extract Data

1. Open the Hera profiles page
2. Open DevTools (F12)
3. Go to Network tab
4. Refresh the page and select Week 13
5. Look for API calls that fetch the profile data
6. Copy the JSON response
7. Save it as `hera_week13_data.json`
8. Run: `python scrape_hera_selenium.py hera_week13_data.json`

## Option 3: Run Selenium Locally

Simply run the scraper - it will try to automatically scrape using your local Chrome browser:

```bash
python scrape_hera_selenium.py
```

This will:
- Open Chrome in headless mode
- Navigate to the Hera page
- Try to extract the data
- Save the page source for debugging if it fails

## Data Format Notes

- **Input**: 15-minute intervals (96 data points per day)
- **Output**: 1-minute intervals (1440 data points per day) 
- **Week 13 of 2026**: 7 days = 10,080 minutes total

## Formulas Applied

The script will automatically calculate:

- `P_truck_L1 = LoadingBay2 + LoadingBay4`
- `P_truck_L2 = LoadingBay1 + LoadingBay3`
- `P_Truck_Total = P_truck_L1 + P_truck_L2`
- `P_gas_Conditional_Bidding = |PGasTotal| when PGasTotal < 0, else 0`
- `P_gas_MSOL_Coverage = PGasTotal when PGasTotal > 0, else 0`
- `P_Physical = P_Truck_Total + PGasTotal`

## After Running

Once the optimization_results_hera.csv is created, validate it:

```bash
python cost_determination.py cost_tests/scenarios/scenario_8_custom
```
