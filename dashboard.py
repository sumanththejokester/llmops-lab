import runpy
from pathlib import Path


dashboard_path = (
    Path(__file__).parent
    / "app"
    / "dashboard"
    / "app.py"
)

runpy.run_path(
    str(dashboard_path),
    run_name="__main__",
)