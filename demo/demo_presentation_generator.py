"""
Hera Demo Presentation Generator
Scans the demo_results directory and generates a self-contained HTML presentation
to showcase the flow for Weeks 13-16.
"""

import os
import re
from pathlib import Path
import base64

def generate_presentation(results_dir: Path, output_file: Path):
    if not results_dir.exists():
        print(f"Error: Results directory {results_dir} not found.")
        return

    # Scan for images
    # Structure: week_XX / step_NAME.png
    slides = []
    
    # Sort weeks numerically
    week_dirs = sorted([d for d in results_dir.iterdir() if d.is_dir() and "week_" in d.name], 
                       key=lambda x: int(x.name.split("_")[1]) if "_" in x.name else 0)
                       
    for week_dir in week_dirs:
        week_num = week_dir.name.replace("week_", "")
        
        # Define the desired order/mapping
        # This allows us to handle both the numbered files and the Template files
        images = sorted([f for f in week_dir.glob("*.png")], key=lambda x: x.name.lower())
        
        for img in images:
            # Create a slide entry
            stem = img.stem
            
            # Heuristic to clean up titles
            # 1. Remove leading numbers like "01_", "01-b_", etc.
            title_text = re.sub(r'^\d+[a-z-_]*\W*', '', stem)
            # 2. handle Template files specifically if they haven't been renamed yet
            if "Template" in title_text and "_" in title_text:
                # e.g. Template_Nomination_File_Week13_NoMaintenance -> Nomination Template (No Maintenance)
                title_text = "Nomination Template"
                m = re.search(r'Template_Nomination_File_Week\d+_(.*)', stem)
                if m:
                    detail = m.group(1).replace("_", " ")
                    title_text = f"Nomination Template ({detail})"
            else:
                title_text = title_text.replace("_", " ").title()

            slides.append({
                "title": f"Week {week_num} - {title_text}",
                "path": os.path.relpath(img, output_file.parent).replace('\\', '/'),
                "desc": f"Demonstration step for Week {week_num}: {title_text}"
            })

    if not slides:
        print("No screenshots found.")
        return

    # Generate HTML
    html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Hera Demo Presentation</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 0;
            background-color: #1e1e1e;
            color: #f0f0f0;
            display: flex;
            flex-direction: column;
            height: 100vh;
        }}
        .header {{
            padding: 1rem;
            background-color: #2d2d2d;
            box-shadow: 0 2px 5px rgba(0,0,0,0.2);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .container {{
            flex: 1;
            display: flex;
            overflow: hidden;
        }}
        .sidebar {{
            width: 250px;
            background-color: #252526;
            overflow-y: auto;
            border-right: 1px solid #3e3e42;
        }}
        .slide-list {{
            list-style: none;
            padding: 0;
            margin: 0;
        }}
        .slide-item {{
            padding: 10px 15px;
            cursor: pointer;
            border-bottom: 1px solid #3e3e42;
            transition: background 0.2s;
            font-size: 0.9rem;
        }}
        .slide-item:hover {{
            background-color: #37373d;
        }}
        .slide-item.active {{
            background-color: #007acc;
            color: white;
        }}
        .viewer {{
            flex: 1;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            padding: 20px;
            background-color: #1e1e1e;
            position: relative;
        }}
        .viewer img {{
            max-width: 100%;
            max-height: 90%;
            box-shadow: 0 0 20px rgba(0,0,0,0.5);
            border: 1px solid #3e3e42;
        }}
        .caption {{
            margin-top: 1rem;
            font-size: 1.2rem;
            color: #ccc;
        }}
        .controls {{
            position: absolute;
            bottom: 20px;
            display: flex;
            gap: 10px;
        }}
        button {{
            padding: 10px 20px;
            background-color: #007acc;
            border: none;
            color: white;
            border-radius: 4px;
            cursor: pointer;
            font-size: 1rem;
        }}
        button:hover {{
            background-color: #005a9e;
        }}
        button:disabled {{
            background-color: #444;
            cursor: not-allowed;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h2>Hera Demo Flow</h2>
        <div>Use Arrow Keys to Navigate</div>
    </div>
    <div class="container">
        <div class="sidebar">
            <ul class="slide-list" id="slideList">
                <!-- Items populated by JS -->
            </ul>
        </div>
        <div class="viewer">
            <img id="currentImage" src="" alt="Slide">
            <div class="caption" id="currentCaption"></div>
            
            <div class="controls">
                <button id="prevBtn" onclick="prevSlide()">Previous</button>
                <button id="nextBtn" onclick="nextSlide()">Next</button>
            </div>
        </div>
    </div>

    <script>
        const slides = {str(slides)};
        let currentIndex = 0;

        const imgEl = document.getElementById('currentImage');
        const captionEl = document.getElementById('currentCaption');
        const listEl = document.getElementById('slideList');
        const prevBtn = document.getElementById('prevBtn');
        const nextBtn = document.getElementById('nextBtn');

        function init() {{
            // Build list
            slides.forEach((slide, index) => {{
                const li = document.createElement('li');
                li.className = 'slide-item';
                li.textContent = slide.title;
                li.onclick = () => showSlide(index);
                li.id = 'slide-' + index;
                listEl.appendChild(li);
            }});
            showSlide(0);
        }}

        function showSlide(index) {{
            if (index < 0 || index >= slides.length) return;
            currentIndex = index;
            
            const slide = slides[index];
            imgEl.src = slide.path;
            captionEl.textContent = slide.title;

            // Update active state in sidebar
            document.querySelectorAll('.slide-item').forEach(el => el.classList.remove('active'));
            document.getElementById('slide-' + index).classList.add('active');

            // Scroll sidebar
            document.getElementById('slide-' + index).scrollIntoView({{behavior: "smooth", block: "nearest"}});

            // Update buttons
            prevBtn.disabled = index === 0;
            nextBtn.disabled = index === slides.length - 1;
        }}

        function nextSlide() {{
            showSlide(currentIndex + 1);
        }}

        function prevSlide() {{
            showSlide(currentIndex - 1);
        }}

        // Keyboard nav
        document.addEventListener('keydown', (e) => {{
            if (e.key === 'ArrowRight' || e.key === ' ') nextSlide();
            if (e.key === 'ArrowLeft') prevSlide();
        }});

        init();
    </script>
</body>
</html>
    """

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    print(f"Presentation generated: {output_file}")


if __name__ == "__main__":
    demo_dir = Path(__file__).parent
    results_dir = demo_dir.parent / "demo_results" # Since hera_demo_runner saves to ../demo_results relative to itself?
    # Wait, check hera_demo_runner.py path logic
    # runner = DemoRunner(output_base) where output_base = Path(__file__).parent.parent / "demo_results"
    # If hera_demo_runner is in optimization/demo/, then parent.parent is optimization/
    # So results are in optimization/demo_results.
    
    # Correction: Let's assume standard layout.
    # If script in demo/, then __file__.parent is demo/
    # We want results in demo/demo_results or similar?
    # Let's check where the previous script puts it.
    
    # Previous script: output_base = Path(__file__).parent.parent / "demo_results"
    # If script is C:/.../optimisation/demo/hera_demo_runner.py
    # parent = demo/
    # parent.parent = optimisation/
    # So results in optimisation/demo_results
    
    project_root = demo_dir.parent
    results_dir = project_root / "demo_results"
    output_html = project_root / "demo_presentation.html"
    
    generate_presentation(results_dir, output_html)
