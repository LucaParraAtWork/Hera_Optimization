import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys

def load_csv(file_path):
    try:
        df = pd.read_csv(file_path)
        return df
    except FileNotFoundError:
        print(f"Warning: {file_path} not found.")
        return pd.DataFrame()

def load_config(file_path="parameters.csv"):
    try:
        df = pd.read_csv(file_path)
        params = dict(zip(df['Parameter'], df['Value']))
        return params, df
    except FileNotFoundError:
        print(f"Error: {file_path} not found.")
        return None, pd.DataFrame()

def create_table_trace(df, header_color='lightgrey', font_size=11):
    # Wrap header values in <b> for bold
    headers = [f"<b>{c}</b>" for c in df.columns]
    
    return go.Table(
        header=dict(
            values=headers,
            fill=dict(color=header_color),
            align='left',
            font=dict(size=font_size+1)
        ),
        cells=dict(
            values=[df[k].tolist() for k in df.columns],
            fill=dict(color='white'),
            align='left',
            font=dict(size=font_size)
        )
    )

def generate_dashboard():
    print("Generating Dashboard...")
    
    # --- Load Data ---
    params_dict, params_df = load_config()
    trucks_df = load_csv("allocated_trucks.csv")
    opt_df = load_csv("optimization_results.csv") # Intermediate
    cost_df = load_csv("cost_results.csv") # Final

    if cost_df.empty:
        print("Error: cost_results.csv is empty or missing. Run pipeline first.")
        return

    # Extract needed params
    P_MAX = float(params_dict.get('P_MAX', 25))
    M_SOL = float(params_dict.get('M_SOL', 5))
    
    # Convert Time (minutes) to readable format (HH:MM)
    def minutes_to_time(minutes):
        hours = int(minutes // 60)
        mins = int(minutes % 60)
        return f"{hours:02d}:{mins:02d}"
    
    cost_df['Time_Formatted'] = cost_df['Time'].apply(minutes_to_time)
    
    # --- Layout Structure ---
    # Rows:
    # 1. Inputs (Parameters + Trucks) - Table
    # 2. Financials (Cumulative) - Chart
    # 3. Operations Overview - Chart
    # 4. Operations Data Preview - Table
    # 5. Market Signals - Chart
    # 6. Alpha Distribution - Chart
    # 7. Alpha/Financial Data Preview - Table
    
    fig = make_subplots(
        rows=10, cols=2, 
        specs=[
            [{"type": "table"}, {"type": "table"}], # Row 1: Params | Trucks
            [{"type": "xy", "colspan": 2}, None],   # Row 2: OpsChart
            [{"type": "table", "colspan": 2}, None],# Row 3: OpsTable
            [{"type": "xy", "colspan": 2, "secondary_y": True}, None], # Row 4: SignalsChart
            [{"type": "xy", "colspan": 2}, None],   # Row 5: AlphaGasChart
            [{"type": "xy", "colspan": 2}, None],   # Row 6: AlphaAFRRChart
            [{"type": "table", "colspan": 2}, None], # Row 7: GasCaseTable
            [{"type": "table", "colspan": 2}, None], # Row 8: aFRRCaseTable
            [{"type": "xy", "colspan": 2}, None],   # Row 9: FinancialChart
            [{"type": "table", "colspan": 2}, None]  # Row 10: FinanceTable
        ],
        vertical_spacing=0.03,
        subplot_titles=(
            "1. System Parameters", "2. Input Logistics (Trucks)",
            "3. Operational Schedule: Power Stack",
            "4. Data Preview: Optimization Results (First 15 rows)",
            "5. Market Signals & Thresholds",
            "6. Alpha Distribution: Gas Injection (Both Off-Takers)",
            "7. Alpha Distribution: aFRR (Both Off-Takers)",
            "8. Logic Verification: Gas Cases",
            "9. Logic Verification: aFRR Cases",
            "10. Financial Performance: Cumulative Net Cost/Profit",
            "11. Financial Data (First 15 rows)"
        )
    )

    # --- Row 1: Inputs ---
    fig.add_trace(create_table_trace(params_df), row=1, col=1)
    
    # Show subset of trucks if too many
    truck_view = trucks_df.head(15) if not trucks_df.empty else trucks_df
    fig.add_trace(create_table_trace(truck_view), row=1, col=2)

    # --- Row 2: Operations (moved up) ---
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_truck_L1'], name="Truck L1", stackgroup='one', line=dict(width=0, color='lightblue')), row=2, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_truck_L2'], name="Truck L2", stackgroup='one', line=dict(width=0, color='navajowhite')), row=2, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_gas_Conditional_Bidding'], name="Gas: Cond. Bidding", stackgroup='one', line=dict(width=0, color='lightgreen')), row=2, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_gas_MSOL_Coverage'], name="Gas: MSOL Coverage", stackgroup='one', line=dict(width=0, color='darkseagreen')), row=2, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_aFRR_Reserved'], name="aFRR", stackgroup='one', line=dict(width=0, color='thistle')), row=2, col=1)
    
    # Thresholds (Manual Scatter to avoid add_hline / Table conflict)
    # Using the full time range for the lines
    x_range = [cost_df['Time'].iloc[0], cost_df['Time'].iloc[-1]]
    
    fig.add_trace(go.Scatter(
        x=x_range, y=[P_MAX, P_MAX], mode='lines', 
        name="P_MAX", line=dict(color="red", dash="solid"), 
        showlegend=False
    ), row=2, col=1)
    
    fig.add_trace(go.Scatter(
        x=x_range, y=[M_SOL, M_SOL], mode='lines', 
        name="M_SOL", line=dict(color="gray", dash="dot"),
        showlegend=False
    ), row=2, col=1)

    # --- Row 3: Ops Table ---
    ops_cols = ['Time', 'P_truck_L1', 'P_truck_L2', 'P_gas_Conditional_Bidding', 'P_gas_MSOL_Coverage', 'P_gas_Global', 'P_aFRR_Reserved', 'Price_Elec', 'Price_Gas']
    ops_view = cost_df[ops_cols].head(15)
    fig.add_trace(create_table_trace(ops_view), row=3, col=1)

    # --- Row 4: Signals ---
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_gas_Conditional_Bidding'], name="Gas: Cond. Bidding", line=dict(color='green', width=1)), row=4, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_gas_MSOL_Coverage'], name="Gas: MSOL Coverage", line=dict(color='darkgreen', width=1, dash='dot')), row=4, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Price_Elec'], name="Elec Price", line=dict(color='blue', dash='dot')), row=4, col=1, secondary_y=True)
    if 'Price_Gas' in cost_df.columns:
         eta = float(params_dict.get('ETA', 0.59))
         gas_val = cost_df['Price_Gas'] * eta
         fig.add_trace(go.Scatter(x=cost_df['Time'], y=gas_val, name="Gas Value", line=dict(color='orange', dash='dot')), row=4, col=1, secondary_y=True)

    # --- Row 5: Alpha Gas (both L1 and L2) ---
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Alpha_Gas_L1'], name="Alpha Gas L1", line=dict(color='blue')), row=5, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Alpha_Gas_L2'], name="Alpha Gas L2", line=dict(color='orange')), row=5, col=1)

    # --- Row 6: Alpha aFRR (both L1 and L2) ---
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Alpha_aFRR_L1'], name="Alpha aFRR L1", line=dict(color='purple')), row=6, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Alpha_aFRR_L2'], name="Alpha aFRR L2", line=dict(color='magenta')), row=6, col=1)

    # --- Row 7: Gas Cases (was row 8) ---

    gas_case_names = {
        'A': 'Case A: No Gas Injection',
        'B': 'Case B: Voluntary Injection',
        'C': 'Case C: MSOL Coverage'
    }
    
    gas_cases = cost_df['Case_Gas'].unique()
    gas_examples = pd.DataFrame()
    for c in gas_cases:
        example_row = cost_df[cost_df['Case_Gas'] == c].iloc[0].to_frame().T
        example_row['Case'] = gas_case_names.get(c, c)
        gas_examples = pd.concat([gas_examples, example_row])
    
    gas_cols = ['Case', 'Time', 'P_gas_Global', 'P_truck_L1', 'P_truck_L2', 'Alpha_Gas_L1', 'Alpha_Gas_L2']
    gas_view = gas_examples[gas_cols]
    fig.add_trace(create_table_trace(gas_view), row=7, col=1)

    # --- Row 8: aFRR Cases (was row 9) ---
    afrr_case_names = {
        'A': 'Scenario A: Low Load',
        'B1 (L1 High)': 'Scenario B1: Mixed (L1 High)',
        'B1 (L2 High)': 'Scenario B1: Mixed (L2 High)',
        'B2': 'Scenario B2: High Usage'
    }
    
    afrr_cases = cost_df['Case_aFRR'].unique()
    afrr_examples = pd.DataFrame()
    for c in afrr_cases:
        example_row = cost_df[cost_df['Case_aFRR'] == c].iloc[0].to_frame().T
        example_row['Case'] = afrr_case_names.get(c, c)
        afrr_examples = pd.concat([afrr_examples, example_row])
        
    afrr_cols = ['Case', 'Time', 'P_gas_Global', 'P_truck_L1', 'P_truck_L2', 'Alpha_aFRR_L1', 'Alpha_aFRR_L2']
    afrr_view = afrr_examples[afrr_cols]
    fig.add_trace(create_table_trace(afrr_view), row=8, col=1)

    # --- Row 9: Financials (moved to end) ---
    cost_df['Cumul_Net_L1'] = cost_df['Net_L1'].cumsum()
    cost_df['Cumul_Net_L2'] = cost_df['Net_L2'].cumsum()
    
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Cumul_Net_L1'], name="Net Cost L1", line=dict(color='blue')), row=9, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Cumul_Net_L2'], name="Net Cost L2", line=dict(color='orange')), row=9, col=1)

    # --- Row 10: Financial Table (moved to end) ---
    fin_cols = ['Time', 'Case_Gas', 'Alpha_Gas_L1', 'Alpha_Gas_L2', 'Case_aFRR', 'Alpha_aFRR_L1', 'Alpha_aFRR_L2', 'Net_L1', 'Net_L2']
    fin_view = cost_df[fin_cols].head(15)
    fig.add_trace(create_table_trace(fin_view), row=10, col=1)

    # --- Layout ---
    fig.update_layout(
        height=3200, 
        title_text="Optimization Process Verification Dashboard",
        template="plotly_white",
        hovermode="x unified"
    )
    
    fig.write_html("dashboard.html")
    print("Dashboard saved to dashboard.html")

if __name__ == "__main__":
    generate_dashboard()
