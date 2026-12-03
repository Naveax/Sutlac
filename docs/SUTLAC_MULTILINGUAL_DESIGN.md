# SÜTLAÇ — Multilingual source and developer experience

Date: 2026-12-03  
Status: **design proposal / research only; not implemented or accepted syntax**.  
User direction: support Turkish, English and additional natural languages.  
Architecture classification: frontend/tooling; Unicode identifiers additionally require a core lexical contract. No new runtime, backend or cost profile is implied.

Related: [Conversation archive](SUTLAC_CONVERSATION_ARCHIVE_2026-12-03.md), [implemented v0 spec](LANGUAGE_SPEC_V0.md), [architecture](ARCHITECTURE.md), [Omni vision](OMNI_VISION.md), [performance contract](PERFORMANCE_CONTRACT.md).

## 1. One language, many human languages

A developer should be able to learn and use Sütlaç in their own language without giving up interoperability, memory safety, native compilation or deterministic builds. The goal is not a separate programming language for each country.

Separate four independent dimensions:

| Dimension | Meaning | Proposed initial setting |
|---|---|---|
| Source syntax family | Grammar style (Sütlaç, future Python-like, C++-like, etc.) | Existing Sütlaç/Evolution grammar |
| Source keyword locale | Local spellings of reserved tokens | English; Turkish opt-in |
| Tool display locale | Diagnostics, help, IDE and reports | English fallback; Turkish opt-in |
| Program data locale | User-facing strings, number/date formatting, collation | Explicit application policy |

Changing display locale must never change parsing, types, integer semantics, emitted code or application output. Localizing source tokens must not be confused with native interop or Kazan semantic translation.

## 2. Preserve the existing foundation

At the inspected base commit `652ef5c634be0abb3f058e78738c15f501f5a64a`, the documented v0 frontend uses UTF-8 source, ASCII identifiers, structural newlines, explicit function types and Rust code generation. Existing `.evo` files and the English token vocabulary must remain valid without migration. The proposed `.stc` extension and CLI name are still future branding/compatibility work.

Do not implement multilingual syntax by creating separate parsers, rewriting source with regular expressions, translating via AI or forking semantic lowering. Hamur is the proposed frontend owner; Fırın owns compilation and stable diagnostics. Pirinç keeps canonical API identities. Mutfak owns editing projections. Elek validates equivalence; Terazi measures costs.

```mermaid
flowchart TD
  A[UTF-8 source + pinned syntax and locale] --> B[Hamur: lexer and token mapping]
  P[Versioned locale data] --> B
  B --> C[Canonical token kinds + original spans]
  C --> D[Existing parser / AST]
  D --> E[Semantic lowering and ownership checks]
  E --> F[Firin: Rust backend and native executable]
  C --> G[Formatter / LSP / diagnostics]
  D --> G
  G --> H[Localized developer view]
```

Future typed IR can replace or extend the existing lowering under the usual acceptance rules, not as a prerequisite for the initial localization experiment.

## 3. Proposed source contract

- Select one syntax family and one keyword locale per module, explicitly in versioned project configuration or future source metadata. Precedence: explicit module declaration, project default, English compatibility fallback.
- Build overrides must not silently reinterpret committed source. The project lock records source locale and language/locale-data version. Unsupported or conflicting settings fail closed.
- Keyword matching is exact and case-sensitive, after a complete identifier-like token is scanned. No host locale case folding, prefix replacement or guessing from natural-language text.
- Map localized spellings to existing token kinds. Preserve original UTF-8 byte spans and lexemes for diagnostics and formatting.
- Only the active locale's keywords are reserved in that module. Existing contextual constructs (shared/share/dup, seq/append/lookup/as, arena/handle/insert/remove and later contextual constructs) remain contextual; localization requires explicit collision and grammar tests.
- Do not translate comments, strings, identifiers, import paths, external ABI symbols or numeric literals implicitly. Structural punctuation, decimal notation, operators, newline behavior and types retain their canonical semantics.
- First experiment: existing grammar + translated reserved tokens with ASCII user identifiers. Full Unicode identifiers are a separately gated feature. No new grammar or borrow-checking exception is needed.

