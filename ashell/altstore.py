#!/usr/bin/env python3
"""Writes altstore.json, the list siboot gets AltStore from, for an IPA built
from Dookie234/AltStore and the address it is out at:

    python3 ashell/altstore.py AltStore.ipa https://github.com/Dookie234/AltStore/releases/download/…/AltStore.ipa
"""

import datetime
import hashlib
import json
import os
import plistlib
import re
import sys
import zipfile

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "altstore.json")
BUNDLE_ID = "com.rileytestut.AltStore"


def source(ipa, url, date=None):
    if not url.startswith("https://"):
        sys.exit("the address has to be https://")
    with zipfile.ZipFile(ipa) as z:
        name = next((n for n in z.namelist() if re.fullmatch(r"Payload/[^/]+\.app/Info\.plist", n)), None)
        if name is None:
            sys.exit("%s isn't an IPA" % ipa)
        info = plistlib.loads(z.read(name))
    if info.get("CFBundleIdentifier") != BUNDLE_ID:
        sys.exit("%s is %s, not AltStore" % (ipa, info.get("CFBundleIdentifier")))
    with open(ipa, "rb") as f:
        data = f.read()
    return {
        "name": "AltStore with WireGuard (unofficial)",
        "identifier": "io.github.dookie234.altstore",
        "apps": [{
            "name": "AltStore",
            "bundleIdentifier": BUNDLE_ID,
            "developerName": "Riley Testut, changed by Dookie234",
            "localizedDescription": "AltStore Classic, which also connects through WireGuard. "
                                    "Source: https://github.com/Dookie234/AltStore",
            "versions": [{
                "version": info["CFBundleShortVersionString"],
                "buildVersion": info["CFBundleVersion"],
                "date": date or datetime.date.today().isoformat(),
                "downloadURL": url,
                "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "minOSVersion": info["MinimumOSVersion"],
            }],
        }],
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    made = source(sys.argv[1], sys.argv[2])
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(made, f, indent=2)
        f.write("\n")
    v = made["apps"][0]["versions"][0]
    print("AltStore %s (%s), iOS %s or later, SHA-256 %s" % (v["version"], v["buildVersion"], v["minOSVersion"], v["sha256"]))
