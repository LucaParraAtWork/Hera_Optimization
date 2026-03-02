import pandas as pd
import sys
from datetime import timedelta

INPUT_FILE = "simple_trucks.csv"
OUTPUT_FILE = "allocated_trucks.csv"

# Configuration: Offtaxes/Lines mapped to Bay IDs
# Line 1 -> Bays 1, 3
# Line 2 -> Bays 2, 4
LINE_TO_BAYS = {
    "Virya Energy NV": [1, 3],
    "Messer Belgium NV": [2, 4]
}

# Bay ID to Line mapping is no longer needed for INPUT, as now input has "Offtaker" column.
# The `bay_allocator.py` will decide the Bay_ID based on Offtaker.


class LoadingBayProvider:
    def __init__(self):
        # State: Last departure time for each bay
        self.bay_state = {
            1: pd.Timestamp.min,
            3: pd.Timestamp.min,
            2: pd.Timestamp.min,
            4: pd.Timestamp.min
        }
        # Round Robin Indices per Line
        # Stores the *index* of the next bay to try in the list associated with the line
        self.rr_indices = {
            "Virya Energy NV": 0,
            "Messer Belgium NV": 0
        }

    def get_bay(self, line_id, arrival_time, departure_time):
        allowed_bays = LINE_TO_BAYS.get(line_id)
        if not allowed_bays:
            return None

        start_index = self.rr_indices[line_id]
        n_bays = len(allowed_bays)

        # Try cyclically starting from start_index
        for i in range(n_bays):
            current_index = (start_index + i) % n_bays
            bay_id = allowed_bays[current_index]
            
            last_departure = self.bay_state[bay_id]
            
            # Check availability
            if last_departure <= arrival_time:
                # Found a free bay
                
                # Update State
                self.bay_state[bay_id] = departure_time
                
                # Update Round Robin Index for next time (Index of THIS bay + 1)
                self.rr_indices[line_id] = (current_index + 1) % n_bays
                
                return bay_id
        
        return None

def main():
    print(f"Reading {INPUT_FILE}...")
    try:
        df = pd.read_csv(INPUT_FILE)
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found.")
        sys.exit(1)

    # Parse dates
    df['Arrival_Time'] = pd.to_datetime(df['Arrival_Time'])
    df['Departure_Time'] = pd.to_datetime(df['Departure_Time'])

    # Sort logic: 
    # "The ScheduledTransfer (DropOff) by Earliest" -> Arrival Time ascending
    # "ScheduledTransfer (PickUp) by Latest" -> Departure Time descending (if arrivals match)
    df = df.sort_values(by=['Arrival_Time', 'Departure_Time'], ascending=[True, False])

    provider = LoadingBayProvider()
    
    allocated_rows = []
    dropped_count = 0

    print("Allocating bays (Round-Robin with blocking)...")
    
    for _, row in df.iterrows():
        # 1. Read Offtaker from Data
        if 'Offtaker' in row:
            line = row['Offtaker']
        else:
            # Fallback for old data or if user provides Bay_ID (Legacy support)
            requested_bay = row.get('Bay_ID')
            bay_to_line_legacy = {1:"Virya Energy NV", 3:"Virya Energy NV", 2:"Messer Belgium NV", 4:"Messer Belgium NV"}
            line = bay_to_line_legacy.get(requested_bay)
        
        if line is None:
            print(f"Warning: Could not determine Offtaker/Line for truck {row['TruckID']}. Skipping.")
            dropped_count += 1
            continue
        
        # 2. Check if a Bay_ID is already assigned (Ongoing Truck)
        assigned_bay = None
        if 'Bay_ID' in row and not pd.isna(row['Bay_ID']):
            pre_assigned_bay = int(row['Bay_ID'])
            # Validate if it belongs to the correct line
            allowed_bays = LINE_TO_BAYS.get(line, [])
            if pre_assigned_bay in allowed_bays:
                # Force allocation to this bay
                last_departure = provider.bay_state[pre_assigned_bay]
                if last_departure <= row['Arrival_Time']:
                    assigned_bay = pre_assigned_bay
                    provider.bay_state[assigned_bay] = row['Departure_Time']
                    print(f"Ongoing/Forced: Truck {row['TruckID']} kept in Bay {assigned_bay}.")
                else:
                    print(f"Conflict: Forced Bay {pre_assigned_bay} for {row['TruckID']} is blocked by previous truck until {last_departure}!")
            else:
                print(f"Invalid: Forced Bay {pre_assigned_bay} does not belong to Line {line} (Allowed: {allowed_bays})!")

        # 3. If not already assigned, Try standard allocation
        if assigned_bay is None:
            assigned_bay = provider.get_bay(line, row['Arrival_Time'], row['Departure_Time'])
        
        if assigned_bay:
            # Success
            new_row = row.copy()
            new_row['Bay_ID'] = assigned_bay
            # We ensure Offtaker is present
            new_row['Offtaker'] = line 
            allocated_rows.append(new_row)
        else:
            # Fail - Flagged/Dropped
            print(f"Flagged: Truck {row['TruckID']} ({row['Arrival_Time']} - {row['Departure_Time']}) could not find a bay on Line {line}. Dropped.")
            dropped_count += 1

    # Output
    if allocated_rows:
        output_df = pd.DataFrame(allocated_rows)
        output_df.to_csv(OUTPUT_FILE, index=False)
        print(f"Success: Written {len(output_df)} trucks to {OUTPUT_FILE}.")
        print(f"Dropped: {dropped_count} trucks.")
    else:
        print("Warning: No trucks allocated!")

if __name__ == "__main__":
    main()
