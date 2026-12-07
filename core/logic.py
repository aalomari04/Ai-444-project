"""
PHASE 2 - Logic (20 points)
SE 444 Course Project: Desert Rescue Drone
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Dict, FrozenSet, Iterable, List, Set, Tuple

from world.desert_map import Cell, DesertMap


# ---------------------------------------------------------------- PROVIDED
def sym(kind: str, cell: Cell) -> str:
    """sym("Safe", (2, 3)) -> "Safe_2_3"."""
    return f"{kind}_{cell[0]}_{cell[1]}"


@dataclass(frozen=True)
class Rule:
    premises: FrozenSet[str]
    conclusion: str

    def __str__(self) -> str:
        return " ∧ ".join(sorted(self.premises)) + " ⇒ " + self.conclusion


# ---------------------------------------------------------------- YOUR KB
class KnowledgeBase:
    """A propositional KB of facts and Horn rules."""

    def __init__(self):
        self.facts: Set[str] = set()
        self.rules: List[Rule] = []

    def tell_fact(self, symbol: str) -> None:
        """Add a known-true symbol."""
        self.facts.add(symbol)

    def tell_rule(self, premises: Iterable[str], conclusion: str) -> None:
        """Add the Horn rule premises => conclusion. Do not store the same rule twice."""
        rule = Rule(frozenset(premises), conclusion)
        if rule not in self.rules:
            self.rules.append(rule)

    def forward_chain(self) -> Set[str]:
        """Apply rules until nothing new can be proved. Return the NEW symbols."""
        new = set()
        changed = True
        while changed:
            changed = False
            for rule in self.rules:
                if rule.premises <= self.facts and rule.conclusion not in self.facts:
                    self.facts.add(rule.conclusion)
                    new.add(rule.conclusion)
                    changed = True
        return new

    def ask(self, symbol: str) -> bool:
        """True if the KB proves symbol (run forward chaining first)."""
        self.forward_chain()
        return symbol in self.facts


# ---------------------------------------------------------------- PERCEPTS
def percept_rules(cell: Cell, dust: bool,
                  neighbors: List[Cell]) -> Tuple[List[str], List[Rule]]:
    """Turn one dust reading into facts and Horn rules."""
    facts = [sym("Safe", cell)]
    rules = []
    if not dust:
        no_dust = sym("NoDust", cell)
        facts.append(no_dust)
        for n in neighbors:
            rules.append(Rule(frozenset({no_dust}), sym("Safe", n)))
    else:
        dust_sym = sym("Dust", cell)
        facts.append(dust_sym)
        for n in neighbors:
            premises = {dust_sym}
            for m in neighbors:
                if m != n:
                    premises.add(sym("Safe", m))
            rules.append(Rule(frozenset(premises), sym("Storm", n)))
    return facts, rules


# ---------------------------------------------------------------- PROVIDED
class SafetyMap:
    """What the drone has proved about sandstorms. PROVIDED - uses your KB."""

    def __init__(self, world: DesertMap):
        self.world = world
        self.kb = KnowledgeBase()
        self.visited: Set[Cell] = set()

    def record_visit(self, cell: Cell, dust: bool) -> Set[str]:
        self.visited.add(cell)
        facts, rules = percept_rules(cell, dust, self.world.neighbors(cell))
        for f in facts:
            self.kb.tell_fact(f)
        for r in rules:
            self.kb.tell_rule(r.premises, r.conclusion)
        return self.kb.forward_chain()

    def is_safe(self, cell: Cell) -> bool:
        return sym("Safe", cell) in self.kb.facts

    def is_storm(self, cell: Cell) -> bool:
        return sym("Storm", cell) in self.kb.facts

    def safe_cells(self) -> Set[Cell]:
        return {c for c in self.world.passable_cells() if self.is_safe(c)}

    def storm_cells(self) -> Set[Cell]:
        return {c for c in self.world.passable_cells() if self.is_storm(c)}