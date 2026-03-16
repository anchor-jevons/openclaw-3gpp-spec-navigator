# Output Schema: System Architecture Document

**Target audience**: System/chip architects designing NR modem hardware blocks,
data paths, and inter-block interfaces.
**Purpose**: Translate 3GPP normative specifications into hardware-level architecture
requirements — block partitioning, interfaces, timing, memory, and compute budgets.

---

## Document Template

```
# {Feature} System Architecture — {Release} ({Spec versions})

Generated: {date}
Sources: {comma-separated spec IDs and versions}

---

## 1. Spec-Derived Architecture Requirements

These requirements are directly mandated by the spec. They are non-negotiable.

| Req ID | Requirement | Value / Constraint | Source |
|--------|-------------|-------------------|--------|
| REQ-01 | {e.g. PDCCH blind decode candidates} | 44 per slot | TS 38.213 §10.1 |
| REQ-02 | ... | | |

---

## 2. Functional Block Diagram

Describe the processing chain as a sequence of functional blocks.
For each block, state: inputs, outputs, normative function (spec ref), and boundaries.

**Processing chain** (in order):

```
[Input: {name, format}]
    ↓
[Block A: {function name}]        → {output name}   [TS xx.xxx §x.x]
    ↓
[Block B: {function name}]        → {output name}   [TS xx.xxx §x.x]
    ↓
[Output: {name, format}]
```

### Block Definitions

**Block A: {name}**
- Function: {normative description from spec}
- Input: {format, width, rate} [§x.x]
- Output: {format, width, rate} [§x.x]
- Spec reference: TS xx.xxx §x.x.x
- Hardware note: {relevant implementation consideration}

---

## 3. Data Flow and Formats

| Interface | From block | To block | Data format | Width | Rate | Spec ref |
|-----------|-----------|---------|-------------|-------|------|---------|
| {name}    |           |         |             |       |      |         |

---

## 4. Timing and Latency Requirements

Spec-mandated timing constraints that drive hardware pipeline design.

| Constraint | Trigger | Deadline | Value | Spec ref |
|------------|---------|----------|-------|---------|
| {e.g. HARQ-ACK timing} | PDSCH reception | PUCCH transmission | n+4 slots (FR1) | TS 38.213 §9.1 |

**Processing budget derivation**:
- Total slot duration at {μ}: {duration} ms
- Mandatory guard periods: {value}
- Available processing time for {feature}: {budget}

---

## 5. Memory Requirements

| Buffer | Purpose | Sizing formula | Worst-case size | Spec ref |
|--------|---------|----------------|-----------------|---------|
| {name} |         |                |                 |         |

**Sizing derivations**: Show the calculation from spec parameters to bytes.
Example: `HARQ buffer = max_HARQ_processes × max_TBS × (1/code_rate) × bits_per_LLR`

---

## 6. Compute and Throughput Requirements

| Operation | Rate | Spec-derived bound | Spec ref |
|-----------|------|-------------------|---------|
| {e.g. LDPC decoding} | {Gbps} | max TBS / slot duration | TS 38.214 §5.1 |

---

## 7. Hardware/Software Partitioning

Based on spec timing and complexity constraints, recommend HW vs SW allocation.

| Function | HW accelerator | SW processing | Rationale |
|----------|----------------|--------------|-----------|
| {name}   | ✓ / —          | ✓ / —        | {timing/complexity reason} |

---

## 8. Interface Specification

### {Interface name} (e.g. PHY-MAC interface)

- Protocol: {description} [TS xx.xxx §x.x]
- Timing: {when signals cross the interface}
- Data: {what information is exchanged}
- Spec-defined primitives: {list from spec}

---

## 9. Configuration Space

Parameters that must be programmable, derived from RRC configuration via spec.

| Parameter | Spec-defined range | Config source | Relevant to |
|-----------|-------------------|---------------|-------------|
| {name}    | {min–max or list} | TS 38.331 §x.x | {block name} |

---

## 10. Spec Traceability Matrix

| Architecture element | Spec | Clause | Normative statement |
|---------------------|------|--------|---------------------|
| {block / req}       | 38.xxx | x.x.x | brief quote |
```

---

## Filling Instructions for the LLM

1. **Requirements are spec-derived, not inferred** — every row in the requirements table must have a spec reference. If the spec implies a requirement rather than stating it, mark as `[inferred from §x.x]`.
2. **Reproduce timing tables in full** — timing tables from the spec (e.g., HARQ timing in 38.213) must appear verbatim as markdown tables.
3. **Sizing formulas must show derivation** — don't just give a number. Show the spec parameters and the calculation.
4. **HW/SW partitioning is advisory** — mark it clearly as architecture recommendation, not normative.
5. **Flag complexity gaps** — if a spec clause contains equations or tables that couldn't be extracted, note them: `⚠️ Manual lookup required: TS xx.xxx Table x.x`
