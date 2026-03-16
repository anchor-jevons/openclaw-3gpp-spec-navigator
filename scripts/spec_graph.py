#!/usr/bin/env python3
"""
3GPP Spec Navigator — Spec Graph Resolution Engine v1.0

Given a topic string (e.g. "PUSCH", "beam management", "HARQ combining"),
resolves which 3GPP specs and clauses need to be fetched and in what order.

Usage:
    python3 spec_graph.py "PUSCH"
    python3 spec_graph.py "beam management" --format json
    python3 spec_graph.py --list-topics
    python3 spec_graph.py "PUSCH" --expand-refs

Output:
    A structured extraction plan: ordered list of (spec_id, clauses, role, priority).
    Includes cross-reference expansion and chip design notes.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

GRAPH_PATH = Path(__file__).resolve().parent.parent / "references" / "spec-graph.json"


# ── Data structures ────────────────────────────────────────────────────────────

@dataclass
class SpecNode:
    spec: str
    clauses: list
    role: str
    key_tables: list
    priority: int          # 1 = primary, 2 = supporting


@dataclass
class ExtractionPlan:
    topic: str
    matched_key: str
    full_name: str
    chip_design_notes: str
    nodes: list            # list[SpecNode], in read_order
    cross_refs: list       # list of {"from", "to", "relation"}
    aliases: list


# ── Graph loading ──────────────────────────────────────────────────────────────

def load_graph(graph_path: Path = GRAPH_PATH) -> dict:
    if not graph_path.exists():
        print(f"❌ spec-graph.json not found at {graph_path}", file=sys.stderr)
        sys.exit(1)
    return json.loads(graph_path.read_text(encoding="utf-8"))


# ── Topic matching ─────────────────────────────────────────────────────────────

def _normalize(s: str) -> str:
    return re.sub(r"[^a-z0-9]", " ", s.lower()).strip()


def resolve_topic(query: str, graph: dict) -> Optional[ExtractionPlan]:
    """
    Match query against topic keys and aliases.
    Returns None if no match found.
    Priority: exact key match > alias match > partial match.
    """
    topics = graph.get("topics", {})
    query_norm = _normalize(query)

    # 1. Exact key match (case-insensitive, normalized)
    for key, data in topics.items():
        if _normalize(key) == query_norm:
            return _build_plan(key, data)

    # 2. Alias match
    for key, data in topics.items():
        aliases = [_normalize(a) for a in data.get("aliases", [])]
        if query_norm in aliases:
            return _build_plan(key, data)

    # 3. Partial / substring match (first key that contains all query words)
    query_words = set(query_norm.split())
    for key, data in topics.items():
        searchable = _normalize(key) + " " + " ".join(_normalize(a) for a in data.get("aliases", []))
        if query_words and query_words.issubset(set(searchable.split())):
            return _build_plan(key, data)

    # 4. Any word overlap
    best_key = None
    best_score = 0
    for key, data in topics.items():
        searchable = _normalize(key) + " " + " ".join(_normalize(a) for a in data.get("aliases", []))
        overlap = len(query_words & set(searchable.split()))
        if overlap > best_score:
            best_score = overlap
            best_key = key

    if best_key and best_score > 0:
        return _build_plan(best_key, topics[best_key])

    return None


def _build_plan(key: str, data: dict) -> ExtractionPlan:
    # Build nodes in read_order
    spec_map = {s["spec"]: s for s in data.get("primary_specs", [])}
    read_order = data.get("read_order", [s["spec"] for s in data.get("primary_specs", [])])

    nodes = []
    for spec_id in read_order:
        if spec_id in spec_map:
            s = spec_map[spec_id]
            nodes.append(SpecNode(
                spec=s["spec"],
                clauses=s.get("clauses", []),
                role=s.get("role", ""),
                key_tables=s.get("key_tables", []),
                priority=s.get("priority", 1),
            ))

    # Any specs in primary_specs not in read_order (shouldn't happen, but be safe)
    for s in data.get("primary_specs", []):
        if s["spec"] not in read_order:
            nodes.append(SpecNode(
                spec=s["spec"],
                clauses=s.get("clauses", []),
                role=s.get("role", ""),
                key_tables=s.get("key_tables", []),
                priority=s.get("priority", 2),
            ))

    return ExtractionPlan(
        topic=key,
        matched_key=key,
        full_name=data.get("full_name", key),
        chip_design_notes=data.get("chip_design_notes", ""),
        nodes=nodes,
        cross_refs=data.get("cross_refs", []),
        aliases=data.get("aliases", []),
    )


# ── Output formatting ──────────────────────────────────────────────────────────

def format_plan_text(plan: ExtractionPlan, spec_descs: dict) -> str:
    lines = []
    lines.append(f"Extraction Plan: {plan.full_name}")
    lines.append(f"Topic key: {plan.matched_key}")
    if plan.aliases:
        lines.append(f"Aliases: {', '.join(plan.aliases[:4])}")
    lines.append("─" * 56)

    lines.append("\nSpecs to fetch (in read order):")
    for i, node in enumerate(plan.nodes, 1):
        priority_label = "● primary" if node.priority == 1 else "○ supporting"
        lines.append(f"\n  {i}. TS {node.spec}  [{priority_label}]")
        desc = spec_descs.get(node.spec, "")
        if desc:
            lines.append(f"     {desc}")
        lines.append(f"     Clauses : {', '.join(node.clauses)}")
        lines.append(f"     Purpose : {node.role}")
        if node.key_tables:
            lines.append(f"     Key tables: {', '.join(node.key_tables)}")

    if plan.cross_refs:
        lines.append("\nCross-spec dependencies:")
        for ref in plan.cross_refs:
            lines.append(f"  {ref['from']} → {ref['to']}: {ref['relation']}")

    if plan.chip_design_notes:
        lines.append(f"\nChip Design Notes:")
        lines.append(f"  {plan.chip_design_notes}")

    lines.append("\n" + "─" * 56)
    lines.append("Confirm this plan or modify before fetching specs.")
    return "\n".join(lines)


def format_plan_json(plan: ExtractionPlan) -> str:
    return json.dumps({
        "topic": plan.topic,
        "full_name": plan.full_name,
        "chip_design_notes": plan.chip_design_notes,
        "extraction_plan": [
            {
                "step": i,
                "spec": node.spec,
                "clauses": node.clauses,
                "role": node.role,
                "key_tables": node.key_tables,
                "priority": "primary" if node.priority == 1 else "supporting",
            }
            for i, node in enumerate(plan.nodes, 1)
        ],
        "cross_refs": plan.cross_refs,
    }, indent=2, ensure_ascii=False)


# ── CLI ────────────────────────────────────────────────────────────────────────

def main() -> None:
    ap = argparse.ArgumentParser(description="Resolve 3GPP spec graph for a given topic.")
    ap.add_argument("topic", nargs="?", default=None,
                    help="Topic to resolve, e.g. 'PUSCH', 'beam management'")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--list-topics", action="store_true",
                    help="List all available topics and exit")
    ap.add_argument("--graph", type=Path, default=GRAPH_PATH,
                    help="Path to spec-graph.json")
    args = ap.parse_args()

    graph = load_graph(args.graph)
    spec_descs = graph.get("spec_descriptions", {})

    if args.list_topics:
        print("Available topics:")
        print("─" * 50)
        for key, data in graph.get("topics", {}).items():
            aliases = ", ".join(data.get("aliases", [])[:3])
            specs = [s["spec"] for s in data.get("primary_specs", []) if s.get("priority") == 1]
            print(f"  {key:25s}  specs: {', '.join(specs)}")
            if aliases:
                print(f"  {'':25s}  aliases: {aliases}")
        sys.exit(0)

    if not args.topic:
        ap.print_help()
        sys.exit(1)

    plan = resolve_topic(args.topic, graph)
    if plan is None:
        print(f"❌ No topic match found for: '{args.topic}'", file=sys.stderr)
        print("   Run with --list-topics to see available topics.", file=sys.stderr)
        sys.exit(1)

    if args.format == "json":
        print(format_plan_json(plan))
    else:
        print(format_plan_text(plan, spec_descs))


if __name__ == "__main__":
    main()
