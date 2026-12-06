import { copyFileSync, mkdirSync, existsSync, writeFileSync, readdirSync, statSync } from "fs";
import { join, resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const PACK_ROOT = resolve(__dirname, "../../..");

export async function install(skill, configDir) {
  const skillsDir = join(configDir, "skills");
  const targetDir = join(skillsDir, skill.name);
  
  mkdirSync(targetDir, { recursive: true });
  
  copyFileSync(skill.skillFile, join(targetDir, "SKILL.md"));
  
  const skillDir = dirname(skill.skillFile);
  const files = readdirSync(skillDir);
  for (const file of files) {
    if (file === "SKILL.md") continue;
    const src = join(skillDir, file);
    const dest = join(targetDir, file);
    if (statSync(src).isFile()) {
      copyFileSync(src, dest);
    }
  }
  
  // Generate .cursor/rules/ skill rule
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

${skill.meta?.whenToUse || "Use this skill when the task matches its description."}

## Core Rules

${skill.meta?.coreRules || "Follow the skill's core rules as defined in SKILL.md"}

---

*This rule was generated from the agent-skills pack. For full details, see \`.cursor/skills/${skill.name}/SKILL.md\`*
`;

  if (!existsSync(ruleFile)) {
    writeFileSync(ruleFile, content);
  }
}