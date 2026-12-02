# Expose explicitly supplied current-work references in the existing advisory run summary

status: checked
primary_invariant: Explicit schema8 execution snapshots expose only source-bound declared current-work references and observations; they never establish full history, causal links or execution authority, and legacy resource/model/OMP behavior remains unchanged.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual existing root summarize-agent-run CLI on the accepted494 schema8 snapshot exited1 with empty stdout and unsupported schema version:8; source bytes remained unchanged. Its version6-only parser is the exact missing entrypoint. Retained private capture4521b9afb6daa3336bd31d98bdfc5039800872618e45068f162c7e4723142360 records the observation.","kind":"existing_mechanism"}
  - {"evidence":"The existing bounded projection contains an empty embedded events carrier, journal event_count48, fixed current_work reference slots with sequence/event/target digests, and counts7 reviews/4 corrections. Existing root wrapper delegates to the sole delivered summary; resource_summary CLI fixtures and all supported Copier lanes are already registered.","kind":"existing_mechanism"}
completion_conditions:
  - Schema8 reports source/genesis identity, declared journal event count, per-run counts and all current_work reference slots, including interrupted-correction start/disposition. Sequence-ordered retained references carry JSON positions and event/target digests, with nulls and differing targets preserved; this is not complete history.
  - Schema8 stays declared_only; journal/receipt verification, causal attribution and authority remain unobserved. Emit no evidence bodies or private reference paths; follow none. Manifest correspondence uses exact supplied-byte digest only. Malformed/conflicting metadata rejects without stdout; legacy schema6/resource/model/OMP behavior and all limits stay unchanged.
  - Actual root, genuine fresh and every supported updated installed CLI exposes equivalent reference/count/unknown/privacy behavior through the existing summary entrypoint. Preserve project-owned product, configuration, policy, plan history and validation.
