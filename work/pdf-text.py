"""Return one searchable text string per PDF page."""
import json
import sys

import pymupdf

with pymupdf.open(sys.argv[1]) as document:
    json.dump([page.get_text() for page in document], sys.stdout)
