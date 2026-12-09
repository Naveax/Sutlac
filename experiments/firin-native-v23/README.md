# Fırın v23 research candidate

Exact V22 parent 41807b958eff3f2ce3f7fb4ce27f4b42c207b5ab. Register-aware u64 selection for direct binary assignments and RHS local operands. Explicit destination alias handling, including noncommutative subtraction, and preservation of deep-stack spilling. No general graph-coloring allocator claim. --no-reg-direct isolates. 246 additional differential scenarios, inherited corpus. V24 combined candidate runs both compilers and all three modes on the exact same SHA. Native and performance pending.

Corrects inherited codegen context: each callee now uses its own verified declaration prefix instead of main's. Regression tests cover conditional mutation under a long main declaration prefix. Earlier accepted suites did not establish this corner case; no retroactive alteration of old evidence.
