import os
import tempfile
from pathlib import Path

# Point test runs at an isolated temporary SQLite file before app modules load.
_TEST_DB_DIR = tempfile.mkdtemp(prefix="bargainiq_pytest_")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{Path(_TEST_DB_DIR) / 'test_bargainiq.db'}")
