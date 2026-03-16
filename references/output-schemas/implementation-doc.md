# Output Schema: Implementation Guide

**Target audience**: RTL/firmware engineers implementing specific NR baseband functions
in silicon or FPGA, using an architecture document as input.
**Purpose**: Translate spec requirements and architecture decisions into implementation-level
guidance — register maps, test vectors, conformance check points, and known tradeoffs.

---

## Document Template

```
# {Feature} Implementation Guide — {Release} ({Spec versions})

Generated: {date}
Prerequisite: {Feature} Algorithm Specification + Architecture Document

---

## 1. Implementation Scope

What is being implemented, what is out of scope, and what the external interfaces are.

| In scope | Out of scope | Interface dependency |
|----------|-------------|---------------------|
| {block A internal logic} | {scheduling decisions} | {signal name from arch doc} |

---

## 2. Conformance Requirements

Spec-mandated requirements that a conformant implementation MUST satisfy.
These define the acceptance criteria for verification.

| Req ID | Category | Requirement | Test method | Spec ref |
|--------|----------|-------------|-------------|---------|
| CONF-01 | Timing | HARQ-ACK on PUCCH within n+4 | Timing measurement | TS 38.213 §9.1 |
| CONF-02 | Output | TBS matches Table 5.1.3.1-2 | Table lookup cross-check | TS 38.214 §5.1.3 |

---

## 3. Reference Tables for Implementation

Reproduce every spec table that the implementation needs to look up at runtime or
that defines output values.

### {Table name} [TS xx.xxx Table x.x.x-y]

{Full markdown table — do not summarize}

**Implementation note**: {How this table is used — ROM lookup, computed, etc.}

---

## 4. Test Vectors and Conformance Points

Spec-defined test conditions and expected outputs. These are the minimum
scenarios for functional verification.

### Test Vector {n}: {scenario name} [TS xx.xxx §x.x]

**Input conditions**:
- {parameter}: {value} [{unit}]
- {parameter}: {value}

**Expected output**:
- {output}: {expected value} (from spec Table x / formula §x)

**Pass criteria**: {what must match}

---

## 5. Processing Pipeline

Cycle-level considerations derived from timing requirements.

| Stage | Operation | Latency budget | Parallelism opportunity |
|-------|-----------|----------------|------------------------|
| {S1}  | {name}    | {N} cycles max | {yes/no, why}          |

**Critical path**: {which stage dominates, from timing constraints}

---

## 6. Configuration Register Map

Parameters that must be programmable per-UE or per-channel.

| Register | Bit field | Meaning | Spec-derived range | Default |
|----------|-----------|---------|-------------------|---------|
| {name}   | [x:y]     | {desc}  | {min–max}          | {val}   |

---

## 7. Known Implementation Tradeoffs

Points where the spec allows implementation freedom, and the options with their
performance/area/power implications.

| Tradeoff | Option A | Option B | Recommendation | Spec freedom |
|----------|----------|----------|----------------|-------------|
| {name}   | {desc}   | {desc}   | {which + why}  | TS xx §x.x explicitly allows |

---

## 8. Verification Checklist

Minimum verification tasks before tape-out or release, mapped to spec requirements.

- [ ] **{check}**: Verify {output} matches spec {table/formula} for all {parameter} values. [CONF-0x]
- [ ] **{check}**: Timing constraint of {value} met in {condition}. [CONF-0y]
- [ ] **{check}**: Exception case {scenario} handled per §x.x.x.

---

## 9. Spec Traceability Matrix

| Implementation element | Spec | Clause | Normative statement |
|------------------------|------|--------|---------------------|
| {register / pipeline stage / table} | 38.xxx | x.x.x | brief quote |
```

---

## Filling Instructions for the LLM

1. **Test vectors are normative** — derive them from spec tables and formula examples. Never invent test values. If the spec defines test configurations, quote them.
2. **Tradeoff analysis is advisory** — clearly distinguish between normative requirements (must) and implementation choices (may). Use "MUST" for normative, "RECOMMENDED" for advisory.
3. **Register maps are derived** — map spec configuration parameters (from 38.331 or 38.214) to a logical register layout. State explicitly that physical register addresses are implementation-defined.
4. **Latency budgets come from timing tables** — derive cycle budgets from the spec's slot/symbol duration constraints. Show the derivation: `slot_duration = 1ms/2^μ → {N} OFDM symbols → available cycles at {F_clk}`.
5. **Flag normatively-undefined behavior** — if the spec doesn't define handling for an edge case, state: `⚠️ Spec does not define behavior for {condition} — implementation-specific handling required.`
