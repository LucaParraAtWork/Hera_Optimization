"""
Hera Demo Runner
Automates the traversal of the Hera application for Weeks 13-16 to demonstrate
the impact of maintenance on nominations, profiles, occupancy, and costs.
"""

import os
import re
import time
import argparse
from pathlib import Path
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

# Configuration
WEEKS = [13, 14, 15, 16]
YEAR = 2026
# Monday dates for 2026
WEEK_STARTS = {
    13: datetime(2026, 3, 23),
    14: datetime(2026, 3, 30),
    15: datetime(2026, 4, 6),
    16: datetime(2026, 4, 13),
}

class DemoRunner:
    def __init__(self, output_dir: Path, headless: bool = False, slow_mo: int = 1000):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.headless = headless
        self.slow_mo = slow_mo
        self.base_url = "https://herawebdev.azurewebsites.net"

    def run(self, weeks=WEEKS):
        with sync_playwright() as p:
            print(f"Launching browser (Headless: {self.headless})...")
            browser = p.chromium.launch(headless=self.headless, slow_mo=self.slow_mo)
            context = browser.new_context(viewport={"width": 1600, "height": 1000})
            page = context.new_page()

            # Initial Login / Navigation
            print("Navigating to home...")
            page.goto(self.base_url, wait_until="domcontentloaded")
            
            # Simple check for login redirect
            if "login" in page.url.lower() or "signin" in page.url.lower():
                print("\n" + "!"*60)
                print("PLEASE LOG IN MANUALLY IN THE BROWSER WINDOW")
                print("!"*60 + "\n")
                # Wait until we are redirected back or user presses Enter?
                # Best hack: wait for a known element of the app
                try:
                    page.wait_for_selector("app-sidebar", timeout=300_000) # 5 min to login
                    print("Login detected, proceeding...")
                except:
                    print("Timeout waiting for login. Proceeding anyway...")

            for week in weeks:
                self.run_week_scenario(page, week)

            browser.close()

    def run_week_scenario(self, page, week: int):
        print(f"\n{'='*60}")
        print(f"RUNNING SCENARIO: WEEK {week}")
        print(f"{'='*60}")
        
        week_dir = self.output_dir / f"week_{week}"
        week_dir.mkdir(parents=True, exist_ok=True)
        
        # 1. Maintenance
        self._visit_step(page, week, "01_Maintenance", 
                        f"{self.base_url}/schedules/maintenance", 
                        week_dir, "app-maintenance-calendar", is_week_view=True)

        # 2. Nominations
        self._visit_step(page, week, "02_Nominations",
                        f"{self.base_url}/nominations/weekly",
                        week_dir, "div.week-view", is_week_view=True)

        # 3. Profiles
        self._visit_step(page, week, "03_Profiles",
                        f"{self.base_url}/schedules/profiles",
                        week_dir, "app-line-graph", is_week_view=True)

        # 4. Occupancy
        self._visit_step(page, week, "04_Occupancy",
                        f"{self.base_url}/schedules/occupancy",
                        week_dir, "app-occupancy-chart", is_week_view=True) # Assuming selector

        # 5. Cost Breakdown (Specific Date: Tuesday)
        self._run_cost_breakdown(page, week, week_dir)

    def _visit_step(self, page, week, step_name, url, save_dir, wait_selector, is_week_view=True):
        print(f"  > {step_name}: {url}")
        page.goto(url, wait_until="domcontentloaded")
        
        try:
            page.wait_for_selector(wait_selector, timeout=15_000) # Increased timeout
        except:
            print(f"    (Warning: Selector {wait_selector} not found)")

        if is_week_view:
            self._ensure_week(page, week)
        
        # Wait for stabilize - increased from 2s to 5s to ensure full data load
        print("    Waiting for data to stabilize...")
        time.sleep(5) 
        
        # Screenshot
        filename = f"{step_name}.png"
        page.screenshot(path=str(save_dir / filename), full_page=True)
        print(f"    Saved: {filename}")

    def _run_cost_breakdown(self, page, week, save_dir):
        print(f"  > 05_Cost_Breakdown: Daily View")
        url = f"{self.base_url}/schedules/costs-breakdown"
        page.goto(url, wait_until="domcontentloaded")
        
        # Calculate Tuesday date
        monday = WEEK_STARTS.get(week)
        if not monday:
            print(f"    (Error: No date map for week {week})")
            return
            
        target_date = monday + timedelta(days=1) # Tuesday
        target_date_str = target_date.strftime("%Y-%m-%d") # Format for logs
        print(f"    Target Date: {target_date_str} (Tuesday of Week {week})")

        # Interaction with Date Picker to select the specific day
        # Assuming there is a date picker we can manipulate or we can use the URL?
        # Usually easier to use the URL if query params supported, but user didn't specify.
        # We will use the calendar navigation. 
        # Strategy: Ensure we are close to the date.
        
        # For daily view, we need to select the specific date.
        # Let's try to assume the date picker works similarly or we just navigate.
        # Check current date on page?
        
        # Rough navigation logic:
        # We can try to just set the date via URL if the app supports it? 
        # Most apps don't support deep linking dates easily without auth/state.
        # Let's rely on the weekly navigation helper logic but adapted for daily?
        # OR: Just try to find the specific day in the calendar if it's a monthly picker?
        
        # Assuming standard Hera date picker:
        # It usually has arrows. We keep clicking until we see the date?
        # That's risky.
        
        # Better approach for this specific page if it's DAILY:
        # The user said "Cost Breakdown c'est jour par jour".
        # We'll try to use the `goto_week` logic but checking for the specific date text?
        # Actually, let's just make it simpler: Nav to specific week first (if possible) then find the day?
        
        # Let's fallback to "Best Effort" navigation using the provided week navigation logic
        # but keep clicking Next/Prev until the date text matches "Tue ... Mar 24" etc.
        
        target_display_text = target_date.strftime("%d %b %Y") # e.g. "24 Mar 2026"
        # Adjust format based on typical UI? "Tue 24 Mar 2026"
        
        self._navigate_to_date(page, target_date)
        
        time.sleep(3)
        filename = "05_Cost_Breakdown.png"
        page.screenshot(path=str(save_dir / filename), full_page=True)
        print(f"    Saved: {filename}")

    def _navigate_to_date(self, page, target_date: datetime):
        print(f"    Navigating to {target_date.date()}...")
        
        # 1. Try URL hack first if it looks standard (optional, skipping for safety)
        
        # 2. Navigation Loop
        MAX_ATTEMPTS = 50
        for _ in range(MAX_ATTEMPTS):
            try:
                # Read current date
                text = page.locator("div.date-picker-current").first.inner_text().strip()
                current_date = self._parse_date_text(text)
                
                if not current_date:
                    print(f"    (Warning: Could not parse date '{text}', retrying...)")
                    time.sleep(1)
                    continue

                if current_date.date() == target_date.date():
                    return # Arrived
                
                diff = (target_date - current_date).days
                
                # Big jump optimization?
                # If diff is large (> 30 days), maybe click faster or detect year?
                # For now, just click.
                
                if diff > 0:
                    page.locator("div.date-picker-next > button").first.click()
                else:
                    page.locator("div.date-picker-previous > button").first.click()
                    
                # Small wait for UI update
                time.sleep(0.2)
                
            except Exception as e:
                print(f"    Navigation error: {e}")
                time.sleep(1)
        
        print(f"    [ERROR] Failed to reach {target_date.date()} after {MAX_ATTEMPTS} attempts.")

    def _parse_date_text(self, text):
        # Clean text
        text = text.strip()
        # Heuristics
        formats = [
            "%A, %d %B %Y", # Tuesday, 24 March 2026
            "%d %B %Y",     # 24 March 2026
            "%Y-%m-%d",     # 2026-03-24
            "%d/%m/%Y",     # 24/03/2026
            "%A %d %B %Y", # Tuesday 24 March 2026
            # Abbreviated months
            "%A, %d %b %Y", # Tuesday, 24 Mar 2026
            "%d %b %Y",     # 24 Mar 2026
            "%A %d %b %Y", # Tuesday 24 Mar 2026
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
        
        # Fallback: Try regex for "24" "March" "2026"
        try:
            # Extract day, month (name), year
            m = re.search(r"(\d{1,2})\s+([a-zA-Z]+)\s+(\d{4})", text)
            if m:
                d_str, m_str, y_str = m.groups()
                # Try full month name
                try:
                    return datetime.strptime(f"{d_str} {m_str} {y_str}", "%d %B %Y")
                except ValueError:
                    # Try abbreviated month name
                    return datetime.strptime(f"{d_str} {m_str} {y_str}", "%d %b %Y")
        except:
            pass

        return None

    def _ensure_week(self, page, target_week):
        # Simplified version of goto_week
        # Keep clicking next/prev until "Week X" is seen
        for _ in range(50):
            try:
                text = page.locator("div.date-picker-current").first.inner_text()
                # Extract week number
                m = re.search(r"Week\s+(\d+)", text, re.I)
                if m:
                    current = int(m.group(1))
                    if current == target_week:
                        return
                    
                    diff = target_week - current
                    # Handle year wrap heuristic (simple)
                    if diff > 0 and diff < 20: 
                        page.locator("div.date-picker-next > button").first.click()
                    elif diff < 0 and diff > -20:
                        page.locator("div.date-picker-previous > button").first.click()
                    else:
                        # Big jump/wrap? Just guess
                        if diff > 0: page.locator("div.date-picker-previous > button").first.click() # Wrap backward?
                        else: page.locator("div.date-picker-next > button").first.click()
                        
                    time.sleep(0.5)
            except:
                break

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hera Demo Scenario Runner")
    parser.add_argument("--weeks", type=int, nargs="+", default=WEEKS, 
                        help="Weeks to run (e.g. --weeks 13 14)")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode")
    parser.add_argument("--slowmo", type=int, default=1000, help="Slow mo delay in ms")
    
    args = parser.parse_args()
    
    output_base = Path(__file__).parent.parent / "demo_results"
    runner = DemoRunner(output_base, headless=args.headless, slow_mo=args.slowmo)
    runner.run(weeks=args.weeks)
