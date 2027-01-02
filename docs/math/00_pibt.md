# 00 · PIBT: how the fleet decides its next step

> Draft written by Claude at Nischay's request (M1). Nischay should rewrite it in his own words before M6.

## The problem

Every tick, each of `n` robots must pick its next cell: one of its 4 neighbours, or stay. Two rules are hard:

- **Vertex:** two robots may not end the tick in the same cell.
- **Edge (swap):** two robots may not trade cells (A→B's cell while B→A's cell).

Following is allowed: A may move into the cell B is leaving in the same tick.

Planning full paths for hundreds of robots, every tick, is too slow. PIBT (Okumura et al., 2022) plans **only the next step**, in time roughly linear in `n`.

## The idea in three rules

1. **Priorities.** Robots plan one at a time, highest priority first. Our priority is *how long the robot has been chasing its current goal* (older = more urgent), with ties broken by lower id. The counter resets every time a goal is reached, so a robot that keeps getting blocked becomes the most urgent robot in the fleet and eventually gets through.
2. **Greedy choice.** A robot sorts its candidate cells (stay + neighbours) by BFS distance to its goal and takes the best one nobody has claimed yet.
3. **Priority inheritance + backtracking.** If the chosen cell holds a robot `j` that has not planned yet, `j` *inherits* the planner's urgency and plans immediately: it must get out of the way, and may not step into the pusher's cell (that would be a swap). If `j` finds a cell, both succeed. If `j` is boxed in, it stays put and reports failure; the pusher **backtracks** and tries its next-best cell. A robot with no options waits.

## Worked example: 3 robots in a corridor

```
cells:   0   1   2   3
         A   B   C   #      (# = wall)      A wants cell 3, B and C are low priority
```

- A (highest) wants cell 1, which holds B. B inherits. B's best is cell 2, which holds C. C inherits.
- C's options: cell 3 is a wall; cell 1 is B's current cell, but B is heading to 2, so taking it would be a swap. C has nowhere to go and fails.
- B backtracks: cell 2 is gone, cell 0 is A's cell (swap), and staying in 1 is claimed by A. B fails.
- A backtracks and waits. No conflict, no deadlock detection needed, in one pass.

If the wall were free, C would step to 3, B to 2 and A to 1: the whole chain moves in one tick, like a train.

## Our one addition: step out of the pusher's way

Plain PIBT breaks ties randomly. On maps with dead ends that can deadlock a swap:

```
  . . . . P . .      P = one-cell side pocket
  A . . . . . B      A wants the right end, B wants the left end
```

When A pushes B at the junction, B has two equally good cells for itself: further right or into the pocket. Right leads to the dead end, where B is pinned forever. The pocket lets A pass. Our tie-break: **a pushed robot prefers, among cells equally good for itself, the one farthest from the pusher's goal**, i.e. it gets off the pusher's path. `tests/test_pibt.py::test_corridor_pocket_swap` checks both pocket orientations; with plain index tie-breaks the "pocket below" case deadlocks.

This doesn't change PIBT's guarantees, since the paper allows any tie-break. It is still incomplete in general on non-biconnected maps. That gap is exactly the kind of jam StuckSense wants to forecast.

## Cost

Each robot is planned once unless it is pushed, and each call sorts at most 5 candidates: about O(n) per tick. BFS distance tables are cached per goal cell. Measured: 1.3 ms/tick for 50 robots and 5.7 ms/tick for 400 robots on warehouse-10-20-10-2-1.

## Where it lives

`src/stucksense/planners/pibt.py`: `PIBT.plan(state)` sets up reservations, pins delayed robots, then calls `_pibt(i, pusher)` in priority order.
