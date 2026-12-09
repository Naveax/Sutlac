# V26 rival evidence
Six workloads; Fırın V24 versus GCC, Clang, G++, Clang++, rustc with -O3 native (plus Fırın isolated register/memory switches). Same binary inputs and checksums, 101 pinned shuffled samples, body timing with CLOCK_MONOTONIC_RAW, empty baseline. Reference array state uses hand-equivalent closed form, so algorithmic equivalence is not identical implementation. C/C++ share source, and timer/call overhead differs; no universal language ranking. Pending CI.

Hosted bde5921 rivals job failed before measurement because C mode omitted -std=. Corrected and added command assertion. V25 accepted on unchanged V24 compiler hash 1831fc5b802254d05b7ecc7be55ad74b62fbdd706327afee93bd23b551e1da3b: GCC/Clang 1656 builds and 4554 executions each. Historical failure retained.
