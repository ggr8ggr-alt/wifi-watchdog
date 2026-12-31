import sys
from pathlib import Path

# Lets the tests import wifi_watchdog.py from the parent folder
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
