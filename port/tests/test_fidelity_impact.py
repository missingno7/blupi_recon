"""Asset-free regression tests for the historical-to-port impact gate."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import check_fidelity as gate


class RetirementTests(unittest.TestCase):
    def setUp(self):
        self.path = "evidence/equivalence/sb1-eggbert-en/WindowProc.json"
        self.target = "sb1/eggbert/en"
        self.entry = dict(certificate=self.path, symbol="WindowProc")
        self.old = json.dumps(dict(status="EQUIVALENT", target=self.target,
                                   declaration=self.entry), indent=2).encode()
        self.record = dict(target=self.target, symbol="WindowProc", sha256=gate.digest(self.old),
                           reason="Replaced by a strict match.")
        self.base = dict(schema=1, edges=[], supported_targets=[self.target], excluded_targets={},
                         not_relevant={}, reviewed_files={})
        self.head = dict(self.base, retired_certificates={self.path: self.record})

    def impact(self, *, change=None, declared=True, active=False, restored=False):
        path = change or self.path
        before, after = gate.Tree("base"), gate.Tree("head")
        for tree, mapping, entries, present in (
                (before, self.base, [self.entry] if declared else [], True),
                (after, self.head, [self.entry] if active else [], restored)):
            files = {gate.MAP: json.dumps(mapping).encode(), "recon.json": b"{}",
                     "targets.json": json.dumps({"targets": {
                         self.target: {"equivalent_functions": entries}}}).encode()}
            if present:
                files[path] = self.old
            tree.read = files.get
            tree.files = lambda root: set()
        with patch.object(gate, "Tree", side_effect=[before, after]), \
                patch.object(gate, "git", return_value=path.encode() + b"\0"), \
                patch.object(gate, "shares", return_value=set()), \
                contextlib.redirect_stdout(io.StringIO()):
            return gate.impact("base", "head")

    def test_exact_deleted_proof_with_normalized_line_endings(self):
        self.old = self.old.replace(b"\n", b"\r\n")
        self.assertEqual(self.impact(), 0)

    def test_unrelated_or_unrecorded_deletion(self):
        self.assertEqual(self.impact(change="tools/build.py"), 1)
        self.head.pop("retired_certificates")
        self.assertEqual(self.impact(), 1)

    def test_changed_proof_or_missing_base_declaration(self):
        self.assertEqual(self.impact(declared=False), 1)
        self.old += b" "
        self.assertEqual(self.impact(), 1)

    def test_still_active_or_restored(self):
        self.assertEqual(self.impact(active=True), 1)
        self.assertEqual(self.impact(restored=True), 1)

    def test_cannot_reuse_a_previous_retirement(self):
        self.base["retired_certificates"] = self.head["retired_certificates"]
        self.assertEqual(self.impact(), 1)

    def test_hash_alone_cannot_retire_a_non_proof(self):
        proof = json.loads(self.old)
        proof["status"] = "MISMATCH"
        self.old = json.dumps(proof).encode()
        self.record["sha256"] = gate.digest(self.old)
        self.assertEqual(self.impact(), 1)

    def test_record_cannot_cover_a_source_path(self):
        self.path = "src/event.cpp"
        self.entry["certificate"] = self.path
        self.head["retired_certificates"] = {self.path: self.record}
        proof = json.loads(self.old)
        proof["declaration"] = self.entry
        self.old = json.dumps(proof).encode()
        self.record["sha256"] = gate.digest(self.old)
        self.assertEqual(self.impact(), 1)

    def test_mismatched_metadata(self):
        for key, value in (("target", "sb1/eggbert/fr"), ("symbol", "DoInit"), ("reason", "  ")):
            with self.subTest(key=key), patch.dict(self.record, {key: value}):
                self.assertEqual(self.impact(), 1)


if __name__ == "__main__":
    unittest.main()
