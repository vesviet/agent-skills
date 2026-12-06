#!/usr/bin/env python3
"""Remove duplicate Red Flags sections from skills."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, collect_skill_files

def remove_duplicate_red_flags(skill_path: Path) -> bool:
    """Remove duplicate Red Flags sections, keeping the first one."""
    content = skill_path.read_text(encoding="utf-8")
    
    # Find all Red Flags sections
    matches = list(re.finditer(r"(?m)^## Red Flags\b", content))
    
    if len(matches) <= 1:
        return False
    
    # Keep the first one, remove subsequent ones
    # Find the end of the first Red Flags section
    first_start = matches[0].start()
    
    # Find the next major section after the first Red Flags
    next_section = re.search(r"(?m)^## (?:Security Guardrails|Related Skills|Output Contracts|Failure Modes|Checklist)\b", content[first_start:])
    
    if next_section:
        first_end = first_start + next_section.start()
    else:
        first_end = len(content)
    
    # Build new content: everything before first Red Flags + first Red Flags section + everything after first_end
    new_content = content[:first_end] + content[first_end:]
    
    # Actually we need to remove the second Red Flags section and everything between first_end and second_start
    second_start = matches[1].start()
    # Find end of second Red Flags section
    second_next = re.search(r"(?m)^## (?:Security Guardrails|Related Skills|Output Contracts|Failure Modes|Checklist)\b", content[second_start:])
    if second_next:
        second_end = second_start + second_next.start()
    else:
        second_end = len(content)
    
    new_content = content[:first_end] + content[second_end:]
    
    skill_path.write_text(new_content, encoding="utf-8")
    return True

def main():
    skill_files = collect_skill_files()
    fixed = 0
    for skill_path in skill_files:
        try:
            if remove_duplicate_red_flags(skill_path):
                fixed += 1
                print(f"Fixed: {skill_path.relative_to(ROOT)}")
        except Exception as exc:
            print(f"ERROR: {skill_path}: {exc}", file=sys.stderr)
    print(f"\nFixed {fixed} skills with duplicate Red Flags sections")

if __name__ == "__main__":
    main()