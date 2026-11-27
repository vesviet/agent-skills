# Security Research Overlay

Composable overlay for the `security-engineer` role when conducting binary disassembly, decompilation triage, malware analysis, firmware auditing, and reverse engineering governance.

This overlay establishes strict ethical and legal boundaries, Tier 2/3 sandbox confinement architecture, multi-toolchain coordination (Ghidra, radare2, Electron asar unpackers), and formal Reverse Engineering Artifact (REA) evidence ledgers.

## Scope

- Binary disassembly, control-flow recovery, and decompilation triage
- Defensive security auditing, vulnerability research, and supply chain binary verification
- Mandatory air-gapped Tier 2 (hardened OCI/gVisor) and Tier 3 (microVM) sandbox containment
- Source code presence guard (automatic bypass of decompilation when source code exists)
- Comprehensive REA evidence ledger tracking (hashes, imports, strings, CVEs, remediation)
- Strict ethical prohibition on malware authoring, DRM circumvention, and license cracking

## Included

- `rules/reverse-engineering-rules.md` — Ethical boundaries, sandbox containment, and evidence logging rules
- Uses core skill `core/skills/security-data/reverse-engineer-binary/SKILL.md` — Binary disassembly, decompilation, and REA ledger skill

## Activation

```
Role: security-engineer
Overlay: overlays/security-research
```

Compose with `core/skills/security-data/security-audit` and `core/skills/security-data/skill-preflight-ast-check` for comprehensive defensive security workflows.

Last updated: 2026-10-15
