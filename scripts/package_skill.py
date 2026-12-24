#!/usr/bin/env python3
"""
package_skill.py - Creates a distributable .skill file

Validates a skill and lists the files that would go into the .skill archive.
Read the lists, then rerun with confirmation to write the archive.

Usage:
    python3 package_skill.py <path/to/skill-folder> [output-directory] [--confirm]

Example:
    python3 package_skill.py ~/Personal/.my-skill-work/my-skill/ ./dist
    python3 package_skill.py ~/Personal/.my-skill-work/my-skill/ ./dist --confirm
"""

import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

# A preview must not create a bytecode cache beside the validator.
if __name__ == "__main__":
    sys.dont_write_bytecode = True

# Import validation from quick_validate
try:
    from quick_validate import validate_skill
except ImportError:
    # If running from different directory, try relative import
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from quick_validate import validate_skill


PRIVATE_WORDS = set("""
student students client clients roster data state token tokens secret secrets
credential credentials creds password passwords passwd private cookie cookies
ssn ssns apikey contacts rsa ecdsa
""".split())
PRIVATE_STARTS = ("student", "client")  # studentlist.md
PRIVATE_SUFFIXES = {".pem", ".key", ".p12", ".jks"}
PACKED_DIRS = {"references", "scripts", "assets"}


def _excluded_part(name):
    return name.startswith(".") or name == "__pycache__"


def _private_word(word):
    word = word.casefold()
    return word in PRIVATE_WORDS or word.startswith(PRIVATE_STARTS)


def _private_name(name):
    split = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", name)  # APIToken is two words
    return _has_private_word(name) or _has_private_word(split)


def _has_private_word(name):
    word = ""
    for char in name:
        if not char.isalpha() or (word and word[-1].islower() and char.isupper()):
            if _private_word(word):
                return True
            word = ""
        if char.isalpha():
            word += char
    return _private_word(word)


def _raise_walk_error(error):
    raise error


def _collect_paths(skill_path):
    packed, excluded, private, outside_links = [], [], [], []
    for directory, dirs, files in os.walk(skill_path, onerror=_raise_walk_error):
        directory_names = set(dirs)
        for name in dirs + files:
            path = Path(directory) / name
            relative = path.relative_to(skill_path)
            target = path
            link = path.is_symlink()
            if link:
                try:
                    target = path.resolve()
                except (OSError, RuntimeError):
                    outside_links.append(relative)
                else:
                    if not target.is_relative_to(skill_path):
                        outside_links.append(relative)

            if any(_excluded_part(part) for part in relative.parts[:-1]):
                continue
            if _excluded_part(name):
                excluded.append(relative)
                continue
            is_directory = name in directory_names
            if _private_name(name) or (not is_directory and path.suffix.lower() in PRIVATE_SUFFIXES):
                private.append(relative)

            if is_directory and not link:
                continue
            allowed = (
                relative.parts[0] in PACKED_DIRS if len(relative.parts) > 1
                else name == "SKILL.md" or name.startswith(("README", "LICENSE"))
            )
            if (allowed and relative not in outside_links and target.is_file()
                    and not any(_excluded_part(part)
                                for part in target.relative_to(skill_path).parts)):
                packed.append(relative)
            else:
                excluded.append(relative)
    return packed, excluded, private, outside_links


def package_skill(skill_path, output_dir=None, *, confirm=False):
    """List the archive contents and write them only when confirmed.

    Return the planned archive path on success or None on error.
    """
    skill_path = Path(skill_path).resolve()

    # Validate skill folder exists
    if not skill_path.exists():
        print(f"❌ Error: Skill folder not found: {skill_path}")
        return None

    if not skill_path.is_dir():
        print(f"❌ Error: Path is not a directory: {skill_path}")
        return None

    # Check links before validation can read SKILL.md.
    try:
        output_path = Path(output_dir or Path.cwd()).resolve()
        packed, excluded, private, outside_links = _collect_paths(skill_path)
    except (OSError, RuntimeError) as exc:
        print(f"❌ Error checking package paths: {exc}")
        return None

    if private:
        print("❌ Private names in the skill:")
        for path in sorted(private):
            print(f"  {path.as_posix()}")
        print("Please move these out of the skill, or rename a file that holds nothing private, "
              "then run again.")
    if outside_links:
        print("❌ Symbolic links outside the skill or without a resolvable target:")
        for path in sorted(outside_links):
            print(f"  {path.as_posix()}")
    inside_output = output_path.is_relative_to(skill_path)
    if inside_output:
        print(f"❌ Output folder is inside the skill: {output_path}")
    if private or outside_links or inside_output:
        return None

    # Validate SKILL.md exists
    skill_md = skill_path / "SKILL.md"
    if not skill_md.exists():
        print(f"❌ Error: SKILL.md not found in {skill_path}")
        return None

    # Run validation before packaging
    print("🔍 Validating skill...")
    valid, message = validate_skill(skill_path)
    if not valid:
        print(f"❌ Validation failed: {message}")
        print("   Please fix the validation errors before packaging.")
        return None
    print(f"✅ {message}\n")

    skill_name = skill_path.name
    skill_filename = output_path / f"{skill_name}.skill"
    packed.sort()
    for title, paths in (("Files to pack", packed), ("Files left out", sorted(excluded))):
        print(f"{title}:")
        for path in paths:
            print(f"  {path.as_posix()}")

    if not confirm:
        print("Nothing was written. Read the lists, then run again with --confirm.")
        return skill_filename

    temporary_path = None
    try:
        output_path.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=output_path, suffix=".tmp", delete=False) as temp:
            temporary_path = Path(temp.name)
            with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as archive:
                for path in packed:
                    archive.write(skill_path / path, Path(skill_name) / path)
        temporary_path.replace(skill_filename)
    except Exception as exc:
        print(f"❌ Error creating .skill file: {exc}")
        return None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    print(f"✅ Successfully packaged skill to: {skill_filename}")
    return skill_filename


def main():
    args = sys.argv[1:]
    confirm = "--confirm" in args
    if confirm:
        args.remove("--confirm")
    if not 1 <= len(args) <= 2 or any(arg.startswith("-") for arg in args):
        print(__doc__.strip())
        sys.exit(1)

    skill_path = args[0]
    output_dir = args[1] if len(args) == 2 else None

    print(f"📦 Packaging skill: {skill_path}")
    if output_dir:
        print(f"   Output directory: {output_dir}")
    print()

    result = package_skill(skill_path, output_dir, confirm=confirm)
    sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
