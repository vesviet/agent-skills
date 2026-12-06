import { homedir } from "os";
import { existsSync } from "fs";
import { join } from "path";

const PLATFORM_CONFIGS = {
  "claude-code": {
    configDirs: [
      join(homedir(), ".claude"),
      join(homedir(), ".config", "claude-code"),
    ],
    skillsSubdir: "skills",
    markerFiles: [".claude/settings.json", ".claude/commands/"],
  },
  "cursor": {
    configDirs: [
      join(homedir(), ".cursor"),
      join(homedir(), ".config", "cursor"),
    ],
    skillsSubdir: "skills",
    markerFiles: [".cursor/rules/"],
  },
  "gemini": {
    configDirs: [
      join(homedir(), ".gemini"),
      join(homedir(), ".config", "gemini"),
    ],
    skillsSubdir: "skills",
    markerFiles: [".gemini/settings.json"],
  },
  "antigravity": {
    configDirs: [
      join(homedir(), ".antigravity"),
      join(homedir(), ".config", "antigravity"),
    ],
    skillsSubdir: "skills",
    markerFiles: [".antigravity/rules.md"],
  },
  "opencode": {
    configDirs: [
      join(homedir(), ".opencode"),
      join(homedir(), ".config", "opencode"),
    ],
    skillsSubdir: "skills",
    markerFiles: [".opencode/skills/"],
  },
  "windsurf": {
    configDirs: [
      join(homedir(), ".windsurf"),
      join(homedir(), ".config", "windsurf"),
    ],
    skillsSubdir: "skills",
    markerFiles: [".windsurf/rules/"],
  },
  "copilot": {
    configDirs: [
      join(homedir(), ".github", "copilot"),
      join(homedir(), ".config", "github-copilot"),
    ],
    skillsSubdir: "skills",
    markerFiles: [".github/copilot-instructions.md"],
  },
  "codex": {
    configDirs: [
      join(homedir(), ".codex"),
      join(homedir(), ".config", "codex"),
    ],
    skillsSubdir: "skills",
    markerFiles: [".codex-plugin/"],
  },
  "kiro": {
    configDirs: [
      join(homedir(), ".kiro"),
      join(homedir(), ".config", "kiro"),
    ],
    skillsSubdir: "skills",
    markerFiles: [".kiro/steering/"],
  },
  "commandcode": {
    configDirs: [
      join(homedir(), ".commandcode"),
      join(homedir(), ".config", "commandcode"),
    ],
    skillsSubdir: "skills",
    markerFiles: [".commandcode/skills/"],
  },
};

export async function detectPlatform() {
  const detected = [];
  
  for (const [platform, config] of Object.entries(PLATFORM_CONFIGS)) {
    for (const dir of config.configDirs) {
      if (existsSync(dir)) {
        // Check for marker files
        let hasMarker = false;
        for (const marker of config.markerFiles) {
          if (existsSync(join(dir, marker))) {
            hasMarker = true;
            break;
          }
        }
        if (hasMarker || config.markerFiles.length === 0) {
          detected.push(platform);
          break;
        }
      }
    }
  }
  
  return detected.length > 0 ? detected : ["auto"];
}

export function getPlatformConfigDir(platform, global = false) {
  const config = PLATFORM_CONFIGS[platform];
  if (!config) {
    throw new Error(`Unknown platform: ${platform}`);
  }
  
  // For global install, use the first config dir (usually ~/.config/<platform>)
  // For local, we'd need project-specific detection which is more complex
  return global ? config.configDirs[0] : config.configDirs[0];
}

export function listPlatforms() {
  return Object.keys(PLATFORM_CONFIGS);
}