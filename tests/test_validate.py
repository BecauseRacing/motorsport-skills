import shutil
import unittest

from support import REPO, RepoTestCase

import validate

DRAFT = "metadata:\n  status: draft\n"


class ValidateTest(RepoTestCase):
    def assertValid(self) -> None:
        self.assertEqual(validate.validate(self.root), [])

    def assertError(self, *parts: str) -> None:
        """Expect exactly one error, containing every part, and a failing exit code."""
        errors = validate.validate(self.root)
        self.assertEqual(len(errors), 1, errors)
        for part in parts:
            self.assertIn(part, errors[0])
        self.assertEqual(self.run_tool(validate)[0], 1)

    def test_valid_skill(self):
        self.skill(extra="compatibility: Needs Python\nmetadata:\n  status: stable\n")
        self.assertValid()
        self.assertEqual(self.run_tool(validate)[0], 0)

    def test_no_skills(self):
        self.assertError("no skills found")

    # Frontmatter

    def test_missing_frontmatter(self):
        self.write("plugins/ecu/skills/acme-one/SKILL.md", "# No frontmatter\n")
        self.assertError("no YAML frontmatter")

    def test_invalid_yaml(self):
        self.skill(extra="compatibility: one: two\n")
        self.assertError("not valid YAML")

    def test_frontmatter_must_be_a_mapping(self):
        self.write("plugins/ecu/skills/acme-one/SKILL.md", "---\njust text\n---\n")
        self.assertError("must be a mapping")

    def test_missing_fields(self):
        for key in ("description", "license"):
            with self.subTest(key=key):
                path = self.skill() / "SKILL.md"
                lines = path.read_text().splitlines(keepends=True)
                path.write_text("".join(x for x in lines if not x.startswith(key)))
                self.assertError(f"missing '{key}'")

    def test_tool_specific_field(self):
        self.skill(extra="allowed-tools: Read\n")
        self.assertError("'allowed-tools' is not allowed")

    def test_field_too_long(self):
        self.skill(extra=f"compatibility: {'x' * 501}\n")
        self.assertError("longer than 500")

    def test_empty_field(self):
        self.skill(extra="compatibility:\n")
        self.assertError("'compatibility' must be a non-empty string")

    def test_metadata_must_be_strings(self):
        self.skill(extra="metadata:\n  revision: 1.0\n")
        self.assertError("must map strings to strings")

    def test_unknown_status(self):
        self.skill(extra="metadata:\n  status: Draft\n")
        self.assertError("metadata.status must be one of")

    def test_internal_skill(self):
        self.skill(extra='metadata:\n  internal: "true"\n')
        self.assertError("metadata.internal")

    # Names and layout

    def test_name_folder_mismatch(self):
        self.skill("acme-one", folder="acme-two")
        self.assertError("does not match folder 'acme-two'")

    def test_bad_names(self):
        for name in ("Acme", "acme--one", "-acme", "acme_one"):
            with self.subTest(name=name):
                folder = self.skill(name)
                self.assertError("must be lowercase")
                shutil.rmtree(folder)

    def test_duplicate_name_across_plugins(self):
        self.skill(plugin="dash")
        self.skill(plugin="ecu")
        self.assertError("plugins/ecu", "already used by plugins/dash/skills/acme-one")

    def test_misplaced_skill(self):
        self.skill()
        self.write("plugins/ecu/skills/acme-one/nested/SKILL.md", "# Nested\n")
        self.assertError("nested/SKILL.md", "must be at plugins/")

    def test_folder_without_skill_file(self):
        self.skill()
        self.write("plugins/ecu/skills/acme-two/notes.md", "x\n")
        self.assertError("acme-two: no SKILL.md")

    def test_nested_references(self):
        self.skill()
        self.write("plugins/ecu/skills/acme-one/references/deep/a.md", "x\n")
        self.assertError("one level deep")

    # Line limit

    def test_line_limit(self):
        self.skill(body="x\n" * 494)  # plus 5 lines of frontmatter
        self.assertValid()
        self.skill(body="x\n" * 495)
        self.assertError("500 lines, must be under 500")

    # Reference files

    REF = "plugins/ecu/skills/acme-one/references/a.md"

    def test_short_reference_needs_no_contents(self):
        self.skill()
        self.write(self.REF, "# A\n\n## One\n" + "x\n" * 90)
        self.assertValid()

    def test_reference_with_contents(self):
        self.skill()
        self.write(self.REF, "# A\n\nContents:\n\n- 1. One\n  - Sub\n\n## 1. One\n" + "x\n" * 120
                   + "```\n## not a section\n```\n")
        self.assertValid()

    def test_reference_without_contents(self):
        self.skill()
        self.write(self.REF, "# A\n\n## One\n" + "x\n" * 120)
        self.assertError("references/a.md: no 'Contents' list")

    def test_reference_section_not_listed(self):
        self.skill()
        self.write(self.REF, "# A\n\nContents:\n\n- One\n\n## One\n## Two\n" + "x\n" * 120)
        self.assertError("section 'Two' is missing")

    def test_reference_size_limits(self):
        self.skill()
        head = "# A\n\nContents:\n\n"
        self.write(self.REF, head + "x\n" * 450)
        self.assertError("lines, must be under 450")
        self.write(self.REF, head + ("x" * 100 + "\n") * 360)
        self.assertError("bytes, must be under 36000")

    # Links

    def test_valid_links(self):
        self.skill(body=(
            "[a](references/a.md#part) [b](<references/b c.md>) [b](references/b%20c.md 'T')\n"
            "[web](https://example.com/../x) [top](#top) `references/a.md`\n\n[ref]: references/a.md\n"
            "`[x](missing.md)`\n\n```\n[x](missing.md)\n```\n"
        ))
        self.write("plugins/ecu/skills/acme-one/references/a.md", "[up](../SKILL.md)\n")
        self.write("plugins/ecu/skills/acme-one/references/b c.md", "x\n")
        self.assertValid()

    def test_broken_links(self):
        for body in (
            "[a](references/no.md)", "![a](no.png)", "[a]: no.md", "See `references/no.md`.",
        ):
            with self.subTest(body=body):
                self.skill(body=body + "\n")
                self.assertError("broken link")

    def test_broken_link_in_reference_file(self):
        self.skill()
        self.write("plugins/ecu/skills/acme-one/references/a.md", "[b](b.md)\n")
        self.assertError("references/a.md: broken link 'b.md'")

    def test_paths_outside_skill(self):
        self.skill("acme-two")  # exists, but must not be reachable
        for body in (
            "[a](../acme-two/SKILL.md)", "Read `../../../../shared/x.py`.",
            "```\ncat references/../../acme-two/SKILL.md ../x\n```",
            "[a](/etc/hosts)", "[a](~/notes.md)", "[a](file:///etc/hosts)",
        ):
            with self.subTest(body=body):
                self.skill(body=body + "\n")
                self.assertError("acme-one", "outside the skill folder")

    def test_path_outside_skill_in_script(self):
        self.skill()
        self.write("plugins/ecu/skills/acme-one/scripts/a.sh", "cat ../../acme-two/x\n")
        self.assertError("scripts/a.sh", "outside the skill folder")

    def test_symlink_outside_skill(self):
        folder = self.skill()
        (folder / "shared.py").symlink_to(self.write("shared/scripts/x.py", "x\n"))
        self.assertError("symlink points outside")

    # TODOs

    def test_todo_needs_draft(self):
        self.skill(body="TODO: write\n")
        self.assertError("SKILL.md:6: TODO")
        self.skill(body="TODO: write\n", extra=DRAFT)
        self.assertValid()

    def test_todo_in_reference_file(self):
        self.skill()
        self.write("plugins/ecu/skills/acme-one/references/a.md", "ok\nTODO\n")
        self.assertError("references/a.md:2: TODO")

    # The template in this repository

    def test_template_is_valid_once_copied_and_renamed(self):
        target = self.root / "plugins/ecu/skills/acme-one"
        shutil.copytree(REPO / "templates/device-skill", target)
        errors = validate.validate(self.root)
        self.assertTrue(any("does not match folder" in e for e in errors), errors)
        self.assertTrue(any("metadata.internal" in e for e in errors), errors)

        path = target / "SKILL.md"
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        text = "".join(line for line in lines if "internal:" not in line)
        path.write_text(text.replace("name: vendor-product", "name: acme-one"), encoding="utf-8")
        self.assertValid()


if __name__ == "__main__":
    unittest.main()
