"""This fork's AltStore: where siboot gets it, and the list altstore.py writes."""

import hashlib
import json
import os
import plistlib
import sys
import tempfile
import unittest
import zipfile

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import altstore  # noqa: E402
from siboot import REPOSITORY, catalog, update  # noqa: E402

URL = "https://github.com/Dookie234/AltStore/releases/download/v/AltStore.ipa"


class Answer:
    ok, status = True, 200

    def __init__(self, doc):
        self.doc = doc

    def json(self):
        return self.doc


class AltStore(unittest.TestCase):
    def setUp(self):
        fd, self.ipa = tempfile.mkstemp(suffix=".ipa")
        os.close(fd)
        self.addCleanup(os.remove, self.ipa)
        self.write("com.rileytestut.AltStore")
        self.asked = []
        kept = catalog.client
        self.addCleanup(setattr, catalog, "client", kept)

    def write(self, bundle_id):
        with zipfile.ZipFile(self.ipa, "w") as z:
            z.writestr("Payload/AltStore.app/Info.plist", plistlib.dumps({
                "CFBundleIdentifier": bundle_id, "CFBundleShortVersionString": "2.3.5",
                "CFBundleVersion": "80", "MinimumOSVersion": "17.4"}))

    def serve(self, doc):
        test = self

        class Client:
            def get(self, url):
                test.asked.append(url)
                return Answer(doc)
        catalog.client = lambda *a, **k: Client()

    def test_siboot_takes_altstore_from_this_fork_only(self):
        self.serve(json.loads(json.dumps(altstore.source(self.ipa, URL))))
        r = catalog.latest(catalog.ALTSTORE, catalog.STABLE, "27.2")
        self.assertEqual(self.asked, ["https://raw.githubusercontent.com/Dookie234/siboot/main/altstore.json"])
        self.assertEqual((r.version, r.url), ("2.3.5", URL))
        with open(self.ipa, "rb") as f:
            self.assertEqual(r.sha256, hashlib.sha256(f.read()).hexdigest())

    def test_an_older_ios_is_told_there_is_none(self):
        self.serve(altstore.source(self.ipa, URL))
        with self.assertRaises(catalog.CatalogError):
            catalog.latest(catalog.ALTSTORE, catalog.STABLE, "17.0")

    def test_only_altstore_over_https_is_listed(self):
        with self.assertRaises(SystemExit):
            altstore.source(self.ipa, "http://example.com/AltStore.ipa")
        self.write("com.example.other")
        with self.assertRaises(SystemExit):
            altstore.source(self.ipa, URL)

    def test_updates_come_from_this_fork(self):
        self.assertEqual(REPOSITORY, "Dookie234/siboot")
        self.assertTrue(update.bases())
        for base in update.bases():
            self.assertIn("Dookie234/siboot", base)


if __name__ == "__main__":
    unittest.main()
