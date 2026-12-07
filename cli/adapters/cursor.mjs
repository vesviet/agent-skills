import { existsSync, mkdirSync, writeFileSync } from "fs";
import { join } from "path";
import { copySkillTree } from "./copy-skill.mjs";

export async function install(skill, configDir) {
  copySkillTree(skill, configDir);
  await generateCursorRule(skill, configDir);
}

async function generateCursorRule(skill, configDir) {
  const rulesDir = join(configDir, "rules");
  mkdirSync(rulesDir, { recursive: true });

  const ruleFile = join(rulesDir, `${skill.name}.mdc`);
  const content = `---
description: ${skill.description}
globs: []
alwaysApply: false
---

# ${skill.name}

${skill.description}

## When to Use

Use this skill when the task matches its description.

## Core Rules

Follow the skill's core rules as defined in SKILL.md.

---

*This rule was generated from the agent-skills pack. For full details, see \`.cursor/skills/${skill.name}/SKILL.md\`*
`;

  if (!existsSync(ruleFile)) {
    writeFileSync(ruleFile, content);
  }
}
