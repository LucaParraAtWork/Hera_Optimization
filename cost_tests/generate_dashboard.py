"""
Generate HTML dashboard with multi-day support and premium tabbed interface.
"""

import pandas as pd
import sys
from pathlib import Path

def calculate_daily_metrics(df):
    """Calculate all metrics for a given dataframe (day or period)"""
    if df.empty:
        return None
        
    # Energy Flows (MWh)
    elec_l1 = (df['P_truck_L1'] + df['P_gas_Global'] * df['Alpha_Gas_L1']).sum() / 60
    elec_l2 = (df['P_truck_L2'] + df['P_gas_Global'] * df['Alpha_Gas_L2']).sum() / 60
    elec_total = elec_l1 + elec_l2
    
    gas_vol_l1 = (df['P_gas_Conditional_Bidding'] * df['Alpha_Gas_L1']).sum() / 60
    gas_vol_l2 = (df['P_gas_Conditional_Bidding'] * df['Alpha_Gas_L2']).sum() / 60
    gas_vol_total = gas_vol_l1 + gas_vol_l2
    
    truck_l1 = df['P_truck_L1'].sum() / 60
    truck_l2 = df['P_truck_L2'].sum() / 60
    truck_total = truck_l1 + truck_l2
    
    gas_msol_l1 = (df['P_gas_MSOL_Coverage'] * df['Alpha_Gas_L1']).sum() / 60
    gas_msol_l2 = (df['P_gas_MSOL_Coverage'] * df['Alpha_Gas_L2']).sum() / 60
    gas_msol_total = gas_msol_l1 + gas_msol_l2
    
    # Costs (€)
    cost_truck_l1 = df['Cost_Truck_L1'].sum() / 60
    cost_truck_l2 = df['Cost_Truck_L2'].sum() / 60
    cost_truck_total = cost_truck_l1 + cost_truck_l2
    
    cost_gas_vol_l1 = (df[df['P_gas_Conditional_Bidding'] > 0]['Cost_Gas_L1']).sum() / 60 if 'P_gas_Conditional_Bidding' in df.columns else 0
    cost_gas_vol_l2 = (df[df['P_gas_Conditional_Bidding'] > 0]['Cost_Gas_L2']).sum() / 60 if 'P_gas_Conditional_Bidding' in df.columns else 0
    cost_gas_vol_total = cost_gas_vol_l1 + cost_gas_vol_l2
    
    # Revenues (€)
    rev_gas_l1 = df['Rev_Gas_L1'].sum() / 60
    rev_gas_l2 = df['Rev_Gas_L2'].sum() / 60
    rev_gas_total = rev_gas_l1 + rev_gas_l2
    
    cost_msol_l1 = (df[df['P_gas_MSOL_Coverage'] > 0]['Cost_Gas_L1']).sum() / 60 if 'P_gas_MSOL_Coverage' in df.columns else 0
    cost_msol_l2 = (df[df['P_gas_MSOL_Coverage'] > 0]['Cost_Gas_L2']).sum() / 60 if 'P_gas_MSOL_Coverage' in df.columns else 0
    cost_msol_total = cost_msol_l1 + cost_msol_l2
    
    rev_afrr_l1 = df['Rev_aFRR_L1'].sum() / 60 if 'Rev_aFRR_L1' in df.columns else 0
    rev_afrr_l2 = df['Rev_aFRR_L2'].sum() / 60 if 'Rev_aFRR_L2' in df.columns else 0
    rev_afrr_total = rev_afrr_l1 + rev_afrr_l2
    
    pen_afrr_l1 = df['Pen_aFRR_L1'].sum() / 60 if 'Pen_aFRR_L1' in df.columns else 0
    pen_afrr_l2 = df['Pen_aFRR_L2'].sum() / 60 if 'Pen_aFRR_L2' in df.columns else 0
    pen_afrr_total = pen_afrr_l1 + pen_afrr_l2
    
    net_l1 = df['Net_L1'].sum() / 60
    net_l2 = df['Net_L2'].sum() / 60
    net_total = net_l1 + net_l2
    
    total_mwh_l1 = truck_l1 + gas_msol_l1 + gas_vol_l1
    total_mwh_l2 = truck_l2 + gas_msol_l2 + gas_vol_l2
    total_mwh = truck_total + gas_msol_total + gas_vol_total
    
    ncc_mwh_l1 = net_l1 / total_mwh_l1 if total_mwh_l1 > 0 else 0
    ncc_mwh_l2 = net_l2 / total_mwh_l2 if total_mwh_l2 > 0 else 0
    ncc_mwh_total = net_total / total_mwh if total_mwh > 0 else 0
    
    kg_per_mwh = 30
    ncc_kg_l1 = ncc_mwh_l1 / kg_per_mwh
    ncc_kg_l2 = ncc_mwh_l2 / kg_per_mwh
    ncc_kg_total = ncc_mwh_total / kg_per_mwh
    
    return {
        "elec_l1": elec_l1, "elec_l2": elec_l2, "elec_total": elec_total,
        "gas_vol_l1": gas_vol_l1, "gas_vol_l2": gas_vol_l2, "gas_vol_total": gas_vol_total,
        "truck_l1": truck_l1, "truck_l2": truck_l2, "truck_total": truck_total,
        "gas_msol_l1": gas_msol_l1, "gas_msol_l2": gas_msol_l2, "gas_msol_total": gas_msol_total,
        "cost_truck_l1": cost_truck_l1, "cost_truck_l2": cost_truck_l2, "cost_truck_total": cost_truck_total,
        "cost_gas_vol_l1": cost_gas_vol_l1, "cost_gas_vol_l2": cost_gas_vol_l2, "cost_gas_vol_total": cost_gas_vol_total,
        "rev_gas_l1": rev_gas_l1, "rev_gas_l2": rev_gas_l2, "rev_gas_total": rev_gas_total,
        "cost_msol_l1": cost_msol_l1, "cost_msol_l2": cost_msol_l2, "cost_msol_total": cost_msol_total,
        "rev_afrr_l1": rev_afrr_l1, "rev_afrr_l2": rev_afrr_l2, "rev_afrr_total": rev_afrr_total,
        "pen_afrr_l1": pen_afrr_l1, "pen_afrr_l2": pen_afrr_l2, "pen_afrr_total": pen_afrr_total,
        "net_l1": net_l1, "net_l2": net_l2, "net_total": net_total,
        "ncc_mwh_l1": ncc_mwh_l1, "ncc_mwh_l2": ncc_mwh_l2, "ncc_mwh_total": ncc_mwh_total,
        "ncc_kg_l1": ncc_kg_l1, "ncc_kg_l2": ncc_kg_l2, "ncc_kg_total": ncc_kg_total
    }

