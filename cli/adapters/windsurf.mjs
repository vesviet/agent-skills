import { existsSync, mkdirSync, writeFileSync } from "fs";
import { join } from "path";
import { copySkillTree } from "./copy-skill.mjs";

export async function install(skill, configDir) {
  copySkillTree(skill, configDir);
  await generateWindsurfRule(skill, configDir);
}

async function generateWindsurfRule(skill, configDir) {
  const rulesDir = join(configDir, "rules");
  mkdirSync(rulesDir, { recursive: true });

  const ruleFile = join(rulesDir, `${skill.name}.md`);
  const content = `# ${skill.name}

${skill.description}

---

*This rule was generated from the agent-skills pack.*
`;

  if (!existsSync(ruleFile)) {
    writeFileSync(ruleFile, content);
  }
}
