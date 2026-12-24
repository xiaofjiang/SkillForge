import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT
TEMPLATE = Path("assets/templates/script-template.py")
MISSING_SCRIPTS = "SKILL.md references scripts/ but no scripts directory exists"


class SkillforgeScriptTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory(dir=ROOT, prefix="test-home-")
        self.addCleanup(sandbox.cleanup)
        self.home = Path(sandbox.name)
        self.env = dict(os.environ, HOME=str(self.home), PYTHONHASHSEED="0",
                        PYTHONDONTWRITEBYTECODE="1")

    def run_script(self, script, *args, cwd=None):
        return subprocess.run(
            [sys.executable, str(script), *map(str, args)],
            cwd=cwd or self.home,
            env=self.env,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_no_usage_line_says_bare_python(self):
        files = [*(TARGET / "scripts").glob("*.py"), TARGET / TEMPLATE]
        self.assertGreaterEqual(len(files), 6)
        for path in files:
            with self.subTest(path=path.name):
                self.assertNotRegex(path.read_text(), r"(?<![\w/])python [\w./{]*\.py")

    def validate_example(self, command, argument=None):
        skill = self.home / ".claude" / "skills" / "lumen-notes"
        skill.mkdir(parents=True, exist_ok=True)
        (skill / "SKILL.md").write_text(textwrap.dedent("""\
            ---
            name: lumen-notes
            description: Collects made-up signals from the lantern and files them in labeled notes.
            metadata:
              status: active
              review-by: "2027-01-10"
            ---
            # Lumen notes

            ## Triggers
            - `collect lantern signals`
            - `file lantern notes`
            - `sort lantern data`

            ## Process
            | Input | Output |
            | Signal | Note |

            ## Verification
            - [ ] Check the signal.
            - [ ] Check the note.

            ## Anti-Patterns
            Keep each signal in its own note.

            ## Extension
            Add more signal types with a description.
            """) + f"\n\n```bash\n{command}\n```\n")
        return self.run_script(TARGET / "scripts/validate-skill.py", argument or skill, cwd=skill)

    def assert_missing_scripts(self, response):
        self.assertIn(MISSING_SCRIPTS, response.stdout, response.stdout + response.stderr)
        self.assertEqual(response.returncode, 1)

    def test_validator_catches_python3_relative_and_preserves_legacy_check(self):
        self.assert_missing_scripts(self.validate_example("python scripts/a.py"))
        self.assert_missing_scripts(self.validate_example("python3 scripts/a.py"))

    def test_validator_catches_python3_full_path_to_own_skill(self):
        for command, argument in (
            ("python3 ~/.claude/skills/lumen-notes/scripts/a.py", None),
            ("python3 /fixture/skills/lumen-notes/scripts/a.py", "."),
            ('python3 "/fixture space/skills/lumen-notes/scripts/a.py"', None),
        ):
            with self.subTest(command=command):
                response = self.validate_example(command, argument)
                self.assert_missing_scripts(response)

    def test_validator_allows_other_scripts_and_checks_own_scripts(self):
        for command in (
            "python3 ~/.claude/skills/ember-notes/scripts/a.py",
            "python3 ~/.claude/skills/lumen-notes-extra/scripts/a.py",
            'python3 "/fixture space/skills/ember-notes/scripts/a.py"',
            "python3 /fixture/skills/ember-notes/scripts/a.py /fixture/skills/lumen-notes/scripts/a.py",
        ):
            with self.subTest(command=command):
                response = self.validate_example(command)
                self.assertEqual(response.returncode, 0, response.stdout + response.stderr)
                self.assertNotIn(MISSING_SCRIPTS, response.stdout)
        self.assert_missing_scripts(
            self.validate_example("python3 /fixture/skills/lumen-notes/scripts/a.py")
        )

    def render_template(self, source=TARGET, transform=None):
        replacements = {
            "SCRIPT_NAME": "lumen",
            "SKILL_NAME": "lumen-notes",
            "BRIEF_DESCRIPTION": "Process a lantern note",
            "RESPONSIBILITY_1": "Read a note",
            "RESPONSIBILITY_2": "Check a note",
            "REVIEW_BY": "2027-01-10",
        }
        content = (source / TEMPLATE).read_text()
        content = re.sub(r"{{([A-Z0-9_]+)}}", lambda m: replacements[m[1]], content)
        destination = self.home / "lumen.py"
        destination.write_text(transform(content) if transform else content)
        return destination

    def test_template_status_header_preserves_shebang_and_early_docstring(self):
        content = (TARGET / TEMPLATE).read_text()
        self.assertEqual(content.splitlines()[0], "#!/usr/bin/env python3")
        self.assertEqual(content.splitlines()[1], "# status: active | review-by: {{REVIEW_BY}}")
        self.assertLess(content.index('"""'), 500)
        self.assertTrue(ast.get_docstring(ast.parse(content)))

    def test_template_result_documents_exit_code_as_final_field(self):
        tree = ast.parse((TARGET / TEMPLATE).read_text())
        result = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Result")
        fields = [node for node in result.body if isinstance(node, ast.AnnAssign)]
        self.assertEqual(fields[-1].target.id, "exit_code")
        self.assertEqual(fields[-1].annotation.id, "int")
        self.assertEqual(ast.literal_eval(fields[-1].value), 1)
        self.assertIn("exit code to use when success is False", ast.get_docstring(result))

    def test_template_missing_input_exits_three_with_stable_output(self):
        missing = self.home / "missing.json"
        for flags in ((), ("--json",)):
            with self.subTest(flags=flags):
                new = self.run_script(self.render_template(), missing, *flags)
                if flags:
                    self.assertFalse(json.loads(new.stdout)["success"])
                self.assertEqual(new.returncode, 3)

    def test_template_example_exits_ten_when_enabled(self):
        content = (TARGET / TEMPLATE).read_text()
        validation = content.split("# ----- Input Validation -----", 1)[1]
        validation = validation.split("# ----- Processing -----", 1)[0]
        example_start = "    # Example:\n"
        self.assertIn(example_start, validation)
        example = validation.split(example_start, 1)[1].rstrip()
        uncommented = "\n".join(
            line.replace("    # ", "    ", 1) for line in example.splitlines()
        )
        empty = self.home / "empty.json"
        empty.touch()
        populated = self.home / "note.json"
        populated.write_text("{}")
        script = self.render_template(transform=lambda text: text.replace(example, uncommented, 1))
        self.assertEqual(self.run_script(script, populated).returncode, 0)
        response = self.run_script(script, empty, "--json")
        self.assertEqual(response.returncode, 10, response.stderr + response.stdout)
        result = json.loads(response.stdout)
        self.assertFalse(result["success"])
        self.assertNotIn("exit_code", result)

    def test_template_custom_exit_preserves_existing_exit_codes(self):
        existing = self.home / "note.json"
        existing.write_text("{}")
        self.assertEqual(self.run_script(self.render_template(), existing).returncode, 0)
        self.assertEqual(self.run_script(self.render_template()).returncode, 2)
        failed_verify = self.render_template(transform=lambda text: text.replace(
            'return True, "Verification passed"', 'return False, "Fixture verification failed"'
        ))
        self.assertEqual(self.run_script(failed_verify, existing).returncode, 11)
        for failure_args, expected in (("", 1), (", exit_code=10", 10)):
            script = self.render_template(transform=lambda text: text.replace(
                "    # ----- Processing -----",
                f'    return Result(success=False, message="Fixture failure"{failure_args})\n'
                "    # ----- Processing -----",
                1,
            ))
            response = self.run_script(script, existing)
            self.assertEqual(response.returncode, expected, response.stderr)
            self.assertEqual(response.stderr, "Failed: Fixture failure\n")

    def triage(self, query, action, score, purpose=None):
        path = self.home / ".cache" / "skillrecommender" / "skill_index.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"skills": [
            {"name": "lumen", "domains": ["workflow"], "triggers": ["process today's meetings"]},
            {"name": "ember", "domains": ["document"], "triggers": ["process today's meetings"]},
            {"name": "glimmer", "domains": ["spreadsheet"], "triggers": ["process today's meetings"]},
        ]}))
        script = TARGET / "scripts/triage_skill_request.py"
        new_json = self.run_script(script, query, "--json")
        self.assertEqual(new_json.returncode, 0)
        data = json.loads(new_json.stdout)["data"]
        self.assertEqual(data["action"], action)
        self.assertEqual(data["details"]["top_score"], score)
        if action == "CREATE_NEW":
            self.assertEqual(data["details"]["purpose"], purpose)
        response = self.run_script(script, query)
        self.assertEqual(response.returncode, 0, response.stderr)
        return response.stdout.splitlines()

    def triage_with_index(self, query, skills):
        index = self.home / ".cache" / "skillrecommender" / "skill_index.json"
        index.parent.mkdir(parents=True, exist_ok=True)
        index.write_text(json.dumps({"skills": skills}))
        result = self.run_script(TARGET / "scripts/triage_skill_request.py", query, "--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout)["data"]

    def test_skill_questions_prioritize_whole_names(self):
        skills = [{"name": "prep-notes", "keywords": ["meal", "prep"]},
                  {"name": "meal-prep"}, {"name": "ticktick"}, {"name": "lantern_notes"}]
        for query, name in (
            ("do I have a skill for meal prep?", "meal-prep"),
            ("do I have a skill for (MEAL_PREP)?", "meal-prep"),
            ("do I have a skill for pushing tasks to ticktick?", "ticktick"),
            ("do I have a skill for lantern-notes?", "lantern_notes"),
        ):
            with self.subTest(query=query):
                result = self.triage_with_index(query, skills)
                self.assertEqual(result["action"], "USE_EXISTING")
                match = result["top_matches"][0]
                self.assertEqual(match["name"], name)
                self.assertGreaterEqual(match["score"], 80)
                self.assertIn(f"name match: {name}", match["reasons"])

    def test_explicit_create_names_the_existing_skill(self):
        result = self.triage_with_index("create a skill for meal prep", [{"name": "meal-prep"}])
        self.assertEqual(result["action"], "CLARIFY")
        self.assertIn("meal-prep", result["details"]["reason"])

    def test_substrings_do_not_match_skill_names(self):
        skills = [{"name": "close"}, {"name": "codex"}]
        result = self.triage_with_index("do I have a skill for disclosed codexes?", skills)
        self.assertEqual(result["action"], "CREATE_NEW")
        self.assertEqual(result["top_matches"], [])

    def test_triage_improvement_uses_skill_edit(self):
        output = self.triage("improve the lumen skill", "IMPROVE_EXISTING", 80)
        self.assertIn("  Use the skill-edit skill to change: lumen", output)

    def test_triage_creation_uses_skillforge(self):
        output = self.triage("create a skill for folding origami", "CREATE_NEW", 0, "folding origami")
        self.assertIn("  Command: SkillForge: create a skill for folding origami", output)

    def test_triage_creation_with_no_purpose_uses_fallback_in_text(self):
        output = self.triage("create a skill", "CREATE_NEW", 0)
        self.assertIn("  Create new skill for: the requested functionality", output)
        self.assertIn("  Command: SkillForge: create a skill for the requested functionality", output)

    def test_triage_composition_runs_the_existing_chain(self):
        output = self.triage("can you process today's meetings", "COMPOSE", 70)
        self.assertIn("  Compose skill chain: lumen → ember → glimmer", output)
        self.assertIn("  Run these existing skills in order; build nothing", output)


if __name__ == "__main__":
    unittest.main()
