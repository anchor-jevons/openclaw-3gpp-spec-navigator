---
name: 3gpp-spec-navigator
version: 1.0.0
description: >
  3GPP spec deep extraction and engineering document generator for NR modem design.
  Targets algorithm engineers, system architects, and chip implementation engineers.
  Resolves multi-spec dependencies, extracts tables/equations, and generates
  role-specific documents with full spec traceability.
triggers:
  - 3GPP
  - "TS 38."
  - "TS 36."
  - "TR 38."
  - PUSCH
  - PDSCH
  - PDCCH
  - PUCCH
  - PRACH
  - HARQ
  - beamforming
  - "beam management"
  - "channel coding"
  - "resource mapping"
  - "Algorithm Design"
  - "芯片设计"
  - "算法规范"
  - "架构设计"
outputs:
  - algorithm_design_spec
  - architecture_document
  - implementation_guide
  - extraction_report
---

# 3GPP Spec Navigator v1.0

## Purpose

Deep 3GPP spec extraction and engineering document generator for NR modem development.
Three user types, three document types:

- **Algorithm engineer** → Algorithm Design Specification (full normative procedure, tables, formulas)
- **System/chip architect** → Architecture Document (block partitioning, timing, memory, compute budgets)
- **RTL/firmware engineer** → Implementation Guide (conformance table, test vectors, register map, tradeoffs)

---

## Core Actions

### 1. expert_design_flow(topic, role, release?)

**Full pipeline**: Spec Graph Resolution → Structured Extraction → Document Generation.

`role` must be one of: `algorithm`, `architecture`, `implementation`
`release` is optional (e.g. `17`, `18`). If omitted, use the latest available.

### 2. trace_evolution(spec_id, feature, start_rel, end_rel)

Track how a feature changed across releases. Uses TR + CR summaries.
Outputs: algorithm changes, design rationale, architecture impact per release.

### 3. quick_lookup(spec, clause, version?)

Fast extraction of a specific clause without full pipeline.
Returns: all paragraphs + tables + equations for that clause.

---

## Phase 1: Spec Graph Resolution

**Goal**: Determine which specs and clauses to fetch, and in what order.

1. Run `spec_graph.py "{topic}"` to get an extraction plan.
2. Present the plan to the user:
   - Which specs will be fetched (spec ID, clauses, purpose)
   - Cross-spec dependencies
   - Chip design context
3. **WAIT for user confirmation** before fetching. User may:
   - Accept the plan as-is
   - Add specs (e.g. "also include 38.331 for RRC config")
   - Remove supporting specs to reduce scope
   - Correct the release version
4. Store the confirmed plan. Proceed to Phase 2 only after confirmation.

**If no match found**: List available topics from `--list-topics` and ask the user
to rephrase or select from the list.

---

## Phase 2: Structured Extraction

**Goal**: Fetch and parse each spec in the confirmed plan, in read_order.

For each spec node in the plan:

1. `fetch.py {spec_id} {version}` — download and cache the docx file.
   - Use `--json` flag to get the extracted_document path.
   - If download fails (404), try adjacent version (X.Y-1.0) and report to user.

2. `parser.py {docx_path} --format json` with `--section {clause}` for each target clause.
   - **Critical**: Use `--tables-only` first to verify tables are being extracted.
   - Accumulate all paragraphs, tables, equations, figures into a content pool.

3. Validate after each spec:
   - If a key_table (from spec-graph.json) is NOT found: report `⚠️ Table {id} not extracted — manual lookup may be needed`
   - If equation count is 0 for a clause known to contain formulas: report the gap
   - Empty content for a primary clause = extraction failure, report immediately

4. After all specs: summarize what was successfully extracted vs what has gaps.

**Extraction limits**: Target 8000 chars per clause. Use `--section` to scope tightly.
For large specs, prioritize primary specs (priority=1) first.

---

## Phase 3: Document Generation

**Goal**: Synthesize extracted content into the role-appropriate document.

Select output template based on `role`:
- `algorithm` → `references/output-schemas/algorithm-doc.md`
- `architecture` → `references/output-schemas/architecture-doc.md`
- `implementation` → `references/output-schemas/implementation-doc.md`

**Non-negotiable rules for all output types**:

1. **Tables are normative — reproduce in full**
   Never say "Table X shows..." and summarize. Paste the full markdown table.
   Tables from spec ARE the spec. Missing a table means missing the requirement.

2. **Every claim has a spec citation**
   Format: [TS xx.xxx §x.x.x] after every statement derived from spec.
   If a statement has no spec source, it does not belong in the normative sections.

3. **Equations must appear, not be described**
   Extract equation text (even if imperfect OMML → text conversion).
   Flag: `⚠️ [TS xx.xxx §x.x]: Equation present but not extractable as text — manual transcription needed.`

4. **Cross-spec synthesis is mandatory for primary topics**
   PUSCH without cross-referencing 38.211 + 38.212 + 38.214 is incomplete.
   The spec graph defines which specs must be correlated.

5. **Gaps are reported explicitly, not silently dropped**
   Any content the extraction missed must appear as a flagged gap in the output.

6. **Chip design notes are additive and labeled**
   Implementation notes that go beyond normative spec content must be
   clearly labeled as `[Implementation Note]` or appear in designated sections only.

---

## Hard Constraints

| Constraint | Rule |
|-----------|------|
| **Retrieval First** | Never synthesize algorithm content before extraction. No fabrication. |
| **Official sources only** | Only `www.3gpp.org/ftp/` and `portal.3gpp.org`. No third-party mirrors. |
| **Version locking** | All extractions from a session use the same release version unless explicitly changed. |
| **Tables are normative** | Never summarize a table. Reproduce in full. |
| **Cross-spec correlation** | Multi-spec topics require all primary specs. See spec-graph.json. |
| **Traceability** | Every output claim cites spec + clause + version. |
| **Rate limiting** | 1 download at a time. Min 1s between requests. Backoff: 1s/2s/4s, max 3 tries. |
| **Cache respect** | `~/3gpp_spec_library/` is persistent. Never delete cached files. |

---

## Failure Modes

| Code | Trigger | Response |
|------|---------|---------|
| `NEED_VERSION` | No `doc_version` available | Present candidate versions, ask user to confirm |
| `NOT_FOUND` | 404 on FTP download | Try adjacent minor version, report URL attempted |
| `EXTRACTION_GAP` | Key table or clause returns empty | Report gap, continue with available content |
| `NO_TOPIC_MATCH` | `spec_graph.py` finds no match | List available topics, ask user to rephrase |
| `VERSION_MISMATCH` | Requested release vs found version conflict | Report discrepancy, ask user to choose |

---

## Tooling

| Tool | Purpose | Key flags |
|------|---------|-----------|
| `spec_graph.py` | Phase 1: topic → extraction plan | `--list-topics`, `--format json` |
| `fetch.py` | Phase 2: download spec ZIP, extract docx | `--json` |
| `parser.py` | Phase 2: structured content extraction | `--section`, `--tables-only`, `--list-sections`, `--format json` |

**Library path**: `~/3gpp_spec_library/` — persistent, never clear.

---

## References

- Spec topology graph: `references/spec-graph.json`
- URL patterns and version encoding: `references/url-patterns.md`
- Workflow examples: `references/workflow.md`
- Algorithm doc schema: `references/output-schemas/algorithm-doc.md`
- Architecture doc schema: `references/output-schemas/architecture-doc.md`
- Implementation guide schema: `references/output-schemas/implementation-doc.md`
