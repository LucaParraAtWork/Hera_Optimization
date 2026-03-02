import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
import sys
import numpy as np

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

def load_metrics(file_path="dashboard_metrics.json"):
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Warning: {file_path} not found.")
        return None

def create_table_trace(df, header_color='lightgrey', font_size=11):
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
    cost_df = load_csv("cost_results.csv") # Final
    metrics = load_metrics("dashboard_metrics.json")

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
    # New Layout (12 Rows):
    # Row 1: Inputs (Parameters + Trucks) - Table
    # Row 2: Operations Overview - Chart (Power Stack)
    # Row 3: Operations Data Preview - Table
    # Row 4: Market Signals - Chart
    # Row 5: Alpha Distribution - Gas - Chart
    # Row 6: Alpha Distribution - aFRR - Chart
    # Row 7: Cases - Gas - Table
    # Row 8: Cases - aFRR - Table
    # Row 9: Offtaker Summary (L1 | L2) - Tables
    # Row 10: Plant Summary - Table
    # Row 11: Cost Evolution Graph - Chart
    # Row 12: Truck Filling Progress - Chart

    fig = make_subplots(
        rows=9, cols=2, 
        specs=[
            [{"type": "table"}, {"type": "table"}],         # Row 1: Params | Trucks
            [{"type": "xy", "colspan": 2}, None],           # Row 2: OpsChart
            [{"type": "xy", "colspan": 2, "secondary_y": True}, None], # Row 3: SignalsChart
            [{"type": "xy", "colspan": 2}, None],           # Row 4: AlphaGasChart
            [{"type": "xy", "colspan": 2}, None],           # Row 5: AlphaAFRRChart
            [{"type": "table"}, {"type": "table"}],         # Row 6: Offtaker Summary
            [{"type": "table", "colspan": 2}, None],        # Row 7: Plant Summary
            [{"type": "xy", "colspan": 2}, None],           # Row 8: Cost Evolution
            [{"type": "xy", "colspan": 2}, None]            # Row 9: Truck Filling Progress
        ],
        vertical_spacing=0.03,
        subplot_titles=(
            "1. System Parameters", "2. Input Logistics (Trucks)",
            "3. Operational Schedule: Power Stack",
            "4. Market Signals & Thresholds",
            "5. Alpha Distribution: Gas Injection",
            "6. Alpha Distribution: aFRR",
            "7. Offtaker 1 Summary", "8. Offtaker 2 Summary",
            "9. Plant Summary (Total)",
            "10. Cost Evolution (Cumulative Objectives)",
            "11. Truck Charging Progress (State of Charge over Time)"
        )
    )

    # --- Row 1: Inputs ---
    fig.add_trace(create_table_trace(params_df), row=1, col=1)
    truck_view = trucks_df.head(15) if not trucks_df.empty else trucks_df
    fig.add_trace(create_table_trace(truck_view), row=1, col=2)

    # --- Row 2: Operations ---
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_truck_Virya Energy NV'], name="Truck Virya", stackgroup='one', line=dict(width=0, color='lightblue')), row=2, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_truck_Messer Belgium NV'], name="Truck Messer", stackgroup='one', line=dict(width=0, color='navajowhite')), row=2, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_gas_Conditional_Bidding'], name="Gas: Cond. Bidding", stackgroup='one', line=dict(width=0, color='lightgreen')), row=2, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_gas_MSOL_Coverage'], name="Gas: MSOL Coverage", stackgroup='one', line=dict(width=0, color='darkseagreen')), row=2, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_aFRR_Reserved'], name="aFRR", stackgroup='one', line=dict(width=0, color='thistle')), row=2, col=1)
    
    x_range = [cost_df['Time'].iloc[0], cost_df['Time'].iloc[-1]]
    fig.add_trace(go.Scatter(x=x_range, y=[P_MAX, P_MAX], mode='lines', name="P_MAX", line=dict(color="red", dash="solid"), showlegend=False), row=2, col=1)
    fig.add_trace(go.Scatter(x=x_range, y=[M_SOL, M_SOL], mode='lines', name="M_SOL", line=dict(color="gray", dash="dot"), showlegend=False), row=2, col=1)

    # --- Row 3: Ops Table (Hidden) ---
    # ops_cols = ['Time', 'P_truck_Virya Energy NV', 'P_truck_Messer Belgium NV', 'P_gas_Conditional_Bidding', 'P_gas_MSOL_Coverage', 'P_gas_Global', 'P_aFRR_Reserved', 'Price_Elec', 'Price_Gas']
    # ops_view = cost_df[ops_cols].head(15)
    # fig.add_trace(create_table_trace(ops_view), row=3, col=1)

    # --- Row 3: Signals (Moved from 4) ---
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_gas_Conditional_Bidding'], name="Gas: Cond. Bidding", line=dict(color='green', width=1)), row=3, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['P_gas_MSOL_Coverage'], name="Gas: MSOL Coverage", line=dict(color='darkgreen', width=1, dash='dot')), row=3, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Price_Elec'], name="Elec Price", line=dict(color='blue', dash='dot')), row=3, col=1, secondary_y=True)
    if 'Price_Gas' in cost_df.columns:
         eta = float(params_dict.get('ETA', 0.59))
         gas_val = cost_df['Price_Gas'] * eta
         fig.add_trace(go.Scatter(x=cost_df['Time'], y=gas_val, name="Gas Value", line=dict(color='orange', dash='dot')), row=3, col=1, secondary_y=True)

    # --- Row 4: Alpha Gas (Moved from 5) ---
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Alpha_Gas_L1'], name="Alpha Gas L1", line=dict(color='blue')), row=4, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Alpha_Gas_L2'], name="Alpha Gas L2", line=dict(color='orange')), row=4, col=1)

    # --- Row 5: Alpha aFRR (Moved from 6) ---
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Alpha_aFRR_L1'], name="Alpha aFRR L1", line=dict(color='purple')), row=5, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Alpha_aFRR_L2'], name="Alpha aFRR L2", line=dict(color='magenta')), row=5, col=1)

    # --- Row 7: Gas Cases (Hidden) ---
    # gas_case_names = {'A': 'Case A: No Gas Injection', 'B': 'Case B: Voluntary Injection', 'C': 'Case C: MSOL Coverage'}
    # gas_cases = cost_df['Case_Gas'].unique()
    # gas_examples = pd.DataFrame()
    # for c in gas_cases:
    #     if cost_df[cost_df['Case_Gas'] == c].empty: continue
    #     example_row = cost_df[cost_df['Case_Gas'] == c].iloc[0].to_frame().T
    #     example_row['Case'] = gas_case_names.get(c, c)
    #     gas_examples = pd.concat([gas_examples, example_row])
    # gas_cols = ['Case', 'Time', 'P_gas_Global', 'P_truck_Virya Energy NV', 'P_truck_Messer Belgium NV', 'Alpha_Gas_L1', 'Alpha_Gas_L2']
    # if not gas_examples.empty:
    #     fig.add_trace(create_table_trace(gas_examples[gas_cols]), row=7, col=1)

    # --- Row 8: aFRR Cases (Hidden) ---
    # afrr_case_names = {'A': 'Scenario A: Low Load', 'B1 (L1 High)': 'Scenario B1: Mixed (L1 High)', 'B1 (L2 High)': 'Scenario B1: Mixed (L2 High)', 'B2': 'Scenario B2: High Usage'}
    # afrr_cases = cost_df['Case_aFRR'].unique()
    # afrr_examples = pd.DataFrame()
    # for c in afrr_cases:
    #     if cost_df[cost_df['Case_aFRR'] == c].empty: continue
    #     example_row = cost_df[cost_df['Case_aFRR'] == c].iloc[0].to_frame().T
    #     example_row['Case'] = afrr_case_names.get(c, c)
    #     afrr_examples = pd.concat([afrr_examples, example_row])
    # afrr_cols = ['Case', 'Time', 'P_gas_Global', 'P_truck_Virya Energy NV', 'P_truck_Messer Belgium NV', 'Alpha_aFRR_L1', 'Alpha_aFRR_L2']
    # if not afrr_examples.empty:
    #     fig.add_trace(create_table_trace(afrr_examples[afrr_cols]), row=8, col=1)

    # --- Row 9: Offtaker Summary ---
    def create_summary_table(offtaker_key):
        if not metrics or offtaker_key not in metrics:
            return go.Table()
        
        data = metrics[offtaker_key]
        
        # Structure the data for display
        rows = []
        # Header Row
        rows.append(["<b>Total Objective</b>", f"<b>{data['Total_Objective']:.2f} \u20ac</b>"])
        rows.append(["", ""]) # Spacer
        
        # Cost Components
        rows.append(["<b>Cost Components:</b>", ""])
        rows.append(["Truck Filling Cost", f"{data['Cost']['Truck_Filling']:.2f} \u20ac"])
        rows.append(["MSOL Coverage Penalty", f"{data['Cost']['MSOL_Penalty']:.2f} \u20ac"])
        rows.append(["", ""]) # Spacer
        
        # Revenue Components
        rows.append(["<b>Revenue Components:</b>", ""])
        rows.append(["aFRR Revenue", f"{data['Revenue']['aFRR']:.2f} \u20ac"])
        rows.append(["Gas Injection Revenue", f"{data['Revenue']['Gas_Injection']:.2f} \u20ac"])
        rows.append(["", ""]) # Spacer

        # Energy Breakdown
        rows.append(["<b>Energy Breakdown:</b>", ""])
        rows.append(["Truck Filling", f"{data['Energy']['Truck_Filling']:.2f} MWh"])
        rows.append(["MSOL Coverage", f"{data['Energy']['MSOL_Coverage']:.2f} MWh"])
        rows.append(["H2 Produced", f"{data['Energy']['H2_Produced']:.2f} MWh"])

        df_summ = pd.DataFrame(rows, columns=["Metric", "Value"])
        
        return go.Table(
            header=dict(values=[f"<b>{data.get('Name', offtaker_key)}</b>", ""], fill_color='lightgrey', align='left'),
            cells=dict(values=[df_summ.Metric, df_summ.Value], fill_color='white', align='left')
        )

    fig.add_trace(create_summary_table("L1"), row=6, col=1)
    fig.add_trace(create_summary_table("L2"), row=6, col=2)

    # --- Row 7: Plant Summary ---
    fig.add_trace(create_summary_table("Plant"), row=7, col=1)
    # Leave col 2 empty or span? Table doesn't span easily in make_subplots without colspan, 
    # but we can just use col 1 and maybe leave col 2 for something else or just empty.
    # Let's use colspan: 2 in specs for Row 10.

    # --- Row 11: Cost Evolution Graph ---
    # Calculate per-minute Objective
    # Total Objective = (Costs) - (Revenues)
    cost_df['Obj_L1'] = (cost_df['Cost_Truck_L1'] + cost_df['Cost_Gas_L1']) - (cost_df['Rev_aFRR_L1'] + cost_df['Rev_Gas_L1'])
    cost_df['Obj_L2'] = (cost_df['Cost_Truck_L2'] + cost_df['Cost_Gas_L2']) - (cost_df['Rev_aFRR_L2'] + cost_df['Rev_Gas_L2'])
    cost_df['Obj_Total'] = cost_df['Obj_L1'] + cost_df['Obj_L2']
    
    # Cumulative Sum
    cost_df['Cumul_Obj_L1'] = cost_df['Obj_L1'].cumsum()
    cost_df['Cumul_Obj_L2'] = cost_df['Obj_L2'].cumsum()
    cost_df['Cumul_Obj_Total'] = cost_df['Obj_Total'].cumsum()
    
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Cumul_Obj_L1'], name="Cumulative Cost L1", line=dict(color='blue', dash='dot')), row=8, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Cumul_Obj_L2'], name="Cumulative Cost L2", line=dict(color='orange', dash='dot')), row=8, col=1)
    fig.add_trace(go.Scatter(x=cost_df['Time'], y=cost_df['Cumul_Obj_Total'], name="Total Plant Cumulative Cost", line=dict(color='green', width=3)), row=8, col=1)

    # --- Row 9: Truck Filling Time-Series ---
    if not trucks_df.empty:
        # Base time for alignment
        prices_df = load_csv("simple_prices.csv")
        try:
            base_time = pd.to_datetime(prices_df['Timestamp'].iloc[0])
            for _, truck in trucks_df.iterrows():
                tid = truck['TruckID']
                offtaker = truck['Offtaker']
                col = f"P_truck_{offtaker}"
                
                # Arrival/Departure in minutes
                t_start = int((pd.to_datetime(truck['Arrival_Time']) - base_time).total_seconds() / 60)
                t_end = int((pd.to_datetime(truck['Departure_Time']) - base_time).total_seconds() / 60)
                
                # Slice cost_df
                mask = (cost_df['Time'] >= t_start) & (cost_df['Time'] <= t_end)
                slice_df = cost_df[mask].copy()
                
                if not slice_df.empty:
                    # Trapezoidal energy per minute
                    p = slice_df[col].values
                    if len(p) > 1:
                        p_curr = p[:-1]
                        p_next = p[1:]
                        energies = (p_curr + p_next) / 2.0 * (1.0/60.0)
                        cum_energy = [0.0] + list(np.cumsum(energies))
                    else:
                        cum_energy = [0.0]
                    
                    fig.add_trace(go.Scatter(
                        x=slice_df['Time'], 
                        y=cum_energy, 
                        name=f"{tid} ({offtaker})",
                        mode='lines',
                        hovertemplate="Time: %{x} min<br>Energy: %{y:.2f} MWh"
                    ), row=9, col=1)
        except Exception as e:
            print(f"Warning: Could not generate Truck Charging Progress chart ({e})")

    # --- Layout ---
    fig.update_layout(
        height=3200, 
        title_text="Optimization Process Verification Dashboard",
        template="plotly_white",
        hovermode="x unified"
    )
    
    fig.update_xaxes(title_text="Time (minutes)", row=9, col=1)
    fig.update_yaxes(title_text="Cumulative Energy (MWh)", row=9, col=1)
    
    fig.write_html("dashboard.html")
    print("Dashboard saved to dashboard.html")

if __name__ == "__main__":
    generate_dashboard()
