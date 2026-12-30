"""Offline compact worker-result contracts; no provider or feature acceptance."""
import json
import unittest

from worker_result import WorkerResultError, validate_worker_result, validate_phase_status


PATH = "docs/checkpoints/phase-8.md"


def result(status="completed"):
    return {"schema_version": 1, "phase_index": 8, "status": status,
            "summary": "Implemented the assigned client contracts.",
            "checks": {"focused": "passed", "build": "passed"},
            "evidence_path": PATH, "next_action": None if status == "completed" else "Review the recorded boundary."}


def validate(value, **kwargs):
    return validate_worker_result(json.dumps(value), expected_phase_index=8,
                                  expected_evidence_path=PATH, required_check_ids=["focused", "build"], **kwargs)


class PhaseStatusTests(unittest.TestCase):
    def parse(self, value):
        return validate_phase_status(json.dumps(value), expected_phase_index=8)

    def test_completed_and_blocked_have_only_three_fields(self):
        for blocker in (None, "Provide the approved fixture."):
            value = {"phase_index": 8, "status": "completed" if blocker is None else "blocked", "blocker": blocker}
            self.assertEqual(self.parse(value), value)

    def test_shape_phase_status_and_blocker_are_strict(self):
        valid = {"phase_index": 8, "status": "completed", "blocker": None}
        cases = [[], {}, {**valid, "extra": True}]
        for field, value in (("phase_index", True), ("phase_index", 0), ("phase_index", 9),
                             ("status", "checkpoint"), ("status", "verification_required"),
                             ("blocker", "unexpected")):
            cases.append({**valid, field: value})
        for blocker in (None, "", "   ", 3, "x" * 401):
            cases.append({**valid, "status": "blocked", "blocker": blocker})
        for field in valid:
            cases.append({key: value for key, value in valid.items() if key != field})
        for value in cases:
            with self.subTest(value=value), self.assertRaises(WorkerResultError):
                self.parse(value)
        for phase in (True, 0, "8"):
            with self.assertRaises(WorkerResultError):
                validate_phase_status(json.dumps(valid), expected_phase_index=phase)

    def test_no_duplicate_keys_prose_legacy_nonfinite_or_invalid_unicode(self):
        for raw in ('{"phase_index":8,"phase_index":8,"status":"completed","blocker":null}',
                    'COMPLETED', '```json\n{}\n```', '{} trailing',
                    '{"phase_index":8,"status":"blocked","blocker":NaN}',
                    '{"phase_index":8,"status":"blocked","blocker":"\\ud800"}'):
            with self.subTest(raw=raw), self.assertRaises(WorkerResultError):
                validate_phase_status(raw, expected_phase_index=8)

    def test_utf8_byte_and_character_limits(self):
        value = {"phase_index": 8, "status": "blocked", "blocker": "ü" * 400}
        raw = json.dumps(value, ensure_ascii=False)
        exact = raw + " " * (1024 - len(raw.encode("utf-8")))
        self.assertEqual(validate_phase_status(exact, expected_phase_index=8), value)
        with self.assertRaises(WorkerResultError):
            validate_phase_status(exact + " ", expected_phase_index=8)
        with self.assertRaises(WorkerResultError):
            self.parse({**value, "blocker": "😀" * 400})

    def test_minimal_blocker_never_echoes_credentials(self):
        for blocker in ("Bearer do-not-log", "password=do-not-log", "api_key=do-not-log"):
            with self.assertRaises(WorkerResultError) as error:
                self.parse({"phase_index": 8, "status": "blocked", "blocker": blocker})
            self.assertNotIn("do-not-log", str(error.exception))


