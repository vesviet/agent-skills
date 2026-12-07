import { homedir } from "os";
import { existsSync } from "fs";
import { basename, join } from "path";

function resolveHomeDir() {
  return process.env.HOME?.trim() || process.env.USERPROFILE?.trim() || homedir();
}

function buildPlatformConfigs(home) {
  return {
    "claude-code": {
      configDirs: [join(home, ".claude"), join(home, ".config", "claude-code")],
      skillsSubdir: "skills",
      markerFiles: ["settings.json", "commands"],
    },
    cursor: {
      configDirs: [join(home, ".cursor"), join(home, ".config", "cursor")],
      skillsSubdir: "skills",
      markerFiles: ["rules", "hooks.json"],
    },
    gemini: {
      configDirs: [join(home, ".gemini"), join(home, ".config", "gemini")],
      skillsSubdir: "skills",
      markerFiles: ["settings.json"],
    },
    antigravity: {
      configDirs: [join(home, ".antigravity"), join(home, ".config", "antigravity")],
      skillsSubdir: "skills",
      markerFiles: ["rules.md"],
    },
    opencode: {
      configDirs: [join(home, ".opencode"), join(home, ".config", "opencode")],
      skillsSubdir: "skills",
      markerFiles: ["skills"],
    },
    windsurf: {
      configDirs: [join(home, ".windsurf"), join(home, ".config", "windsurf")],
      skillsSubdir: "skills",
      markerFiles: ["rules"],
    },
    copilot: {
      configDirs: [join(home, ".github", "copilot"), join(home, ".config", "github-copilot")],
      skillsSubdir: "skills",
      markerFiles: ["copilot-instructions.md"],
    },
    codex: {
      configDirs: [join(home, ".codex"), join(home, ".config", "codex")],
      skillsSubdir: "skills",
      markerFiles: [".codex-plugin", "config.toml"],
    },
    kiro: {
      configDirs: [join(home, ".kiro"), join(home, ".config", "kiro")],
      skillsSubdir: "skills",
      markerFiles: ["steering"],
    },
    commandcode: {
      configDirs: [join(home, ".commandcode"), join(home, ".config", "commandcode")],
      skillsSubdir: "skills",
      markerFiles: ["skills"],
    },
  };
}

export async function detectPlatform() {
  const configs = buildPlatformConfigs(resolveHomeDir());
  const detected = [];

  for (const [platform, config] of Object.entries(configs)) {
    for (const dir of config.configDirs) {
      if (!existsSync(dir)) continue;
      const dirName = basename(dir);
      const hasMarker =
        config.markerFiles.length === 0 ||
        config.markerFiles.some((marker) => {
          const trimmed = marker.startsWith(`${dirName}/`)
            ? marker.slice(dirName.length + 1)
            : marker;
          return existsSync(join(dir, trimmed));
        });
      if (hasMarker) {
        detected.push(platform);
        break;
      }
    }
  }

  return detected;
}

export function getPlatformConfigDir(platform, global = false) {
  const configs = buildPlatformConfigs(resolveHomeDir());
  const config = configs[platform];
  if (!config) {
    throw new Error(`Unknown platform: ${platform}`);
  }
  return global ? (config.configDirs[1] ?? config.configDirs[0]) : config.configDirs[0];
}

export function listPlatforms() {
  return Object.keys(buildPlatformConfigs(resolveHomeDir()));
}
