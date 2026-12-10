#!/bin/bash
# Trusted, pinned opt-in packed-source Stage2/3 bootstrap components; no Python or Stage0 at use time.
# Linux x86-64, GNU coreutils. Output is exclusive, never overwritten.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
fail() { local status="$1"; shift; printf 'sutlac-bootstrap: %s\n' "$*" >&2; exit "$status"; }
[[ $# == 3 ]] || fail 64 'usage: bash sutlac-bootstrap-packed-source.sh COMPONENT_DIR SOURCE OUTPUT'
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]] || fail 69 'requires Linux x86-64'
components="$1"
source="$2"
output="$3"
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
for name in lexer_bootstrap parse_bootstrap_module emit_bootstrap_module; do
    [[ -f "$components/$name" ]] || fail 66 "missing component: $name"
    head -c 65537 -- "$components/$name" > "$tmp/$name"
    chmod 700 -- "$tmp/$name"
done
(
    cd -- "$tmp"
    sha256sum --strict --check --status <<'SUMS'
e5324984b2bccbcf567cc3bc22053025dea22557d4a996128275ca0088c9d898  lexer_bootstrap
da5e3715d63fca697dcb35ad136b26ff6c02e639d8606ca54d96ef04a6e280dc  parse_bootstrap_module
2cd566d4c1a29b3b8f3194a93dbb3a07f968f71f0c87a63462213bbba83f73cf  emit_bootstrap_module
SUMS
) || fail 65 'component hash mismatch'

head -c 65537 -- "$source" > "$tmp/source"
length=$(wc -c < "$tmp/source")
(( length <= 65536 )) || fail 65 'source exceeds 65536 bytes'
# Little-endian u64 header, exact source bytes, zero-padded last word.
# Bash variables hold only printable octal escapes, never NUL bytes.
header=""
for ((i=0; i<8; i++)); do
    printf -v oct '\\0%03o' "$(( (length >> (8*i)) & 255 ))"
    header="$header$oct"
done
padding=$(( (8-length%8)%8 ))
(
    printf '%b' "$header" &&
    cat -- "$tmp/source" &&
    head -c "$padding" /dev/zero
) > "$tmp/framed" || fail 74 'source framing failed'
[[ $(wc -c < "$tmp/framed") == $((8+length+padding)) ]] || fail 74 'incorrect frame size'

run_stage() {
    local name="$1" input="$2" result="$3" status=0
    (
        ulimit -f 2048
        timeout --kill-after=1s 20s "$tmp/$name" < "$tmp/$input" > "$tmp/$result"
    ) || status=$?
    (( status == 0 )) || fail "$status" "$name rejected or failed (status $status)"
}
run_stage lexer_bootstrap framed tokens
run_stage parse_bootstrap_module tokens ir
run_stage emit_bootstrap_module ir native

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
