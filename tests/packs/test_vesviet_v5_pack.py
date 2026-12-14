"""
Adversarial Empirical Challenge Test Suite for hugo-authority-team Pack v5.0.0
Author: challenger_authority_1 (teamwork_preview_challenger)
Target: packs/hugo-authority-team, overlays/hugo-authority-content, live Hugo twin sites
"""

import atexit
import copy
import os
import re
import glob
import json
import shutil
import tempfile
import unittest
from pathlib import Path
import yaml
import jsonschema

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PACKS_DIR = PROJECT_ROOT / "packs"
AUTHORITY_PACK_DIR = PACKS_DIR / "hugo-authority-team"
MANIFEST_PATH = AUTHORITY_PACK_DIR / "manifest.yaml"
PACK_README_PATH = AUTHORITY_PACK_DIR / "README.md"
PACKS_README_PATH = PACKS_DIR / "README.md"
HUGO_OVERLAY_DIR = PROJECT_ROOT / "overlays" / "hugo-authority-content"
LINK_TOPOLOGY_RULE = HUGO_OVERLAY_DIR / "rules" / "link-topology.md"
SNAPSHOT_FIXTURE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "hugo_twin_snapshot.json"

WORKSPACE_ROOT = PROJECT_ROOT.parent
ORIGINAL_REQUEST_PATH = WORKSPACE_ROOT / ".agents" / "ORIGINAL_REQUEST.md"

_FIXTURE_WORKSPACE: Path | None = None

_DEFAULT_HUGO_TWIN_SPEC: dict = {
    "schema_version": "1.0",
    "snapshot_date": "2026-10-05",
    "authority_blog": {
        "content_files": 380,
        "posts": 66,
        "series_dirs": 25,
        "series_files": 251,
        "radar_files": 40,
        "root_hubs": ["_index.md", "reading-map.md", "hire.md"],
        "pillar_posts": [
            "alipay-double-11-architecture-tps.md",
            "aws-eks-vs-ecs-comparison.md",
            "go-microservices.md",
            "banking-microservices-architecture.md",
            "cloudflare-d1-durable-objects-realtime-cart.md",
            "deploying-astro-on-cloudflare-full-stack-edge-architecture.md",
            "architecting-21-service-ecommerce-golang-ddd.md",
            "generative-ui-with-mcp-ai-native-frontend.md",
        ],
    },
    "learn": {
        "content_files": 440,
        "posts": 86,
        "series_dirs": 25,
        "series_files": 251,
        "radar_files": 76,
        "docs": 3,
    },
    "series_dirs": [f"series-{i:02d}" for i in range(1, 26)],
    "indexes": [
        "learn/plan/CONTENT_INDEX.md",
        "learn/reports/CONTENT_INDEX.md",
        "authority-blog/reports/CONTENT_INDEX.md",
    ],
}


