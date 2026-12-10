"""Run tests from the reorganized repository, independent of working directory."""
import sys, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'01_Application'))
raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover(str(HERE))).wasSuccessful())
