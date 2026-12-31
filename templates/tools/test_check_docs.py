"""Behavior tests for check_docs.py, run against small throwaway repositories."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import check_docs


class DocsCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.write("web/src/service.py", "class FavoriteService:\n    pass\n")

    def write(self, relative, text):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def findings(self, *relative, **options):
        options.setdefault("templates", self.repo / "docs/templates")
        targets = [self.repo / item for item in (relative or ["docs"])]
        return check_docs.check(targets, self.repo, **options)

    def codes(self, *relative, **options):
        return [item.code for item in self.findings(*relative, **options)]

    def details(self, *relative, **options):
        return [item.detail for item in self.findings(*relative, **options)]


class CodePaths(DocsCase):
    def test_path_that_does_not_exist_is_an_error(self):
        self.write("docs/a.md", "# A\n\nSee `web/src/missing.py`.\n")
        found = self.findings()
        self.assertEqual(
            [("docs/a.md", 3, "error", "missing-path", "web/src/missing.py")],
            [tuple(item) for item in found],
        )

    def test_existing_path_with_line_number_or_anchor_passes(self):
        self.write("docs/a.md", "`web/src/service.py:12` `web/src/service.py#L3` `web/src/`\n")
        self.assertEqual([], self.codes())

    def test_patterns_placeholders_routes_and_commands_are_not_paths(self):
        self.write(
            "docs/a.md",
            "`web/src/**` `web/{a,b}/x.py` `/api/v1/favorites` `GET web/nope.py` "
            "`application/json` `web/.../x.py` `https://example.com/a.py`\n",
        )
        self.assertEqual([], self.codes())

    def test_file_with_a_code_extension_is_checked_even_under_an_unknown_folder(self):
        self.write("docs/a.md", "`src/app/missing.tsx`\n")
        self.assertEqual(["missing-path"], self.codes())

    def test_build_output_and_ignored_patterns_are_skipped(self):
        self.write("docs/a.md", "`web/target/report.json` `web/local/seed.sql`\n")
        self.assertEqual([], self.codes(ignore=["web/local/*"]))

    def test_paths_inside_fenced_blocks_are_not_checked(self):
        self.write("docs/a.md", "```text\n`web/src/missing.py`\n```\n")
        self.assertEqual([], self.codes())

    def test_test_node_id_after_a_path_is_ignored(self):
        self.write("docs/a.md", "`web/src/service.py::test_limit` `web/src/service.py::Case::test_x`\n")
        self.assertEqual([], self.codes())

    def test_path_written_from_a_component_is_a_warning_not_a_missing_file(self):
        self.write("web/app/(main)/page.tsx", "x\n")
        self.write("docs/a.md", "`app/(main)/page.tsx`\n")
        self.assertEqual([("warning", "partial-path", "app/(main)/page.tsx is web/app/(main)/page.tsx")],
                         [(i.severity, i.code, i.detail) for i in self.findings()])

    def test_a_code_span_used_as_a_link_label_is_left_to_the_link_check(self):
        self.write("docs/guide/web/src/a.py", "x\n")
        self.write("docs/a.md", "[`web/src/a.py`](guide/web/src/a.py)\n")
        self.assertEqual([], self.codes("docs/a.md"))

    def test_a_path_that_starts_with_a_variable_is_not_checked(self):
        self.write("docs/a.md", "`SCRIPT_DIR/../x.py` `DOCS_ROOT/templates/README.md`\n")
        self.assertEqual([], self.codes())

    def test_bare_file_name_found_nowhere_is_a_warning(self):
        self.write("docs/a.md", "`service.py` and `MissingTest.java`\n")
        self.assertEqual([("warning", "unknown-file", "MissingTest.java")],
                         [(i.severity, i.code, i.detail) for i in self.findings()])


class Links(DocsCase):
    def test_broken_relative_link_is_an_error(self):
        self.write("docs/a.md", "[x](gone.md)\n")
        self.assertEqual(["broken-link"], self.codes())

    def test_web_and_mail_links_are_not_checked(self):
        self.write("docs/a.md", "[x](https://example.com/a) [y](mailto:a@example.com)\n")
        self.assertEqual([], self.codes())

    def test_missing_heading_anchor_is_an_error_and_real_ones_pass(self):
        self.write("docs/b.md", "# B\n\n## Code Touch Map\n\n## Run `it` now!\n\n## Twice\n\n## Twice\n")
        self.write(
            "docs/a.md",
            "[1](b.md#code-touch-map) [2](b.md#run-it-now) [3](b.md#twice-1) [4](b.md#nope)\n",
        )
        self.assertEqual(["b.md#nope"], self.details("docs/a.md"))

    def test_target_with_parentheses_and_encoded_spaces_resolves(self):
        self.write("web/app/(main)/page.tsx", "x\n")
        self.write("docs/my notes.md", "# N\n")
        self.write("docs/a.md", "[p](../web/app/(main)/page.tsx) [n](my%20notes.md)\n")
        self.assertEqual([], self.codes("docs/a.md"))


class Placeholders(DocsCase):
    def setUp(self):
        super().setUp()
        self.write(
            "docs/templates/sub-feature-template.md",
            "# <Feature name>\n<!-- <ignored in comments> -->\n| `<symbol>` | <what it does> |\n",
        )

    def test_unfilled_template_placeholder_is_an_error_even_inside_code(self):
        self.write("docs/a.md", "# <Feature name>\n\n`<symbol>`\n")
        self.assertEqual(["<Feature name>", "<symbol>"], self.details("docs/a.md"))
        self.assertEqual(["placeholder", "placeholder"], self.codes("docs/a.md"))

    def test_placeholder_that_is_only_part_of_a_longer_value_is_not_flagged(self):
        self.write(
            "docs/templates/sub-feature-template.md",
            "Not applicable: <reason>\n`<frontend-dir>/src/...`\n```powershell\n<command>\n```\n",
        )
        self.write("docs/a.md", "`NOT_BATCHED_<reason>` `BLOCKED: <reason>`\n```text\nrun <command> now\n```\n")
        self.assertEqual([], self.codes("docs/a.md"))

    def test_folder_placeholder_and_a_whole_fenced_line_are_errors(self):
        self.write("docs/templates/sub-feature-template.md", "`<frontend-dir>/src/...`\n```\n<command>\n```\n")
        self.write("docs/a.md", "`<frontend-dir>/src/app`\n```powershell\n<command>\n```\n")
        self.assertEqual(["<frontend-dir>", "<command>"], self.details("docs/a.md"))

    def test_an_unfilled_folder_in_a_command_is_an_error(self):
        self.write("docs/templates/x-template.md", "```powershell\npython <tools-dir>/x.py\n```\n")
        self.write("docs/a.md", "```powershell\npython <tools-dir>/x.py\n```\n")
        self.assertEqual(["<tools-dir>"], self.details("docs/a.md"))

    def test_reworded_placeholder_outside_code_is_an_error(self):
        self.write("docs/a.md", "Used by <the people who use it>.\n")
        self.assertEqual(["placeholder"], self.codes("docs/a.md"))

    def test_generic_types_html_and_comments_are_not_placeholders(self):
        self.write("docs/a.md", "`Map<String, Integer>` `Optional<User>` <br> <!-- <Feature name> -->\n")
        self.assertEqual([], self.codes("docs/a.md"))


    def test_comparison_signs_in_prose_are_not_placeholders(self):
        self.write("docs/a.md", "Rejects a length (<0 or >127). Keeps n < 3 and m > 1.\n")
        self.assertEqual([], self.codes())


    def test_an_html_element_is_not_a_placeholder_when_a_template_uses_the_same_word(self):
        self.write("docs/templates/x-template.md", "[<title>](a.md) <code> <object>\n")
        self.write("docs/a.md", 'Sets <title> and <code>, closes </object>, keeps <title lang="en">.\n')
        self.assertEqual([], self.codes("docs/a.md"))

    def test_a_phrase_that_starts_with_an_element_name_is_still_a_placeholder(self):
        self.write("docs/a.md", "Named <title of the page> and <code for this error>.\n")
        self.assertEqual(["<title of the page>", "<code for this error>"], self.details("docs/a.md"))


    def test_an_unfilled_sentence_that_starts_like_a_tag_is_still_a_placeholder(self):
        self.write("docs/a.md", "<a trap or an order of reading>\n")
        self.assertEqual(["placeholder"], self.codes("docs/a.md"))

    def test_real_tags_with_attributes_are_not_placeholders(self):
        self.write("docs/a.md", '<a href="x.md">x</a> <details open> <br /> <td colspan="2">\n')
        self.assertEqual([], self.codes("docs/a.md"))


class Portability(DocsCase):
    def test_machine_paths_are_errors(self):
        self.write("docs/a.md", "C:\\Users\\someone\\x.md\n\nfile:///tmp/x\n")
        self.assertEqual(["machine-path", "machine-path"], self.codes())

    def test_an_elided_drive_path_and_a_url_are_fine(self):
        self.write("docs/a.md", "Never write `C:\\...` or `file://` paths. See http://localhost:3000/a.\n")
        self.assertEqual([], self.codes())


class EnvironmentFiles(DocsCase):
    def test_an_untracked_environment_file_is_not_a_missing_path(self):
        self.write("docs/a.md", "Ignored by Git: `web/.env`, `web/.env.local`, `web/.env.production`.\n")
        self.assertEqual([], self.codes())

    def test_an_example_environment_file_must_exist(self):
        self.write("docs/a.md", "Copy `web/.env.example`.\n")
        self.assertEqual(["missing-path"], self.codes())


class CodeTouchMap(DocsCase):
    HEADER = "| Area | Path | Key symbol | Watch out for |\n| --- | --- | --- | --- |\n"

    def test_symbol_that_is_not_in_the_file_is_an_error(self):
        self.write("docs/a.md", self.HEADER + "| Service | `web/src/service.py` | `FavouriteService` | x |\n")
        self.assertEqual(["missing-symbol"], self.codes())

    def test_present_symbol_and_free_text_symbol_pass(self):
        self.write(
            "docs/a.md",
            self.HEADER
            + "| Service | `web/src/service.py` | `FavoriteService` | x |\n"
            + "| Route | `web/src/service.py` | `/favorites` entry | x |\n",
        )
        self.assertEqual([], self.codes())


    def test_every_symbol_in_a_cell_is_checked(self):
        row = "| Service | `web/src/service.py` | `FavoriteService`, `removeAll` (`@Transactional`) | x |\n"
        self.write("docs/a.md", self.HEADER + row)
        self.assertEqual(["removeAll in web/src/service.py"], self.details())

    def test_a_symbol_may_be_in_any_file_the_row_lists(self):
        self.write("web/src/dto.py", "class FavoriteDto:\n    pass\n")
        row = "| Data | `web/src/service.py`<br>`dto.py` | `FavoriteService`, `FavoriteDto`, `Ghost` | x |\n"
        self.write("docs/a.md", self.HEADER + row)
        self.assertEqual(["Ghost in web/src/service.py, web/src/dto.py"], self.details())


class Budgets(DocsCase):
    def test_long_feature_documents_are_warnings(self):
        self.write("docs/features/x/README.md", "line\n" * 251 + "[s](s.md)\n")
        self.write("docs/features/x/s.md", "line\n" * 301)
        self.assertEqual(["line-budget", "line-budget"], self.codes("docs/features/x"))

    def test_long_table_cell_is_a_warning(self):
        self.write("docs/a.md", "| A |\n| --- |\n| " + "word " * 26 + "|\n")
        self.assertEqual(["long-cell"], self.codes())

    def test_phase_numbers_and_plan_codes_are_warnings(self):
        self.write("docs/a.md", "Added in Phase 4 for AC-12.\nUses SHA-256 and UTF-8, see ADR-0007.\n")
        self.assertEqual([("warning", "plan-code", "Phase 4, AC-12")],
                         [(i.severity, i.code, i.detail) for i in self.findings()])


    def test_a_compound_code_is_reported_whole(self):
        self.write("docs/a.md", "Required by BR-EIG-01.\n")
        self.assertEqual(["BR-EIG-01"], self.details())

    def test_allowed_code_prefixes_are_not_reported(self):
        self.write("docs/a.md", "See G-48, BR-EIG-01 and AC-12.\n")
        self.assertEqual(["AC-12"], self.details(allow_codes=["G", "BR"]))


class Trackers(DocsCase):
    def test_a_gap_tracker_may_number_its_items(self):
        self.write("docs/implementation-gap-and-drift-tracker.md", "| ID |\n| --- |\n| G-01 |\n")
        self.assertEqual([], self.codes())


class History(DocsCase):
    def test_decision_records_and_plans_may_cite_removed_code(self):
        self.write("docs/adr/0001-x.md", "`web/src/removed.py` in Phase 2\n")
        self.write("docs/implementation-plan/p.md", "`web/src/removed.py` T-001\n")
        self.assertEqual([], self.codes())

    def test_broken_link_in_history_is_only_a_warning(self):
        self.write("docs/adr/0001-x.md", "[x](gone.md)\n")
        self.assertEqual([("warning", "broken-link")], [(i.severity, i.code) for i in self.findings()])


class Index(DocsCase):
    def test_feature_missing_from_the_index_and_orphan_sub_feature_are_warnings(self):
        self.write("docs/features/README.md", "# Index\n")
        self.write("docs/features/x/README.md", "# X\n")
        self.write("docs/features/x/s.md", "# S\n")
        self.assertEqual(
            [("docs/features/x/README.md", "not-indexed"), ("docs/features/x/s.md", "not-indexed")],
            [(i.path, i.code) for i in self.findings()],
        )

    def test_listed_documents_pass(self):
        self.write("docs/features/README.md", "[X](x/README.md)\n")
        self.write("docs/features/x/README.md", "[S](s.md#s)\n")
        self.write("docs/features/x/s.md", "# S\n")
        self.assertEqual([], self.codes())


class TemplateFiles(DocsCase):
    def test_templates_are_skipped_when_a_folder_is_checked(self):
        self.write("docs/templates/x-template.md", "<Feature name> [a](<sub>.md) [b](gone.md)\n")
        self.assertEqual([], self.codes())

    def test_a_template_passed_by_name_may_link_to_files_it_will_sit_beside(self):
        self.write("docs/templates/x-template.md", "<Feature name> `web/nope.py` [a](<sub>.md) [b](README.md)\n")
        self.assertEqual([], self.codes("docs/templates/x-template.md"))

    def test_the_templates_readme_gets_link_checks(self):
        self.write("docs/templates/README.md", "`<docs-root>/x` `web/nope.py` [b](gone.md)\n")
        self.assertEqual(["broken-link"], self.codes("docs/templates/README.md"))


    def test_the_templates_folder_named_as_a_target_is_checked_throughout(self):
        self.write("docs/templates/README.md", "# T\n")
        self.write("docs/templates/features/x-template.md", "C:\\Users\\someone\\x.md\n")
        self.assertEqual(["machine-path"], self.codes("docs/templates"))


class Worktrees(DocsCase):
    def test_a_cited_path_found_only_in_a_worktree_is_missing(self):
        self.write(".claude/worktrees/old/platforms/__init__.py", "")
        self.write("docs/a.md", "`platforms/__init__.py`\n")
        self.assertEqual(["missing-path"], self.codes())

    def test_a_file_name_found_only_in_a_worktree_is_unknown(self):
        self.write(".claude/worktrees/old/web/OldTest.java", "")
        self.write("docs/a.md", "`OldTest.java`\n")
        self.assertEqual(["unknown-file"], self.codes())

    def test_the_rest_of_the_claude_folder_is_still_searched(self):
        self.write(".claude/settings.json", "{}\n")
        self.write(".claude/hooks/guard/check.py", "")
        self.write("docs/a.md", "`.claude/settings.json` `settings.json` `guard/check.py`\n")
        self.assertEqual(["guard/check.py is .claude/hooks/guard/check.py"], self.details())

    def test_a_worktrees_folder_elsewhere_is_still_searched_and_checked(self):
        self.write("web/worktrees/pool.py", "")
        self.write("docs/worktrees/a.md", "`worktrees/pool.py`\n")
        self.assertEqual(["worktrees/pool.py is web/worktrees/pool.py"], self.details())

    def test_worktree_documents_are_left_out_of_a_wider_folder(self):
        self.write(".claude/worktrees/old/docs/a.md", "[x](gone.md)\n")
        self.write(".claude/skills/s.md", "[y](lost.md)\n")
        self.assertEqual(["lost.md"], self.details("."))
        self.assertEqual(["lost.md"], self.details(".claude"))
        # The .claude folder reached by a route that does not end in its name.
        self.assertEqual(["lost.md"], self.details(".claude/skills/.."))

    def test_a_folder_inside_a_worktree_can_be_checked_by_name(self):
        self.write(".claude/worktrees/old/docs/a.md", "[x](gone.md)\n")
        self.assertEqual(["gone.md"], self.details(".claude/worktrees/old/docs"))

    def test_a_worktree_can_be_the_repository(self):
        self.repo = self.repo / ".claude/worktrees/old"
        self.write("web/src/service.py", "")
        self.write("docs/a.md", "`src/service.py`\n")
        self.assertEqual(["src/service.py is web/src/service.py"], self.details())


class CommandLine(DocsCase):
    def run_main(self, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = check_docs.main([*arguments, "--repo", str(self.repo)])
        return code, output.getvalue()

    def test_clean_documents_exit_zero(self):
        self.write("docs/a.md", "# A\n")
        code, output = self.run_main(str(self.repo / "docs"))
        self.assertEqual(0, code)
        self.assertIn("0 error(s), 0 warning(s) in 1 file(s)", output)

    def test_errors_exit_one_and_are_listed_with_their_line(self):
        self.write("docs/a.md", "[x](gone.md)\n")
        code, output = self.run_main(str(self.repo / "docs"))
        self.assertEqual(1, code)
        self.assertIn("docs/a.md:1: error broken-link: gone.md", output)

    def test_warnings_fail_only_when_strict(self):
        self.write("docs/a.md", "Phase 1\n")
        self.assertEqual(0, self.run_main(str(self.repo / "docs"))[0])
        self.assertEqual(1, self.run_main(str(self.repo / "docs"), "--strict")[0])

    def test_an_allowed_code_prefix_can_be_passed_on_the_command_line(self):
        self.write("docs/a.md", "See G-48.\n")
        code, output = self.run_main(str(self.repo / "docs"), "--allow-code", "G", "--strict")
        self.assertEqual(0, code, output)

    def test_unknown_target_is_a_usage_error(self):
        self.assertEqual(2, self.run_main(str(self.repo / "nope"))[0])


if __name__ == "__main__":
    unittest.main()