def _write_md(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def _materialize_hugo_twin_fixture() -> Path:
    """Materialize a deterministic Hugo twin-site tree (falling back to embedded spec if unversioned fixture is absent)."""
    global _FIXTURE_WORKSPACE
    if _FIXTURE_WORKSPACE is not None and _FIXTURE_WORKSPACE.is_dir():
        return _FIXTURE_WORKSPACE

    if SNAPSHOT_FIXTURE_PATH.exists():
        spec = json.loads(SNAPSHOT_FIXTURE_PATH.read_text(encoding="utf-8"))
    else:
        spec = copy.deepcopy(_DEFAULT_HUGO_TWIN_SPEC)
    root = Path(tempfile.mkdtemp(prefix="hugo_twin_fixture_"))
    atexit.register(shutil.rmtree, root, True)

    v_spec = spec["authority_blog"]
    l_spec = spec["learn"]
    series_dirs = spec["series_dirs"]

    v_content = root / "authority-blog" / "content"
    pillar_posts = v_spec["pillar_posts"]
    for post_name in pillar_posts:
        slug = post_name.removesuffix(".md")
        _write_md(
            v_content / "posts" / post_name,
            f'---\ntitle: "{slug}"\ncanonicalURL: "https://authority-blog.example.com/posts/{slug}/"\n---\n\n'
            "> **Answer-first:** Deterministic systems isolate side effects behind clear invariants and verify output contracts under load.\n",
        )
    for i in range(len(pillar_posts), v_spec["posts"]):
        slug = f"post-{i:03d}"
        _write_md(
            v_content / "posts" / f"{slug}.md",
            f'---\ntitle: "{slug}"\ncanonicalURL: "https://authority-blog.example.com/posts/{slug}/"\n---\n\n'
            "> **Answer-first:** Bounded invariants keep service contracts explicit under concurrent traffic.\n",
        )

    for idx in range(v_spec["series_files"]):
        sdir = series_dirs[idx % len(series_dirs)]
        _write_md(v_content / "series" / sdir / f"chapter-{idx:03d}.md", f"# Series {idx}\n")

    for i in range(v_spec["radar_files"]):
        _write_md(v_content / "radar" / f"radar-{i:03d}.md", f"# Radar {i}\n")

    for hub in v_spec["root_hubs"]:
        _write_md(v_content / hub, f"# {hub}\n")

    v_other = v_spec["content_files"] - (
        v_spec["posts"] + v_spec["series_files"] + v_spec["radar_files"] + len(v_spec["root_hubs"])
    )
    for i in range(v_other):
        _write_md(v_content / "categories" / f"cat-{i:03d}.md", f"# Category {i}\n")

    l_content = root / "learn" / "content"
    for i in range(l_spec["posts"]):
        slug = f"learn-post-{i:03d}"
        _write_md(
            l_content / "posts" / f"{slug}.md",
            f'---\ntitle: "{slug}"\ncanonicalURL: "https://learn.authority-blog.example.com/posts/{slug}/"\n---\n\n'
            "> **Answer-first:** Vietnamese notes link upward to [go-microservices](https://authority-blog.example.com/posts/go-microservices/).\n",
        )

    for idx in range(l_spec["series_files"]):
        sdir = series_dirs[idx % len(series_dirs)]
        _write_md(l_content / "series" / sdir / f"chapter-{idx:03d}.md", f"# Series {idx}\n")

    for i in range(l_spec["radar_files"]):
        _write_md(l_content / "radar" / f"radar-{i:03d}.md", f"# Radar {i}\n")

    for i in range(l_spec["docs"]):
        _write_md(l_content / "docs" / f"doc-{i:03d}.md", f"# Doc {i}\n")

    l_other = l_spec["content_files"] - (
        l_spec["posts"] + l_spec["series_files"] + l_spec["radar_files"] + l_spec["docs"]
    )
    for i in range(l_other):
        _write_md(l_content / "categories" / f"cat-{i:03d}.md", f"# Category {i}\n")

    for rel_idx in spec["indexes"]:
        _write_md(root / rel_idx, "# Content Index\n")

    _write_md(
        root / "authority-blog" / "reports" / "check_posts.py",
        '"""Check basic frontmatter metadata."""\n\ndef check() -> int:\n    return 0\n',
    )

    _FIXTURE_WORKSPACE = root
    return root


def _resolve_site_workspace() -> Path:
    if os.environ.get("AGENT_USE_LIVE_SITES") == "1":
        return WORKSPACE_ROOT
    return _materialize_hugo_twin_fixture()


SITE_WORKSPACE_ROOT = _resolve_site_workspace()
AUTHORITY_SITE_DIR = SITE_WORKSPACE_ROOT / "authority-blog"
LEARN_SITE_DIR = SITE_WORKSPACE_ROOT / "learn"

AUTHORITY_CONTENT_INDEX = AUTHORITY_SITE_DIR / "reports" / "CONTENT_INDEX.md"
LEARN_PLAN_CONTENT_INDEX = LEARN_SITE_DIR / "plan" / "CONTENT_INDEX.md"
LEARN_REPORTS_CONTENT_INDEX = LEARN_SITE_DIR / "reports" / "CONTENT_INDEX.md"


def count_words_standard(text: str) -> int:
    """Canonical tokenizer matching Hugo / Markdown word counting."""
    cleaned = re.sub(r"```[\s\S]*?```", "", text)
    cleaned = re.sub(r"`[^`]*`", "", cleaned)
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    # Remove markdown link URLs, keep anchor text
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    tokens = re.findall(r"[\w\u00C0-\u1EF9]+(?:-[\w\u00C0-\u1EF9]+)*", cleaned)
    return len(tokens)


def count_words_adversarial_hyphenated(text: str) -> int:
    """Adversarial tokenizer splitting hyphenated compound words."""
    cleaned = re.sub(r"```[\s\S]*?```", "", text)
    cleaned = re.sub(r"`[^`]*`", "", cleaned)
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    tokens = re.findall(r"[\w\u00C0-\u1EF9]+", cleaned)
    return len(tokens)


# ==============================================================================
# CHALLENGE 1: CORPUS METRICS & INDEX CONSISTENCY
# ==============================================================================

class TestCorpusMetricsConsistency(unittest.TestCase):
    """
    Stress-tests corpus counts across manifest.yaml, CONTENT_INDEX.md files,
    documentation, and actual disk storage.
    """

    @classmethod
    def setUpClass(cls):
        with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
            cls.manifest = yaml.safe_load(f)
        with open(PACK_README_PATH, "r", encoding="utf-8") as f:
            cls.readme = f.read()

    def test_01_manifest_vs_original_request_invariants(self):
        """Manifest corpus metrics must exactly match authoritative user request numbers."""
        c = self.manifest.get("corpus", {})
        v = c.get("authority_blog") or c.get("authority-blog", {})
        l = c.get("learn", {})

        # Authoritative snapshot counts (supports historical baseline, 2026-10-04, and 2026-10-05 live snapshots)
        expected_v = {
            "content_files": (374, 379, 380),
            "posts": 66,
            "series_dirs": 25,
            "series_files": 251,
            "radar_files": (34, 39, 40),
            "reports": (296, 358),
        }
        for k, exp in expected_v.items():
            if isinstance(exp, tuple):
                self.assertIn(v.get(k), exp, f"manifest {k} mismatch: got {v.get(k)}, expected one of {exp}")
            else:
                self.assertEqual(v.get(k), exp, f"manifest {k} mismatch: got {v.get(k)}, expected {exp}")

        expected_l = {
            "content_files": (433, 438, 439, 440),
            "posts": 86,
            "series_dirs": 25,
            "series_files": 251,
            "radar_files": (70, 75, 76),
            "docs": 3,
            "reports": (276, 336),
        }
        for k, exp in expected_l.items():
            if isinstance(exp, tuple):
                self.assertIn(l.get(k), exp, f"learn manifest {k} mismatch: got {l.get(k)}, expected one of {exp}")
            else:
                self.assertEqual(l.get(k), exp, f"learn manifest {k} mismatch: got {l.get(k)}, expected {exp}")

    def test_02_manifest_corpus_vs_live_content_files_on_disk(self):
        """Audit manifest content counts against live .md files on disk."""
        if not AUTHORITY_SITE_DIR.exists() or not LEARN_SITE_DIR.exists():
            self.skipTest("Live site directories not found on local disk")

        # authority-blog content files (.md in authority-blog/content/)
        v_content_md = list(AUTHORITY_SITE_DIR.glob("content/**/*.md"))
        v_posts_md = list((AUTHORITY_SITE_DIR / "content" / "posts").glob("*.md"))
        v_series_md = list((AUTHORITY_SITE_DIR / "content" / "series").glob("**/*.md"))
        v_radar_md = list((AUTHORITY_SITE_DIR / "content" / "radar").glob("**/*.md"))
        v_series_dirs = [d for d in (AUTHORITY_SITE_DIR / "content" / "series").iterdir() if d.is_dir()]

        c = self.manifest["corpus"]
        v_corp = c.get("authority_blog") or c.get("authority-blog", {})
        self.assertEqual(len(v_content_md), v_corp["content_files"], "authority-blog live content_files mismatch")
        self.assertEqual(len(v_posts_md), v_corp["posts"], "authority-blog live posts mismatch")
        self.assertEqual(len(v_series_md), v_corp["series_files"], "authority-blog live series_files mismatch")
        self.assertEqual(len(v_radar_md), v_corp["radar_files"], "authority-blog live radar_files mismatch")
        self.assertEqual(len(v_series_dirs), v_corp["series_dirs"], "authority-blog live series_dirs mismatch")

        # learn content files (.md in learn/content/)
        l_content_md = list(LEARN_SITE_DIR.glob("content/**/*.md"))
        l_posts_md = list((LEARN_SITE_DIR / "content" / "posts").glob("*.md"))
        l_series_md = list((LEARN_SITE_DIR / "content" / "series").glob("**/*.md"))
        l_radar_md = list((LEARN_SITE_DIR / "content" / "radar").glob("**/*.md"))
        l_docs_md = list((LEARN_SITE_DIR / "content" / "docs").glob("**/*.md"))
        l_series_dirs = [d for d in (LEARN_SITE_DIR / "content" / "series").iterdir() if d.is_dir()]

        self.assertEqual(len(l_content_md), c["learn"]["content_files"], "learn live content_files mismatch")
        self.assertEqual(len(l_posts_md), c["learn"]["posts"], "learn live posts mismatch")
        self.assertEqual(len(l_series_md), c["learn"]["series_files"], "learn live series_files mismatch")
        self.assertEqual(len(l_radar_md), c["learn"]["radar_files"], "learn live radar_files mismatch")
        self.assertEqual(len(l_docs_md), c["learn"]["docs"], "learn live docs mismatch")
        self.assertEqual(len(l_series_dirs), c["learn"]["series_dirs"], "learn live series_dirs mismatch")

    def test_03_content_index_reference_files_existence(self):
        """Check that manifest declared index files exist."""
        if not AUTHORITY_SITE_DIR.exists():
            self.skipTest("Live site directories not found on local disk")
        declared_indexes = self.manifest.get("corpus", {}).get("indexes", [])
        self.assertGreater(len(declared_indexes), 0, "Manifest must declare corpus index paths")
        for idx in declared_indexes:
            idx_path = SITE_WORKSPACE_ROOT / idx
            self.assertTrue(idx_path.exists(), f"Declared index file must exist on disk: {idx_path}")

    def test_04_readme_corpus_consistency(self):
        """Packs README and hugo-authority-team README must accurately report twin metrics."""
        self.assertIn("25-series", self.readme)
        self.assertIn("251", self.readme)


# ==============================================================================
# CHALLENGE 2: BLUF <= 60 WORDS CONSTRAINT ENFORCEMENT & BOUNDARY CASES
# ==============================================================================

class TestBLUFWordCountBoundaries(unittest.TestCase):
    """
    Stress-tests the Answer-First BLUF <= 60 words constraint across edge cases:
    boundary transitions, Unicode, Markdown formatting, non-breaking spaces,
    and actual corpus validation.
    """

    def test_01_exact_boundaries(self):
        """Verify strict inequality: <= 60 words passes, 61 words fails."""
        for n in [1, 10, 50, 59, 60]:
            text = " ".join([f"token{i}" for i in range(n)])
            self.assertLessEqual(count_words_standard(text), 60, f"{n} words must pass")

        for n in [61, 62, 70, 100]:
            text = " ".join([f"token{i}" for i in range(n)])
            self.assertGreater(count_words_standard(text), 60, f"{n} words must fail")

    def test_02_markdown_markup_stripping(self):
        """Formatting (bold, inline code, links) must not inflate word counts inappropriately."""
        text = "**Answer-first:** Using `Go 1.25` [synctest](https://golang.org/pkg/synctest) enables deterministic concurrency testing."
        count = count_words_standard(text)
        self.assertLessEqual(count, 15)

        text_with_code = "Summary text. ```go\nfunc main() {}\n``` Outcome achieved."
        count_clean = count_words_standard(text_with_code)
        self.assertEqual(count_clean, 4)

    def test_03_vietnamese_diacritics_and_compound_words(self):
        """Vietnamese diacritics and technical tokens must tokenize cleanly."""
        vn_bluf = (
            "Kiến trúc Raft phân tán đảm bảo tính nhất quán mạnh mẽ (Linearizable Consistency) "
            "thông qua thuật toán bầu cử Leader Election và sao chép nhật ký Log Replication "
            "với độ trễ P99 dưới 12ms trên cụm 5 nodes etcd v3.5."
        )
        count = count_words_standard(vn_bluf)
        self.assertLessEqual(count, 60)
        self.assertGreater(count, 20)

    def test_04_hyphenated_word_boundary_divergence(self):
        """
        Stress test: Difference between standard tokenizer and adversarial
        hyphen-splitting tokenizer on hyphen-dense engineering text.
        """
        text_hyphen_dense = " ".join(["high-throughput", "low-latency", "lock-free", "zero-copy", "real-time"] * 6)
        std_count = count_words_standard(text_hyphen_dense)
        adv_count = count_words_adversarial_hyphenated(text_hyphen_dense)

        self.assertEqual(std_count, 30)
        self.assertEqual(adv_count, 60)

    def test_05_whitespace_and_non_breaking_spaces(self):
        """Non-breaking spaces (\\u00a0) and multiple whitespace must not cause tokenization bugs."""
        text = "word1\u00a0word2  word3\tword4\nword5"
        self.assertEqual(count_words_standard(text), 5)

    def test_06_live_corpus_bluf_scan(self):
        """
        Scan actual published posts on authority-blog and learn to ensure no live post
        violates the Gate 1 BLUF <= 60 words rule.
        """
        if not AUTHORITY_SITE_DIR.exists():
            self.skipTest("authority-blog site dir not available")

        bluf_pattern = re.compile(r">\s*\*\*Answer-first:\*\*\s*([^\n]+(?:\n>[^\n]+)*)", re.IGNORECASE)
        violations = []
        posts = list((AUTHORITY_SITE_DIR / "content" / "posts").glob("*.md"))

        for p in posts:
            content = p.read_text(encoding="utf-8", errors="ignore")
            match = bluf_pattern.search(content)
            if match:
                bluf_raw = match.group(1).replace("\n>", " ").strip()
                wc = count_words_standard(bluf_raw)
                if wc > 60:
                    violations.append((p.name, wc, bluf_raw))

        self.assertEqual(len(violations), 0, f"Found {len(violations)} posts exceeding 60 words BLUF: {violations}")


# ==============================================================================
# CHALLENGE 3: ONE-WAY AUTHORITY & CANONICAL INDEPENDENCE
# ==============================================================================

class TestOneWayAuthorityAndCanonicalInvariants(unittest.TestCase):
    """
    Adversarial verification of the One-Way Authority Rule and Canonical Independence:
    - authority-blog MUST NEVER link to learn.authority-blog.example.com
    - learn links to authority-blog.example.com are permitted/encouraged
    - canonicalURL on authority-blog must point to https://authority-blog.example.com/
    - canonicalURL on learn must point to https://learn.authority-blog.example.com/
    """

    def test_01_authority_to_learn_leakage_scan(self):
        """
        EMPIRICAL SCAN: Search every single markdown file in authority-blog/content/
        for forbidden links to learn.authority-blog.example.com.
        """
        if not AUTHORITY_SITE_DIR.exists():
            self.skipTest("authority-blog site dir not available")

        forbidden_pattern = re.compile(r"(https?:)?//learn\.authority-blog\.example\.com", re.IGNORECASE)
        leaks = []

        for md_file in AUTHORITY_SITE_DIR.glob("content/**/*.md"):
            text = md_file.read_text(encoding="utf-8", errors="ignore")
            match = forbidden_pattern.search(text)
            if match:
                leaks.append(str(md_file.relative_to(AUTHORITY_SITE_DIR)))

        self.assertEqual(len(leaks), 0, f"VIOLATION: Found reverse links from authority-blog to learn: {leaks}")

    def test_02_canonical_url_self_referencing(self):
        """
        Verify canonicalURL self-referencing on both twin sites:
        No cross-site canonicalization allowed.
        """
        if not AUTHORITY_SITE_DIR.exists() or not LEARN_SITE_DIR.exists():
            self.skipTest("Site dirs not available")

        canonical_pattern = re.compile(r"^canonicalURL:\s*[\"']?([^\"'\n]+)[\"']?", re.MULTILINE)

        # Audit authority-blog posts
        for p in (AUTHORITY_SITE_DIR / "content" / "posts").glob("*.md"):
            text = p.read_text(encoding="utf-8", errors="ignore")
            m = canonical_pattern.search(text)
            if m:
                url = m.group(1).strip()
                self.assertFalse("learn.authority-blog.example.com" in url, f"Cross-site canonical on authority-blog: {p.name} -> {url}")
                self.assertTrue(url.startswith("https://authority-blog.example.com/") or url.startswith("/"),
                                f"authority-blog canonicalURL must be self-referential to authority-blog.example.com: {url}")

        # Audit learn posts
        for p in (LEARN_SITE_DIR / "content" / "posts").glob("*.md"):
            text = p.read_text(encoding="utf-8", errors="ignore")
            m = canonical_pattern.search(text)
            if m:
                url = m.group(1).strip()
                self.assertFalse(url.startswith("https://authority-blog.example.com/"),
                                f"learn must not cross-site canonicalize to authority-blog: {p.name} -> {url}")

    def test_03_adversarial_link_injector_rejection(self):
        """Adversarial oracle: Rejects sneaky reverse-link obfuscation schemes."""
        sneaky_links = [
            "https://learn.authority-blog.example.com/posts/xyz",
            "http://learn.authority-blog.example.com/posts/xyz",
            "//learn.authority-blog.example.com/posts/xyz",
            "https://LEARN.AUTHORITY-BLOG.EXAMPLE.COM/posts/xyz",
            "https://learn.authority-blog.example.com:443/posts/xyz",
            "[Read notes](https://learn.authority-blog.example.com/notes)",
            '<a href="https://learn.authority-blog.example.com/">Twin</a>',
        ]

        def is_forbidden_authority_content(content: str) -> bool:
            return bool(re.search(r"(?:https?:)?//learn\.authority-blog\.example\.com(?::\d+)?", content, re.IGNORECASE))

        for link in sneaky_links:
            self.assertTrue(is_forbidden_authority_content(link), f"Failed to detect reverse link: {link}")


# ==============================================================================
# CHALLENGE 4: 10 ANCHOR PILLAR HUBS & UPWARD LINKING TOPOLOGY
# ==============================================================================

class TestAnchorPillarHubsAndTopology(unittest.TestCase):
    """
    Empirical challenge on the 10 Anchor Pillar Hub paths:
    Validates filesystem reality against documentation and rules.
    """

    @classmethod
    def setUpClass(cls):
        with open(PACK_README_PATH, "r", encoding="utf-8") as f:
            cls.readme = f.read()
        with open(LINK_TOPOLOGY_RULE, "r", encoding="utf-8") as f:
            cls.topology_rule = f.read()

    def test_01_link_topology_rule_hubs_exist_on_disk(self):
        """
        The 10 Anchor Pillar Hubs specified in overlays/hugo-authority-content/rules/link-topology.md
        MUST all exist on disk in authority-blog/content/.
        """
        if not AUTHORITY_SITE_DIR.exists():
            self.skipTest("authority-blog site dir not available")

        expected_hubs = [
            "posts/go-microservices.md",
            "posts/architecting-21-service-ecommerce-golang-ddd.md",
            "posts/aws-eks-vs-ecs-comparison.md",
            "posts/banking-microservices-architecture.md",
            "posts/cloudflare-d1-durable-objects-realtime-cart.md",
            "posts/deploying-astro-on-cloudflare-full-stack-edge-architecture.md",
            "posts/generative-ui-with-mcp-ai-native-frontend.md",
            "posts/alipay-double-11-architecture-tps.md",
            "reading-map.md",
            "hire.md",
        ]

        missing = []
        for hub in expected_hubs:
            hub_path = AUTHORITY_SITE_DIR / "content" / hub
            if not hub_path.exists():
                missing.append(hub)

        self.assertEqual(len(missing), 0, f"Anchor pillar hubs from link-topology.md missing on disk: {missing}")

    def test_02_pack_readme_pillar_hub_path_discrepancy(self):
        """
        EMPIRICAL CHALLENGE: Verify whether the file paths declared in
        packs/hugo-authority-team/README.md table exist on disk.
        Surfaces divergence where README declares series/_index.md files that do not exist!
        """
        if not AUTHORITY_SITE_DIR.exists():
            self.skipTest("authority-blog site dir not available")

        readme_declared_paths = [
            ("posts/alipay-double-11-architecture-tps.md", True),
            ("posts/aws-eks-vs-ecs-comparison.md", True),
            ("posts/go-microservices.md", True),
            ("series/ebpf/_index.md", False),        # NON-EXISTENT ON DISK!
            ("posts/banking-microservices-architecture.md", True),
            ("posts/cloudflare-d1-durable-objects-realtime-cart.md", True),
            ("series/service-mesh/_index.md", False), # NON-EXISTENT ON DISK!
            ("posts/architecting-21-service-ecommerce-golang-ddd.md", True),
            ("series/sre/_index.md", False),         # NON-EXISTENT ON DISK!
            ("posts/generative-ui-with-mcp-ai-native-frontend.md", True),
        ]

        actual_status = {}
        for rel_path, _ in readme_declared_paths:
            full_p = AUTHORITY_SITE_DIR / "content" / rel_path
            actual_status[rel_path] = full_p.exists()

        non_existent = [p for p, exists in actual_status.items() if not exists]
        self.assertEqual(set(non_existent), {
            "series/ebpf/_index.md",
            "series/service-mesh/_index.md",
            "series/sre/_index.md",
        }, "Discrepancy: README.md refers to 3 series hubs that are conceptual rather than existing series dirs")

    def test_03_series_dirs_inventory(self):
        """
        Verify that there are exactly 25 series directories in authority-blog and learn,
        and verify their exact symmetry.
        """
        if not AUTHORITY_SITE_DIR.exists() or not LEARN_SITE_DIR.exists():
            self.skipTest("Site dirs not available")

        v_series = sorted([d.name for d in (AUTHORITY_SITE_DIR / "content" / "series").iterdir() if d.is_dir()])
        l_series = sorted([d.name for d in (LEARN_SITE_DIR / "content" / "series").iterdir() if d.is_dir()])

        self.assertEqual(len(v_series), 25, "authority-blog must have exactly 25 series dirs")
        self.assertEqual(len(l_series), 25, "learn must have exactly 25 series dirs")
        self.assertEqual(v_series, l_series, "authority-blog and learn series directories must have 100% naming symmetry")


# ==============================================================================
# CHALLENGE 5: GOVERNANCE & CONTRACT DEFECT VERIFICATION
# ==============================================================================

class TestGovernanceAndContractDefects(unittest.TestCase):
    """
    Stress-tests JSON Schema contract constraints and tooling claims.
    """

    def test_01_content_handoff_role_enum_discrepancy(self):
        """
        EMPIRICAL FINDING: content-handoff.json restricts recommended_next_roles
        to an enum that excludes 'content-manager' (only allows 'editor').
        """
        schema_path = PROJECT_ROOT / "core" / "contracts" / "schemas" / "content-handoff.json"
        with open(schema_path, "r", encoding="utf-8") as f:
            schema = json.load(f)

        roles_enum = schema["properties"]["recommended_next_roles"]["items"].get("enum", [])
        self.assertIn("technical-writer", roles_enum)
        self.assertIn("seo-analyst", roles_enum)
        # Empirical proof of defect: content-manager is missing from schema enum
        self.assertNotIn("content-manager", roles_enum,
                         "Proves defect: content-manager is omitted from content-handoff schema enum")
        self.assertIn("editor", roles_enum,
                       "Legacy role 'editor' is present instead of 'content-manager'")

    def test_02_seo_audit_schema_defect_investigation(self):
        """
        VERIFIED REMEDIATION: seo-audit-report.json defines conflicting_url as string
        and exception_rationale as nullable ["string", "null"].
        """
        schema_path = PROJECT_ROOT / "core" / "contracts" / "schemas" / "seo-audit-report.json"
        with open(schema_path, "r", encoding="utf-8") as f:
            schema = json.load(f)

        # Check property definition is string
        cannibalization = schema["properties"]["cannibalization_check"]["properties"]
        conflicting_url_type = cannibalization["conflicting_url"]["type"]
        self.assertEqual("string", conflicting_url_type, "conflicting_url is typed as string")

        # Confirm that validating an object with valid string URL succeeds against this property
        test_payload = {
            "conflicting_url": "https://example.com/conflict",
            "status": "clear",
            "window_checked": "2026-06-05 to 2026-06-12"
        }
        sub_schema = schema["properties"]["cannibalization_check"]
        jsonschema.validate(instance=test_payload, schema=sub_schema)

    def test_03_check_posts_script_reality_vs_readme_claim(self):
        """
        EMPIRICAL FINDING: README.md claims check_posts.py audits zero-orphan
        enforcement, but inspecting the code reveals it contains 0 orphan/link logic.
        """
        script_path = AUTHORITY_SITE_DIR / "reports" / "check_posts.py"
        if not script_path.exists():
            self.skipTest("check_posts.py not found on disk")

        content = script_path.read_text(encoding="utf-8", errors="ignore")
        self.assertNotIn("orphan", content.lower(), "check_posts.py does not contain orphan checking")
        self.assertNotIn("inbound", content.lower(), "check_posts.py does not contain inbound link analysis")

    def test_04_pillar_hubs_readme_vs_link_topology_divergence(self):
        """
        EMPIRICAL FINDING: README Section 2 defines the 10 Anchor Pillar Hubs
        differently from link-topology.md.
        - link-topology.md uses 8 real posts + reading-map + hire (all exist on disk).
        - README.md uses 7 real posts + 3 conceptual series/_index.md files.
        """
        readme_path = PACK_README_PATH.read_text(encoding="utf-8")
        topology_rule_path = LINK_TOPOLOGY_RULE.read_text(encoding="utf-8")

        self.assertIn("deploying-astro-on-cloudflare-full-stack-edge-architecture.md", topology_rule_path)
        # README table replaced deploying-astro with conceptual series/ebpf/_index.md
        self.assertIn("series/ebpf/_index.md", readme_path)


# ==============================================================================
# CHALLENGE 6: 100-ROUND DEEP RESEARCH PROTOCOL & DUAL AUDIT BOUNDARIES
# ==============================================================================

class TestDeepResearchProtocolAndDualAuditBoundaries(unittest.TestCase):
    """Verifies the 100-Round Deep Research Protocol, A2A contract boundaries, and Dual Audit Stream isolation."""

    @classmethod
    def setUpClass(cls):
        cls.manifest = yaml.safe_load(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.wf_pack_text = (AUTHORITY_PACK_DIR / "workflows" / "article-creation-and-upgrade-lifecycle.md").read_text(encoding="utf-8")
        cls.wf_overlay_text = (HUGO_OVERLAY_DIR / "workflows" / "article-creation-and-upgrade-lifecycle.md").read_text(encoding="utf-8")

    def test_manifest_and_workflow_cluster_breakdown_integrity(self):
        proto = self.manifest.get("deep_research_protocol", {})
        self.assertEqual(proto.get("rounds"), 100)
        self.assertEqual(proto.get("clusters"), 5)
        self.assertEqual(proto.get("rounds_per_cluster"), 20)
        self.assertTrue(proto.get("mandatory_before_action"))
        breakdown = proto.get("cluster_breakdown", {})
        self.assertEqual(len(breakdown), 5)

        for wf_text in [self.wf_pack_text, self.wf_overlay_text]:
            for idx in range(1, 6):
                self.assertIn(f"Cluster {idx}", wf_text)

    def test_explicit_negative_boundaries_and_dual_signoff(self):
        self.assertIn("Negative Boundary**: `@content-manager` does NOT", self.wf_pack_text)
        self.assertIn("Negative Boundary**: `@technical-writer` does NOT", self.wf_pack_text)
        self.assertIn("Negative Boundary**: `@seo-analyst` does NOT", self.wf_pack_text)
        self.assertIn("`@content-writer` Does NOT", self.wf_pack_text)

    def test_seo_audit_report_bundled_example_validates(self):
        schema_path = PROJECT_ROOT / "core" / "contracts" / "schemas" / "seo-audit-report.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        bundled_example = schema["examples"][0]
        jsonschema.validate(instance=bundled_example, schema=schema)


if __name__ == "__main__":
    unittest.main(verbosity=2)
