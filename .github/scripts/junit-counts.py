"""Prints the counts of one test file, and the names of failed and skipped tests with the kind of error."""
import os
import sys
import xml.etree.ElementTree as ET

name, path, code = sys.argv[1:]
if not os.path.exists(path):
    print(f"{name}: no result, the run ended with code {code}")
    sys.exit()
cases = list(ET.parse(path).getroot().iter("testcase"))
kinds = {k: [c for c in cases if c.find(k) is not None] for k in ("failure", "error", "skipped")}
passed = len(cases) - sum(map(len, kinds.values()))
print(f"{name}: {passed} passed, " + ", ".join(f"{len(v)} {k}" for k, v in kinds.items()) + f" (code {code})")
for kind, found in kinds.items():
    for c in found:
        why = "" if kind == "skipped" else " - " + (c.find(kind).get("message") or "").split(":")[0][:60]
        print(f"   {kind}: {c.get('name').encode('ascii', 'backslashreplace').decode()}{why}")
