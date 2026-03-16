# Output Schema: Algorithm Document

**Target audience**: Algorithm engineers designing NR baseband processing algorithms.
**Purpose**: Translate 3GPP normative specifications into implementable algorithm descriptions
with complete traceability back to specific spec clauses.

---

## Document Template

```
# {Feature} Algorithm Specification — {Release} ({Spec versions})

Generated: {date}
Sources: {comma-separated spec IDs and versions}

---

## 1. Normative Basis

List every clause that defines or constrains this algorithm.

| Spec | Clause | Content summary | Normative? |
|------|--------|-----------------|-----------|
| TS 38.xxx | x.x.x | Brief description | Yes/No |

---

## 2. Functional Overview

One paragraph: what this algorithm does, where it sits in the processing chain,
and what its inputs and outputs are. No implementation assumptions. Spec-only facts.

---

## 3. Input / Output Specification

| Parameter | Type | Range / Size | Spec Reference | Notes |
|-----------|------|--------------|----------------|-------|
| input_1   |      |              | TS xx.xxx §x.x |       |

---

## 4. Algorithm Flow

Numbered steps matching the normative procedure. Each step cites its spec clause.

**Trigger**: {What initiates this algorithm — DCI reception, timer expiry, etc.}

1. **{Step name}** [TS xx.xxx §x.x.x]
   {Step description from spec. Quote normative text where precision matters.}

2. **{Step name}** [TS xx.xxx §x.x.x]
   {Step description.}
   - Sub-condition A: ...
   - Sub-condition B: ...

...

---

## 5. Key Parameters and Tables

For each parameter table extracted from the spec, reproduce the table in full.
Never summarize normative tables — the numbers ARE the spec.

### {Parameter set name} [TS xx.xxx Table x.x.x-y]

{Reproduced markdown table}

**Design notes**: {Which fields matter most for implementation, typical value ranges
                   in deployed systems, hardware-relevant constraints.}

---

## 6. Mathematical Formulation

For each formula in the spec, reproduce in readable form with variable definitions.

**{Formula name}** [TS xx.xxx §x.x.x, Eq. (x)]

```
{Formula in text/pseudo-math notation}
```

Variables:
- {var}: {definition, units, range} [TS xx.xxx §x.x]
- ...

**Precision notes**: {Fixed-point considerations, quantization, overflow risks.}

---

## 7. Conditional Logic and State Machines

Reproduce decision trees, mode switches, and state conditions from spec.
Use pseudo-code or flow descriptions — never invent; map directly to spec conditions.

```
IF {condition from spec §x.x}:
    apply {procedure A} [§x.x.x]
ELSE IF {condition}:
    apply {procedure B} [§x.x.x]
```

---

## 8. Timing Constraints

| Constraint | Value | Unit | Spec Reference |
|------------|-------|------|----------------|
| {name}     |       |      | TS xx.xxx §x.x |

---

## 9. Edge Cases and Exception Handling

Spec-defined exceptional conditions and their handling.

- **{Edge case}** [TS xx.xxx §x.x]: {normative handling}

---

## 10. Spec Traceability Matrix

Every output claim in this document maps to a spec clause.

| Section | Claim | Spec | Clause | Quote/summary |
|---------|-------|------|--------|---------------|
| §4     | ...   | 38.xxx | x.x.x | "..." |
```

---

## Filling Instructions for the LLM

When generating this document:

1. **Reproduce tables in full** — never say "Table X shows..." and summarize. Paste the markdown table.
2. **Quote normative text for step-critical conditions** — "shall", "shall not", "if and only if" conditions must be quoted, not paraphrased.
3. **Every claim in sections 3–9 must have a §reference** — if a statement has no spec source, it does not belong in this document.
4. **Flag missing content explicitly** — if a clause was not extractable (table lost, equation complex), write: `⚠️ [TS xx.xxx §x.x.x]: Content not extractable — manual spec lookup required.`
5. **Chip design notes are additive** — they go in "Design notes" subsections only. Never mix with normative content.
