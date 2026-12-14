"""Local launcher: python3 -I -B lilac.py install [atlas.png]"""
from pathlib import Path
import runpy

if __name__ == "__main__":
    script = Path(__file__).resolve().parent / "plugins/lilac-dragon-pet/skills/lilac-dragon/scripts/pet.py"
    runpy.run_path(str(script), run_name="__main__")
