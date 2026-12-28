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

    def direct(self, *responses):
        url = "https://media.example/clip.mp4"
        self.enterContext(patch.dict("os.environ", {"VHS_ALLOWED_URL_HOSTS": "media.example"}))
        replies = []
        for status, data, size in responses:
            response = Mock(status_code=status, headers={"Content-Length": str(size)})
            response.iter_content.return_value = [data]
            replies.append((None, False, response, float("inf")))
        requests = self.enterContext(patch.object(self.net, "_bounded_requests_open", side_effect=replies))
        return url, requests

    def test_no_content_then_same_url_retries(self):
        from io import BytesIO
        import av

        buf = BytesIO()
        with av.open(buf, "w", format="mp4") as movie:
            stream = movie.add_stream("libx264", rate=8)
            stream.width = stream.height = 16
            stream.pix_fmt = "yuv420p"
            frame = av.VideoFrame(16, 16, "yuv420p")
            for plane in frame.planes:
                plane.update(bytes(plane.buffer_size))
            for packet in stream.encode(frame) + stream.encode(None):
                movie.mux(packet)
        data = buf.getvalue()
        url, requests = self.direct((204, b"", 0), (200, data, len(data)))
        with self.assertRaises(ValueError):
            self.utils.try_download_video(url)
        self.assertNotIn(url, self.utils.download_history)
        self.assertEqual(list(Path(self.utils.folder_paths.get_temp_directory()).iterdir()), [])
        path = self.utils.try_download_video(url)
        self.assertEqual(requests.call_count, 2)
        self.assertEqual(Path(path).read_bytes(), data)
        with av.open(path) as movie:
            self.assertEqual(len(list(movie.decode(video=0))), 1)
        self.assertEqual(self.utils.try_download_video(url), path)
        self.assertEqual(requests.call_count, 2)

    def test_processing_page_then_valid_media_retries(self):
        page = b"<html><body>Processing</body></html>"
        url, requests = self.direct((200, page, len(page)), (200, b"media", 5))
        responses = list(requests.side_effect)
        responses[0][2].headers["Content-Type"] = "Text/HTML; charset=UTF-8"
        requests.side_effect = responses
        with self.assertRaises(ValueError):
            self.utils.try_download_video(url)
        self.assertNotIn(url, self.utils.download_history)
        self.assertEqual(list(Path(self.utils.folder_paths.get_temp_directory()).iterdir()), [])
        path = self.utils.try_download_video(url)
        self.assertEqual(Path(path).read_bytes(), b"media")
        self.assertEqual(requests.call_count, 2)

    def test_unlabelled_html_and_stale_page_are_not_cached(self):
        page = b"\xef\xbb\xbf \n<!DOCTYPE html><html>Waiting</html>"
        url, requests = self.direct((200, page, len(page)), (200, b"media", 5))
        with self.assertRaises(RuntimeError):
            self.utils.try_download_video(url)
        self.assertNotIn(url, self.utils.download_history)
        directory = Path(self.utils.folder_paths.get_temp_directory())
        self.assertEqual(list(directory.iterdir()), [])
        cached = directory / "old.mp4"
        cached.write_bytes(page)
        self.utils.download_history[url] = str(cached)
        self.assertEqual(Path(self.utils.try_download_video(url)).read_bytes(), b"media")
        self.assertFalse(cached.exists())
        self.assertEqual(requests.call_count, 2)

    def test_empty_or_incomplete_media_never_cached(self):
        url, requests = self.direct((200, b"", 0), (206, b"part", 4), (200, b"part", 8))
        for _ in range(3):
            with self.assertRaises(ValueError):
                self.utils.try_download_video(url)
            self.assertNotIn(url, self.utils.download_history)
            self.assertEqual(list(Path(self.utils.folder_paths.get_temp_directory()).iterdir()), [])
        self.assertEqual(requests.call_count, 3)

    def test_empty_cache_hit_is_removed_and_retried(self):
        url, requests = self.direct((200, b"fresh", 5))
        stale = Path(self.utils.folder_paths.get_temp_directory()) / "empty.mp4"
        stale.touch()
        self.utils.download_history[url] = str(stale)
        path = self.utils.try_download_video(url)
        self.assertFalse(stale.exists())
        self.assertEqual(requests.call_count, 1)
        self.assertEqual(Path(path).read_bytes(), b"fresh")

    def test_empty_extractor_output_is_rejected(self):
        url, _ = self.direct()
        empty = Path(self.utils.folder_paths.get_temp_directory()) / "empty.mp4"
        empty.touch()
        self.utils.get_ytdl_path.return_value = "extractor"
        with patch.object(self.utils, "_download_with_extractor", return_value=str(empty)):
            with self.assertRaises(RuntimeError):
                self.utils.try_download_video(url)
        self.assertNotIn(url, self.utils.download_history)
