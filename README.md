# 3GPP Spec Navigator

> Deep 3GPP specification extraction and engineering document generator for NR modem design.
> 中文版本: [README_zh.md](README_zh.md)

### What It Does

3GPP Spec Navigator is an AI agent skill that automates the hardest part of NR modem development:
reading 3GPP specifications deeply and turning them into actionable engineering documents.

**The problem it solves**: A single NR feature (e.g., PUSCH) spans 3–4 specifications (38.211, 38.212,
38.214, 38.321). Finding all the relevant clauses, extracting the normative tables and formulas,
and synthesizing them into something an algorithm or chip engineer can act on takes days.
This skill does it in minutes.

**Three output types, three engineering roles**:

| Role | Output | What's in it |
|------|--------|-------------|
| Algorithm engineer | Algorithm Design Specification | Normative procedure, full tables, formulas, state machines, traceability matrix |
| System/chip architect | Architecture Document | Block diagram, timing budgets, memory sizing, HW/SW partitioning |
| RTL/firmware engineer | Implementation Guide | Conformance tables, test vectors, register map, known tradeoffs |

**Key capabilities**:

- **Spec graph resolution**: Automatically determines which specs and clauses to fetch for a given topic (e.g., "PUSCH" → 38.214 + 38.212 + 38.211 + 38.321 in the right order)
- **Structured extraction**: Extracts paragraphs, **tables** (with headers), equations, and figure references from official 3GPP docx files — not just raw text
- **Cross-spec synthesis**: Correlates content across multiple specs with explicit cross-references
- **Full traceability**: Every output claim cites spec + clause + version

**Supported topics** (v1.0): PUSCH, PDSCH, PDCCH, PUCCH, PRACH, HARQ, CSI, DMRS, SRS, SSB,
Beam Management, Power Control, Initial Access, TDD Frame Structure, Scheduling, RedCap.

---

### Installation

#### Prerequisites

```bash
pip install python-docx
```

The skill uses Python 3.10+ for full feature support (3.9 works with minor limitations).

#### OpenClaw

Place this skill directory in your OpenClaw skills folder:

```bash
# Default location
~/.openclaw/skills/3gpp-spec-navigator/

# Or wherever your OPENCLAW_SKILLS_DIR points
```

OpenClaw auto-discovers skills in the skills directory. The skill activates on trigger keywords
defined in `SKILL.md` (e.g., "3GPP", "TS 38.", "PUSCH", "芯片设计").

#### Claude Code

Claude Code loads agents from `~/.claude/agents/`. To use this skill as a Claude Code agent:

```bash
# Option A: symlink
ln -s ~/.openclaw/skills/3gpp-spec-navigator/SKILL.md ~/.claude/agents/3gpp-spec-navigator.md

# Option B: copy SKILL.md to agents directory
cp ~/.openclaw/skills/3gpp-spec-navigator/SKILL.md ~/.claude/agents/3gpp-spec-navigator.md
```

Then in Claude Code, reference the agent by name in your prompt:
```
Using 3gpp-spec-navigator, analyze PUSCH processing for Rel-17.
```

#### Gemini CLI

```bash
# Copy to Gemini extensions
cp -r ~/.openclaw/skills/3gpp-spec-navigator \
       ~/.gemini/extensions/3gpp-spec-navigator/

# Or for antigravity
cp SKILL.md ~/.gemini/antigravity/skills/3gpp-spec-navigator.md
```

#### OpenCode

```bash
cp -r ~/.openclaw/skills/3gpp-spec-navigator \
       ~/.config/opencode/agents/3gpp-spec-navigator/
```

---

### How to Use

#### Triggering the skill

The skill activates automatically when your prompt contains trigger keywords:
`3GPP`, `TS 38.`, `PUSCH`, `PDSCH`, `PDCCH`, `beam management`, `HARQ`, `Algorithm Design`, `芯片设计`, etc.

You can also invoke it explicitly in agents that support named skill invocation:
```
/3gpp-spec-navigator: analyze PDCCH blind decoding requirements
```

#### Natural language usage

Just describe what you need. The skill handles the rest:

```
"详细分析 5G NR PUSCH 的处理流程，我需要算法工程师版本的规范文档"

"Give me the HARQ timing requirements for FR1 — I'm doing chip architecture,
need the memory buffer sizing derivation"

"What changed in RedCap between Rel-17 and Rel-18? I'm an algorithm engineer."

"快速查一下 TS 38.214 Table 5.1.3.1-2 的内容"

"Analyze NR PDCCH blind decoding — output an implementation guide
for RTL engineers including conformance test vectors"
```

#### What happens behind the scenes

1. **Phase 1 — Spec Graph Resolution**: The skill runs `spec_graph.py` to find which specs and
   clauses are needed for your topic, then presents the extraction plan and waits for your confirmation.

2. **Phase 2 — Structured Extraction**: For each confirmed spec, `fetch.py` downloads the official
   ZIP from `www.3gpp.org/ftp/`, `parser.py` extracts paragraphs + tables + equations from the docx.
   Specs are cached in `~/3gpp_spec_library/` — subsequent requests are instant.

3. **Phase 3 — Document Generation**: Content is synthesized into your role-specific document
   with every claim cited to a spec clause.

#### What you get

- A structured engineering document matching your role (algorithm / architecture / implementation)
- Full reproduction of normative tables (never summaries)
- Formula extraction with variable definitions
- Explicit `⚠️` flags for any content that couldn't be extracted automatically
- A traceability matrix mapping every claim to a spec clause and version