class WorkerResultTests(unittest.TestCase):
    def test_completed_and_optional_extra(self):
        value = result()
        value["checks"]["extra-1"] = "passed"
        self.assertEqual(validate(value), value)

    def test_verification_required_keeps_unrun_check_visible(self):
        value = result("verification_required")
        value["checks"]["build"] = "not_run"
        self.assertEqual(validate(value), value)

    def test_blocked_and_checkpoint(self):
        for status in ("blocked", "checkpoint"):
            value = result(status)
            value["checks"]["build"] = "not_run"
            self.assertEqual(validate(value), value)

    def test_completion_and_verification_cannot_hide_failure_or_missing_check(self):
        cases = []
        for status in ("completed", "verification_required", "checkpoint"):
            value = result(status)
            value["checks"]["build"] = "failed"
            cases.append(value)
        value = result(); value["checks"]["build"] = "not_run"; cases.append(value)
        value = result(); del value["checks"]["build"]; cases.append(value)
        cases.append(result("verification_required"))
        for value in cases:
            with self.subTest(value=value), self.assertRaises(WorkerResultError): validate(value)

    def test_strict_shapes_and_values(self):
        cases = []
        for key, value in (("schema_version", True), ("schema_version", 2), ("phase_index", True),
                           ("phase_index", 9), ("status", "unknown"), ("summary", ""),
                           ("summary", "x" * 401), ("checks", []), ("next_action", "unexpected")):
            candidate = result(); candidate[key] = value; cases.append(candidate)
        for key in result():
            candidate = result(); del candidate[key]; cases.append(candidate)
        candidate = result(); candidate["raw_log"] = "not allowed"; cases.append(candidate)
        for check, status in (("unknown", "passed"), ("extra bad", "passed"), ("extra-1", "skipped")):
            candidate = result(); candidate["checks"][check] = status; cases.append(candidate)
        for candidate in cases:
            with self.subTest(candidate=candidate), self.assertRaises(WorkerResultError): validate(candidate)

    def test_paths_and_phase_binding(self):
        for path in ("../outside.md", "/absolute.md", "C:/outside.md", "common\\phase.md", "common/./phase.md", "other.md"):
            value = result(); value["evidence_path"] = path
            with self.subTest(path=path), self.assertRaises(WorkerResultError): validate(value)
        for phase in (0, True, "8"):
            with self.subTest(phase=phase), self.assertRaises(WorkerResultError):
                validate_worker_result(json.dumps(result()), expected_phase_index=phase,
                                       expected_evidence_path=PATH, required_check_ids=["focused"])

    def test_duplicate_keys_non_json_and_no_legacy_fallback(self):
        for text in ("COMPLETED", "```json\n{}\n```", "{} trailing", '{"schema_version":1,"schema_version":1}',
                     json.dumps(result()).replace('"passed"', 'NaN', 1)):
            with self.subTest(text=text), self.assertRaises(WorkerResultError):
                validate_worker_result(text, expected_phase_index=8, expected_evidence_path=PATH,
                                       required_check_ids=["focused", "build"])

    def test_utf8_payload_and_action_limits(self):
        value = result("blocked"); value["next_action"] = "x" * 241
        with self.assertRaises(WorkerResultError): validate(value)
        text = json.dumps(result()) + " " * 4096
        with self.assertRaises(WorkerResultError):
            validate_worker_result(text, expected_phase_index=8, expected_evidence_path=PATH, required_check_ids=["focused"])
        raw = json.dumps(result())
        exact = raw + " " * (4096 - len(raw.encode("utf-8")))
        self.assertEqual(validate_worker_result(exact, expected_phase_index=8, expected_evidence_path=PATH,
                         required_check_ids=["focused", "build"]), result())
        value = result(); value["summary"] = "\u00e4" * 400
        self.assertEqual(validate(value), value)

    def test_credentials_in_text_are_rejected_without_echoing_them(self):
        for text in ("Bearer do-not-log", "password=do-not-log", "api_key=do-not-log"):
            for field in ("summary", "next_action"):
                value = result("blocked"); value[field] = text
                with self.assertRaises(WorkerResultError) as error: validate(value)
                self.assertNotIn("do-not-log", str(error.exception))

    def test_escaped_lone_surrogates_are_rejected_and_valid_unicode_is_supported(self):
        for field in ("summary", "next_action", "evidence_path"):
            value = result("blocked"); value[field] = chr(0xD800)
            with self.subTest(field=field), self.assertRaises(WorkerResultError): validate(value)
        with self.assertRaises(WorkerResultError):
            validate_worker_result(json.dumps(result()), expected_phase_index=8,
                                   expected_evidence_path=chr(0xD800), required_check_ids=["focused"])
        value = result(); value["evidence_path"] = "reports/\u00fcberblick-\u4e2d\u6587.md"
        self.assertEqual(validate_worker_result(json.dumps(value), expected_phase_index=8,
                         expected_evidence_path=value["evidence_path"], required_check_ids=["focused", "build"]), value)


if __name__ == "__main__":
    unittest.main()
