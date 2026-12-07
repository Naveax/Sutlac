# Fırın v27 TSC measurement candidate

V24 repaired compiler snapshot; V26 command fix parent 598178a16c3a35234cc5fddfb98c154f44a74561. Adds research-only --bench-tsc output ABI (result u64, elapsed invariant-TSC ticks u64). CPUID checks RDTSCP and invariant TSC before local initialization. MFENCE/RDTSCP/LFENCE samples and TSC_AUX equality check; unsupported/migrated execution exits 77. Ordinary output and --bench-kernel remain unchanged. TSC ticks are not CPU core cycles or nanoseconds. No conversion, no subtraction, no claim of zero time.

Paired raw clock and TSC timing for four workloads, 201 shuffled samples per mode, CPU affinity, independent no-opt output oracle, GCC/Clang matrix, short input smoke including no-opt TSC. Virtual runner may not expose invariant TSC; unsupported is recorded explicitly, not a measurement. Native full-suite acceptance for V24 recorded separately; V27 is a timing candidate, not production backend acceptance.
