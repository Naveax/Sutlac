#!/bin/bash
# S247 opt-in native optimizer pipeline. Trusted manifest digest supplied by caller.
# Linux x86-64, GNU coreutils and awk. Output is exclusive, never overwritten.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
fail() { local status="$1"; shift; printf 'sutlac-bootstrap: %s\n' "$*" >&2; exit "$status"; }
[[ $# == 4 ]] || fail 64 'usage: bash sutlac-opt-s247.sh COMPONENT_DIR SOURCE OUTPUT TRUSTED_MANIFEST_SHA256'
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || fail 69 'requires Linux x86-64'
components="$1"
source="$2"
output="$3"
expected="$4"
[[ "$expected" =~ ^[0-9a-f]{64}$ ]] || fail 64 'invalid manifest digest'
# Treat a file literally named "-" as a pathname, not stdin.
[[ "$source" == /* ]] || source="$PWD/$source"
[[ -f "$source" ]] || fail 66 'source must be a regular file'
[[ ! -e "$output" && ! -L "$output" ]] || fail 73 'output already exists'
parent=$(dirname -- "$output")
[[ -d "$parent" ]] || fail 73 'output parent must exist'
tmp=$(mktemp -d -- "$parent/.sutlac-bootstrap.XXXXXXXX") || fail 73 'cannot create private workspace'
trap 'rm -rf -- "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Snapshot component bytes, validate the copies before execution. A trusted
# output parent and trusted host utilities are assumed; this is not a sandbox.
for name in lexer parser straight even emitter; do
    [[ -f "$components/$name" ]] || fail 66 "missing component: $name"
    head -c 524289 -- "$components/$name" > "$tmp/$name"
    chmod 700 -- "$tmp/$name"
done
[[ -f "$components/SHA256SUMS" ]] || fail 66 'missing manifest'
head -c 4097 -- "$components/SHA256SUMS" > "$tmp/SHA256SUMS"
(
    cd -- "$tmp"
    [[ $(sha256sum SHA256SUMS | cut -d' ' -f1) == "$expected" ]] || exit 65
    [[ $(wc -l < SHA256SUMS) == 5 ]] || exit 65
    [[ $(awk '{print $2}' SHA256SUMS | paste -sd, -) == lexer,parser,straight,even,emitter ]] || exit 65
    [[ $(awk 'length($1)!=64 || $1 !~ /^[0-9a-f]+$/ || $0 != $1 "  " $2 {bad=1} END {print bad+0}' SHA256SUMS) == 0 ]] || exit 65
    sha256sum --strict --check --status SHA256SUMS
) || fail 65 'component manifest mismatch'

head -c 16385 -- "$source" > "$tmp/source"
length=$(wc -c < "$tmp/source")
(( length <= 16384 )) || fail 65 'source exceeds 16384 bytes'
# Frame length and each source byte as a little-endian u64. LC_ALL=C
# makes awk %c byte-valued (including zero); od preserves every byte.
od -An -v -tu1 -- "$tmp/source" | awk -v n="$length" '
function u64(x, j, byte) {
    for (j=0; j<8; j++) {
        byte=x%256; printf "%c",byte; x=int(x/256)
    }
}
BEGIN { u64(n); count=0 }
{ for (i=1; i<=NF; i++) { u64($i); count++ } }
END { if (count!=n) exit 1 }
' > "$tmp/framed" || fail 74 'source framing failed'
[[ $(wc -c < "$tmp/framed") == $((8*(length+1))) ]] || fail 74 'incorrect frame size'

run_stage() {
    local name="$1" input="$2" result="$3" status=0
    (
        ulimit -f 2048
        timeout --kill-after=1s 20s "$tmp/$name" < "$tmp/$input" > "$tmp/$result"
    ) || status=$?
    (( status == 0 )) || fail "$status" "$name rejected or failed (status $status)"
}
run_stage lexer framed tokens
run_stage parser tokens ir
run_stage straight ir folded
run_stage even folded optimized
run_stage emitter optimized native

# Check ELF magic and exact file length; emitter is hash-pinned and trusted.
magic=$(od -An -v -tx1 -N4 -- "$tmp/native" | tr -d ' \n')
[[ "$magic" == 7f454c46 ]] || fail 65 'emitter did not produce ELF'
size=$(wc -c < "$tmp/native")
(( size >= 184 && size <= 524288 )) || fail 65 'unexpected ELF size'
# p_filesz/p_memsz at offset 96/104. od -tu8 is little-endian on x86-64.
read -r filesz memsz < <(od -An -v -tu8 -j96 -N16 -- "$tmp/native")
[[ "$filesz" == "$size" && "$memsz" == "$size" ]] || fail 65 'ELF length mismatch'
chmod 700 -- "$tmp/native"
# Atomic publication to a previously absent pathname on the same filesystem.
# -T prevents treating an existing directory as a destination directory.
ln -T -- "$tmp/native" "$output" || fail 73 'cannot publish exclusive output'