completion_witness_map:
  - {"condition_sha256":"sha256:e694787c3752a0790f29097307bf0f56203a21cc1c9a3e741391549855a222ce","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:2595f4f6f91a4799935e60c2a19cf9ca7641d3bd263b6fcca6738d8af54f2a5b","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:8f8aa0c3665f5396c50291f6fc490fe3895594472fbfd6dca5c1e518d0ea22d7","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - template/.project-agent-workflow/scripts/summarize-agent-run.py
  - tests/hooks/resource_summary.py
  - tests/copier-update.sh
  - docs/agent/SPEC_AGENT_LOGGING.md
  - template/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/delegation-policy.json
  - docs/agent/spec-index.yaml
  - scripts/create-root-plan.py
  - scripts/summarize-agent-run.py
  - scripts/plan-execution-state.py
  - scripts/check-copier-template.py
  - scripts/project_workflow/copier_inventory.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - references/validation.md
  - docs/plan/checked/2026/10/16-31/494-describe-paired-elapsed-quartiles.md
required_specs:
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-hooks.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The existing root and delivered summary accepts explicit schema8 snapshots and exposes source-bound declared retained current-work references and counts in JSON/text, preserving unknowns, holds, privacy, legacy schema6/resource/model/OMP behavior and all bounds without granting verification or execution authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:466db8b36962f35ccc952503203a70805d1ea9c1a54b112a7d2589283bca9033","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
integration_gates:
  - Actual494 product7308990277e41ec9d25dc6bca2cd2da698764058 and local publication99610ba56967b0268629ec55923e9878020f750c are accepted with exact task checkout/branch absent; Issue15 has only its proven quartile child checked. Use checked authoring and normal publication before implementing this plan.
  - Issue31 remains open. No current-work projection alone proves journal integrity, complete chronology, causal review/correction attribution or reduced maintenance burden; preserve every broader remaining requirement.
checked_summary_ja: 既存の集計に現在作業の参照を表示する

## Decisions

- Tier1, exactly one acceptance item and one advisory source-reference invariant. Retain necessity-1 accepted494 ancestry, canonical reviewer registry, every unresolved old finding and unknown historical consumption. Do not reopen stopped execution478 or any other stopped run.
- Extend only the existing positional execution-state input and delivered summary implementation for schema8; retain schema6 unchanged. Read only explicit files and never replay or auto-open the journal, policy, receipt or referenced artifacts. No new command, model call, state writer or controller dependency.
- Expose a fixed allowlist of schema8 current_work counters and reference metadata, including nested interrupted-correction start/disposition. Preserve null slots and exact target distinctions; show sequence order as retained-reference order, never a full chronology. Journal event_count is declared metadata, not an embedded event count.
- All schema8 output is declared_only, with journal verification and causal correspondence not_observed and no allowed-next-action derivation. Show source byte digest, genesis, JSON positions, event/target and available review severity/manifest digest only; never emit evidence bodies, command/cause/strategy or journal/receipt/reference paths.
- An optional supplied run manifest matches a reference only when its exact input bytes hash to the reference manifest_digest. The match proves bytes only, not that a review, source/session attribution or authority was verified. No OMP name/time matching.
- Keep legacy schema6 output bytes, model/resource/duration semantics, OMP-only output and every finite/input/output bound. Reject malformed metadata and conflicting supplied snapshots rather than inventing zero or success. Do not infer total history or all-run consumption from per-run projection counts.
- Use existing consumer-visible CLI tests and actual fresh/all supported Copier update scenarios. Parent owns initial smoke, mirrored logging contract/changelog, final-target independent review, unchanged focused/full suites, actual descendant commit/acceptance, lifecycle, normal local publication/retirement and evidence-scoped Issue update. No push, PR, runtime/provider/account/payment or controller-adoption change.

## Tasks

- [x] Extend existing execution-state summary parsing and JSON/text presentation with the bounded declared schema8 current-work view.
- [x] Add meaningful malformed/unresolved/different-target/private/correspondence CLI regressions and actual fresh/all supported installed scenarios; preserve legacy output.
- [x] Exercise the changed actual CLI on accepted and inert counterexample inputs, then mirror the logging contract and changelog.
- [x] Obtain exact-final-target independent clearing review and every unchanged declared focused/full witness; commit and accept only that product.
- [x] Complete/archive and normally publish/retire the exact task, synchronize only proven Issue evidence and select the next reachable requirement.

## Validation Notes

- Unnumbered parent audit sha256:ecf43bb1a64fc75a13f14d59bce4c603d364077a4ad0c69c5d0b5ef6a5620b9f and actual failing-before evidence stay outside numbered plans under issue31-projection-connection-20261025. They are feasibility observations, not validation or acceptance.
- The retained before output was initially interpreted by a parent assertion as classification failure. Actual stderr proves classification succeeded and the schema6-only parser rejected schema8. Preserve the original capture and corrected interpretation; no failing operation was rerun to confirm it.
- Current-work was restored through the adopted existing CLI after publication494. Its empty events carrier must never erase the declared48 journal events. No private source log was scanned; no model, provider or external service operation is needed for this observation feature.
- Full timeline/causal/effect requirements remain on Issue31. Exact-byte manifest correspondence does not verify a receipt or correlate OMP sessions; formal workflow state and next permitted action remain exclusively with the adopted controller.
- Checked authoring input586d7005c29533e29698a6ed24a99c3d389cfe66a7fc562a491aa303d044ccf5 names exactly six product paths and two focused commands. Current optional scope candidates include the unchanged root wrapper and existing inventories; those suggestions grant no edit authority. Existing registrations already carry the delivered summary and logging specification; actual installed witnesses remain required.
- Original authoring lint exited1, outputd10bd71eebe8e7b733a1881d0061c5e22759dfe784561766ef724f2bf597edcd. Parent recorded diagnosis_required before repair, retained the full failed prefix, and obtained independent source diagnosis02ae4e8027957855d08616907d0c617011191a2984a48eab7f3f37bcf94d6a4a confirming the capture parent's inherited077 umask changed the public-input fixture. No product/test/policy or authored requirement was altered. A fresh capture removes only that override and preserves explicit0700/0600 output modes; ambient0002 remains the invoking context. The original rejection consumer then passed, including its unchanged0644/input-byte assertions.
- Fresh authoring capture18e1a1ea8db5cfce2650c1a3c0b4c6b0b679cb56faaf5b054cd91bacdde7980f ran both original commands from the beginning in this exact task's own locked environment: scripts/lint-project-workflow.sh output877135018f2397ace5e68049e1401bc7359e8558a5b5f15652d893b7e353e9b2 and tests/smoke.sh output9eda3806caf7b42e4e6424b34ebd3e78e6a904a33a7cdc1621c77341145b6967, both exit0. Parent verified command order, complete output bytes and unchanged plan/index/input. These are authoring prerequisites only; scoped authoring commit, normal local publication/retirement and separate product admission must occur before implementation.
- Actual new root/shared CLI regressions failed before implementation on unsupported schema8, then passed. Initial changed-code smoke9bfa4909460916cda1bce8b5809782a13a7ff408ed326247b728b32682c7c6a1 exposed the canonical empty-string route target; parent inspected the producer, retained that failure and corrected only the observation parser and inert fixture. No null or malformed target is converted to a digest or authority.
- Actual accepted494 input now yields48 declared journal events,7 per-run reviews and4 completed corrections without source mutation; combined manifest output52b86ffe12a14232ce40e394dfb07e3b673a4e719da6a76d24a8bc97072a36a0 matches its explicitly selected retired manifest by exact bytes only. Default textd5fb7924ed2cd5a8d93a537aa4017909b0534757743f7c313fbf68808aef6c6d also preserves declared-only provenance and retained pointers. Legacy6 JSON/text remain byte-identical to captured before outputs; actual OMP composition7ebff45382c2cd55d53949451179e6277978eca745e7f691b6e44e8277ad45ac preserves its old view and leaves causal attribution unobserved.
- Selected early report388d54187015a56c7c162f8e5b4096ea2bc22b8be86c6e4f7788faad4679a93c passed all eight existing diagnostics, including root policy, automatic template alignment, actual Copier consumer execution, syntax and Python lint. These results retain uncovered correspondence and are not declared focused/full validation receipts. Exact-target independent review, both original focused commands and unchanged lint/smoke remain required before committed acceptance.
- Initial native review retained one Medium finding: duplicate and noncanonical review-severity lists were accepted. Actual JSON/text regressions failed before correction, then passed after enforcing the producer's unique High/Medium/Low order. One same-genesis correction and both reviews remain recorded; no history or consumption was reset.
- Final-target independent review returned none for sha256:9c7edca1e9152d99a57c26e00e92ac689ef55b129787c018abbf46167f780631. Parent admitted its runtime-bound receipt through the canonical reviewer registry before formal validation. Helpers were read-only native independent reviewers; write_scope was empty and parent retained final acceptance.
- Focused capture sha256:5cd10fb30d23dadcedb7e38236615c9e22df7aef802a52be05a13cdb05f53c8d ran both original commands, exit0: hook251 and actual Copier root/fresh plus all seven supported update lanes. Parent verified complete output digests, command order, genesis and final target before admission.
- Authoritative capture sha256:b4cd402bdf36760a71cf72be782962b02d5ef5abb1dd7a466c765b0af88e662f ran unchanged scripts/lint-project-workflow.sh and tests/smoke.sh in this task's own locked environment, both exit0. Complete output digests were 4ffc655ea4a909ac0be1ece21e5436a83c4200084a03784d760403d57c3b0771 and 5ca99e3df81158c6e0c84c37dacaeeba6e0740efe534322ed825c596bf704717. The lint reported665 tests and85 lifecycle tests, all successful.
- Parent committed only the six reviewed product paths as 3a9dc086693c7a88125b6decb3f8f35c9f8f1376 and canonically accepted that actual descendant under event342625eade16f6e6e21651696219b0395f8069e53b154be915d2fd9c9891d545. Source-byte correspondence, explicit snapshot observations and unchanged legacy behavior are covered; complete event chronology, causal attribution and comparative maintenance benefit remain unproved.
- Reviewed local feedback was prepared only as an ignored draft through scripts/template-feedback.py, report validation-capture-inherited-permissions, checked digest3a2f4745cfe41006d05d9a2efddaafaf5bb7a57c1a86b2f6635d71f936e01e9b. Template revision and attribution remain unknown; no tracked feedback record or policy change was made.
- All checked markers are unpublished lifecycle-transaction bookkeeping until ordinary completion/archive, exact local source-branch publication and task checkout/branch retirement are observed. The parent must then read back any evidence-scoped Issue update and select the next unmet requirement. No code push, link change, full-Issue completion, causal claim or additional authority is authorized or claimed.
