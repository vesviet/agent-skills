import { loadSkillManifest } from "../utils/skill-manifest.mjs";
import { Table } from "console-table-printer";

function scoreSkill(skill, query) {
  const terms = query.toLowerCase().split(/\s+/);
  let score = 0;
  
  const searchable = `${skill.name} ${skill.description} ${skill.category} ${skill.tags?.join(" ") || ""}`.toLowerCase();
  
  for (const term of terms) {
    if (skill.name.toLowerCase().includes(term)) score += 10;
    if (skill.category.toLowerCase().includes(term)) score += 5;
    if (skill.description.toLowerCase().includes(term)) score += 2;
    if (skill.tags?.some(t => t.toLowerCase().includes(term))) score += 3;
  }
  
  return score;
}

export async function searchCommand(query, options) {
  const manifest = await loadSkillManifest();
  const skills = manifest.skills;
  
  let filtered = skills;
  if (options.category) {
    filtered = skills.filter(s => s.category === options.category);
  }
  
  const scored = filtered
    .map(s => ({ skill: s, score: scoreSkill(s, query) }))
    .filter(s => s.score > 0)
    .sort((a, b) => b.score - a.score);
  
  if (options.format === "json") {
    console.log(JSON.stringify(scored.map(s => s.skill), null, 2));
    return;
  }
  
  const table = new Table({
    columns: [
      { name: "name", alignment: "left", color: "cyan" },
      { name: "category", alignment: "left", color: "green" },
      { name: "score", alignment: "right", color: "yellow" },
      { name: "description", alignment: "left", maxLen: 80 }
    ]
  });
  
  for (const { skill, score } of scored) {
    table.addRow({
      name: skill.name,
      category: skill.category,
      score,
      description: skill.description
    });
  }
  
  table.printTable();
  console.log(`\nFound ${scored.length} matching skills`);
}