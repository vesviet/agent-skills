import { loadSkillManifest } from "../utils/skill-manifest.mjs";
import { Table } from "console-table-printer";

export async function listCommand(source, options) {
  const manifest = await loadSkillManifest(source);
  const skills = manifest.skills;
  
  let filtered = skills;
  if (options.category) {
    filtered = skills.filter(s => s.category === options.category);
  }
  
  if (options.format === "json") {
    console.log(JSON.stringify(filtered, null, 2));
    return;
  }
  
  if (options.format === "yaml") {
    const yaml = await import("yaml");
    console.log(yaml.default.stringify(filtered));
    return;
  }
  
  // Table format
  const table = new Table({
    columns: [
      { name: "name", alignment: "left", color: "cyan" },
      { name: "category", alignment: "left", color: "green" },
      { name: "description", alignment: "left", maxLen: 80 }
    ]
  });
  
  for (const skill of filtered) {
    table.addRow({
      name: skill.name,
      category: skill.category,
      description: skill.description
    });
  }
  
  table.printTable();
  console.log(`\nTotal: ${filtered.length} skills`);
}