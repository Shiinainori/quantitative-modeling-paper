# Literature Verification

## Non-Negotiable Rule

A reference is not a text string. It is a claim that a specific publication
exists. Never produce a bibliography entry from memory, pattern completion, or a
guess based on the author-topic-year style.

## Allowed Evidence

Accept a bibliographic record only when at least one of these is present:

- a live response from a trusted scholarly provider;
- a DOI resolved through Crossref, DataCite, or another authoritative registration
  agency;
- an arXiv identifier resolved through the arXiv API;
- an imported publisher/registry export whose raw file and hash are retained.

Search snippets, an author name, a remembered title, and a language model's
confidence are not evidence.

## Zero-Memory Citation Gate

Use this sequence for every citation:

1. formulate a search query from the concept actually needed in the sentence;
2. run `literature_gate.py search` or `doi` and retain the raw provider response;
3. match title, authors, year, venue, and DOI/identifier against the final item;
4. let the audit resolve the same record online and check title similarity;
5. record the locator (page, section, table, equation, or dataset field) that
   supports the manuscript claim;
6. cite only after the bibliography key, ledger record, raw evidence hash, and
   supported claim all agree.

Existence verification is necessary but not sufficient. A real paper cited for a
claim it does not support is still a citation error. If the full text cannot be
inspected, narrow the sentence to what the abstract or metadata actually supports
and state the limitation, or omit the citation.

Never “repair” a failed literature gate by changing the citation format or
inventing a plausible DOI. An unresolved source blocks the final literature
claim.

## Citation-Claim Ledger

Existence and rhetorical support are separate checks. Create
`references/CITATION_CLAIMS.jsonl` with one row per cited claim:

```json
{"claim_id":"C1","citation_key":"author2024","claim_text":"exact sentence fragment used in the paper","locator":"abstract, Section 2.1, Table 3, or dataset field","source_scope":"metadata|abstract|full-text|dataset","support_note":"what the inspected material supports and what it does not support","status":"supported|supported_metadata_only"}
```

- `claim_text` must occur in the manuscript sources after whitespace is removed.
- `locator` must identify the page/section/table/equation/dataset field checked.
- Use `metadata` or `abstract` scope only when the manuscript sentence is narrowed
  to what that metadata actually establishes.
- Every cited key needs at least one claim row.
- A real paper used for an unrelated sentence still fails the gate.

## Workflow

### 1. Search

```text
literature_gate.py search "<topic or title>" --ledger references/literature.jsonl
```

The tool stores selected provider metadata and the raw response under
`references/raw/`, including query, provider, timestamp, provider id, and hashes.

### 2. Resolve an identifier

```text
literature_gate.py doi "10.xxxx/xxxxx" --ledger references/literature.jsonl
```

Prefer DOI resolution when the user already has a DOI. Do not guess a DOI.

### 3. Inspect support

Read the abstract or legitimate accessible source text. Confirm that the source:

- is the kind of publication claimed;
- supports the sentence at the cited location;
- is not a different work with a similar title;
- has the correct year, venue, and authors when those are stated.

Existence is necessary but not sufficient. A real but irrelevant citation is
still a citation defect.

### 4. Build BibTeX

Use metadata from the provider record. Keep the entry key stable and descriptive.
Do not manually "enhance" volume, issue, pages, DOI, or URL unless the provider
or publisher record supplies that value.

### 5. Audit

```text
literature_gate.py audit \
  --ledger references/literature.jsonl \
  --claims references/CITATION_CLAIMS.jsonl \
  --bib paper/references.bib \
  --paper paper \
  --online required \
  --strict
```

Strict mode fails when:

- a bibliography entry has no matching provider record;
- a cited key is missing from the bibliography;
- a bibliography key is never cited;
- the ledger's raw response is missing or its hash changed;
- a DOI or provider record cannot be refreshed online;
- the refreshed title does not match the bibliography;
- an unresolved or placeholder reference remains.
- a cited key has no claim row;
- a claim text cannot be found in the manuscript sources;
- a claim lacks a locator, support note, valid scope, or supported status.

Offline mode may be used during drafting with a previously verified ledger, but
it cannot certify final submission readiness.

## Chinese and Non-DOI Sources

Many legitimate Chinese books and journal articles have no DOI. Do not fabricate
one and do not automatically discard them. Obtain an authoritative export from a
publisher, library, CNKI/Wanfang/VIP export, ISBN record, or official catalog.
Resolve books by ISBN when possible; resolve journals by a stable database or
publisher record.

If a source cannot be authoritatively resolved, do not cite it in the final paper.
Rewrite the sentence so it does not require the citation, or state that the point
is the paper's own derivation.

## Failure Semantics

- `not_found`: provider/identifier explicitly reports no record.
- `unavailable`: network or provider is unavailable; not a pass.
- `metadata_mismatch`: a record exists but does not match title/author/year.
- `unverified_ledger`: ledger entry lacks raw evidence or a trusted provider.

Only resolved, matched records may enter the final bibliography.

## Zero-Citation Papers

A paper may legitimately make no external publication claim. In that case run
the workspace check with `--allow-no-literature` and record the literature gate
as `not_applicable`, not as `passed`. The empty audit remains visible because it
did not verify anything.

The override is only a declaration about the absence of citation keys. If any
`\cite` command appears, the paper must still provide BibTeX, verified ledger
records, claim rows, and a passing strict audit. The override never waives a
cited source.

## Why This Prevents Ghost References

The model is forced to perform a lookup before using a source. The lookup leaves
a provider id and raw response. The final audit independently compares every
BibTeX entry with that evidence and refreshes the identifier when strict mode is
used. If the tool cannot establish existence, the result is "unresolved", never
"probably real".

## Optional Future Expansion (Not a Default Gate)

The 0.7.1 controls already separate provider-resolved existence from the
citation-claim ledger and require a locator, source scope, and support note for
each cited key. Those controls remain the default for the integrated workflow.

A possible later, opt-in enhancement could add finer support states such as
`supported`, `weak_support`, `not_supported`, and `unverified` per extracted
claim fragment, forcing a pass only when a core claim has an exact source
locator. This is a design option, not a new default requirement. It must not be
reported as implemented unless a dedicated schema, validator, tests, and a
user-confirmed threshold/policy are added later. It also does not replace the
existing zero-memory, strict-online, citation-claim gate.
