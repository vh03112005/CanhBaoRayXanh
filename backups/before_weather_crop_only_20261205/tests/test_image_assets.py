import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


class ImageAssetTests(unittest.TestCase):
    def test_every_reference_image_is_local_and_attributed(self):
        sources = json.loads((ASSETS / "image_sources.json").read_text(encoding="utf-8"))

        self.assertGreaterEqual(len(sources), 9)
        for filename, metadata in sources.items():
            with self.subTest(filename=filename):
                self.assertTrue((ASSETS / filename).is_file())
                self.assertTrue(metadata["credit"])
                self.assertTrue(metadata["source"].startswith("https://"))
                self.assertTrue(metadata["license"])
                self.assertTrue(metadata["license_url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