def generate_table_html(m):
    """Generate the <tbody> content for a dashboard table"""
    pen_row = f"<tr><td>aFRR Penalties (€)</td><td class='negative'>{m['pen_afrr_total']:.0f} €</td><td class='negative'>{m['pen_afrr_l1']:.0f} €</td><td class='negative'>{m['pen_afrr_l2']:.0f} €</td></tr>" if m['pen_afrr_total'] > 0 else ""
    
    return f"""
        <table>
            <thead>
                <tr>
                    <th>Metric</th>
                    <th>Total Planning</th>
                    <th>Offtaker 1</th>
                    <th>Offtaker 2</th>
                </tr>
            </thead>
            <tbody>
                <tr class="section-header">
                    <td colspan="4">Energy Flows (MWh)</td>
                </tr>
                <tr>
                    <td>Electricity Consumed</td>
                    <td>{m['elec_total']:.2f}</td>
                    <td>{m['elec_l1']:.2f}</td>
                    <td>{m['elec_l2']:.2f}</td>
                </tr>
                <tr>
                    <td>Voluntary Gas Injected (MWh)</td>
                    <td>{m['gas_vol_total']:.2f}</td>
                    <td>{m['gas_vol_l1']:.2f}</td>
                    <td>{m['gas_vol_l2']:.2f}</td>
                </tr>
                <tr>
                    <td>Truck Filling (MWh)</td>
                    <td>{m['truck_total']:.2f}</td>
                    <td>{m['truck_l1']:.2f}</td>
                    <td>{m['truck_l2']:.2f}</td>
                </tr>
                <tr>
                    <td>Gas injected due to MSOL (MWh)</td>
                    <td>{m['gas_msol_total']:.2f}</td>
                    <td>{m['gas_msol_l1']:.2f}</td>
                    <td>{m['gas_msol_l2']:.2f}</td>
                </tr>
                
                <tr class="section-header">
                    <td colspan="4">Costs (€)</td>
                </tr>
                <tr>
                    <td>Electricity Costs for Truck Filling (€)</td>
                    <td>{m['cost_truck_total']:.0f} €</td>
                    <td>{m['cost_truck_l1']:.0f} €</td>
                    <td>{m['cost_truck_l2']:.0f} €</td>
                </tr>
                <tr>
                    <td>Electricity Costs for Gas Injection voluntary (€)</td>
                    <td>{m['cost_gas_vol_total']:.0f} €</td>
                    <td>{m['cost_gas_vol_l1']:.0f} €</td>
                    <td>{m['cost_gas_vol_l2']:.0f} €</td>
                </tr>
                
                <tr class="section-header">
                    <td colspan="4">Revenues (€)</td>
                </tr>
                <tr>
                    <td>Gas Injection Revenues (€)</td>
                    <td class="positive">{m['rev_gas_total']:.0f} €</td>
                    <td class="positive">{m['rev_gas_l1']:.0f} €</td>
                    <td class="positive">{m['rev_gas_l2']:.0f} €</td>
                </tr>
                <tr>
                    <td>MSOL Coverage (€)</td>
                    <td>{m['cost_msol_total']:.0f} €</td>
                    <td>{m['cost_msol_l1']:.0f} €</td>
                    <td>{m['cost_msol_l2']:.0f} €</td>
                </tr>
                <tr>
                    <td>aFRR Revenues (€)</td>
                    <td class="positive">{m['rev_afrr_total']:.0f} €</td>
                    <td class="positive">{m['rev_afrr_l1']:.0f} €</td>
                    <td class="positive">{m['rev_afrr_l2']:.0f} €</td>
                </tr>
                {pen_row}
                
                <tr class="section-header">
                    <td colspan="4">Summary</td>
                </tr>
                <tr class="total-row">
                    <td>Net Costs (€)</td>
                    <td>{m['net_total']:.0f} €</td>
                    <td>{m['net_l1']:.0f} €</td>
                    <td>{m['net_l2']:.0f} €</td>
                </tr>
                <tr>
                    <td>NCC (€/MWh)</td>
                    <td>{m['ncc_mwh_total']:.2f}</td>
                    <td>{m['ncc_mwh_l1']:.2f}</td>
                    <td>{m['ncc_mwh_l2']:.2f}</td>
                </tr>
                <tr>
                    <td>NCC (€/kg)</td>
                    <td>{m['ncc_kg_total']:.2f}</td>
                    <td>{m['ncc_kg_l1']:.2f}</td>
                    <td>{m['ncc_kg_l2']:.2f}</td>
                </tr>
            </tbody>
        </table>
    """

