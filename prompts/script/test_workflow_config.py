"""Offline structural/contract tests, not live model or feature-execution evidence."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import workflow_config as workflow

SCRIPT_DIR = Path(__file__).resolve().parent
PROMPTS_ROOT = SCRIPT_DIR.parent
WORKFLOW_DIR = PROMPTS_ROOT / "coding-agent"


def entry(config, index=1, complexity="medium", ownership="frontend", rule="fallback"):
    selection = workflow.select_routing(config, ownership, complexity, rule)
    return {"index": index, "phase": f"### Phase {index} — Scoped increment {index}", "status": "pending",
            "execution": {**selection, "reasoning_effort": "high", "complexity": complexity,
                          "reason": f"Increment {index} uses established contracts at {complexity} complexity."}}


def plan_for(rows, config):
    sections = ["# Synthetic fixture plan\n"]
    for row in rows:
        section = row["phase"] + "\n\n"
        if "execution" in row:
            section += "**Execution model**\n\n"
            section += "\n".join(f"- `{key}`: `{value}`" for key,value in row["execution"].items())
            resolved = workflow.resolve_execution(row, config)
            section += "\n\n**Verification ownership**\n\n`" + resolved["verification_owner"] + "`\n"
        section += "\n**Implementation tasks**\n\n"
        if "execution" in row and "complexity" in row["execution"]:
            section += "1. [low] Preserve the existing contract.\n2. [" + row["execution"]["complexity"] + "] Implement the prescribed change.\n"
        else:
            section += "1. Legacy unlabelled task.\n"
        section += "\n**Acceptance criteria**\n\nThe prescribed output is observable.\n"
        sections.append(section)
    return "\n".join(sections)


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.config = workflow.load_config()

    def test_default_routing_and_ownership(self):
        for level in ("low", "medium"):
            selection = workflow.select_routing(self.config, "frontend", level, "critical_or_complex")
            self.assertEqual(selection, self.config["routing"]["frontend"][level])
            self.assertEqual(selection["runtime"], "antigravity")
        high = workflow.select_routing(self.config, "frontend", "high", "critical_or_complex")
        self.assertEqual(high["runtime"], "codex")
        self.assertEqual(self.config["runtimes"]["codex"]["verification_owner"], "worker")
        self.assertEqual(self.config["runtimes"]["antigravity"]["verification_owner"], "coordinator")

    def test_non_frontend_ordered_roles(self):
        for rule in workflow.NON_FRONTEND_RULES:
            self.assertEqual(workflow.select_routing(self.config, "non_frontend", "high", rule), self.config["routing"]["non_frontend"][rule])

    def test_custom_registry_and_mapping_need_no_prompt_change(self):
        config = deepcopy(self.config)
        config["runtimes"]["antigravity"]["models"].append("custom-external-model")
        config["routing"]["frontend"]["low"]["model"] = "custom-external-model"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            loaded = workflow.load_config(path)
        self.assertEqual(workflow.select_routing(loaded, "frontend", "low")["model"], "custom-external-model")

    def test_malformed_configs_are_rejected(self):
        invalid = []
        for key,value in (("schema_version", 2), ("schema_version", True), ("runtimes", None), ("routing", [])):
            invalid.append({**deepcopy(self.config), key: value})
        for models in ([], [None], ["bad model"], ["duplicate", "duplicate"]):
            value = deepcopy(self.config)
            value["runtimes"]["codex"]["models"] = models
            invalid.append(value)
        for owner in (None, "provider", []):
            value = deepcopy(self.config)
            value["runtimes"]["antigravity"]["verification_owner"] = owner
            invalid.append(value)
        value = deepcopy(self.config)
        value["runtimes"]["unknown"] = value["runtimes"]["codex"]
        invalid.append(value)
        value = deepcopy(self.config)
        del value["routing"]["frontend"]["medium"]
        invalid.append(value)
        for selection in ({"runtime": "codex", "model": "unlisted"}, {"runtime": [], "model": "unlisted"}, {"runtime": "other", "model": "x"}, None):
            value = deepcopy(self.config)
            value["routing"]["frontend"]["low"] = selection
            invalid.append(value)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            for config in invalid:
                with self.subTest(config=config):
                    path.write_text(json.dumps(config), encoding="utf-8")
                    with self.assertRaises(workflow.WorkflowError):
                        workflow.load_config(path)

    def test_duplicate_keys_nan_and_missing_config_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            for content in ('{"schema_version":1,"schema_version":1}', '{"value":NaN}', 'not json'):
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(workflow.WorkflowError):
                    workflow.load_config(path)
            with self.assertRaises(workflow.WorkflowError):
                workflow.load_config(Path(folder) / "missing.json")

    def test_selection_returns_a_copy_and_invalid_classification_blocks(self):
        before = deepcopy(self.config)
        selection = workflow.select_routing(self.config, "frontend", "low")
        selection["model"] = "changed"
        self.assertEqual(before, self.config)
        for args in (("frontend", "unknown"), ("other", "low"), ("frontend", [])):
            with self.assertRaises(workflow.WorkflowError):
                workflow.select_routing(self.config, *args)


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.config = workflow.load_config()
        self.rows = [entry(self.config)]

    def test_complete_mirror_and_maximum_complexity(self):
        result = workflow.validate_artifacts(plan_for(self.rows, self.config), self.rows, self.config)
        self.assertEqual(result[0]["complexity"], "medium")
        self.assertEqual(result[0]["verification_owner"], "coordinator")

    def test_empty_template_is_valid_for_no_remaining_work(self):
        self.assertEqual(workflow.validate_artifacts("# All requirements already satisfied", [], self.config), [])
        self.assertEqual(workflow.read_json(WORKFLOW_DIR / "phased-implementation-execution-tracker.json"), [])

    def test_absent_execution_inherits_without_task_reclassification(self):
        self.rows[0].pop("execution")
        result = workflow.validate_artifacts(plan_for(self.rows, self.config), self.rows, self.config)
        self.assertEqual(result[0]["format"], "inherit")
        self.assertIsNone(result[0]["model"])
        self.assertIsNone(result[0]["complexity"])

    def test_three_field_native_assignment_preserves_effort_and_legacy(self):
        self.rows[0]["execution"] = {"model": self.config["runtimes"]["codex"]["models"][0], "reasoning_effort": "medium", "reason": "Historical assignment."}
        resolved = workflow.validate_artifacts(plan_for(self.rows, self.config), self.rows, self.config)[0]
        self.assertEqual(resolved["format"], "legacy")
        self.assertEqual(resolved["reasoning_effort"], "medium")
        self.assertIsNone(resolved["complexity"])

    def test_partial_null_and_unsupported_execution_block(self):
        complete = self.rows[0]["execution"]
        invalid = [None, {}, {key: complete[key] for key in workflow.LEGACY_FIELDS},
                   {**complete, "model": "unlisted"}, {**complete, "runtime": "codex"},
                   {**complete, "reasoning_effort": "medium"}, {**complete, "complexity": "extreme"},
                   {**complete, "reason": "<fill this>"}]
        invalid.extend({key:value for key,value in complete.items() if key != field} for field in workflow.ROUTING_FIELDS)
        for spec in invalid:
            with self.subTest(spec=spec):
                with self.assertRaises(workflow.WorkflowError):
                    workflow.validate_tracker([{**self.rows[0], "execution": spec}], self.config)

    def test_tracker_shape_status_indices_and_heading_must_match(self):
        invalid = [{}, [None], [{**self.rows[0], "index": True}], [{**self.rows[0], "index": 2}],
                   [{**self.rows[0], "status": "done"}], [{**self.rows[0], "phase": "### Phase 2 — Wrong index"}],
                   [self.rows[0], deepcopy(self.rows[0])]]
        for rows in invalid:
            with self.subTest(rows=rows):
                with self.assertRaises(workflow.WorkflowError):
                    workflow.validate_tracker(rows, self.config)

    def test_markdown_mismatch_duplicate_and_missing_values_block(self):
        text = plan_for(self.rows, self.config)
        mutations = [text.replace("complexity`: `medium", "complexity`: `high"),
                     text.replace("**Execution model**", "**Missing section**"),
                     text.replace("- `reasoning_effort`: `high`", ""),
                     text.replace("- `reasoning_effort`: `high`", "- `reasoning_effort`: `high`\n- `reasoning_effort`: `high`"),
                     text.replace(self.rows[0]["phase"], self.rows[0]["phase"] + " changed")]
        for value in mutations:
            with self.assertRaises(workflow.WorkflowError):
                workflow.validate_artifacts(value, self.rows, self.config)

    def test_unlabelled_tasks_wrong_aggregation_and_missing_tasks_block(self):
        text = plan_for(self.rows, self.config)
        for value in (text.replace("2. [medium]", "2."), text.replace("2. [medium]", "2. [high]"),
                      text.replace("**Implementation tasks**", "**Missing tasks**")):
            with self.assertRaises(workflow.WorkflowError):
                workflow.validate_artifacts(value, self.rows, self.config)

    def test_nested_high_core_task_controls_phase_level(self):
        rows = [entry(self.config, complexity="high")]
        text = plan_for(rows, self.config).replace("2. [high] Implement the prescribed change.", "2. [low] Add a wrapper.\n   - [high] Reconcile the coupled state.")
        self.assertEqual(workflow.validate_artifacts(text, rows, self.config)[0]["complexity"], "high")

    def test_fenced_examples_are_not_real_phases_or_tasks(self):
        text = plan_for(self.rows, self.config)
        text += "\n```markdown\n### Phase 99 — Not a phase\n1. unlabelled sample\n```\n"
        self.assertEqual(len(workflow.validate_artifacts(text, self.rows, self.config)), 1)
        with self.assertRaises(workflow.WorkflowError):
            workflow.validate_artifacts(text + "\n```\nnot closed", self.rows, self.config)

    def test_contradictory_verification_ownership_blocks(self):
        text = plan_for(self.rows, self.config).replace("`coordinator`", "`worker`")
        with self.assertRaisesRegex(workflow.WorkflowError, "verification_ownership_mismatch"):
            workflow.validate_artifacts(text, self.rows, self.config)

    def test_inherited_phase_with_stated_owner_conflict_blocks(self):
        self.rows[0].pop("execution")
        text = plan_for(self.rows, self.config).replace("**Implementation tasks**", "**Verification ownership**\n\n`coordinator`\n\n**Implementation tasks**")
        with self.assertRaisesRegex(workflow.WorkflowError, "verification_ownership_mismatch"):
            workflow.validate_artifacts(text, self.rows, self.config)

    def test_changed_role_defaults_do_not_reassign_existing_phase(self):
        old = deepcopy(self.rows[0]["execution"])
        self.config["routing"]["frontend"]["medium"] = deepcopy(self.config["routing"]["frontend"]["high"])
        selection = workflow.validate_artifacts(plan_for(self.rows, self.config), self.rows, self.config)[0]
        self.assertEqual(selection["model"], old["model"])
        self.assertEqual(self.rows[0]["execution"], old)


class CoordinatorContractTests(unittest.TestCase):
    def setUp(self):
        self.config = workflow.load_config()
        self.rows = [entry(self.config), entry(self.config, 2, "low", "non_frontend", "mechanical")]
        self.rows[0]["unknown"] = {"preserve": [1, 2]}

    def test_status_update_is_pure_and_preserves_all_metadata(self):
        before = deepcopy(self.rows)
        result = workflow.with_phase_status(self.rows, 1, "completed", acceptance_verified=True, expected_entry=deepcopy(self.rows[0]))
        self.assertEqual(self.rows, before)
        self.assertEqual(result[1], before[1])
        self.assertEqual({k:v for k,v in result[0].items() if k != "status"}, {k:v for k,v in before[0].items() if k != "status"})
        result[0]["unknown"]["preserve"].append(3)
        self.assertEqual(self.rows, before)

    def test_failed_acceptance_never_completes_tracker(self):
        before = deepcopy(self.rows)
        for evidence in (False, None, 1, "passed"):
            with self.assertRaisesRegex(workflow.WorkflowError, "acceptance_required"):
                workflow.with_phase_status(self.rows, 1, "completed", acceptance_verified=evidence)
        self.assertEqual(self.rows, before)
        blocked = workflow.with_phase_status(self.rows, 1, "blocked")
        self.assertEqual(blocked[0]["status"], "blocked")
        self.assertEqual(blocked[1], self.rows[1])

    def test_cannot_skip_or_reset_blocked_phase(self):
        with self.assertRaises(workflow.WorkflowError):
            workflow.with_phase_status(self.rows, 2, "completed", acceptance_verified=True)
        self.rows[0]["status"] = "blocked"
        for status in ("pending", "completed"):
            with self.assertRaises(workflow.WorkflowError):
                workflow.with_phase_status(self.rows, 1, status, acceptance_verified=True)

    def test_concurrent_entry_change_blocks(self):
        before = deepcopy(self.rows[0])
        self.rows[0]["execution"]["reason"] = "Concurrent change"
        with self.assertRaisesRegex(workflow.WorkflowError, "concurrent_entry_change"):
            workflow.with_phase_status(self.rows, 1, "completed", acceptance_verified=True, expected_entry=before)

    def test_checkpoint_selection_and_owner_are_frozen(self):
        frozen = workflow.freeze_phase(self.rows[0], self.config)
        workflow.validate_continuation(frozen, self.rows[0], self.config)
        for field,value in (("runtime", "codex"), ("model", "unlisted"), ("reasoning_effort", "medium"), ("complexity", "high")):
            changed = deepcopy(self.rows[0])
            changed["execution"][field] = value
            with self.assertRaises(workflow.WorkflowError):
                workflow.validate_continuation(frozen, changed, self.config)
        changed_config = deepcopy(self.config)
        changed_config["runtimes"]["antigravity"]["verification_owner"] = "worker"
        with self.assertRaises(workflow.WorkflowError):
            workflow.validate_continuation(frozen, self.rows[0], changed_config)

    def test_checkpoint_applicable_settings_and_limit(self):
        frozen = workflow.freeze_phase(self.rows[0], self.config)
        changed = deepcopy(self.config)
        changed["runtimes"]["antigravity"]["models"].append("another-model")
        with self.assertRaises(workflow.WorkflowError):
            workflow.validate_continuation(frozen, self.rows[0], changed)
        other = deepcopy(self.config)
        other["routing"]["frontend"]["medium"] = deepcopy(other["routing"]["frontend"]["high"])
        other["runtimes"]["codex"]["models"].append("other-native-model")
        workflow.validate_continuation(frozen, self.rows[0], other)
        for count in (1, 2, -1, True):
            with self.assertRaisesRegex(workflow.WorkflowError, "checkpoint_limit_reached"):
                workflow.validate_continuation(frozen, self.rows[0], self.config, continuations_used=count)

    def test_disposable_sequential_stub_run_stops_on_block(self):
        rows = [entry(self.config, n, "low", "frontend" if n in (1,4) else "non_frontend", "mechanical") for n in range(1,5)]
        observed = []
        with tempfile.TemporaryDirectory(prefix="phase workflow ü ") as folder:
            root = Path(folder)
            for n in range(1,5):
                selection = workflow.resolve_execution(rows[n-1], self.config)
                observed.append(selection["runtime"])
                if n == 3:
                    rows = workflow.with_phase_status(rows, n, "blocked")
                    break
                output = root / f"phase-{n}.txt"
                output.write_text(str(n), encoding="utf-8")  # offline worker stub
                self.assertEqual(output.read_text(), str(n))  # independent acceptance
                rows = workflow.with_phase_status(rows, n, "completed", acceptance_verified=True)
            self.assertFalse((root / "phase-4.txt").exists())
        self.assertEqual(observed, ["antigravity", "codex", "codex"])
        self.assertEqual([row["status"] for row in rows], ["completed", "completed", "blocked", "pending"])


class PortabilityTests(unittest.TestCase):
    def test_copied_packages_validate_from_unrelated_project_roots(self):
        config = workflow.load_config()
        with tempfile.TemporaryDirectory(prefix="portable workflow ü ") as folder:
            for label, owners in (("single app", ["src"]), ("mono 例", ["apps/browser", "services/api"])):
                root = Path(folder) / label
                root.mkdir()
                for owner in owners:
                    (root / owner).mkdir(parents=True)
                package = root / "tools" / "workflow kit"
                shutil.copytree(WORKFLOW_DIR, package / "coding-agent", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                shutil.copytree(SCRIPT_DIR, package / "script", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
                docs = root / "notes"
                docs.mkdir()
                rows = [entry(config), entry(config, 2, "low", "non_frontend", "mechanical")]
                plan, tracker = docs / "plan.md", docs / "tracker.json"
                plan.write_text(plan_for(rows, config), encoding="utf-8")
                tracker.write_text(json.dumps(rows), encoding="utf-8")
                before = (plan.read_bytes(), tracker.read_bytes())
                result = subprocess.run([sys.executable, "-B", str(package / "script" / "workflow_config.py"), "--plan", str(plan), "--tracker", str(tracker)], cwd=root, capture_output=True, text=True, encoding="utf-8", check=False)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                value = json.loads(result.stdout)
                self.assertEqual(value["phases"], 2)
                self.assertFalse(value["availability_checked"])
                self.assertFalse(value["semantic_classification_checked"])
                self.assertEqual((plan.read_bytes(), tracker.read_bytes()), before)
                result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", str(package / "script"), "-p", "test_run_antigravity_phase.py", "-q"], cwd=root, capture_output=True, text=True, encoding="utf-8", check=False)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_cli_config_override_and_paired_arguments(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = root / "custom.json"
            config.write_bytes((WORKFLOW_DIR / "workflow-config.json").read_bytes())
            for args, code in ((["--config", str(config)], 0), (["--plan", "missing.md"], 1), (["--tracker", "missing.json"], 1), (["--config", "missing.json"], 1)):
                result = subprocess.run([sys.executable, "-B", str(SCRIPT_DIR / "workflow_config.py"), *args], cwd=root, capture_output=True, text=True, encoding="utf-8", check=False)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                self.assertEqual(len(result.stdout.splitlines()), 1)
                self.assertEqual(json.loads(result.stdout)["status"], "VALID" if code == 0 else "INVALID")


if __name__ == "__main__":
    unittest.main()
