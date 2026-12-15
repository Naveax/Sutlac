#!/bin/bash
# S272 opt-in native optimizer pipeline. Trusted manifest digest supplied by caller.
# Linux x86-64, GNU coreutils and awk. Output is exclusive, never overwritten.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
fail() { local status="$1"; shift; printf 'sutlac-bootstrap: %s\n' "$*" >&2; exit "$status"; }
[[ $# == 4 ]] || fail 64 'usage: bash sutlac-opt-s264.sh COMPONENT_DIR SOURCE OUTPUT TRUSTED_MANIFEST_SHA256'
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
for name in lexer parser gf2 ssa straight even emitter gf2emitter constpass constemitter valuepass; do
    [[ -f "$components/$name" ]] || fail 66 "missing component: $name"
    head -c 524289 -- "$components/$name" > "$tmp/$name"
    chmod 700 -- "$tmp/$name"
done
[[ -f "$components/SHA256SUMS" ]] || fail 66 'missing manifest'
head -c 4097 -- "$components/SHA256SUMS" > "$tmp/SHA256SUMS"
(
    cd -- "$tmp"
    [[ $(sha256sum SHA256SUMS | cut -d' ' -f1) == "$expected" ]] || exit 65
    [[ $(wc -l < SHA256SUMS) == 11 ]] || exit 65
    [[ $(awk '{print $2}' SHA256SUMS | paste -sd, -) == lexer,parser,gf2,ssa,straight,even,emitter,gf2emitter,constpass,constemitter,valuepass ]] || exit 65
    [[ $(awk 'length($1)!=64 || $1 !~ /^[0-9a-f]+$/ || $0 != $1 "  " $2 {bad=1} END {print bad+0}' SHA256SUMS) == 0 ]] || exit 65
    sha256sum --strict --check --status SHA256SUMS
) || fail 65 'component manifest mismatch'

head -c 16385 -- "$source" > "$tmp/source"
length=$(wc -c < "$tmp/source")
(( length <= 16384 )) || fail 65 'source exceeds 16384 bytes'
# P107 lexer frame: u64 byte count, raw bytes, zero padding to eight bytes.
# Unlike Stage2, one byte is NOT expanded into an eight-byte word.
pad=$(( (8-length%8)%8 ))
(
    awk -v n="$length" 'BEGIN { for (j=0;j<8;j++) { printf "%c",n%256; n=int(n/256) } }' || exit 74
    cat -- "$tmp/source" || exit 74
    head -c "$pad" /dev/zero || exit 74
) > "$tmp/framed" || fail 74 'packed source framing failed'
[[ $(wc -c < "$tmp/framed") == $((8+length+pad)) ]] || fail 74 'incorrect packed frame size'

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
# The specialized opcode namespace is isolated from the ordinary emitter.
# A hash-pinned native rule changes only the two admitted full IR shapes.
run_stage gf2 ir gf2ir
cmp_status=0
cmp -s -- "$tmp/ir" "$tmp/gf2ir" || cmp_status=$?
case "$cmp_status" in
  0)
    run_stage constpass ir constir
    const_status=0
    cmp -s -- "$tmp/ir" "$tmp/constir" || const_status=$?
    case "$const_status" in
      0)
        run_stage ssa ir parity
        run_stage straight parity folded
        run_stage even folded optimized
        run_stage valuepass optimized valued
        run_stage emitter valued native
        ;;
      1)
        # Validate the original ordinary IR before admitting an extension.
        run_stage emitter ir validated
        run_stage constemitter constir native
        ;;
      *) fail 74 'cannot compare const optimizer output' ;;
    esac
    ;;
  1) run_stage gf2emitter gf2ir native ;;
  *) fail 74 'cannot compare optimizer output' ;;
esac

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
