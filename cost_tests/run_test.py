"""
Cost Determination Test Runner - Simplified Version

This script runs cost determination directly on pre-generated optimization results.
No optimization pipeline needed - just test cost allocation logic!

Usage:
    Run all scenarios:        python run_test.py --all
    Run specific scenario:    python run_test.py --scenario scenario_1_high_load_cb
    List all scenarios:       python run_test.py --list
"""

import os
import sys
import shutil
import argparse
from datetime import datetime
import subprocess

# Configuration
SCENARIO_DIR = "scenarios"
OUTPUT_DIR = "outputs"
PARENT_DIR = ".."  # Main optimisation folder

# Files to backup and restore
INPUT_FILES = ["parameters.csv", "optimization_results.csv"]
RESULT_FILES = ["cost_results.csv"]

def list_scenarios():
    """List all available test scenarios"""
    scenario_path = os.path.join(os.path.dirname(__file__), SCENARIO_DIR)
    scenarios = [d for d in os.listdir(scenario_path) 
                 if os.path.isdir(os.path.join(scenario_path, d))]
    scenarios.sort()
    
    print("\n" + "="*70)
    print("AVAILABLE TEST SCENARIOS")
    print("="*70)
    for i, scenario in enumerate(scenarios, 1):
        print(f"  {i}. {scenario}")
    print("="*70 + "\n")
    return scenarios

def backup_original_files():
    """Backup current input files from parent directory"""
    backup_dir = os.path.join(os.path.dirname(__file__), "temp_backup")
    os.makedirs(backup_dir, exist_ok=True)
    
    backed_up = []
    parent_path = os.path.join(os.path.dirname(__file__), PARENT_DIR)
    
    for filename in INPUT_FILES:
        src = os.path.join(parent_path, filename)
        if os.path.exists(src):
            dst = os.path.join(backup_dir, filename)
            shutil.copy2(src, dst)
            backed_up.append(filename)
    
    return backed_up

def restore_original_files(backed_up_files):
    """Restore original input files to parent directory"""
    backup_dir = os.path.join(os.path.dirname(__file__), "temp_backup")
    parent_path = os.path.join(os.path.dirname(__file__), PARENT_DIR)
    
    for filename in backed_up_files:
        src = os.path.join(backup_dir, filename)
        dst = os.path.join(parent_path, filename)
        if os.path.exists(src):
            shutil.copy2(src, dst)
    
    # Clean up backup directory
    if os.path.exists(backup_dir):
        shutil.rmtree(backup_dir)

def copy_scenario_files(scenario_name):
    """Copy scenario files to parent directory"""
    scenario_path = os.path.join(os.path.dirname(__file__), SCENARIO_DIR, scenario_name)
    parent_path = os.path.join(os.path.dirname(__file__), PARENT_DIR)
    
    if not os.path.exists(scenario_path):
        print(f"Error: Scenario '{scenario_name}' not found!")
        return False
    
    print(f"\n📁 Copying scenario files from {scenario_name}...")
    for filename in INPUT_FILES:
        src = os.path.join(scenario_path, filename)
        dst = os.path.join(parent_path, filename)
        if os.path.exists(src):
            shutil.copy2(src, dst)
            print(f"  ✓ Copied {filename}")
        else:
            print(f"  ⚠ Warning: {filename} not found in scenario")
    
    return True

def run_cost_determination():
    """Run cost determination only (no optimization)"""
    parent_path = os.path.join(os.path.dirname(__file__), PARENT_DIR)
    
    print("\n🚀 Running cost determination...")
    print("-" * 70)
    
    # Run only cost determination
    print(f"\n▶ Cost Determination...")
    result = subprocess.run("python cost_determination.py", shell=True, cwd=parent_path, 
                          capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"  ❌ Error in Cost Determination")
        print(f"  Error output: {result.stderr}")
        return False
    else:
        print(f"  ✓ Cost Determination completed successfully")
    
    print("-" * 70)
    return True

