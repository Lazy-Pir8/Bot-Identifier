"""Keep tests away from the real database, archive and network."""
import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="rbi-tests-")
os.environ["DB_PATH"] = os.path.join(_tmp, "test.sqlite")
os.environ["ARCHIVE_DB_PATH"] = os.path.join(_tmp, "archive.sqlite")
