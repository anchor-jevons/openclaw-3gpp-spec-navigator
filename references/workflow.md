# 3GPP Spec Navigator — Workflow Examples (v1.0)

Hard rules that apply to all workflows:

- **Retrieval First**: Never synthesize before extraction. Tables and formulas must appear in output.
- **Cross-Spec Correlation**: Multi-spec topics require all primary specs per spec-graph.json.
- **Tables are normative**: Reproduce in full markdown. Never summarize.
- **Traceability**: Every claim cites spec + clause + version.

---

## Workflow A — Full Pipeline (Algorithm Engineer)

**User**: 详细分析 5G NR PUSCH 的处理流程，我需要算法设计规范，包含所有参数表和计算公式。

**Phase 1: Spec Graph Resolution**

```
> python3 spec_graph.py "PUSCH"
```

Output to user:
```
Extraction Plan: Physical Uplink Shared Channel
Read order: 38.214 → 38.212 → 38.211 → 38.321

  1. TS 38.214 [primary]  clauses: 5.1, 6.1, 6.2
     Purpose: MCS table, TBS calculation, resource allocation, power control
     Key tables: Table 5.1.3.1-1, Table 5.1.3.1-2, Table 6.1.4.1-1

  2. TS 38.212 [primary]  clauses: 6.2, 6.3
     Purpose: Channel coding (LDPC), code block segmentation, rate matching, scrambling
     Key tables: Table 6.2.1-1, Table 6.2.2-1

  3. TS 38.211 [primary]  clauses: 6.3.1, 6.3.2, 6.3.3
     Purpose: Waveform selection (DFT-s-OFDM vs CP-OFDM), RE mapping, DMRS
     Key tables: Table 6.3.2.2-1

  4. TS 38.321 [supporting]  clauses: 5.4.3, 5.4.4, 6.1.3
     Purpose: MAC UL grant handling, BSR, padding

Cross-spec: 38.214:5.1.3.1 → 38.212:6.3.2 (TBS drives code rate)
            38.212:6.3 → 38.211:6.3.1 (coded bits → RE mapping)

Confirm this plan? (yes / modify / add specs)
```

**Phase 2: Structured Extraction** (after user confirms)

```
# Fetch each spec
> fetch.py 38.214 17.9.0 --json    → extracts docx path
> parser.py {docx_path} --section 5.1 --format json
> parser.py {docx_path} --tables-only   # validate Table 5.1.3.1-1 present

# Repeat for 38.212, 38.211, 38.321
```

Validation check: Report if Table 5.1.3.1-1, 5.1.3.1-2 extracted.
If missing: `⚠️ Table 5.1.3.1-1 not found in extraction — manual lookup required.`

**Phase 3: Algorithm Design Spec** (using algorithm-doc.md schema)

Output structure:
1. Normative Basis — table of all clauses cited
2. Functional Overview — PUSCH processing chain in plain terms
3. Input/Output Specification — all parameters with ranges and spec refs
4. Algorithm Flow — CRC → LDPC → rate match → scramble → modulate → DFT → RE map (each step with §ref)
5. Key Parameters and Tables — reproduce Table 5.1.3.1-1 (MCS index), Table 5.1.3.1-2 in full
6. Mathematical Formulation — TBS formula, code rate formula with variable definitions
7. Conditional Logic — CP-OFDM vs DFT-s-OFDM selection conditions
8. Timing Constraints — slot timing, HARQ timing
9. Spec Traceability Matrix

---

## Workflow B — Architecture Document

**User**: 基于 PUSCH 算法分析，给我一个芯片架构设计文档。

(Assumes Phase 1+2 already done, or run them fresh with role=architecture)

**Phase 3: Architecture Document** (using architecture-doc.md schema)

Output structure:
1. Spec-Derived Architecture Requirements
   - REQ-01: Support CP-OFDM and DFT-s-OFDM waveforms [38.211 §6.3.1]
   - REQ-02: LDPC encoding, max TBS = 1277992 bits [38.212 §6.2.4]
   - REQ-03: HARQ-ACK timing n+4 for FR1 [38.213 §9.1]

2. Functional Block Diagram
   ```
   [MAC UL grant] → [TBS lookup: Table 5.1.3.1-2] → [CRC attach 24A]
       → [LDPC encode] → [Rate match (circular buffer)] → [Scramble]
       → [Modulate: QPSK/16QAM/64QAM/256QAM] → [DFT-s-OFDM/bypass]
       → [RE map: avoid DMRS, PTRS] → [OFDM: CP insert]
   ```

3. Timing — HARQ processing budget at FR1 (μ=1): 1ms slot / 2 = 0.5ms total

4. Memory — HARQ soft buffer sizing derivation from spec params

5. Compute — LDPC throughput requirement from max TBS and slot rate

---

## Workflow C — Implementation Guide

**User**: 帮我生成 PUSCH LDPC 编码器的实现指导文档。

**Scoped extraction** (add 38.212 §5.2 to plan if not already fetched):

```
> parser.py {38212_docx} --section 5.2 --tables-only
# Get: Table 5.2.1-1 (base graph selection), Table 5.2.2-1 (lifting size Zc)
```

**Phase 3: Implementation Guide** (using implementation-doc.md schema)

1. Conformance Requirements — from Table 5.2.1-1 and 5.2.2-1
2. Reference Tables — Table 5.2.1-1 (base graph selection rules) in full
3. Test Vectors — spec §5.2 example conditions
4. Pipeline — encode stages, latency budget vs HARQ timing
5. Register Map — configurable parameters: base_graph, lifting_size_index, RV
6. Known Tradeoffs — base graph 1 vs 2 selection; lifting size flexibility

---

## Workflow D — Feature Evolution

**User**: 追踪 RedCap 从 Rel-17 到 Rel-18 的主要变化。

```
trace_evolution(spec="38.300", feature="RedCap", start_rel=17, end_rel=18)
```

Plan:
1. Fetch 38.300 Rel-17 (version 17.x.x) — extract §5 (RedCap description)
2. Fetch 38.300 Rel-18 (version 18.x.x) — extract §5
3. Fetch relevant TR (e.g. TR 38.875 for Rel-17 RedCap study) for rationale
4. Compare: BW reduction (20→5MHz eRedCap), initial access changes, half-duplex FDD additions

Output sections:
- Algorithm changes per release (normative procedure diffs)
- Design rationale (why: market requirements, cost targets)
- Architecture impact (RF chain simplification, BW filter changes)
- Spec clause mapping (which clauses changed between releases)

---

## Workflow E — Quick Lookup

**User**: 查一下 38.214 Table 5.1.3.1-2 的内容。

```
quick_lookup(spec="38.214", clause="5.1.3.1", version="17.9.0")

> fetch.py 38.214 17.9.0 --json
> parser.py {docx_path} --section 5.1.3.1 --tables-only
```

Output: Reproduce Table 5.1.3.1-2 in full markdown with caption and source citation.
No Phase 1 confirmation needed for quick_lookup — proceed directly.

---

## Library

- Spec cache: `~/3gpp_spec_library/{spec}/{version}/` — persistent, never delete
- Primary series: 38.2xx (physical layer), 38.3xx (RRC), 38.3x1 (MAC)
- URL patterns: see `references/url-patterns.md`
