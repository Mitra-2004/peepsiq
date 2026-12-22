import gzip
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hosted import BlobSnapshots, Conflict, StorageError, MAX_BYTES

class Response(io.BytesIO):
    def __init__(self, data, headers):
        super().__init__(data)
        self.headers = headers

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.store = BlobSnapshots("vercel_blob_rw_teststore_fixture")

    def test_read_preserves_version(self):
        with patch("hosted.urlopen", return_value=Response(gzip.compress(b"sqlite"), {"ETag": "v1"})):
            self.assertEqual(self.store.fetch("fixture"), (b"sqlite", "v1"))

    def test_missing_blob_returns_empty_workspace(self):
        with patch("hosted.urlopen", side_effect=HTTPError("https://example.invalid",404,"missing",{},None)):
            self.assertEqual(self.store.fetch("fixture"), (None, None))

    def test_write_conflict_and_size_limit(self):
        with patch("hosted.urlopen", side_effect=HTTPError("https://example.invalid",412,"conflict",{},None)):
            with self.assertRaises(Conflict):
                self.store.save("fixture", b"sqlite", "v1")
        with patch("hosted.urlopen") as request:
            with self.assertRaises(StorageError):
                self.store.save("fixture", b"x" * (MAX_BYTES+1), None)
            request.assert_not_called()

if __name__ == "__main__":
    unittest.main()
