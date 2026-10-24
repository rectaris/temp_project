# Authenticate signed notifications before existing advisory PR refresh

status: in_progress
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

- [ ] Implement bounded authenticated receipt and reuse existing event selection without weakening ordinary commands or safety.
- [ ] Extend consumer-visible signature, tamper, routing, replay and installed fresh/update behavior.
- [ ] Exercise actual CLI normal/refused paths, then update mirrored specification and changelog.
- [ ] Obtain independent exact-target clearance and every declared focused/full witness, accept only the reviewed commit, complete/archive and managed-publish locally.

## Validation Notes

- Current-work restores accepted488 and select_next_authorized_requirement. Retained478 remains non-runnable with original service refusal, High/Medium findings and unknown effects. Latest GitHub Issue23 body and empty comments were read through the exact authenticated/authorized gh context.
- This bounded implementation advances only authenticated local receipt. Automatic Actions delivery, aggregation/collection integration, single remote writer, repair/publication/CI/reply/recovery and real-PR deployment remain required; no unchecked whole criterion becomes checked.
