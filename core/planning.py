"""
PHASE 3 - Planning (20 points)
SE 444 Course Project: Desert Rescue Drone
"""

from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Dict, FrozenSet, List, Optional, Tuple

State = FrozenSet[str]

MAX_FUEL = 4
SITES = ("Base", "Oasis", "Hiker")
REFUEL_SITES = ("Base", "Oasis")


# ---------------------------------------------------------------- ACTIONS
@dataclass(frozen=True)
class Action:
    name: str
    pre: FrozenSet[str]
    add: FrozenSet[str]
    delete: FrozenSet[str]

    def is_applicable(self, state: State) -> bool:
        """True if every precondition fact is in `state`."""
        return self.pre.issubset(state)

    def apply(self, state: State) -> State:
        """Result of doing the action: (state - delete) | add. Return a frozenset."""
        return (state - self.delete) | self.add

    def __str__(self) -> str:
        return self.name


def make_action(name: str, pre, add, delete) -> Action:
    """Helper: make_action("PickUp(Kit,Base)", [...], [...], [...]). PROVIDED."""
    return Action(name, frozenset(pre), frozenset(add), frozenset(delete))


@dataclass
class PlanningProblem:
    initial: State
    goal: FrozenSet[str]
    actions: List[Action] = field(default_factory=list)

    def is_goal(self, state: State) -> bool:
        return self.goal <= state


@dataclass
class PlanResult:
    plan: Optional[List[Action]]
    expanded: int = 0

    @property
    def found(self) -> bool:
        return self.plan is not None


# ---------------------------------------------------------------- PROVIDED SCHEMAS
def ground_fly_and_refuel(fuel_cost: Dict[Tuple[str, str], int]) -> List[Action]:
    """All ground Fly and Refuel actions. PROVIDED."""
    actions = []
    for (a, b), c in sorted(fuel_cost.items()):
        for k in range(c, MAX_FUEL + 1):
            actions.append(make_action(
                f"Fly({a},{b},{k})",
                pre=[f"At({a})", f"Fuel({k})"],
                add=[f"At({b})", f"Fuel({k - c})"],
                delete=[f"At({a})", f"Fuel({k})"] if c > 0 else [f"At({a})"]))
    for s in REFUEL_SITES:
        for k in range(0, MAX_FUEL):
            actions.append(make_action(
                f"Refuel({s},{k})",
                pre=[f"At({s})", f"Fuel({k})"],
                add=[f"Fuel({MAX_FUEL})"],
                delete=[f"Fuel({k})"]))
    return actions


# ---------------------------------------------------------------- YOUR SCHEMAS
def ground_pickup_and_drop(items: Dict[str, str]) -> List[Action]:
    """Ground the PickUp and Drop schemas."""
    actions = []

    for item, site in items.items():
        item_at = f"ItemAt({item},{site})"
        holding = f"Holding({item})"

        actions.append(make_action(
            f"PickUp({item},{site})",
            pre=[f"At({site})", item_at, "HandEmpty"],
            add=[holding],
            delete=[item_at, "HandEmpty"]
        ))

        actions.append(make_action(
            f"Drop({item})",
            pre=["At(Hiker)", holding],
            add=[f"Delivered({item})", "HandEmpty"],
            delete=[holding]
        ))

    return actions


def build_rescue_problem(fuel_cost: Dict[Tuple[str, str], int],
                         items: Optional[Dict[str, str]] = None,
                         start_fuel: int = MAX_FUEL) -> PlanningProblem:
    """The delivery problem. PROVIDED."""
    items = items or {"Kit": "Base", "Water": "Oasis"}
    initial = {"At(Base)", f"Fuel({start_fuel})", "HandEmpty"}
    initial |= {f"ItemAt({i},{s})" for i, s in items.items()}
    goal = {f"Delivered({i})" for i in items} | {"At(Base)"}
    actions = ground_fly_and_refuel(fuel_cost) + ground_pickup_and_drop(items)
    return PlanningProblem(frozenset(initial), frozenset(goal), actions)


# ---------------------------------------------------------------- PLANNERS
def forward_bfs(problem: PlanningProblem) -> PlanResult:
    """Forward state-space search with BFS. Returns the plan with the FEWEST actions."""
    start = problem.initial
    frontier = deque([start])
    parent = {start: None}
    expanded = 0

    while frontier:
        state = frontier.popleft()
        expanded += 1

        if problem.is_goal(state):
            plan = []
            while state != start:
                state, action = parent[state]
                plan.append(action)
            plan.reverse()
            return PlanResult(plan, expanded)

        for action in problem.actions:
            if action.is_applicable(state):