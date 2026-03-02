import os
import sys

def run_step(command, step_name):
    print(f"--- Starting {step_name} ---")
    ret = os.system(command)
    if ret != 0:
        print(f"Error in {step_name}. Exiting.")
        sys.exit(1)
    print(f"--- Finished {step_name} ---")

def main():
    print("=== Starting Full Optimization Pipeline ===")
    
    # 1. Bay Allocation (Converts simple_trucks to allocated_trucks)
    run_step("python bay_allocator.py", "Bay Allocation")

    # 2. Optimisation
    run_step("python optimisation_google.py", "Optimization")
    
    # 3. Cost Determination
    run_step("python cost_determination.py", "Cost Determination")
    
    # 4. Metric Calculation (Required for Dashboard)
    run_step("python calculate_dashboard_metrics.py", "Metric Calculation")

    # 5. Dashboard Generation
    run_step("python dashboard_generator.py", "Dashboard Generation")
    
    print("\n=== Pipeline Complete ===")
    print("Open dashboard.html to view results.")

if __name__ == "__main__":
    main()