def save_results(scenario_name):
    """Move results to outputs folder with scenario-specific name"""
    parent_path = os.path.join(os.path.dirname(__file__), PARENT_DIR)
    output_path = os.path.join(os.path.dirname(__file__), OUTPUT_DIR)
    os.makedirs(output_path, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    scenario_output_dir = os.path.join(output_path, f"{scenario_name}_{timestamp}")
    os.makedirs(scenario_output_dir, exist_ok=True)
    
    print(f"\n💾 Saving results to outputs/{scenario_name}_{timestamp}/...")
    
    saved_files = []
    for filename in RESULT_FILES:
        src = os.path.join(parent_path, filename)
        if os.path.exists(src):
            dst = os.path.join(scenario_output_dir, filename)
            shutil.copy2(src, dst)
            print(f"  ✓ Saved {filename}")
            saved_files.append(filename)
    
    # Also save the scenario input files for reference
    print(f"  💾 Copying scenario inputs for reference...")
    for filename in INPUT_FILES:
        src = os.path.join(parent_path, filename)
        if os.path.exists(src):
            dst = os.path.join(scenario_output_dir, f"input_{filename}")
            shutil.copy2(src, dst)
    
    # Generate HTML dashboard
    print(f"  📊 Generating HTML dashboard...")
    cost_results_file = os.path.join(scenario_output_dir, "cost_results.csv")
    dashboard_file = os.path.join(scenario_output_dir, "dashboard.html")
    
    if os.path.exists(cost_results_file):
        dashboard_script = os.path.join(os.path.dirname(__file__), "generate_dashboard.py")
        result = subprocess.run(
            f"python \"{dashboard_script}\" \"{cost_results_file}\" \"{dashboard_file}\"",
            shell=True,
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print(f"  ✓ Dashboard created: dashboard.html")
            saved_files.append("dashboard.html")
        else:
            print(f"  ⚠ Dashboard generation failed: {result.stderr}")
    
    return scenario_output_dir, saved_files

def run_scenario(scenario_name):
    """Run a single test scenario"""
    print("\n" + "="*70)
    print(f"RUNNING SCENARIO: {scenario_name}")
    print("="*70)
    
    # Step 1: Backup original files
    print("\n🔒 Backing up original files...")
    backed_up = backup_original_files()
    if backed_up:
        print(f"  ✓ Backed up {len(backed_up)} files")
    else:
        print(f"  ℹ No existing files to backup")
    
    try:
        # Step 2: Copy scenario files
        if not copy_scenario_files(scenario_name):
            return False
        
        # Step 3: Run cost determination
        if not run_cost_determination():
            return False
        
        # Step 4: Save results
        output_dir, saved_files = save_results(scenario_name)
        
        print("\n" + "="*70)
        print(f"✅ SCENARIO COMPLETED SUCCESSFULLY")
        print(f"📊 Results saved to: {output_dir}")
        print(f"📁 Files saved: {', '.join(saved_files)}")
        print("="*70)
        
        return True
        
    finally:
        # Step 5: Always restore original files
        if backed_up:
            print("\n🔓 Restoring original files...")
            restore_original_files(backed_up)
            print("  ✓ Original files restored")

def run_all_scenarios():
    """Run all test scenarios"""
    scenarios = list_scenarios()
    
    print(f"\n🎯 Running ALL {len(scenarios)} scenarios...\n")
    
    results = {}
    for i, scenario in enumerate(scenarios, 1):
        print(f"\n{'#'*70}")
        print(f"# SCENARIO {i}/{len(scenarios)}")
        print(f"{'#'*70}")
        
        success = run_scenario(scenario)
        results[scenario] = "✅ PASSED" if success else "❌ FAILED"
        
        if not success:
            print(f"\n⚠ Scenario {scenario} failed. Continuing with remaining scenarios...\n")
    
    # Print summary
    print("\n" + "="*70)
    print("SUMMARY OF ALL SCENARIOS")
    print("="*70)
    for scenario, result in results.items():
        print(f"  {result} - {scenario}")
    print("="*70 + "\n")

def main():
    parser = argparse.ArgumentParser(
        description="Run cost determination tests on predefined scenarios",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_test.py --all                                    # Run all scenarios
  python run_test.py --scenario scenario_1_high_load_cb       # Run specific scenario
  python run_test.py --list                                   # List all scenarios
        """
    )
    
    parser.add_argument('--scenario', '-s', type=str,
                       help='Run a specific scenario')
    parser.add_argument('--all', '-a', action='store_true',
                       help='Run all scenarios')
    parser.add_argument('--list', '-l', action='store_true',
                       help='List all available scenarios')
    
    args = parser.parse_args()
    
    # Change to script directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    if args.list:
        list_scenarios()
    elif args.all:
        run_all_scenarios()
    elif args.scenario:
        run_scenario(args.scenario)
    else:
        parser.print_help()
        print("\n")
        list_scenarios()

if __name__ == "__main__":
    main()
