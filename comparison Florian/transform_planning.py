import pandas as pd
from datetime import datetime, timedelta

def transform_floral_planning():
    input_file = "input_planning_from_florian.csv"
    output_file = "input_planning.csv"
    
    # Read the original CSV
    df = pd.read_csv(input_file)
    
    # Base date as per input_planning.csv template
    current_date = datetime(2025, 12, 22)
    
    new_rows = []
    
    last_start_time = None
    
    for idx, row in df.iterrows():
        # Make PickUpSlotID 0-indexed to match template
        slot_id = int(row['PickUpSlotID']) - 1 
        
        # Parse times
        start_time_str = str(row['Start Time']).strip()
        end_time_str = str(row['End Time']).strip()
        
        # Extract HH:MM
        start_hh_mm = start_time_str[:5]
        end_hh_mm = end_time_str[:5]
        
        start_hour = int(start_hh_mm[:2])
        end_hour = int(end_hh_mm[:2])
        
        # If the start hour is less than the last start hour, we crossed midnight
        if last_start_time is not None and start_hour < last_start_time:
            current_date += timedelta(days=1)
            
        last_start_time = start_hour
        
        # Start datetime
        start_dt = current_date.replace(hour=start_hour, minute=int(start_hh_mm[3:5]))
        
        # End datetime (might cross midnight relative to start)
        end_dt = current_date.replace(hour=end_hour, minute=int(end_hh_mm[3:5]))
        if end_hour < start_hour:
            end_dt += timedelta(days=1)
            
        start_dt_str = start_dt.strftime("%d/%m/%Y %H:%M")
        end_dt_str = end_dt.strftime("%d/%m/%Y %H:%M")
        
        # Mapping trailers
        drop_off = str(row['Drop-Off Trailer']).strip() if pd.notna(row['Drop-Off Trailer']) else ""
        pick_up = str(row['Pick-Up Trailer']).strip() if pd.notna(row['Pick-Up Trailer']) else ""
        
        if drop_off == "1" or drop_off == "1.0": drop_off = "type 1"
        if pick_up == "1" or pick_up == "1.0": pick_up = "type 1"
        
        # State
        state = ""
        
        # Offtaker mapping based on prompt: Odd -> Virya, Even -> Messer
        # Using the ORIGINAL slot ID from Florian's file for the parity check
        original_slot = int(row['PickUpSlotID'])
        if original_slot % 2 != 0:
            offtaker = "Virya Energy NV"
        else:
            offtaker = "Messer Belgium NV"
            
        # In the template, rows with no trailers defined have NO offtaker assigned (blank)
        if drop_off == "" and pick_up == "":
            offtaker = ""
            
        new_rows.append({
            "PickUpSlotID": slot_id,
            "Start Time": start_dt_str,
            "End Time": end_dt_str,
            "Drop-Off Trailer": drop_off,
            "Pick-Up Trailer": pick_up,
            "State": state,
            "Offtaker": offtaker
        })

    out_df = pd.DataFrame(new_rows)
    out_df.to_csv(output_file, index=False)
    print(f"Successfully transformed {input_file} into {output_file}")

if __name__ == '__main__':
    transform_floral_planning()
