from pathlib import Path
import runpy


runpy.run_path(str(Path(__file__).with_name("single_page_app.py")), run_name="__main__")
