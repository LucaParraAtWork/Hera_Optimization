"""
Hera CEO Presentation Generator
Generates a high-quality, narrative-driven HTML dashboard for executive demonstrations.
Features scenario switching, contextual annotations, and a polished UI.
"""

import os
import re
from pathlib import Path
import base64

# Scenario Definitions
SCENARIOS = {
    "13": {
        "title": "Baseline Operations",
        "subtitle": "Normal Week (No Maintenance)",
        "description": "A standard operational week with 100% plant and bay availability. This serves as our control scenario for a baseline plan of 12 trailers per offtaker.",
        "icon": "✅"
    },
    "14": {
        "title": "Reduced Capacity",
        "subtitle": "Partial Plant Maintenance",
        "description": "Maintenance reduces the nominal production capacity. This demonstrates how the system and slot generator automatically adjust power profiles to meet the 12-trailer requirement.",
        "icon": "⚠️"
    },
    "15": {
        "title": "System Unavailability",
        "subtitle": "Full Plant Downtime",
        "description": "A complete plant shutdown for maintenance. Shows the slot generator removing all available slots for the period while striving to fulfill the 12-trailer target around the outage.",
        "icon": "🛑"
    }
}

# Step Definitions and Narratives
STEPS = [
    {
        "id": "maintenance",
        "pattern": "01_Maintenance",
        "title": "Maintenance Event",
        "narrative": "Strategic planning begins by defining the maintenance window. Whether it's a bay or the entire plant, the system visualizes the constraint instantly.",
        "is_excel": False
    },
    {
        "id": "power_input",
        "pattern": "Power.png",
        "title": "Power Definition",
        "narrative": "For each week, we define the available power capacity in the optimization tool. This ensures our plan is based on real-world constraints.",
        "is_excel": True
    },
    {
        "id": "slot_restriction",
        "pattern": "01_z_Template",
        "title": "Slot Restriction",
        "narrative": "The system applies these power constraints across the schedule, automatically restricting the available nomination slots in the template for the offtakers.",
        "is_excel": True
    },
    {
        "id": "nominations",
        "pattern": "02_Nominations",
        "title": "Offtaker Nominations",
        "narrative": "Offtakers submit their nominations for the required 12 trailers. The system ensures every nomination respects the reduced capacity and slot limits.",
        "is_excel": False
    },
    {
        "id": "profiles",
        "pattern": "03_Profiles",
        "title": "Power Optimization",
        "narrative": "Hera's engine recalculates power profiles. The optimization ensures that even with maintenance, the 12-trailer energy demand is met efficiently.",
        "is_excel": False
    },
    {
        "id": "costs",
        "pattern": "05_Cost_Breakdown",
        "title": "Economic Impact",
        "narrative": "The delta in cost vs. the Baseline (Week 13) represents the true economic impact of maintenance for a fixed target of 12 trailers per offtaker.",
        "is_excel": False
    }
]

def generate_ceo_presentation(results_dir: Path, output_file: Path):
    if not results_dir.exists():
        print(f"Error: Results directory {results_dir} not found.")
        return

    # Data Structure
    presentation_data = {}
    
    # Global/Generator Dir
    generator_dir = results_dir / "PowerContraintsGenerator"
    
    # Sort weeks
    week_dirs = sorted([d for d in results_dir.iterdir() if d.is_dir() and "week_" in d.name], 
                       key=lambda x: int(x.name.split("_")[1]) if "_" in x.name else 0)

    for week_dir in week_dirs:
        week_num = week_dir.name.replace("week_", "")
        if week_num not in SCENARIOS:
            continue
            
        scenario_data = SCENARIOS[week_num].copy()
        scenario_steps = []
        
        for step_def in STEPS:
            # Find matching image
            # Check week dir first, then generator dir
            found_img = next((f for f in week_dir.glob("*.png") if step_def["pattern"] in f.name), None)
            if not found_img and generator_dir.exists():
                found_img = next((f for f in generator_dir.glob("*.png") if step_def["pattern"] in f.name), None)
            
            if found_img:
                rel_path = os.path.relpath(found_img, output_file.parent).replace('\\', '/')
                scenario_steps.append({
                    "title": step_def["title"],
                    "narrative": step_def["narrative"],
                    "path": rel_path,
                    "is_excel": step_def.get("is_excel", False)
                })
        
        scenario_data["steps"] = scenario_steps
        presentation_data[week_num] = scenario_data

    # Generate HTML
    html_content = build_html(presentation_data)
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    print(f"CEO Presentation generated: {output_file}")


