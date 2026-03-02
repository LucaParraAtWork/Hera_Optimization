# Cost Determination Testing Framework - Simplified

## Overview

This framework lets you test cost determination logic directly with pre-generated `optimization_results.csv` files. **No optimization needed** - just run cost allocation and see the results!

**Each scenario = 24 hours (1440 minutes) with constant values throughout the entire day.**

## Quick Start

```powershell
cd cost_tests

# List scenarios
python run_test.py --list

# Run one scenario
python run_test.py --scenario scenario_1_high_load_cb

# Run all scenarios
python run_test.py --all
```

Results are saved in `outputs/[scenario]_[timestamp]/cost_results.csv`

## Available Scenarios

Each scenario represents **one full day (1440 minutes)** with the **same power/price values repeated every minute**. This makes it easy to see the cost allocation for a specific operational state.

| Scenario | Description | Tests |
|----------|-------------|-------|
| **scenario_1_high_load_cb** | High load with conditional bidding | Gas Case: Conditional Bidding |
| **scenario_2_msol_coverage** | Low load requiring MSOL coverage | Gas Case: MSOL Coverage |
| **scenario_3_mixed_usage** | Line 1 high, Line 2 low | aFRR Case: B1 (asymmetric) |
| **scenario_4_balanced_load** | Equal load on both lines | Balanced allocation (~50/50) |
| **scenario_5_price_arbitrage** | Profitable gas injection | Low E_price vs Gas price |
| **scenario_6_no_trucks** | Zero logistics | Pure aFRR + MSOL |
| **scenario_7_peak_capacity** | Near P_MAX limit | Capacity constraints |

## Scenario Files

Each scenario folder contains:

```
scenario_X/
├── parameters.csv              # System config (P_MAX, M_SOL, ETA, etc.)
└── optimization_results.csv    # Pre-generated power profiles
```

### optimization_results.csv Columns

**File contains 1440 rows (one per minute for 24 hours) with constant values.**

| Column | Description |
|--------|-------------|
| `Time` | Timestep (0-1439 for full day) |
| `Price_Elec` | Electricity price (€/MWh) - constant |
| `Price_Gas` | Gas price (€/MWh) - constant |
| `P_truck_L1` | Truck power Line 1 (MW) - constant |
| `P_truck_L2` | Truck power Line 2 (MW) - constant |
| `P_gas_Global` | Total gas injection (MW) - constant |
| `P_gas_Conditional_Bidding` | Gas for conditional bidding (MW) - constant |
| `P_gas_MSOL_Coverage` | Gas for MSOL coverage (MW) - constant |
| `P_aFRR_Reserved` | aFRR reservation (MW) - constant |
| `Regime` | Regime label (for reference) |

**Key Point**: All values except `Time` are identical for all1440 rows. This simplifies testing by representing a single operational state maintained for 24 hours.

## How It Works

**Simple workflow:**
1. Test runner copies `parameters.csv` and `optimization_results.csv` to main folder
2. Runs `python cost_determination.py`
3. Saves `cost_results.csv` to outputs folder
4. Restores your original files

**No optimization pipeline!** Fast testing of cost allocation logic only.

## Understanding Results

### `cost_results.csv` Key Columns

**Gas Allocation**:
- `Case_Gas`: "No_Gas", "Conditional_Bidding", or "MSOL_Coverage"
- `Alpha_Gas_L1` / `Alpha_Gas_L2`: Allocation fractions (sum = 1.0)

**aFRR Allocation**:
- `Case_aFRR`: "A" (low load), "B1" (mixed), or "B2" (both high)
- `Alpha_aFRR_L1` / `Alpha_aFRR_L2`: Allocation fractions (sum = 1.0)

**Financial**:
- `Cost_Truck_L1/L2`: Direct trucking costs
- `Cost_Gas_L1/L2`: Gas injection costs (allocated)
- `Rev_Gas_L1/L2`: Gas sales revenue (allocated)
- `Rev_aFRR_L1/L2`: aFRR reservation revenue (allocated)
- `Net_L1/L2`: Total net cost per offtaker

## Creating Custom Scenarios

### Method 1: Edit Existing CSV

1. Copy a scenario folder:
   ```powershell
   Copy-Item -Recurse scenarios\scenario_1_high_load_cb scenarios\my_test
   ```