def generate_dashboard(cost_results_path, output_path):
    """Generate HTML dashboard with multiple tabs for different days"""
    df_raw = pd.read_csv(cost_results_path)
    
    # Check if we have multiple days
    num_rows = len(df_raw)
    days = []
    
    if num_rows >= 1440:
        num_full_days = num_rows // 1440
        for i in range(num_full_days):
            day_df = df_raw.iloc[i*1440 : (i+1)*1440].copy()
            metrics = calculate_daily_metrics(day_df)
            days.append({"label": f"Day {i+1}", "metrics": metrics, "footer": f"Summary for Day {i+1} (1440 timesteps)"})
            
        remaining = num_rows % 1440
        if remaining > 0:
            rem_df = df_raw.iloc[num_full_days*1440:].copy()
            metrics = calculate_daily_metrics(rem_df)
            days.append({"label": "Final Period", "metrics": metrics, "footer": f"Summary for final {remaining} timesteps"})
            
        # Add Week Total if more than 1 day
        if num_full_days > 1:
            metrics_total = calculate_daily_metrics(df_raw)
            days.insert(0, {"label": "Week Total", "metrics": metrics_total, "footer": f"Aggregated summary for {num_rows} timesteps"})
    else:
        # Just one period
        metrics = calculate_daily_metrics(df_raw)
        days.append({"label": f"{num_rows/60:.1f}h Summary", "metrics": metrics, "footer": f"Summary for {num_rows} timesteps"})

    # Build Tabs HTML
    tab_buttons = []
    tab_contents = []
    
    for i, day in enumerate(days):
        checked = "checked" if i == 0 else ""
        tab_id = f"tab{i}"
        
        tab_buttons.append(f"""
            <input type="radio" name="tabs" id="{tab_id}" {checked}>
            <label for="{tab_id}">{day['label']}</label>
        """)
        
        table_html = generate_table_html(day['metrics'])
        tab_contents.append(f"""
            <div class="tab-content" id="content{i}">
                <h1>📊 {day['label']} Cost Determination Summary</h1>
                {table_html}
                <p class="footer-msg">Generated from cost_results.csv | {day['footer']}</p>
            </div>
        """)

    # Standard Styles
    style = """
        body { font-family: 'Segoe UI', Tahoma, Arial, sans-serif; margin: 0; background-color: #f0f2f5; color: #333; }
        .container { max-width: 1000px; margin: 40px auto; background: white; padding: 20px; border-radius: 12px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); }
        
        /* Tab Logic */
        .tabs { display: flex; flex-wrap: wrap; list-style: none; padding: 0; margin: 0 0 20px 0; border-bottom: 2px solid #ddd; }
        input[type="radio"] { display: none; }
        label { padding: 12px 24px; cursor: pointer; font-weight: 600; color: #777; transition: all 0.3s; border-bottom: 3px solid transparent; margin-bottom: -2px; }
        label:hover { color: #3498db; background: #f9f9f9; }
        input:checked + label { color: #3498db; border-bottom: 3px solid #3498db; }
        
        .tab-content { display: none; padding: 20px 0; animation: fadeIn 0.5s; }
        #tab0:checked ~ #content0, #tab1:checked ~ #content1, #tab2:checked ~ #content2, 
        #tab3:checked ~ #content3, #tab4:checked ~ #content4, #tab5:checked ~ #content5, 
        #tab6:checked ~ #content6, #tab7:checked ~ #content7, #tab8:checked ~ #content8 { display: block; }

        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

        /* Table Styling */
        h1 { color: #2c3e50; font-size: 1.8em; margin-bottom: 20px; text-align: center; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; border-radius: 8px; overflow: hidden; }
        th { background: #34495e; color: white; padding: 14px; text-align: right; font-weight: 500; }
        th:first-child { text-align: left; }
        td { padding: 12px 14px; border-bottom: 1px solid #eee; text-align: right; }
        td:first-child { text-align: left; font-weight: 600; color: #444; }
        tr:last-child td { border-bottom: none; }
        tr:hover { background-color: #fcfcfc; }
        
        .section-header { background-color: #f8fbfd; font-weight: 700; color: #2980b9; }
        .section-header td { border-bottom: 2px solid #d6eaf8; padding-top: 20px; }
        .total-row { background-color: #3498db; color: white !important; font-weight: 700; }
        .total-row td { color: white !important; border: none; font-size: 1.1em; }
        
        .positive { color: #27ae60; font-weight: 600; }
        .negative { color: #e74c3c; font-weight: 600; }
        .footer-msg { margin-top: 30px; color: #95a5a6; font-size: 0.85em; text-align: center; border-top: 1px solid #eee; padding-top: 15px; }
    """

    full_html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Hera Cost Analysis Dashboard</title>
    <style>{style}</style>
</head>
    <div class="container">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
            <a href="../hera_analysis_portal.html" style="text-decoration: none; color: #3498db; font-weight: 600; font-size: 0.9em; display: flex; align-items: center; gap: 5px;">
                <span>&larr;</span> Analysis Portal
            </a>
            <div style="font-size: 0.8em; color: #95a5a6;">Hera Optimization Engine</div>
        </div>
        <div class="tabs">
            {''.join(tab_buttons)}
            {''.join(tab_contents)}
        </div>
    </div>
</body>
</html>
"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(full_html)
    print(f"[SUCCESS] Multi-day dashboard generated at {output_path}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python generate_dashboard.py <csv> <html_path>")
        sys.exit(1)
    generate_dashboard(sys.argv[1], sys.argv[2])
