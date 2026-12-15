# Phase 226: Strict Action-Branch Resolution

TexasSolver can prune a requested bet size into an all-in abstraction at
shallow stacks. The parser previously selected the nearest remaining branch,
which could turn a requested 75% c-bet into a false 33% exact match.

The parser now:

- accepts small solver rounding differences;
- rejects materially different monetary branches;
- stops traversal with `action_not_found`;
- refuses to save unresolved action-node answers.

The c-bet75 pack now starts at 25bb, avoiding shallow stacks where the local
TexasSolver tree replaces that size with an all-in branch.