2. Edit `optimization_results.csv`:
   - Change power values (`P_truck_L1`, `P_truck_L2`, `P_gas_Global`)
   - Adjust prices (`Price_Elec`, `Price_Gas`)
   - Update regime columns (`P_gas_Conditional_Bidding`, `P_gas_MSOL_Coverage`)

3. Run it:
   ```powershell
   python run_test.py --scenario my_test
   ```

### Method 2: Create from Scratch

Create `optimization_results.csv` with these rules:

**Gas Regime**:
- If `P_truck_total + P_gas > M_SOL` (5 MW):
  - Set `P_gas_Conditional_Bidding = P_gas`
  - Set `P_gas_MSOL_Coverage = 0`
- If `P_truck_total + P_gas <= M_SOL`:
  - Set `P_gas_Conditional_Bidding = 0`
  - Set `P_gas_MSOL_Coverage = P_gas`

**Example Row**:
```csv
Time,Price_Elec,Price_Gas,P_gas_Global,P_truck_L1,P_truck_L2,...
0,50.0,80.0,2.5,10.5,9.8,...
```

Where `P_truck_total = 20.3`, `P_physical = 22.8` > 5 MW → Conditional Bidding

## Tips for Effective Testing

### Testing Conditional Bidding
Set high truck loads:
- `P_truck_L1 + P_truck_L2 > 2.5 MW` (so total > M_SOL with gas)
- Add gas injection: `P_gas_Global = 2-4 MW`
- All gas goes to `P_gas_Conditional_Bidding`

### Testing MSOL Coverage
Set low truck loads:
- `P_truck_L1 + P_truck_L2 < 2.5 MW`
- Add gas to reach M_SOL: `P_gas_Global = 5 - (P_truck_L1 + P_truck_L2)`
- All gas goes to `P_gas_MSOL_Coverage`

### Testing aFRR Case B1 (Asymmetric)
Set different offtaker loads:
- Line 1: `P_truck_L1 > 2.5 MW` (high)
- Line 2: `P_truck_L2 < 2.5 MW` (low)
- Expect `Alpha_aFRR` allocation favors low-usage offtaker

### Testing Price Impact
- **Profitable gas**: `Price_Elec < 0.59 * Price_Gas` (e.g., 40 < 47.2)
- **Unprofitable gas**: `Price_Elec > 0.59 * Price_Gas` (e.g., 60 > 47.2)
- Gas injection more likely when profitable

## Troubleshooting

**"Scenario not found"**
- Check spelling with `--list`
- Scenario folders must be in `scenarios/` directory

**"Error in Cost Determination"**
- Check `optimization_results.csv` has all required columns
- Verify `parameters.csv` exists in scenario folder
- Check CSV formatting (commas, no extra spaces)

**Unexpected alpha values**
- Review `P_truck_L1` and `P_truck_L2` values
- Check if total load is above/below M_SOL (5 MW)
- Verify `P_gas_Conditional_Bidding` vs `P_gas_MSOL_Coverage` split

## Examples

### Example 1: Test 50/50 Allocation
```csv
# Equal loads → expect Alpha ≈ 0.5
Time,Price_Elec,Price_Gas,P_truck_L1,P_truck_L2,P_gas_Global,...
0,50.0,80.0,9.0,9.0,2.0,...
```

### Example 2: Test High Load on One Line
```csv
# Asymmetric → expect different Alpha values
Time,Price_Elec,Price_Gas,P_truck_L1,P_truck_L2,P_gas_Global,...
0,50.0,80.0,12.0,2.0,2.0,...
```

### Example 3: Test No Gas
```csv
# Zero gas injection → Alpha_Gas should be N/A or defaults
Time,Price_Elec,Price_Gas,P_truck_L1,P_truck_L2,P_gas_Global,...
0,50.0,80.0,8.0,7.0,0.0,...
```

## Advanced Usage

### Batch Testing
```powershell
# PowerShell: Run multiple specific scenarios
@("scenario_1_high_load_cb", "scenario_2_msolcoverage") | ForEach-Object {
    python run_test.py --scenario $_
}
```

### Result Analysis
```powershell
# View latest results
Get-ChildItem outputs | Sort-Object CreationTime -Descending | Select-Object -First 1 | Get-ChildItem
```

---

**Framework Version**: 2.0 (Simplified)  
**Last Updated**: 2026-01-23  
**Key Benefit**: Direct CSV testing - no optimization pipeline needed!
