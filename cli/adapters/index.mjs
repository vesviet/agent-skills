const ADAPTERS = {
  "claude-code": await import("./claude-code.mjs"),
  cursor: await import("./cursor.mjs"),
  gemini: await import("./gemini.mjs"),
  antigravity: await import("./antigravity.mjs"),
  opencode: await import("./opencode.mjs"),
  windsurf: await import("./windsurf.mjs"),
  copilot: await import("./copilot.mjs"),
  codex: await import("./codex.mjs"),
  kiro: await import("./kiro.mjs"),
  commandcode: await import("./commandcode.mjs"),
};

export async function copySkillToPlatform(skill, platform, configDir) {
  const adapter = ADAPTERS[platform];
  if (!adapter) {
    throw new Error(`No adapter for platform: ${platform}`);
  }

  await adapter.install(skill, configDir);
}
