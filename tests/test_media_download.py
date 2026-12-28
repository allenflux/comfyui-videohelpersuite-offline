"""Run without a server, external downloader or network access."""
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import Mock, patch


class MediaDownloads(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / "videohelpersuite"
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        package = "media_test.videohelpersuite"
        modules = {
            "folder_paths": Mock(get_temp_directory=lambda: temp.name),
            "torch": Mock(), "server": Mock(), "media_test._offline_memory": Mock(),
            package: ModuleType(package), package + ".logger": Mock(),
        }
        modules[package].__path__ = [str(root)]
        override = patch.dict(sys.modules, modules)
        override.start()
        self.addCleanup(override.stop)
        spec = importlib.util.spec_from_file_location(package + ".utils", root / "utils.py")
        self.utils = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.utils)
        self.utils.get_ytdl_path = Mock(return_value=None)
        self.net = __import__(package + "._safe_net", fromlist=["*"])

    def test_no_downloader_still_validates(self):
        with patch.dict("os.environ", {"VHS_ALLOWED_URL_HOSTS": ""}):
            with self.assertRaises(ValueError):
                self.utils.try_download_video("http://localhost/video")
        self.utils.get_ytdl_path.assert_not_called()

    def test_direct_media_is_local_and_rechecked_on_cache_hits(self):
        def save(url, path, **options):
            self.assertTrue(options["validate_ssrf"])
            self.assertGreater(options["max_bytes"], 0)
            Path(path).write_bytes(b"media")

        url = "https://media.example/foo.mp4?part=3"
        with patch.dict("os.environ", {"VHS_ALLOWED_URL_HOSTS": "media.example"}), \
                patch.object(self.net, "bounded_download_to_file", side_effect=save) as download:
            path = self.utils.try_download_video(url)
            self.assertTrue(path.endswith(".mp4"))
            self.assertEqual(self.utils.try_download_video(url), path)
            self.assertEqual(download.call_count, 1)
            Path(path).unlink()
            self.assertEqual(self.utils.try_download_video(url), path)
            self.assertEqual(download.call_count, 2)
            with patch.object(self.net, "validate_remote_url", side_effect=ValueError):
                with self.assertRaises(ValueError):
                    self.utils.try_download_video(url)
