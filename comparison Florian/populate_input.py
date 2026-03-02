import pandas as pd
from datetime import datetime, timedelta

def update_input_planning():
    base_date = datetime(2025, 9, 22, 0, 0, 0)
    rows = []
    
    # Flags from image (1-indexed slot IDs)
    # format: (drop_off, pick_up)
    # The user said "consider the 1 as the type of trailer"
    flags = {
        2: (1, 0),
        3: (1, 0),
        5: (1, 1),
        8: (1, 1),
        13: (1, 1),
        18: (1, 1),
        28: (1, 1),
        39: (1, 1),
        48: (1, 1),
        63: (1, 1),
        64: (1, 1),
        71: (0, 1),
    }
    
    current_start = base_date
    for i in range(1, 75):
        arrival = current_start
        departure = arrival + timedelta(hours=1, minutes=30)
        
        drop_val, pick_val = flags.get(i, (0, 0))
        
        drop_trailer = "type 1" if drop_val == 1 else ""
        pick_trailer = "type 1" if pick_val == 1 else ""
        
        # Assign offtaker. 
        # If we have concurrent drop-offs (like Slot 2 and 3), they must be different offtakers
        # if we only have one bay per offtaker. But we have 2 bays per offtaker.
        # However, for the matching logic to work correctly (S2->S5, S3->S8 etc), 
        # they need to be on same offtaker but distinct sessions.
        # The logic in data_from_input.py matches the FIRST available pick-up.
        
        # I'll use Offtaker 1 for everything and see. 
        # Actually, let's alternate to avoid total congestion on one line if possible,
        # but matching requires same offtaker.
        # If I use 1 offtaker:
        # S2(D) -> S5(P)
        # S3(D) -> S8(P)
        # S5(D) -> S13(P)
        # ...
        
        rows.append({
            "PickUpSlotID": i,
            "Start Time": arrival.strftime("%d/%m/%Y %H:%M"),
            "End Time": departure.strftime("%d/%m/%Y %H:%M"),
            "Drop-Off Trailer": drop_trailer,
            "Pick-Up Trailer": pick_trailer,
            "State": "",
            "Offtaker": "Virya Energy NV" if i % 2 != 0 else "Messer Belgium NV"
        })
        
        current_start = departure + timedelta(minutes=45)

    df = pd.DataFrame(rows)
    df.to_csv("input_planning.csv", index=False)
    print("Updated input_planning.csv with 74 slots.")

if __name__ == "__main__":
    update_input_planning()