### Illustrative equivalence (not current compiler syntax)

English compatibility example:

```text
fn add(a int, b int) int
    return a + b
end

print add(10, 20)
```

Turkish keyword locale proposal, same identifier names for a controlled comparison:

```text
fonksiyon add(a tamsayi, b tamsayi) tamsayi
    döndür a + b
son

yaz add(10, 20)
```

Japanese and Spanish are later locale candidates; e.g. `関数` / `función` are illustrative spellings, not frozen vocabulary. Source may retain spaces and punctuation required by the common grammar. All equivalent examples must output 30 and preserve identical static types and ownership behavior.

## 4. Locale packs

Proposed declarative package contents (format to be reviewed):

```toml
schema = 1
locale = "tr"
syntax = "sutlac-v0"
# Exact grammar revision and Unicode data version must also be pinned.

[keywords]
fn = "fonksiyon"
return = "döndür"
end = "son"
print = "yaz"
int = "tamsayi"
```

This is an excerpt, not a complete installable pack. Each pack must cover the supported token inventory or explicitly declare unsupported features; missing required mappings fail validation rather than silently mixing grammars. Validate normalized spellings, unique reverse mappings, identifier boundaries, contextual-token collisions, compatibility, resource bounds and content hash. Catalog text is inert data, never executable code or a build hook. Official packs should be reviewed, versioned, bundled or installed by explicit consent, with offline builds and lockfile integrity. Community packs require the same conformance tests before being labeled supported.

Locale tags should follow BCP 47 conventions (e.g. tr, en, es, pt-BR, zh-Hans, ar). Locale aliases and fallback chains are explicit and acyclic. Diagnostic fallback is allowed; fallback during source parsing is not.

## 5. Unicode and source security

