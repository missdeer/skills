---
name: dual-channels-reverse-engineer
description: "Reverse engineer compiled binaries through two complementary channels — zword (fast scout: inventory, strings, selectors, xrefs, provenance-tagged evidence, seconds-scale indexing) and IDA Pro driven by ida-cli (microscope: Hex-Rays deep reads, persistent database annotations, patches, debugger). Use when the task needs both engines: triage before deep reading, writing zword evidence into the IDB as comments, seeding IDA names from a zword inventory (metadata-poor binaries only), version-to-version diffs, or cross-validating findings between engines. Check reachability first (zword MCP mounted; ida-cli broker up); when one engine already answers the question, prefer whichever single-engine skill is installed for the job (zword, ida-cli, REA) instead of paying broker+GUI setup. Not for source-repository architecture analysis."
metadata:
  version: "9"
---

# Dual-channel reverse engineering

Two engines, one discipline: **zword picks the targets and supplies provenance; IDA does the
deep read and keeps the human annotation asset.** The numbers below are calibration from one
measured run on macOS arm64e system binaries (per-run logs live with the analysed repo,
not here):

- zword index build: ~0.1–2 s per binary, zero setup, unattended.
- IDA loads an existing database in 2–4 s; a cold analysis costs minutes (one-time).
- Naming hand-off zword→IDA on metadata-rich binaries: **≈ 0 new names** — of 479 zword
  ObjC-metadata names, 466 sit at function heads and all 466 already agreed in IDA (214 exact
  + 252 `_`-prefix convention); the other 13 are non-head msgSend stubs. Both tools read the
  same ObjC metadata tables (Swift parity inferred from the shared-tables design, not
  separately measured). Expect payoff only on metadata-poor (pure C) binaries — untested.
- Real, repeated payoff: triage division of labour, evidence persistence into the IDB,
  cross-engine agreement as a correctness signal.

## Bundled references (`references/`, snapshots 2026-12-23)

Pinned sources for the few behavioural contracts this skill states about the IDA side
(where a rename lands, which comment slot a write touches, query pagination defaults).
Per-run logs are deliberately **not** bundled; they live with the repo that produced them.

- `api_modify.py`, `api_core.py` — ida-cli 0.3 plugin sources
  (`…/ida-cli/internal/plugin/assets/ida_mcp/`).
- `ida_name.py`, `ida_funcs.py` — IDA 9.3 python stubs
  (`D:/IDAPro9.3/ida93/portable_win/python/`).

## Readiness (check, don't assume)

`o2ctl` and the eval tool proxy below are o2/omp-host specifics. In other MCP hosts, call the
zword server's tools natively (tool names per the host's own tool list — see Channel A).

```sh
o2ctl mcp status zword        # zword connected? lists tool names mcp__zword_*
```

The IDA side is fully owned by the `ida-cli` skill: broker health (`status` / `doctor`), the
supervised `serve` launch, opening a target, and instance discovery all live there — run them
per that skill. Record which broker service and instance IDs **this run** started; Closeout
touches only those.

## Channel A — zword playbook

