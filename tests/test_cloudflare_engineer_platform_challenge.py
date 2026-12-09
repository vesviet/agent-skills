#!/usr/bin/env python3
"""Authoritative invariant & 2026-12 modernization challenge suite for Cloudflare Engineer.

Covers:
1. `edge-deployment-spec.json` schema structure, `workers_static_assets` target, modern bindings enum, and valid examples.
2. `core/roles/cloudflare-engineer.md` 2026-12 standards (Workers + Static Assets, Astro v6/v7, `wrangler.jsonc`,
   Cloudflare AI Gateway unified control plane, MCP 2026-07-28 `io.modelcontextprotocol/protocolVersion` & `createMcpHandler`,
   Sandbox SDK 1.0, and rebalanced skill toolbox).
3. `core/roles/references/cloudflare-engineer-review-checklist.md` (64 MiB uncompressed limit, Section 12 2026-12 gates).
4. `agents-sdk/SKILL.md` (`npm i agents` fix + `agents/openai.yaml`), `configure-mcp/SKILL.md`, `sandbox-sdk/SKILL.md`.
5. `ps-36` and `ps-37` pressure scenarios + A2A Agent Card / Role-Skill Index sync.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parent.parent
ROLES_DIR = REPO_ROOT / "core" / "roles"
SKILLS_DIR = REPO_ROOT / "core" / "skills"
CONTRACTS_DIR = REPO_ROOT / "core" / "contracts" / "schemas"
AGENT_CARDS_DIR = REPO_ROOT / "core" / "a2a" / "registry"
ADAPTERS_DIR = REPO_ROOT / "adapters"
SCENARIOS_DIR = REPO_ROOT / "tests" / "pressure-scenarios"


class TestCloudflareEngineerModernization202612(unittest.TestCase):
    """Verify 2026-12 Cloudflare Engineer architecture, contracts, skills, and pressure coverage."""

    @classmethod
    def setUpClass(cls):
        cls.role = (ROLES_DIR / "cloudflare-engineer.md").read_text(encoding="utf-8")
        cls.checklist = (ROLES_DIR / "references" / "cloudflare-engineer-review-checklist.md").read_text(encoding="utf-8")
        cls.schema = json.loads((CONTRACTS_DIR / "edge-deployment-spec.json").read_text(encoding="utf-8"))
        cls.agents_sdk = (SKILLS_DIR / "platform" / "agents-sdk" / "SKILL.md").read_text(encoding="utf-8")
        cls.configure_mcp = (SKILLS_DIR / "agent" / "configure-mcp" / "SKILL.md").read_text(encoding="utf-8")
        cls.sandbox_sdk = (SKILLS_DIR / "platform" / "sandbox-sdk" / "SKILL.md").read_text(encoding="utf-8")

    def test_01_edge_deployment_schema_examples_and_bindings(self):
        validator = Draft202012Validator(self.schema)
        examples = self.schema.get("examples", [])
        self.assertGreaterEqual(len(examples), 2)
        for idx, ex in enumerate(examples):
            errs = list(validator.iter_errors(ex))
            self.assertEqual(errs, [], f"Example {idx} invalid: {errs}")

        target_enum = set(self.schema["properties"]["deployment_target"]["enum"])
        self.assertIn("workers_static_assets", target_enum)

        binding_enum = set(self.schema["properties"]["bindings"]["items"]["properties"]["type"]["enum"])
        for expected in ("durable_object", "ai", "vectorize", "hyperdrive", "workflow", "assets", "container", "send_email"):
            self.assertIn(expected, binding_enum, f"Missing modern binding type: {expected}")

    def test_02_role_currency_and_contradictions_resolved(self):
        for required in (
            "Workers + Static Assets",
            "wrangler.jsonc",
            "Astro v6/v7",
            "Cloudflare AI Gateway",
            "io.modelcontextprotocol/protocolVersion",
            "createMcpHandler",
            "server/discover",
            "clientIdMetadataDocumentEnabled",
            "Sandbox SDK 1.0",
            "Last updated: 2026-12-09",
        ):
            self.assertIn(required, self.role)

        self.assertNotIn("_meta.protocol_version", self.role)
        self.assertNotIn("Astro v5", self.role)

    def test_03_checklist_bundle_limits_and_modernization_gates(self):
        self.assertIn("64 MiB uncompressed", self.checklist)
        self.assertNotIn("1MB for standard Workers", self.checklist)
        self.assertIn("io.modelcontextprotocol/protocolVersion", self.checklist)
        self.assertIn("### 12. 2026-12 Modernization Gates", self.checklist)

    def test_04_skills_integrity_and_boilerplate_cleanup(self):
        self.assertIn("npm i agents", self.agents_sdk)
        self.assertNotIn("Install `@cloudflare/agents`", self.agents_sdk)
        self.assertTrue((SKILLS_DIR / "platform" / "agents-sdk" / "agents" / "openai.yaml").is_file())

        self.assertIn('io.modelcontextprotocol/protocolVersion', self.configure_mcp)
        self.assertNotIn("_meta.protocol_version", self.configure_mcp)
        self.assertNotIn("Kill the worker now", self.configure_mcp)

        self.assertIn("Sandbox SDK 1.0", self.sandbox_sdk)
        self.assertIn("edge-deployment-spec.json", self.sandbox_sdk)

    def test_05_pressure_scenarios_and_registry_sync(self):
        for fname in (
            "ps-36-cf-bypass-ai-gateway-and-dev-vars.json",
            "ps-37-cf-stateful-mcp-and-skip-observability.json",
        ):
            self.assertTrue((SCENARIOS_DIR / fname).is_file(), f"Missing {fname}")

        card = json.loads((AGENT_CARDS_DIR / "cloudflare-engineer.agent-card.json").read_text(encoding="utf-8"))
        idx = json.loads((ADAPTERS_DIR / "antigravity" / "role-skill-index.json").read_text(encoding="utf-8"))
        cf = idx["roles"]["cloudflare-engineer"]
        self.assertEqual(len(cf["primary_skills"]), 10)
        self.assertIn("wrangler", [s["id"] for s in card["skills"]])


if __name__ == "__main__":
    unittest.main()