def build_html(data):
    # Pass data as JSON object to JS
    import json
    data_json = json.dumps(data)
    
    return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Hera Optimization | Executive Demo</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --primary: #2563eb;
            --surface: #0f172a;
            --surface-light: #1e293b;
            --text: #f8fafc;
            --text-dim: #94a3b8;
            --accent: #38bdf8;
            --border: #334155;
        }}
        
        body {{
            font-family: 'Inter', sans-serif;
            background-color: var(--surface);
            color: var(--text);
            margin: 0;
            display: flex;
            height: 100vh;
            overflow: hidden;
        }}
        
        /* Sidebar */
        .sidebar {{
            width: 300px;
            background-color: var(--surface-light);
            border-right: 1px solid var(--border);
            display: flex;
            flex-direction: column;
            padding: 2rem;
            box-shadow: 4px 0 24px rgba(0,0,0,0.3);
            z-index: 10;
        }}
        
        .brand {{
            font-size: 1.5rem;
            font-weight: 700;
            margin-bottom: 3rem;
            display: flex;
            align-items: center;
            gap: 10px;
            color: var(--accent);
        }}
        
        .nav-label {{
            text-transform: uppercase;
            font-size: 0.75rem;
            color: var(--text-dim);
            letter-spacing: 0.1em;
            margin-bottom: 1rem;
            font-weight: 600;
        }}
        
        .scenario-list {{
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }}
        
        .scenario-btn {{
            background: transparent;
            border: 1px solid transparent;
            color: var(--text-dim);
            padding: 1rem;
            text-align: left;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            gap: 12px;
        }}
        
        .scenario-btn:hover {{
            background-color: rgba(255,255,255,0.05);
            color: var(--text);
        }}
        
        .scenario-btn.active {{
            background-color: var(--primary);
            color: white;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.4);
        }}
        
        .scenario-icon {{
            font-size: 1.2rem;
        }}
        
        /* Main Content */
        .main {{
            flex: 1;
            display: flex;
            flex-direction: column;
            position: relative;
        }}
        
        .header {{
            padding: 2rem 3rem;
            border-bottom: 1px solid var(--border);
            background: rgba(15, 23, 42, 0.95);
            backdrop-filter: blur(10px);
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
        }}
        
        .scenario-title {{
            font-size: 2rem;
            font-weight: 700;
            margin: 0;
            background: linear-gradient(to right, #fff, #94a3b8);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        
        .scenario-subtitle {{
            color: var(--accent);
            font-size: 1rem;
            margin-top: 0.5rem;
        }}

        .scenario-description {{
            color: var(--text-dim);
            font-size: 0.95rem;
            max-width: 600px;
            margin-top: 1rem;
            line-height: 1.5;
        }}
        
        .step-progress {{
            display: flex;
            gap: 8px;
        }}
        
        .step-dot {{
            width: 40px;
            height: 4px;
            background-color: var(--border);
            border-radius: 2px;
            cursor: pointer;
            transition: all 0.3s;
        }}
        
        .step-dot.active {{
            background-color: var(--accent);
            box-shadow: 0 0 10px var(--accent);
        }}
        
        .content-area {{
            flex: 1;
            padding: 3rem;
            display: flex;
            gap: 3rem;
            overflow: hidden;
            animation: fadeIn 0.5s ease;
        }}
        
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(10px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        
        .preview {{
            flex: 2;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 12px;
            overflow: hidden;
            background-color: #000;
            box-shadow: 0 20px 50px rgba(0,0,0,0.5);
            border: 1px solid var(--border);
            position: relative;
        }}
        
        .preview img {{
            width: 100%;
            height: 100%;
            object-fit: contain;
        }}
        
        .narrative-panel {{
            flex: 1;
            display: flex;
            flex-direction: column;
            justify-content: center;
            gap: 2rem;
            max-width: 400px;
        }}
        
        .step-title {{
            font-size: 1.5rem;
            font-weight: 600;
            color: var(--text);
            border-left: 4px solid var(--accent);
            padding-left: 1rem;
        }}
        
        .step-desc {{
            font-size: 1.1rem;
            line-height: 1.6;
            color: var(--text-dim);
        }}
        
        .nav-controls {{
            display: flex;
            gap: 1rem;
            margin-top: 2rem;
        }}
        
        .nav-btn {{
            padding: 1rem 2rem;
            border-radius: 8px;
            border: 1px solid var(--border);
            background: var(--surface-light);
            color: var(--text);
            cursor: pointer;
            font-weight: 600;
            transition: all 0.2s;
        }}
        
        .nav-btn:hover {{
            background: var(--border);
            transform: translateY(-2px);
        }}
        
        .nav-btn-primary {{
            background: var(--primary);
            border-color: var(--primary);
        }}
        
        .nav-btn-primary:hover {{
            background: #1d4ed8;
        }}

        .excel-badge {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: #15803d;
            color: white;
            padding: 4px 12px;
            border-radius: 9999px;
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            margin-bottom: 1rem;
            box-shadow: 0 4px 12px rgba(21, 128, 61, 0.3);
        }}

    </style>
</head>
<body>

    <div class="sidebar">
        <div class="brand">
            <span style="font-size: 2rem">⚡</span> HERA
        </div>
        
        <div class="nav-label">Scenarios</div>
        <div class="scenario-list" id="scenarioList">
            <!-- Populated by JS -->
        </div>
    </div>

    <div class="main">
        <div class="header">
            <div>
                <h1 class="scenario-title" id="mainTitle">...</h1>
                <div class="scenario-subtitle" id="mainSubtitle">...</div>
                <div class="scenario-description" id="mainDescription">...</div>
            </div>
            <div class="step-progress" id="progressDots">
                <!-- Dots -->
            </div>
        </div>

        <div class="content-area">
            <div class="preview">
                <img id="mainImage" src="" alt="Demo Screen">
            </div>
            
            <div class="narrative-panel">
                <div id="excelBadge" class="excel-badge" style="display: none;">
                    <span style="font-size: 1rem">📅</span> Excel Generator
                </div>
                <div class="step-title" id="stepTitle">...</div>
                <div class="step-desc" id="stepDesc">...</div>
                
                <div class="nav-controls">
                    <button class="nav-btn" onclick="prevStep()">Previous</button>
                    <button class="nav-btn nav-btn-primary" onclick="nextStep()">Next</button>
                </div>
            </div>
        </div>
    </div>

    <script>
        const data = {data_json};
        let currentScenarioId = '13';
        let currentStepIndex = 0;
        
        // Init
        function init() {{
            renderSidebar();
            loadScenario('13');
        }}
        
        function renderSidebar() {{
            const container = document.getElementById('scenarioList');
            container.innerHTML = '';
            
            Object.keys(data).sort().forEach(id => {{
                const s = data[id];
                const btn = document.createElement('button');
                btn.className = `scenario-btn ${{id === currentScenarioId ? 'active' : ''}}`;
                btn.innerHTML = `
                    <span class="scenario-icon">${{s.icon}}</span>
                    <div>
                        <div style="font-weight: 600">${{s.title}}</div>
                        <div style="font-size: 0.8rem; opacity: 0.7">Week ${{id}}</div>
                    </div>
                `;
                btn.onclick = () => loadScenario(id);
                container.appendChild(btn);
            }});
        }}
        
        function loadScenario(id) {{
            currentScenarioId = id;
            currentStepIndex = 0;
            renderSidebar(); // Update active state
            renderStep();
        }}
        
        function renderStep() {{
            const scenario = data[currentScenarioId];
            const step = scenario.steps[currentStepIndex];
            
            // Header
            document.getElementById('mainTitle').textContent = scenario.title;
            document.getElementById('mainSubtitle').textContent = scenario.subtitle;
            document.getElementById('mainDescription').textContent = scenario.description;
            
            // Progress Dots
            const dotsContainer = document.getElementById('progressDots');
            dotsContainer.innerHTML = '';
            scenario.steps.forEach((_, idx) => {{
                const dot = document.createElement('div');
                dot.className = `step-dot ${{idx === currentStepIndex ? 'active' : ''}}`;
                dot.onclick = () => {{ currentStepIndex = idx; renderStep(); }};
                dotsContainer.appendChild(dot);
            }});
            
            // Content
            const img = document.getElementById('mainImage');
            img.style.opacity = '0';
            setTimeout(() => {{
                img.src = step.path;
                img.onload = () => {{ img.style.opacity = '1'; }};
            }}, 200);
            
            document.getElementById('stepTitle').textContent = step.title;
            document.getElementById('stepDesc').textContent = step.narrative;
            
            // Excel Badge
            const badge = document.getElementById('excelBadge');
            badge.style.display = step.is_excel ? 'inline-flex' : 'none';
        }}
        
        function nextStep() {{
            const scenario = data[currentScenarioId];
            if (currentStepIndex < scenario.steps.length - 1) {{
                currentStepIndex++;
                renderStep();
            }} else {{
                // Maybe auto-advance to next scenario?
                const keys = Object.keys(data).sort();
                const currentKeyIdx = keys.indexOf(currentScenarioId);
                if (currentKeyIdx < keys.length - 1) {{
                    loadScenario(keys[currentKeyIdx + 1]);
                }}
            }}
        }}
        
        function prevStep() {{
            if (currentStepIndex > 0) {{
                currentStepIndex--;
                renderStep();
            }}
        }}
        
        // Keyboard nav
        document.addEventListener('keydown', (e) => {{
            if (e.key === 'ArrowRight') nextStep();
            if (e.key === 'ArrowLeft') prevStep();
        }});
        
        init();
    </script>
</body>
</html>
    """

if __name__ == "__main__":
    demo_dir = Path(__file__).parent
    project_root = demo_dir.parent
    results_dir = project_root / "demo_results"
    output_html = project_root / "ceo_presentation.html"
    
    generate_ceo_presentation(results_dir, output_html)