In o2/omp eval, MCP tools surface as **`tool.mcp__zword_<tool>`** and every reply arrives
wrapped as `{"text": "<json>"}`. In other hosts the same server tools are callable natively
under host-specific names (o2 uses `mcp__zword_*`; other hosts may double-underscore or
server-qualify — confirm via the host's tool list), possibly without the envelope.
Observed o2 failure modes: bare `zword` / `mcp-zword` / tool-name-only →
`Unknown tool from js runtime`; `tool.defined()`
returns `[]` yet `getattr` proxies anything — trust `o2ctl mcp status zword` for real names.

```python
# o2/omp eval runtime
r = await tool.mcp__zword_list_functions({"path": p, "limit": 256, "budget_ms": 120000})
d = json.loads(r["text"])            # every reply arrives wrapped as {"text": "<json>"}
# status preparing|busy → repeat the SAME call after ~2 s (budget_ms was too small)
# status partial       → rows valid, coverage bounded; a missing row is NOT absence
```

- `path`: absolute Windows paths worked here (allow-path-open). If refused, copy under the
  server's import root or reuse a `binary_id` already in the store.
- Keep the `binary_id` from the first reply; later calls skip re-hashing/re-indexing.
- `metadata` kinds (exact list from the server): `summary, classes, class, categories,
  protocols, protocol, selectors, imp, senders, swift_types, swift_type, swift_protocols,
  swift_conformances, demangle`. `kind:"senders","name":"<selector>"` → who sends a selector
  (msgsend stubs + selector refs). `kind:"summary"` → ObjC/Swift section counts.
- Row-key schemas differ per tool — dump one row's keys before writing a loop:
  functions → `name`/`named_by`/`kind`; strings → `text`/`address`/`confidence`;
  selectors → `selector` (not `name`).
- `find_function` matches names exactly unless `"contains": true`; for an address use
  `function_at`, not `find_function`.
- Provenance is the point: `named_by` (observed tables) vs `name_inferred_from` +
  `name_confidence` (engine guesses); `partial_reasons` say what coverage is missing
  (e.g. `unreached_executable_bytes`). Quote them; never upgrade inferred to observed.
- Whole-binary bulk work: `start_sweep` → `sweep_job_status` (long-poll) → read pages while
  it runs *(catalog capability; unexercised)*. Single-function questions
  need no sweep.

## Channel B — IDA (delegated to the `ida-cli` skill)

Everything IDA-specific is the `ida-cli` skill's job: command shapes and tool groups,
per-tool semantics and options, [UNSAFE] consent gates, instance selection, error and exit
codes, and the measured environment notes in its `references/`. Load it and use it as the
reference; this skill keeps only the dual-channel contracts:

- Prefer safe tools over the consent-gated `py_eval` escape hatch whenever one covers the
  need — consent and escaping are real costs.
- Verify every write by reading back the same entity **and the slot the write reported**; a
  probe that reads a different slot or object proves nothing.
- Writes can land on a related target — a rename on the enclosing function, a comment on a
  chosen slot — so confirm the landing instead of assuming the request applied verbatim.
- Diff baselines must be taken at the level the writes land in (Bridge 3, N1), and any paged
  query must be paginated to exhaustion.
- Closeout touches only resources this run started, and confirms persistence through the
  database file, never through call status.

## Bridge 1 — triage → deep read (default workflow)

1. zword pass, no IDA open: `metadata kind:"summary"`, `kind:"classes"`,
   `search_strings` on domain keywords, `find_string` + `decompile_rows` for code sites,
   `xrefs`/`callers` for reachability. Seconds, unattended.
2. Write down the ~5% of functions that matter, with addresses and provenance.
3. Open IDA only for those and deep-read with the ida-cli skill's function-analysis tools.
4. Anything zword marks `partial` stays a bound, not a conclusion.

## Bridge 2 — evidence comments (cheap)

Push a zword finding into the IDB so later IDA sessions inherit its provenance — through
ida-cli's comment tooling, **appending rather than setting**: the setting variant replaces
the comments at the EA and the annotation history dies on save.

```sh
ida-cli modify append_comments --items '{"addr":"<head-ea>",
  "comment":"<finding>: <site> (zword evidence, bin <binary_id>, <version>)"}'
```

The appending tool reports which comment slot it wrote (scope options and the exact response
contract live in the ida-cli skill and its plugin notes); verify by reading that slot back —
a name probe verifies names, not comments. Reverse direction (IDA renames → zword
`annotate`) exists in the catalog but is **untested** here.

## Bridge 3 — naming pipeline (metadata-poor binaries only)

Exercised once on a metadata-rich stripped system binary (net new names ≈ 0). N1, N7 and the
collision guidance come from that run's false positives; the pure-C regime itself is
**untested**:

1. zword `list_functions`, paginate to exhaustion → inventory JSON
   (addr / name / named_by / kind / size). Split: observed names (`named_by` non-empty),
   import stubs, inferred names, unnamed.
2. IDA baseline at **Names()-level** — every global name at any EA, via whatever paged query
   the ida-cli skill offers, **paginated to exhaustion** (a default page silently
   misclassifies later names as rename targets). A head-only listing misses non-head stubs;
   a containing-function boolean does not establish head-ness.
3. Classify per EA and build the batch:
   - **N1** baseline must be Names()-level (every global name at any EA). Head-only listings
     produce false "unnamed" positives for non-head stubs (the measured run produced 13/13
     such artifacts).
   - **N2** adapt to IDA naming conventions before writing; check what the IDB already does
     for the same class of name.
   - **N3** rename only what IDA leaves unnamed; never overwrite an existing IDA name.
   - **N4** import stubs and ObjC/Swift metadata names are redundant hand-offs — skip.
   - **N5** inferred zword names (with `name_confidence`) go to comments, not renames.
   - **N6** chunks ≤ 200 items per rename batch call.
   - **N7** a rename can land on the enclosing function's head instead of the requested EA
     (ida-cli plugin notes) — target heads only; non-head candidates become comments (N5)
     or are skipped.
4. Dry-run first (the rename tool exposes it as a batch option — see the ida-cli skill).
   Per-item errors mean "inspect", never "unchanged": post-write steps can fail **after**
   the name is applied. Probe every target EA **and its enclosing function head**; a
   pre-existing name can make a rejection look like success. On a name collision, keep the
   existing holder and skip, or add your own disambiguating suffix; the tool's overwrite
   flag auto-suffixes — do not rely on it to protect names. Then recount named/unnamed
   heads.
5. Expected yield: ≈ 0 on metadata-rich binaries. On a fully stripped pure-C binary the
   observed-name pool may be nearly empty (N4 strips stubs/metadata, N5 demotes inferred
   names) — run step 1 first and let the counts decide whether the pipeline is worth running.
   State the expected yield in the report before starting, not after.

## Bridge 4 — cross-validation

Cheap correctness habits when both engines are open:

- Reconcile 2–3 EAs across engines (name + extent). Agreement is a strong sanity signal for
  base/slice alignment — on universal binaries with shared layouts it cannot prove slice
  identity; confirm via load commands/metadata when it matters. Disagreement means stop and
  find out why before trusting either side.
- Decompile one small function in both; the delta is a live quality map for the task at hand
  (Hex-Rays: typed signatures, resolved stubs, per-line EAs. zword: register-level names,
  explicit uncertainty markers).
- zword's `partial_reasons` vs IDA's silent autoanalysis: use zword to bound claims, IDA for
  the broader static xref set. zword explicitly records unresolved indirect calls; IDA does
  not announce its gaps — neither guarantees indirect/dispatch coverage, so absence stays
  bounded in both and individually resolved references still count.

## Decision table

| Task | Combination | Why |
|---|---|---|
| Unknown binary, fast overview | zword alone | no broker/GUI cost; seconds |
| Deep read of few complex functions | zword triage → IDA | Hex-Rays quality + focus |
| Long-lived annotated IDB, patches, debug | IDA alone (keep the database warm) | annotation asset lives there |
| Pure-C stripped binary needs names | Bridge 3, inventory-first | expected-payoff regime — untested; step-1 counts decide |
| Version diff (two releases of one component) | zword both versions of the component; IDA for annotated deep dives | two slices of one universal file are an architecture axis, not a version axis; strings/xrefs diff is cheap in zword *(diff flow unexercised)* |
| Claims must survive "absence ≠ proof" scrutiny | zword semantics + IDA xrefs | complementary coverage bounds |

## Cost model / when NOT to combine

Broker + GUI instance + plugin + instance selection ≈ 30 s of setup plus ongoing
coordination (instance selection, consent-gated tools, API drift). Stay single-tool when
one engine already answers the question; combine only when a bridge above is the actual goal.

## Closeout checklist

1. Close **only what this run started** (record instance IDs and the broker at open time);
   pre-existing user windows and a shared broker stay untouched. Saving and exiting are
   separate steps among the ida-cli skill's tools — saving does not exit, and
   save-without-exit leaves the GUI process and the database lock behind.
2. An agent-driven exit can surface as a broker disconnect error — trust the database
   file's mtime over the call status.
3. Stop the broker only if this run started it (o2 host: `o2ctl services stop
   <broker-service>`); then confirm it is unreachable.
4. Check for leftover IDA/CLI processes with the host's process lister.
5. zword store keeps indexes/pins across sessions — nothing to close; record `binary_id`s in
   the notes so the next session skips re-import.
