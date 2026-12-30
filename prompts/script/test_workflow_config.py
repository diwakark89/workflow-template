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

import phase_invocation as invocation
import workflow_config as workflow

SCRIPT_DIR = Path(__file__).resolve().parent
PROMPTS_ROOT = SCRIPT_DIR.parent
WORKFLOW_DIR = PROMPTS_ROOT / "coding-agent"
CHATGPT_CONFIG_PATH = WORKFLOW_DIR / "chatgpt-workflow-config.json"
CLAUDE_CONFIG_PATH = WORKFLOW_DIR / "claude-workflow-config.json"
GEMINI_CONFIG_PATH = WORKFLOW_DIR / "gemini-workflow-config.json"
PROMPTS = (
    "implementation-phase-create-prompt.md",
    "implementation-phase-sub-agent-executor.md",
    "implementation-plan-phase-exec.md",
)
CANONICAL_FILES = (
    "README.md",
    *("coding-agent/" + name for name in (
        *PROMPTS, "phased-implementation-execution-tracker.json",
        CHATGPT_CONFIG_PATH.name, CLAUDE_CONFIG_PATH.name, GEMINI_CONFIG_PATH.name)),
    *("script/" + name for name in (
        "workflow_config.py", "run-antigravity-phase.py", "test_workflow_config.py",
        "test_run_antigravity_phase.py", "run-phase-command.py", "test_run_phase_command.py", "phase_invocation.py")),
    "script/worker_result.py", "script/test_worker_result.py",
)


def copy_package(source, destination):
    """Copy the complete canonical grouped package, never archives or unrelated prompts."""
    for relative in CANONICAL_FILES:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / relative, target)


def gemini_config():
    """Load the single-runtime Gemini/Antigravity config."""
    return workflow.load_config(GEMINI_CONFIG_PATH)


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