---

### Worked Example (manually testable)

**Goal**: Get the MCS table for PUSCH, suitable for algorithm engineers.

**Step 1 — Test spec graph resolution**:
```bash
python3 scripts/spec_graph.py "PUSCH"
```

Expected output:
```
Extraction Plan: Physical Uplink Shared Channel
Read order: 38.214 → 38.212 → 38.211 → 38.321

  1. TS 38.214 [primary]
     Clauses: 5.1, 6.1, 6.2
     Purpose: MCS table, TBS calculation, resource allocation, power control
     Key tables: Table 5.1.3.1-1, Table 5.1.3.1-2, Table 6.1.4.1-1
  ...

Confirm this plan or modify before fetching specs.
```

**Step 2 — Fetch the spec**:
```bash
python3 scripts/fetch.py 38.214 17.9.0 --json
```

Expected output (after download):
```json
{
  "spec_id": "38.214",
  "doc_version": "17.9.0",
  "extracted_document": "~/3gpp_spec_library/38.214/17.9.0/38214-h90.docx"
}
```

**Step 3 — Extract and verify tables**:
```bash
# List sections to verify extraction
python3 scripts/parser.py ~/3gpp_spec_library/38.214/17.9.0/38214-h90.docx --list-sections

# Extract MCS clause with tables
python3 scripts/parser.py ~/3gpp_spec_library/38.214/17.9.0/38214-h90.docx \
    --section 5.1.3 --tables-only
```

Expected: Table 5.1.3.1-1 and 5.1.3.1-2 (MCS index tables) rendered as markdown.

**Step 4 — Use with your AI agent**:

Prompt your agent:
```
Using 3gpp-spec-navigator, I'm an algorithm engineer. Analyze PUSCH for Rel-17.
I need the full algorithm design specification including all MCS tables and
the TBS calculation formula.
```

The agent runs the above pipeline and generates the Algorithm Design Specification
with the tables reproduced in full and the TBS formula extracted.

---

### File Structure

```
3gpp-spec-navigator/
├── SKILL.md                          # Agent behavior instructions (load this in your agent)
├── README.md                         # This file
├── scripts/
│   ├── fetch.py                      # Download 3GPP spec ZIPs from official FTP
│   ├── parser.py                     # Structured extraction: paragraphs + tables + equations
│   ├── spec_graph.py                 # Topic → spec dependency graph resolution
│   └── requirements.txt              # python-docx, requests, beautifulsoup4
├── references/
│   ├── spec-graph.json               # 3GPP spec topology: 16 NR topics, cross-references
│   ├── url-patterns.md               # FTP URL construction rules, version encoding
│   ├── workflow.md                   # Workflow examples for all use cases
│   └── output-schemas/
│       ├── algorithm-doc.md          # Algorithm Design Specification template
│       ├── architecture-doc.md       # Architecture Document template
│       └── implementation-doc.md     # Implementation Guide template
└── logs/                             # (optional) session extraction logs
```

---

### Spec Coverage

| Topic | Primary Specs | Key content |
|-------|--------------|-------------|
| PUSCH | 38.211, 38.212, 38.214, 38.321 | Waveform, LDPC coding, MCS/TBS tables, MAC grants |
| PDSCH | 38.211, 38.212, 38.214 | RE mapping, LDPC, MCS tables |
| PDCCH | 38.211, 38.212, 38.213 | CORESET, CCE/REG, polar coding, DCI formats, blind decode |
| PUCCH | 38.211, 38.212, 38.213 | Format 0–4, UCI encoding, HARQ codebook |
| PRACH | 38.211, 38.213, 38.321 | Zadoff-Chu sequences, RACH procedure Msg1–Msg4 |
| HARQ | 38.212, 38.213, 38.321 | RV definition, HARQ-ACK timing, soft combining |
| CSI | 38.211, 38.214 | CSI-RS, CQI/PMI/RI, Type-I/Type-II codebook |
| DMRS | 38.211, 38.214 | Sequence generation, RE mapping, port/CDM config |
| SRS | 38.211, 38.214 | Sounding sequences, frequency hopping, trigger types |
| SSB | 38.211, 38.212, 38.213 | PSS/SSS/PBCH structure, beam sweeping |
| Beam Management | 38.211, 38.213, 38.214, 38.321 | BFD, BFR, TCI state, QCL |
| Power Control | 38.213, 38.214 | PUSCH/PUCCH/SRS/PRACH PC formulas |
| Initial Access | 38.211, 38.213, 38.321, 38.331 | Cell search, RACH, MIB/SIB1 |
| TDD Frame | 38.211, 38.213 | Numerology, slot formats, DL/UL switching |
| Scheduling | 38.212, 38.214 | RA Type 0/1, DCI fields, RIV encoding |
| RedCap | 38.213, 38.214, 38.331 | Reduced BW, half-duplex FDD, eRedCap |

---

### Limitations

- Table extraction quality depends on docx formatting. Some legacy 3GPP docs use non-standard styles; tables in those files may partially extract.
- Equation extraction converts OMML to approximate text. Complex multi-line equations may need manual transcription (flagged with `⚠️`).
- The spec graph covers NR (Rel-15 through Rel-18). LTE (36.xxx) and core network specs (23.xxx, 29.xxx) are not in the graph but can be accessed via `quick_lookup`.
- Download requires internet access to `www.3gpp.org`. Once cached, offline use is fully supported.
