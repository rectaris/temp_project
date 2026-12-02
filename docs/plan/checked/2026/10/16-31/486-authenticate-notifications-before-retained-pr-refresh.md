# Authenticate signed notifications before existing advisory PR refresh

status: checked
primary_invariant: Only exact-byte authenticated notifications may enter the new receipt command; existing enrollment, filtering, advisory-only state and replay behavior stay unchanged and signing credentials never persist or reach children.
task_types:
  - template_workflow
  - planning_docs
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Existing request_event_refresh performs enrolled routing, source-author filtering and request_refresh under one private state lock. The current CLI has no authenticated receipt command; existing installed refresh helper already runs in fresh and all update lanes.","kind":"existing_mechanism"}
  - {"evidence":"Python standard-library hmac/hashlib support constant-time SHA256 authentication before JSON parsing. Existing read_input/open_directory/read_fd provide bounded no-follow reads; a signed envelope can be passed to the same filter without a second state store or collection path.","kind":"existing_mechanism"}
completion_conditions:
  - Verify one bounded exact-byte HMAC-SHA256 envelope covering event_type, request_id and event before state access. Read the shared key only from the fixed runtime environment variable, never arguments, files, output, retained state or child processes. Missing/malformed/incorrect signatures refuse without state effects.
  - Authenticated input reuses existing event filtering, enrolled target, ID replay, private lock and atomic storage; it never serves hints, collects, grants authority or changes ordinary commands. Corrupt JSON, contradictory routing, ignored authors, changed signed bytes and served replay preserve prior state.
  - Actual fresh and supported updated installed CLIs exercise valid signed receipt, tamper refusal and replay through delivered code, keeping existing project-owned preservation and mandatory validation. Local success is not GitHub provenance, automatic transport, deployment or Issue23 completion.