def worker_contract():
    return {"protocol": "compact-json-v1", "evidence_path": "reports/phase-1.md",
            "checks": [{"id": "focused", "stage": "acceptance", "argv": ["python", "-B", "test.py"],
                        "cwd": ".", "env": {}, "expected_evidence": "Offline contract checks pass."}],
            "references": ["AGENTS.md"], "additional_verification": "Scoped tools and fixtures only."}


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.config = gemini_config()

    def test_default_routing_and_ownership(self):
        for level in ("low", "medium", "high"):
            selection = workflow.select_routing(self.config, "frontend", level, "critical_or_complex")
            self.assertEqual(selection, self.config["routing"]["frontend"][level])
            self.assertEqual(selection["runtime"], "antigravity")
        self.assertEqual(self.config["runtimes"]["antigravity"]["verification_owner"], "worker")
        self.assertEqual(set(self.config["runtimes"]), {"antigravity"})

    def test_v2_defaults_route_every_bucket_to_a_native_worker(self):
        config = workflow.load_config(CHATGPT_CONFIG_PATH)
        self.assertEqual(set(config["runtimes"]), {"codex"})
        frontend = {"low": "gpt-6-luna", "medium": "gpt-6.1-terra", "high": "gpt-6.2-sol"}
        non_frontend = {"critical_or_complex": "gpt-6.3-astra", "mechanical": "gpt-6-luna",
                        "bounded": "gpt-6.1-terra", "fallback": "gpt-6.3-astra"}
        for complexity, model in frontend.items():
            with self.subTest(frontend=complexity):
                self.assertEqual(workflow.select_routing(config, "frontend", complexity),
                                 {"runtime": "codex", "model": model})
        for rule, model in non_frontend.items():
            with self.subTest(non_frontend=rule):
                self.assertEqual(workflow.select_routing(config, "non_frontend", "medium", rule),
                                 {"runtime": "codex", "model": model})
        self.assertEqual(config["runtimes"]["codex"]["verification_owner"], "worker")

    def test_gemini_defaults_route_every_bucket_to_antigravity_worker(self):
        config = workflow.load_config(GEMINI_CONFIG_PATH)
        self.assertEqual(set(config["runtimes"]), {"antigravity"})
        self.assertEqual(config["runtimes"]["antigravity"]["verification_owner"], "worker")
        frontend = {"low": "gemini-helium", "medium": "gemini-4-neon", "high": "gemini-4-neon"}
        non_frontend = {"critical_or_complex": "gemini-4-carbon", "mechanical": "gemini-helium",
                        "bounded": "gemini-4-neon", "fallback": "gemini-4-carbon"}
        for complexity, model in frontend.items():
            with self.subTest(frontend=complexity):
                self.assertEqual(workflow.select_routing(config, "frontend", complexity),
                                 {"runtime": "antigravity", "model": model})
        for rule, model in non_frontend.items():
            with self.subTest(non_frontend=rule):
                self.assertEqual(workflow.select_routing(config, "non_frontend", "medium", rule),
                                 {"runtime": "antigravity", "model": model})

    def test_multi_runtime_config_is_rejected(self):
        config = workflow.load_config(CHATGPT_CONFIG_PATH)
        config["runtimes"]["antigravity"] = deepcopy(workflow.load_config(GEMINI_CONFIG_PATH)["runtimes"]["antigravity"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "mixed.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with self.assertRaisesRegex(workflow.WorkflowError, "multiple_runtimes_not_allowed"):
                workflow.load_config(path)

    def test_explicit_coordinator_owned_external_checks_remain_supported(self):
        config = deepcopy(self.config)
        config["runtimes"]["antigravity"]["verification_owner"] = "coordinator"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "coordinator-settings.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            loaded = workflow.load_config(path)
        rows = [entry(loaded)]
        resolved = workflow.validate_artifacts(plan_for(rows, loaded), rows, loaded)
        self.assertEqual(resolved[0]["verification_owner"], "coordinator")

    def test_non_frontend_ordered_roles(self):
        for rule in workflow.NON_FRONTEND_RULES:
            self.assertEqual(workflow.select_routing(self.config, "non_frontend", "high", rule), self.config["routing"]["non_frontend"][rule])

    def test_custom_registry_and_mapping_need_no_prompt_change(self):
        config = workflow.load_config(GEMINI_CONFIG_PATH)
        config["runtimes"]["antigravity"]["models"].append("custom-external-model")
        selection = {"runtime": "antigravity", "model": "custom-external-model"}
        config["routing"]["frontend"]["low"] = selection
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            loaded = workflow.load_config(path)
        self.assertEqual(workflow.select_routing(loaded, "frontend", "low"), selection)

    def test_malformed_configs_are_rejected(self):
        invalid = []
        for key,value in (("schema_version", 2), ("schema_version", True), ("runtimes", None), ("routing", [])):
            invalid.append({**deepcopy(self.config), key: value})
        for models in ([], [None], ["bad model"], ["duplicate", "duplicate"]):
            value = deepcopy(self.config)
            value["runtimes"]["antigravity"]["models"] = models
            invalid.append(value)
        for owner in (None, "provider", []):
            value = deepcopy(self.config)
            value["runtimes"]["antigravity"]["verification_owner"] = owner
            invalid.append(value)
        value = deepcopy(self.config)
        value["runtimes"]["unknown"] = deepcopy(value["runtimes"]["antigravity"])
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


class ClaudeConfigTests(unittest.TestCase):
    def test_claude_defaults_route_every_bucket_to_a_native_claude_worker(self):
        config = workflow.load_config(CLAUDE_CONFIG_PATH)
        self.assertEqual(set(config["runtimes"]), {"claude"})
        self.assertEqual(config["runtimes"]["claude"]["verification_owner"], "worker")
        frontend = {"low": "claude-haiku-5-5", "medium": "claude-sonnet-5-5", "high": "claude-sonnet-5-5"}
        non_frontend = {"critical_or_complex": "claude-opus-5-5", "mechanical": "claude-haiku-5-5",
                        "bounded": "claude-sonnet-5-5", "fallback": "claude-opus-5-5"}
        for complexity, model in frontend.items():
            with self.subTest(frontend=complexity):
                self.assertEqual(workflow.select_routing(config, "frontend", complexity),
                                 {"runtime": "claude", "model": model})
        for rule, model in non_frontend.items():
            with self.subTest(non_frontend=rule):
                self.assertEqual(workflow.select_routing(config, "non_frontend", "medium", rule),
                                 {"runtime": "claude", "model": model})
        rows = [entry(config, 1, "low"), entry(config, 2, "high", "non_frontend", "critical_or_complex")]
        resolved = workflow.validate_artifacts(plan_for(rows, config), rows, config)
        self.assertEqual([r["runtime"] for r in resolved], ["claude", "claude"])
        self.assertEqual([r["verification_owner"] for r in resolved], ["worker", "worker"])

    def test_routing_to_a_runtime_missing_from_the_config_is_rejected(self):
        config = workflow.load_config(CLAUDE_CONFIG_PATH)
        config["routing"]["frontend"]["low"] = {"runtime": "codex", "model": "gpt-6-luna"}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with self.assertRaisesRegex(workflow.WorkflowError, "unsupported_runtime"):
                workflow.load_config(path)
        with self.assertRaisesRegex(workflow.WorkflowError, "unsupported_runtime"):
            workflow.settings_fingerprint(workflow.load_config(CLAUDE_CONFIG_PATH), "codex")


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.config = gemini_config()
        self.rows = [entry(self.config)]

    def contract(self):
        return worker_contract()

    def new_plan(self):
        return ("Worker result protocol: compact-json-v1\n" + plan_for(self.rows, self.config)
                + "\n**Worker handoff**\n\nRead the assigned goal, exact scope and references; preserve unrelated edits.\n"
                + "\n**Worker contract**\n\n```json\n" + json.dumps(self.contract()) + "\n```\n")

    def test_new_contract_required_and_resolved(self):
        plan = self.new_plan()
        workflow.validate_artifacts(plan, self.rows, self.config)
        self.assertEqual(workflow.resolve_phase_contract(plan, self.rows[0]), self.contract())
        self.assertEqual(workflow.resolve_phase_contract(plan + "\n## Quality audit\nPreserved.\n", self.rows[0]), self.contract())
        for text in (plan.replace("**Worker handoff**", "**Other**"), plan.replace('"focused"', '"extra-1"'),
                     plan.replace('"cwd": "."', '"cwd": "../outside"'), plan.replace('"argv": [', '"bad": [')):
            with self.subTest(text=text), self.assertRaises(workflow.WorkflowError):
                workflow.validate_artifacts(text, self.rows, self.config)

    def test_minimal_plan_and_explicit_old_contract_override_preserve_source(self):
        old = self.contract()
        minimal_plan = self.new_plan().replace("compact-json-v1", "phase-status-v1")
        resolved = workflow.resolve_phase_contract(minimal_plan, self.rows[0])
        self.assertEqual(resolved["protocol"], "phase-status-v1")
        workflow.validate_artifacts(minimal_plan, self.rows, self.config)
        frozen = workflow.freeze_phase(self.rows[0], self.config, contract=old, result_protocol="phase-status-v1")
        self.assertEqual(frozen["result_protocol"], "phase-status-v1")
        self.assertEqual(frozen["contract"], old)
        self.assertEqual(self.contract(), old)
        self.assertNotIn("result_protocol", workflow.freeze_phase(self.rows[0], self.config, contract=old))
        self.assertEqual(workflow.freeze_phase(self.rows[0], self.config, contract=resolved)["result_protocol"], "phase-status-v1")
        with self.assertRaisesRegex(workflow.WorkflowError, "worker_protocol_mismatch"):
            workflow.resolve_phase_contract(self.new_plan().replace("Worker result protocol: compact-json-v1",
                         "Worker result protocol: phase-status-v1"), self.rows[0])

    def test_explicit_compatibility_override_preserves_guarded_continuation(self):
        for protocol in ("compact-json-v1", "legacy"):
            with self.subTest(protocol=protocol):
                frozen = workflow.freeze_phase(self.rows[0], self.config, contract=self.contract(),
                                               result_protocol=protocol)
                workflow.validate_continuation(frozen, self.rows[0], self.config, contract=self.contract(),
                                               result_protocol=protocol)
                with self.assertRaisesRegex(workflow.WorkflowError, "checkpoint_selection_changed"):
                    workflow.validate_continuation(frozen, self.rows[0], self.config, contract=self.contract())

    def test_minimal_mode_rejects_coordinator_owner_and_automatic_continuation(self):
        frozen = workflow.freeze_phase(self.rows[0], self.config, contract=self.contract(), result_protocol="phase-status-v1")
        with self.assertRaisesRegex(workflow.WorkflowError, "automatic_continuation_disabled"):
            workflow.validate_continuation(frozen, self.rows[0], self.config, contract=self.contract())
        selected = workflow.resolve_execution(self.rows[0], self.config)["runtime"]
        self.config["runtimes"][selected]["verification_owner"] = "coordinator"
        with self.assertRaisesRegex(workflow.WorkflowError, "worker_verification_required"):
            workflow.freeze_phase(self.rows[0], self.config, contract=self.contract(), result_protocol="phase-status-v1")
        with self.assertRaisesRegex(workflow.WorkflowError, "worker_verification_required"):
            workflow.validate_artifacts(self.new_plan().replace("compact-json-v1", "phase-status-v1"),
                                        self.rows, self.config)

    def test_legacy_and_completed_history_are_not_retrofitted(self):
        self.assertIsNone(workflow.resolve_phase_contract(plan_for(self.rows, self.config), self.rows[0]))
        self.rows[0]["status"] = "completed"
        plan = "Worker result protocol: compact-json-v1\n" + plan_for(self.rows, self.config)
        workflow.validate_artifacts(plan, self.rows, self.config)

    def test_contract_freeze_detects_all_verification_and_protocol_drift(self):
        c = self.contract()
        frozen = workflow.freeze_phase(self.rows[0], self.config, contract=c)
        workflow.validate_continuation(frozen, self.rows[0], self.config, contract=c)
        for mutate in (lambda x: x["checks"][0]["argv"].append("changed"),
                       lambda x: x["checks"][0]["env"].update({"MODE": "changed"}),
                       lambda x: x.update(evidence_path="reports/other.md"),
                       lambda x: x["references"].append("other.md")):
            changed = deepcopy(c); mutate(changed)
            with self.assertRaises(workflow.WorkflowError):
                workflow.validate_continuation(frozen, self.rows[0], self.config, contract=changed)
        with self.assertRaises(workflow.WorkflowError):
            workflow.validate_continuation(frozen, self.rows[0], self.config)
        legacy = workflow.freeze_phase(self.rows[0], self.config)
        self.assertEqual(set(legacy), {"entry", "selection"})
        workflow.validate_continuation(legacy, self.rows[0], self.config)

    def test_materialize_verified_tools_and_environment_before_freeze(self):
        source = self.contract()
        binding = {"python": ["C:/tools/python313/python.exe"]}
        env = {"PATH": "C:/tools/node24;C:/Windows/System32"}
        resolved = workflow.materialize_phase_contract(source, 1, command_bindings=binding, environment_overrides=env)
        self.assertEqual(source, self.contract())
        self.assertEqual(resolved["checks"][0]["argv"][0], binding["python"][0])
        self.assertEqual(resolved["checks"][0]["env"], env)
        frozen = workflow.freeze_phase(self.rows[0], self.config, contract=resolved)
        workflow.validate_continuation(frozen, self.rows[0], self.config, contract=resolved)
        for bad in ({}, {"python": ["<verified python>"]}):
            with self.assertRaises(workflow.WorkflowError):
                workflow.materialize_phase_contract(source, 1, command_bindings=bad, environment_overrides=env)
        with self.assertRaises(workflow.WorkflowError):
            workflow.materialize_phase_contract(source, 1, command_bindings=binding, environment_overrides={"PATH": "<inherited PATH>"})
        for placeholder in ("<missing-file>", "--out=<missing-file>", "src/<missing-file>.py"):
            changed = deepcopy(source); changed["checks"][0]["argv"].append(placeholder)
            with self.subTest(placeholder=placeholder), self.assertRaises(workflow.WorkflowError):
                workflow.materialize_phase_contract(changed, 1, command_bindings=binding, environment_overrides=env)
        concrete = deepcopy(source); concrete["checks"][0]["argv"] = ["python", "-c", "print('<b>literal data</b>')"]
        self.assertEqual(workflow.materialize_phase_contract(concrete, 1, command_bindings=binding,
                         environment_overrides=env)["checks"][0]["argv"][-1], concrete["checks"][0]["argv"][-1])

    def test_authoring_and_execution_prompts_share_the_new_contract(self):
        author, coordinator, worker = ((WORKFLOW_DIR / name).read_text(encoding="utf-8") for name in PROMPTS)
        readme = (PROMPTS_ROOT / "README.md").read_text(encoding="utf-8")
        for text in (author, coordinator, worker, readme):
            self.assertIn("compact-json-v1", text)
            self.assertIn("phase-status-v1", text)
        for text in (author, worker, readme):
            self.assertIn("evidence_path", text)
        self.assertIn(f"PROMPTS_ROOT/{WORKFLOW_DIR.name}", author)
        for cfg in (CHATGPT_CONFIG_PATH, CLAUDE_CONFIG_PATH, GEMINI_CONFIG_PATH):
            self.assertIn(f"WORKFLOW_DIR/{cfg.name}", author)
        self.assertIn("Worker result protocol: phase-status-v1", author)
        self.assertIn("**Worker handoff**", author)
        self.assertIn("**Worker contract**", author)
        invocation_example = coordinator.split("```text\n", 1)[1].split("```", 1)[0]
        self.assertRegex(invocation_example.strip(), r"^PLAN_MD_PATH: <?\S+\.md>?$")
        self.assertIn(f"`{PROMPTS[2]}`", coordinator)
        self.assertIn('fork_turns="none"', coordinator)
        self.assertNotIn("agent_type=", coordinator)
        self.assertIn("phase_invocation.py prepare", coordinator)
        self.assertIn("phase_invocation.py record", coordinator)
        self.assertIn("../README.md#manual-dispatch-and-recording", coordinator)
        self.assertIn("### Manual dispatch and recording", readme)
        self.assertIn("materialize_phase_contract", readme)
        self.assertIn("with_phase_status(..., worker_result=result, expected_entry=frozen_entry)", readme)

    def test_cross_agent_plan_and_config_mismatch_is_rejected(self):
        chatgpt_config = workflow.load_config(CHATGPT_CONFIG_PATH)
        plan = self.new_plan().replace("compact-json-v1", "phase-status-v1")
        with self.assertRaisesRegex(workflow.WorkflowError, "unsupported_runtime"):
            workflow.validate_artifacts(plan, self.rows, chatgpt_config)
        claude_config = workflow.load_config(CLAUDE_CONFIG_PATH)
        with self.assertRaisesRegex(workflow.WorkflowError, "unsupported_runtime"):
            workflow.validate_artifacts(plan, self.rows, claude_config)

    def test_complete_mirror_and_maximum_complexity(self):
        result = workflow.validate_artifacts(plan_for(self.rows, self.config), self.rows, self.config)
        self.assertEqual(result[0]["complexity"], "medium")
        self.assertEqual(result[0]["verification_owner"], "worker")

    def test_empty_template_is_valid_for_no_remaining_work(self):
        self.assertEqual(workflow.validate_artifacts("# All requirements already satisfied", [], self.config), [])
        self.assertEqual(workflow.read_json(WORKFLOW_DIR / "phased-implementation-execution-tracker.json"), [])

    def test_absent_execution_inherits_without_task_reclassification(self):
        codex_config = workflow.load_config(CHATGPT_CONFIG_PATH)
        self.rows[0].pop("execution")
        result = workflow.validate_artifacts(plan_for(self.rows, codex_config), self.rows, codex_config)
        self.assertEqual(result[0]["format"], "inherit")
        self.assertIsNone(result[0]["model"])
        self.assertIsNone(result[0]["complexity"])

    def test_three_field_native_assignment_preserves_effort_and_legacy(self):
        codex_config = workflow.load_config(CHATGPT_CONFIG_PATH)
        self.rows[0]["execution"] = {"model": codex_config["runtimes"]["codex"]["models"][0], "reasoning_effort": "medium", "reason": "Historical assignment."}
        resolved = workflow.validate_artifacts(plan_for(self.rows, codex_config), self.rows, codex_config)[0]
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
        owner = workflow.resolve_execution(self.rows[0], self.config)["verification_owner"]
        conflicting_owner = "coordinator" if owner == "worker" else "worker"
        text = plan_for(self.rows, self.config).replace(f"`{owner}`", f"`{conflicting_owner}`")
        with self.assertRaisesRegex(workflow.WorkflowError, "verification_ownership_mismatch"):
            workflow.validate_artifacts(text, self.rows, self.config)

    def test_inherited_phase_with_stated_owner_conflict_blocks(self):
        codex_config = workflow.load_config(CHATGPT_CONFIG_PATH)
        self.rows[0].pop("execution")
        text = plan_for(self.rows, codex_config).replace("**Implementation tasks**", "**Verification ownership**\n\n`coordinator`\n\n**Implementation tasks**")
        with self.assertRaisesRegex(workflow.WorkflowError, "verification_ownership_mismatch"):
            workflow.validate_artifacts(text, self.rows, codex_config)

    def test_changed_role_defaults_do_not_reassign_existing_phase(self):
        old = deepcopy(self.rows[0]["execution"])
        self.config["routing"]["frontend"]["medium"] = deepcopy(self.config["routing"]["frontend"]["high"])
        selection = workflow.validate_artifacts(plan_for(self.rows, self.config), self.rows, self.config)[0]
        self.assertEqual(selection["model"], old["model"])
        self.assertEqual(self.rows[0]["execution"], old)


class CoordinatorContractTests(unittest.TestCase):
    def setUp(self):
        self.config = gemini_config()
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

    def test_worker_report_advances_without_claiming_independent_acceptance(self):
        before = deepcopy(self.rows)
        report = {"phase_index": 1, "status": "completed", "blocker": None}
        updated = workflow.with_phase_status(self.rows, 1, "completed", worker_result=report,
                                            expected_entry=deepcopy(self.rows[0]))
        self.assertEqual(updated[0]["status"], "completed")
        self.assertEqual(updated[0]["unknown"], self.rows[0]["unknown"])
        self.assertEqual(updated[1], self.rows[1])
        self.assertEqual(self.rows, before)

    def test_worker_report_cannot_hide_failure_mismatch_or_concurrent_edit(self):
        valid = {"phase_index": 1, "status": "completed", "blocker": None}
        for report in ({**valid, "phase_index": 2}, {**valid, "status": "blocked", "blocker": "Need input"},
                       {**valid, "extra": True}, {**valid, "blocker": "unexpected"}, [], "completed"):
            with self.subTest(report=report), self.assertRaises(workflow.WorkflowError):
                workflow.with_phase_status(self.rows, 1, "completed", worker_result=report)
        expected = deepcopy(self.rows[0])
        self.rows[0]["unknown"]["preserve"].append(3)
        with self.assertRaisesRegex(workflow.WorkflowError, "concurrent_entry_change"):
            workflow.with_phase_status(self.rows, 1, "completed", worker_result=valid, expected_entry=expected)
        with self.assertRaisesRegex(workflow.WorkflowError, "earlier_phase_unfinished"):
            workflow.with_phase_status(self.rows, 2, "completed", worker_result={**valid, "phase_index": 2})

    def test_minimal_fake_worker_chain_stops_without_reading_evidence_or_continuing(self):
        rows = [entry(self.config, n) for n in range(1, 5)]
        seen = []
        for n in range(1, 5):
            seen.append(n)
            # A fake worker's entire response; no report read, diff inspection or acceptance command.
            report = {"phase_index": n, "status": "blocked" if n == 3 else "completed",
                      "blocker": "Provide the approved fixture." if n == 3 else None}
            rows = workflow.with_phase_status(rows, n, report["status"], worker_result=report,
                                              expected_entry=deepcopy(rows[n - 1]))
            if report["status"] == "blocked":
                break
        self.assertEqual(seen, [1, 2, 3])
        self.assertEqual([row["status"] for row in rows], ["completed", "completed", "blocked", "pending"])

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
        owner = changed_config["runtimes"]["antigravity"]["verification_owner"]
        changed_config["runtimes"]["antigravity"]["verification_owner"] = "coordinator" if owner == "worker" else "worker"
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
        self.assertEqual(observed, ["antigravity", "antigravity", "antigravity"])
        self.assertEqual([row["status"] for row in rows], ["completed", "completed", "blocked", "pending"])


class PhaseInvocationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="native phase 例 ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.plan = self.root / "plan.md"
        self.tracker = self.plan.with_suffix(".json")
        self.build(CHATGPT_CONFIG_PATH)

    def build(self, source_config):
        self.config = self.root / "routing.json"
        self.config.write_bytes(source_config.read_bytes())
        config = workflow.load_config(self.config)
        self.inputs = self.root / "inputs.json"
        self.assignment = self.root / "assignment.json"
        self.rows = [entry(config, index=index, complexity="low") for index in (1, 2)]
        self.rows[1]["metadata"] = {"keep": "original"}
        sections = ["# Local plan\n\nWorker result protocol: phase-status-v1\n\n"
                    "## Shared decisions\n\nRead the approved fixture rule here.\n"]
        for row in self.rows:
            _, phase = plan_for([row], config).split("\n", 1)
            contract = {**worker_contract(), "protocol": "phase-status-v1", "references": ["plan.md#shared-decisions"]}
            sections += [phase, "**Worker handoff**\n\nUse [the fixture rule](#shared-decisions).",
                         "```text\n### Phase 9 — Example rather than executable work\n**Worker contract**\n```",
                         f"**Worker contract**\n\n```json\n{json.dumps(contract)}\n```"]
        sections.append("## Audit\n\nUnrelated to dispatch.")
        self.plan.write_text("\n\n".join(sections) + "\n", encoding="utf-8")
        self.tracker.write_text(json.dumps(self.rows), encoding="utf-8")
        self.inputs.write_text(json.dumps({
            "command_bindings": {"python": [sys.executable]},
            "environment_overrides": {"FIXTURE_MODE": "local"},
            "invocation_notes": "Approved fixture repair for this attempt.",
        }), encoding="utf-8")

    def prepare(self):
        return invocation.prepare(self.root, self.plan, None, self.config, self.inputs, self.assignment)

    def test_prepare_extracts_one_phase_and_binds_commands_once(self):
        before = self.tracker.read_bytes()
        self.assertEqual(self.prepare(), {"assignment_path": str(self.assignment), "phase_index": 1,
                                          "runtime": "codex", "model": "gpt-6-luna", "reasoning_effort": "high"})
        prepared = workflow.read_json(self.assignment)
        prose = prepared["phase_markdown"]
        self.assertIn("fixture rule](#shared-decisions)", prose)
        self.assertIn("### Phase 9 — Example", prose)
        self.assertNotIn("### Phase 2", prose)
        self.assertNotIn("**Execution model**", prose)
        self.assertNotIn('"expected_evidence"', prose)
        self.assertNotIn("Unrelated to dispatch", prose)
        self.assertEqual(prepared["invocation_notes"], "Approved fixture repair for this attempt.")
        self.assertEqual(prepared["frozen"]["entry"], self.rows[0])
        contract = prepared["frozen"]["contract"]
        self.assertEqual(contract["references"], ["plan.md#shared-decisions"])
        self.assertEqual(contract["checks"][0]["argv"], [sys.executable, "-B", "test.py"])
        self.assertEqual(contract["checks"][0]["env"], {"FIXTURE_MODE": "local"})
        self.assertEqual(self.tracker.read_bytes(), before)

    def test_claude_runtime_prepares_and_records_natively(self):
        self.build(CLAUDE_CONFIG_PATH)
        self.assertEqual(self.prepare(), {"assignment_path": str(self.assignment), "phase_index": 1,
                                          "runtime": "claude", "model": "claude-haiku-5-5",
                                          "reasoning_effort": "high"})
        result = invocation.record(self.assignment, b'{"phase_index":1,"status":"completed","blocker":null}')
        self.assertEqual(result["status"], "completed")
        self.assertEqual([row["status"] for row in workflow.read_json(self.tracker)], ["completed", "pending"])

    def test_prepare_missing_binding_preserves_pending_tracker(self):
        self.inputs.write_text('{"command_bindings": {}, "environment_overrides": {}}', encoding="utf-8")
        with self.assertRaisesRegex(workflow.WorkflowError, "unresolved_tool_binding"):
            self.prepare()
        self.assertFalse(self.assignment.exists())
        self.assertEqual(workflow.read_json(self.tracker), self.rows)

    def test_prepare_stops_or_selects_manual_dispatch(self):
        cases = [("blocked", "pending", "blocked"), ("completed", "completed", "complete")]
        for first, second, status in cases:
            with self.subTest(status=status):
                rows = [{**row, "status": value} for row, value in zip(self.rows, (first, second))]
                self.tracker.write_text(json.dumps(rows), encoding="utf-8")
                self.assertEqual(self.prepare()["status"], status)
                self.assertEqual(workflow.read_json(self.tracker), rows)
        self.tracker.write_text(json.dumps(self.rows), encoding="utf-8")
        text = self.plan.read_text(encoding="utf-8").replace("phase-status-v1", "compact-json-v1")
        self.plan.write_text(text, encoding="utf-8")
        self.assertEqual(self.prepare(), {"status": "manual", "phase_index": 1})
        self.assertFalse(self.assignment.exists())

    def test_record_uses_latest_unrelated_rows_and_rejects_replay(self):
        self.prepare()
        self.rows[1]["metadata"]["keep"] = "edited during the run"
        self.tracker.write_text(json.dumps(self.rows), encoding="utf-8")
        reply = b'{"phase_index":1,"status":"completed","blocker":null}'
        self.assertEqual(invocation.record(self.assignment, reply)["status"], "completed")
        expected = [{**self.rows[0], "status": "completed"}, self.rows[1]]
        self.assertEqual(workflow.read_json(self.tracker), expected)
        with self.assertRaisesRegex(workflow.WorkflowError, "stale_assignment"):
            invocation.record(self.assignment, reply)
        self.assertEqual(workflow.read_json(self.tracker), expected)

    def test_record_blocks_missing_or_invalid_terminal_reply(self):
        self.prepare()
        cases = [(b"", "missing_worker_result"), (b"{bad", "invalid_result_json"),
                 (b"\xff", "invalid_result_unicode"), (b" " * 1025, "result_size_limit"),
                 (b'{"phase_index":2,"status":"completed","blocker":null}', "result_phase_mismatch")]
        for reply, problem in cases:
            with self.subTest(problem=problem):
                self.tracker.write_text(json.dumps(self.rows), encoding="utf-8")
                result = invocation.record(self.assignment, reply)
                self.assertEqual(result["status"], "blocked")
                self.assertIn(problem, result["blocker"])
                self.assertEqual(workflow.read_json(self.tracker), [{**self.rows[0], "status": "blocked"}, self.rows[1]])

    def test_record_rejects_scope_contract_settings_and_tracker_drift(self):
        self.prepare()
        plan = self.plan.read_text(encoding="utf-8")
        config = workflow.load_config(self.config)
        config["runtimes"]["codex"]["models"].append("additional-native-model")
        cases = [(self.plan, plan.replace("Use [the fixture rule]", "Skip [the fixture rule]", 1)),
                 (self.plan, plan.replace('"test.py"', '"different.py"', 1)),
                 (self.plan, plan.replace("Worker result protocol: phase-status-v1", "")),
                 (self.config, json.dumps(config)),
                 (self.tracker, json.dumps([{**self.rows[0], "metadata": "changed"}, self.rows[1]]))]
        for path, content in cases:
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_text(content, encoding="utf-8")
                before = self.tracker.read_bytes()
                with self.assertRaisesRegex(workflow.WorkflowError, "stale_assignment"):
                    invocation.record(self.assignment, b'{"phase_index":1,"status":"completed","blocker":null}')
                self.assertEqual(self.tracker.read_bytes(), before)
                path.write_bytes(original)

    def test_cli_prepare_and_record_output(self):
        script = [sys.executable, "-B", str(SCRIPT_DIR / "phase_invocation.py")]
        prepare = subprocess.run([*script, "prepare", "--repo-root", str(self.root), "--plan", self.plan.name,
                                  "--inputs", self.inputs.name, "--assignment", self.assignment.name],
                                 cwd=SCRIPT_DIR, capture_output=True, check=True)
        self.assertEqual(json.loads(prepare.stdout)["phase_index"], 1)
        reply = {"phase_index": 1, "status": "blocked", "blocker": "Restore approved fixture GRÜN."}
        record = subprocess.run([*script, "record", "--assignment", str(self.assignment)],
                                input=json.dumps(reply, ensure_ascii=False).encode("utf-8"),
                                cwd=SCRIPT_DIR, capture_output=True, check=True)
        self.assertEqual(json.loads(record.stdout), reply)
        self.assertEqual(workflow.read_json(self.tracker)[0]["status"], "blocked")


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
                copy_package(PROMPTS_ROOT, package)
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
                marked = ("Worker result protocol: compact-json-v1\n" + plan_for(rows[:1], config)
                          + "\n**Worker handoff**\n\nRead the scoped assignment and references.\n"
                          + "\n**Worker contract**\n\n```json\n" + json.dumps(worker_contract()) + "\n```\n")
                plan.write_text(marked, encoding="utf-8")
                tracker.write_text(json.dumps(rows[:1]), encoding="utf-8")
                result = subprocess.run([sys.executable, "-B", str(package / "script" / "workflow_config.py"), "--plan", str(plan), "--tracker", str(tracker)], cwd=root, capture_output=True, text=True, encoding="utf-8", check=False)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                for pattern in ("test_run_antigravity_phase.py", "test_worker_result.py"):
                    result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", str(package / "script"), "-p", pattern, "-q"], cwd=root, capture_output=True, text=True, encoding="utf-8", check=False)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_cli_config_override_and_paired_arguments(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = root / "custom.json"
            config.write_bytes(CHATGPT_CONFIG_PATH.read_bytes())
            for args, code in ((["--config", str(config)], 0), (["--plan", "missing.md"], 1), (["--tracker", "missing.json"], 1), (["--config", "missing.json"], 1)):
                result = subprocess.run([sys.executable, "-B", str(SCRIPT_DIR / "workflow_config.py"), *args], cwd=root, capture_output=True, text=True, encoding="utf-8", check=False)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                self.assertEqual(len(result.stdout.splitlines()), 1)
                self.assertEqual(json.loads(result.stdout)["status"], "VALID" if code == 0 else "INVALID")


class GroupedLayoutTests(unittest.TestCase):
    def test_default_config_path_uses_grouped_layout(self):
        self.assertEqual(workflow.DEFAULT_CONFIG, CHATGPT_CONFIG_PATH)
        self.assertFalse((SCRIPT_DIR / "workflow-config.json").exists())

    def test_copy_allowlist_excludes_archives_and_unrelated_prompts(self):
        with tempfile.TemporaryDirectory(prefix="grouped copy ü ") as folder:
            root = Path(folder)
            source, target = root / "source", root / "copy"
            copy_package(PROMPTS_ROOT, source)
            (source / "legacy" / "old").mkdir(parents=True)
            (source / "legacy" / "old" / "workflow-config.json").write_text("private historical data")
            (source / "unrelated-prompt.md").write_text("preserve but do not copy")
            copy_package(source, target)
            actual = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()}
            self.assertEqual(actual, set(CANONICAL_FILES))
            for relative in CANONICAL_FILES:
                self.assertEqual((source / relative).read_bytes(), (target / relative).read_bytes())

    def test_default_config_ignores_caller_decoy_and_missing_override_does_not_fallback(self):
        with tempfile.TemporaryDirectory(prefix="config caller 例 ") as folder:
            root = Path(folder)
            (root / "workflow-config.json").write_text("invalid decoy", encoding="utf-8")
            for args, status in (([], "VALID"), (["--config", "workflow-config.json"], "INVALID"),
                                 (["--config", "missing.json"], "INVALID")):
                value = subprocess.run([sys.executable, "-B", str(SCRIPT_DIR / "workflow_config.py"), *args],
                                       cwd=root, capture_output=True, text=True, encoding="utf-8", check=False)
                self.assertEqual(value.returncode, 0 if status == "VALID" else 1, value.stderr)
                self.assertEqual(json.loads(value.stdout)["status"], status)

    def test_relative_config_override_resolves_against_process_cwd(self):
        with tempfile.TemporaryDirectory(prefix="override ü ") as folder:
            root = Path(folder)
            config = workflow.load_config()
            config["schema_version"] = 99
            (root / "custom.json").write_text(json.dumps(config), encoding="utf-8")
            result = subprocess.run([sys.executable, "-B", str(SCRIPT_DIR / "workflow_config.py"),
                                     "--config", "custom.json"], cwd=root, capture_output=True,
                                    text=True, encoding="utf-8", check=False)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["diagnostic_code"], "unsupported_config_version")

    def test_copied_package_default_discovery_and_sibling_imports_from_multiple_cwds(self):
        with tempfile.TemporaryDirectory(prefix="portable grouped ü ") as folder:
            root = Path(folder)
            package = root / "workflow kit 例"
            copy_package(PROMPTS_ROOT, package)
            unrelated = root / "unrelated caller"
            unrelated.mkdir()
            for cwd in (root, unrelated, package / "coding-agent", package / "script"):
                result = subprocess.run([sys.executable, "-B", str(package / "script" / "workflow_config.py")],
                                        cwd=cwd, capture_output=True, text=True, encoding="utf-8", check=False)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(json.loads(result.stdout)["status"], "VALID")
                # Loading the adapter CLI imports its sibling validator; invalid model must fail before launch.
                result = subprocess.run([sys.executable, "-B", str(package / "script" / "run-antigravity-phase.py"),
                                         "--repo-root", str(root), "--handoff-file", "absent.txt", "--model", "unlisted",
                                         "--effort", "high"], cwd=cwd, capture_output=True, text=True,
                                        encoding="utf-8", check=False)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(json.loads(result.stdout)["diagnostic_code"], "unsupported_selection")


if __name__ == "__main__":
    unittest.main()
