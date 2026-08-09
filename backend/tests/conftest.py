import os
import sys
import tempfile
from pathlib import Path

# Use a throwaway SQLite database for the test session, set before any
# application module is imported.
_tmpdir = tempfile.mkdtemp(prefix="clausefinder-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmpdir) / 'test.db'}"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