completion_witness_map:
  - {"condition_sha256":"sha256:d8b43e8ce41cb2d4920ea81b7f0579c60b3a5688afdb43f7099b3fd038f2e822","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:3213ebc04929f133a63c91b9d059bdd10d6f8254046372fdbc8d27ce63ff402c","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:7b08fca67df6a96d1b0f42591e456d1a227143b778d7f1cec8de1fe065053de9","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - scripts/project_workflow/pr_review_intake.py
  - template/.project-agent-workflow/scripts/pr_review_intake.py
  - tests/validation_tools/pr_review_intake.py
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - template/.project-agent-workflow/docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - scripts/pr-review-intake.py
  - template/.project-agent-workflow/scripts/pr-review-intake.py
  - tests/test-validation-tools.py
  - tests/copier-update.sh
  - tests/smoke.sh
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - references/validation.md
required_specs:
  - docs/agent/SPEC_PR_REVIEW_INTAKE.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Root and actual fresh/updated installed receipt commands verify the complete signed notification before state effects, reuse existing enrolled advisory filtering and durable replay, refuse tampering without replacing state, and never disclose keys, collect, execute or grant authority; transport deployment and GitHub provenance remain unclaimed.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:dc93399a5de4c9845f30d09408828b24cd26a30df4877df497e547a22aa8d2bb","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 署名付き通知を認証して既存のPR再取得要求へ渡す

## Decisions

- Implement receive-event-refresh for an exact signed JSON envelope containing event_type, request_id and event. The fixed runtime key is PR_REVIEW_INTAKE_SIGNING_KEY; accept only sha256=<64 lowercase hex> signature. HMAC authenticates key possession, not GitHub provenance, freshness or operational authority.
- Use existing private input read and verify raw bytes before decode or state lock creation. Refactor existing filter only to receive already decoded input optionally; preserve ordinary file input and every routing/author/replay check. No new state schema, server, workflow, queue, controller, registry, dependency or provider call.
- Use a runtime key of32 through4096 UTF-8 bytes, rejecting absence or invalid values with fixed diagnostics. Never echo or persist the key, signature, raw event or body; call no child or provider from receipt. Only synthetic keys in isolated examples; create no actual credentials or Secrets.
- Keep the six exact product paths, existing mirrored registrations and installed helper. Existing wildcard/inventory registration is inspected, not assumed to prove complete coverage. No validation-authority edits or catalog digest changes are needed for the PR intake spec.
- Use existing necessity-1 serial parent_direct admission inheriting accepted488, canonical reviewer registry, retained478 refusal and cumulative/unknown history. Independent exact-target review and unchanged focused/full own-environment checks remain required.
- Default completion is managed local dev publication with exact task checkout/branch removal. No push, PR, merge, release, secret/account/permission/payment change, live transport activation or unsupported whole-Issue claim.

## Tasks

- [x] Implement bounded authenticated receipt and reuse existing event selection without weakening ordinary commands or safety.
- [x] Extend consumer-visible signature, tamper, routing, replay and installed fresh/update behavior.
- [x] Exercise actual CLI normal/refused paths, then update mirrored specification and changelog.
- [x] Obtain independent exact-target clearance and every declared focused/full witness, accept only the reviewed commit, complete/archive and managed-publish locally.

## Validation Notes

- Current-work restores accepted488 and select_next_authorized_requirement. Retained478 remains non-runnable with original service refusal, High/Medium findings and unknown effects. Latest GitHub Issue23 body and empty comments were read through the exact authenticated/authorized gh context.
- This bounded implementation advances only authenticated local receipt. Automatic Actions delivery, aggregation/collection integration, single remote writer, repair/publication/CI/reply/recovery and real-PR deployment remain required; no unchecked whole criterion becomes checked.
- Checked authoring was published as c9665cecef9fd4655b9b0c5512b040bb81ea7fd1 before product preparation. The initial authoring lint exited1 because its tracked-file fixture copied the modified index but omitted the unstaged new plan; smoke did not run. Parent recorded diagnosis_required, retained the exact assertion excerpt with full raw failure output unavailable, and independently confirmed the source/index invariant through an Orca-supervised native change_reviewer with write_scope=[] before staging the exact plan/index snapshot. Unchanged authoring lint and smoke then both exited0; no product or old execution was reopened.
- Product admission inherited accepted488 and the canonical reviewer registry under necessity-1. The actual stock native route completed and its canonical route admission and execution gate passed before product edits. Source478 remains retained_non_runnable with its refusal, High/Medium findings, frozen candidate and unknown effects.
- Actual receipt CLI exercised valid pending hints, ID replay without replacement, signed-type/ID/event/whitespace tamper refusal and self-response exclusion. A genuine first review returned Medium for signing-key inheritance through ordinary collect; the actual parent-owned GET-only fixture reproduced child key presence and exit1 before the bounded correction, then no child key and a saved coherent observation at exit0 afterward.
- The second exact-target review reported Low for signed UTF16/32 acceptance. Actual signed UTF16 input recorded a hint before correction. StrictUTF8 parsing is now selected only by authenticated receipt; all six UTF16/32 forms with/without BOM refused without state/inode replacement afterward, while validUTF8, replay/tamper and collection credential isolation remained exercised. Both original findings and both correction events remain in the same execution.
- Third genuine native review returned REVIEW-VERDICT: none for the complete six-path target sha256:f322447c87c376b42d9b6acd59413bf1e8a1fab2d26f47159bca6c8dd3a87dbd. Main inspected the original output and admitted its receipt with inherited_turns=0 and review_round=3. Provider-resolved model identity remains unobserved; no formal review or ledger was replaced by helper claims.
- Both declared focused commands passed unchanged: python3 tests/test-validation-tools.py ran662 tests successfully; tests/copier-update.sh --require-copier passed actual fresh and supported updated installed receipt/tamper/replay and existing preservation scenarios. Earlier six-command diagnostic selection also passed, but is not substituted for these formal witnesses.
- Both declared authoritative commands passed unchanged in this task's own uv environment: scripts/lint-project-workflow.sh and tests/smoke.sh. Parent verified every captured output digest and admitted both exact-genesis/exact-target captures. The reviewed six-path product commit4731ce6f06ed63ce0b870f64bda267f03adc1d9d received canonical implementation_accepted; no declared test was removed, skipped or weakened.
- Parent-owned original review, correction, smoke and validation evidence is retained outside all checkouts under the issue23-authenticated-reception-486-20261025 execution directory. Native review manifests/transcripts/hooks remain in task-local .agent-logs for managed relocation. The main full-turn transcript was not ingested; the first failed authoring output remains excerpt-only. The observed template lesson is a local unpersisted draft, with revision and attribution unknown.
- The Orca source-diagnosis role completed and was normally released with closed_agent_terminal; its source evidence was advisory and parent-verified, not formal product clearance. No writable implementation helper, user-terminal takeover, account/provider/permission/payment change, code push, PR, merge, release, live notification deployment or product/public-URL change occurred.
- This task satisfies only the bounded local signed-receipt acceptance. The Issue23 automatic Actions delivery, aggregation/acquisition integration, remote single-writer, semantic repair, publication/CI/reply/recovery and real-PR criteria remain required. HMAC proves shared-key possession, not GitHub provenance or freshness. Final lifecycle edits remain provisional until the ordinary manager publishes the accepted tip to local dev and removes this exact task checkout and temporary branch.
