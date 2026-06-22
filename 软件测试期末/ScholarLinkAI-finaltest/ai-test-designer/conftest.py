import sys
from pathlib import Path

# Add src/ to sys.path so tests can import modules directly
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
