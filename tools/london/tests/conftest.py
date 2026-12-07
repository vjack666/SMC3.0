"""Windows-friendly temporary paths with inherited workspace ACLs.

The managed Windows runner cannot traverse Python's owner-only (0700) temp
directories. Use ordinary inherited directory permissions for test fixtures.
"""
import os
import shutil
import stat
import tempfile
import uuid
from pathlib import Path

import pytest


@pytest.fixture
def tmp_path(request):
    path = Path(tempfile.gettempdir()) / (
        "ict3-pytest-" + request.node.name + "-" + uuid.uuid4().hex
    )
    os.mkdir(path, 0o777)
    try:
        yield path
    finally:
        def make_writable_and_retry(function, name, error):
            # Git creates read-only object files on Windows. These paths are
            # created by this fixture inside its unique temporary root.
            os.chmod(name, stat.S_IWRITE | stat.S_IREAD)
            function(name)

        shutil.rmtree(path, onerror=make_writable_and_retry)