Use [UAX #31](https://www.unicode.org/reports/tr31/) as the identifier-profile reference, [UAX #15](https://www.unicode.org/reports/tr15/) for normalization and [UTS #39](https://www.unicode.org/reports/tr39/) for confusable/mixed-script checks. Choose and pin a Unicode version before implementation. These references do not imply conformance today.

Proposed policy for the separate Unicode-identifier experiment:

- Strict UTF-8 decoding; malformed sequences, forbidden controls and invalid identifiers receive bounded diagnostics.
- NFC-normalized identifiers with a documented XID_Start/XID_Continue-based profile including the existing underscore convention. Reject non-NFC identifiers with an explicit fix rather than silently merge symbols. Preserve string/comment bytes.
- Case-sensitive, locale-independent lookup: Turkish I, İ, ı, i remain distinct code points where permitted. No automatic transliteration or case conversion.
- Reject ambiguous normalized duplicates. Confusable skeletons are security diagnostics, never symbol identity. Reject collisions with reserved words and conflicting in-scope symbols in strict mode; audit mixed scripts without categorically banning legitimate Japanese or other writing systems.
- Reject raw bidirectional formatting and invisible identifier controls in executable source; raw bidi controls in comments/strings need a documented reject-or-escape policy. Right-to-left scripts themselves are not forbidden. IDE should visibly expose suspicious characters; escaped literal data retains intended application semantics.
- Preserve original byte offsets and map editor positions explicitly (including UTF-16 LSP coordinates where negotiated). Test combining marks, emoji in strings, CRLF, astral characters and tabs.
- Use deterministic collision-free canonical backend mangling with namespace boundaries; never inject user spelling into generated Rust syntax or rewrite external ABI symbols. Protect Windows/Linux/macOS path and case-normalization boundaries separately.

## 6. Cross-language collaboration

Keep a single checked-in source of truth per file. Different keyword locales may coexist across modules once module metadata/import resolution is proven. APIs bind through canonical symbol identities, not translated spellings.

Mutfak may eventually display a file with English/Turkish/Japanese keywords on demand while preserving comments, formatting, literals, identifiers and binding identity. A lossless projection must have source maps and round-trip tests. Identifier aliases or translated documentation are optional metadata, never automatic renames. Unrepresentable projections are rejected with a clear diagnostic. Merge conflicts are resolved against canonical source; a locale switch must not reformat the repository by default.

Proposed CLI (future only):

```text
sutlac check --lang tr
sutlac build --lang en
sutlac locale list
sutlac fmt --to-locale tr --output preview.stc
```

Here --lang controls diagnostic/help display, not source semantics. Source conversion is a distinct explicit command/mode. By default a conversion preview writes only the explicitly selected output path and never overwrites the original.

## 7. Full developer localization

- Stable diagnostic IDs, typed structured arguments and original spans; translated message templates are display-only. JSON output retains machine-readable IDs and data regardless of display locale.
- Missing translations fall back to English without changing exit codes. Validate placeholder sets and message catalog versions; escape untrusted source text in terminals and IDEs.
- Localize LSP hovers, completion descriptions, documentation, Kaşık package reports, Kazan migration reports, Usta explanations and debugger UI independently from source syntax.
- Library and dependency names, package coordinates, external API names and ABI remain canonical. Optional local documentation and aliases cannot silently change dependency resolution.
- Usta may suggest translations or explain code but deterministic tooling owns token mapping and validation. No network/AI dependency for compiling a localized source file.

## 8. Acceptance matrix

All gates below are proposed, not executed.

| ID | Required evidence |
|---|---|
| ML-01 | Existing English v0 lexer/parser/formatter/lowering and benchmark fixtures pass unchanged. |
| ML-02 | Paired EN/TR programs map to equivalent canonical tokens/AST (ignoring spans), semantics and generated Rust, with original source spans intact. |
| ML-03 | All currently supported reserved/contextual tokens have coverage, including lookalikes, prefix collisions, strings/comments and mixed-locale rejection. |
| ML-04 | Invalid UTF-8, normalization, confusables, bidi controls, identifier duplicates, path collisions and bounded error recovery have positive/negative tests. |
| ML-05 | Locale pack schema validation, hash/version pinning, duplicate maps, unsupported locales, offline reproducibility and malicious catalog inputs are tested. |
| ML-06 | Formatting is idempotent; locale conversion preserves semantic identity and round trips losslessly within declared scope. |
| ML-07 | Same runtime output/exit behavior, no hidden allocation/clone/dispatch/runtime and native Rust parity under the existing performance contract. |
| ML-08 | Diagnostics have matching IDs/spans/exit codes in both locales; JSON is locale-neutral. |
| ML-09 | Cross-platform CI on supported Windows/Linux/macOS; report exact SHA, toolchain, locale-pack version, Unicode version and fixture hashes. |
| ML-10 | Mixed-module symbol resolution, LSP coordinates, RTL display, external ABI and package identities tested before enabling those features. |

Terazi should separately report frontend time, peak memory, binary size and runtime parity; Unicode table cost belongs in compiler/tooling unless explicitly linked by application code. Record EN vs TR code generation, and compare both with equivalent Rust under the existing benchmark discipline. AI-token efficiency is an empirical question per tokenizer and task, not a promised saving.

## 9. Staged development and next action

1. ML0: review this proposal; inventory exact lexer token kinds, contextual parser sites, formatter and span APIs without changing implementation.
2. ML1: English compatibility + Turkish reserved-keyword prototype behind explicit opt-in; paired conformance fixtures, no Unicode user identifier expansion yet.
3. ML2: separately review Unicode identifier profile and security; deterministic backend naming and negative tests.
4. ML3: diagnostic catalogs and formatter projection; CLI source/display locale separation.
5. ML4: additional audited packs (Spanish, German, French, then Japanese, Chinese, Korean, Arabic and other community-supported locales); script-specific tests and RTL tooling before declaring support.
6. ML5: module mixing, Mutfak/LSP round trips, Kaşık/Kazan/Usta localization and broader adoption.

Do not claim a supported locale until its published acceptance matrix is green. No promised support for every natural language at once. English remains the proposed compatibility default; Turkish is the first additional locale candidate. The vocabulary, exact metadata format, Unicode version and rollout require review and tests.

This research lane does not supersede active Weak storage, benchmark provenance, or other P0 work. No changes to the implemented spec, active continuation pointer, source code, workflow or runtime contract are part of this proposal.
