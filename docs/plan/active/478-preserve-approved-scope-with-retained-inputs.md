# Preserve approved requirements through checked two-file scope additions

primary_invariant: A same-requirement scope addition preserves every approved requirement, safety condition, validation obligation, authority boundary and retained execution fact; no authoring or advisory artifact grants implementation, review, acceptance or adoption authority.
focused_validation:
  - python3 tests/test-validation-tools.py
completion_witness_map:
  - {"condition_sha256":"sha256:eb720f5c0454d90823c5abf4686dbb3ba70659f33013beb39f3bb8548b2b99de","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:d0187ad7e29f226c46bf7447ce0473df160fd6184febf4bb1d896e444163fc30","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f21942c84e0c5626cdea4ca8dd1ba86911b6e522dc6f8da77955930f0c450446","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:90ce04d5a1b4ef2ed5e1adc4874a0e5b71a26f5dd1c20faecf08d6cc33bb5c4a","witness":"python3 tests/test-validation-tools.py"}
validation_witness_map:
  - {"acceptance_sha256":"sha256:f7c76168a46c32683488c3a3048ea91cfac5090570c1be7d0c8c643a851f7a66","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:774c5b80e9e66ca1b5af1fd9b7746c9adb66ca557f7a0805a01e6295a7caf4a7","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:14176b2c9ca97277b0490702af187c9bbb9ad2b2d141d74706874e544ee2a370","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
status: in_progress
implementation_mode: parent_direct
replan_sources:
  - docs/plan/active/477-preserve-approved-scope-with-native-review-inputs.md
replan_contract: docs/plan/replanned/contracts/477-preserve-approved-scope-with-retained-inputs.json
successor_plans:
  - docs/plan/active/478-preserve-approved-scope-with-retained-inputs.md
inherited_acceptance_digests:
  - sha256:f7c76168a46c32683488c3a3048ea91cfac5090570c1be7d0c8c643a851f7a66
  - sha256:774c5b80e9e66ca1b5af1fd9b7746c9adb66ca557f7a0805a01e6295a7caf4a7
  - sha256:14176b2c9ca97277b0490702af187c9bbb9ad2b2d141d74706874e544ee2a370
integration_source_ids:
  - 477
write_scope:
  - scripts/project_workflow/plan_authoring.py
  - template/.project-agent-workflow/scripts/plan_authoring.py
  - template/.project-agent-workflow/scripts/create-plan.sh
  - tests/validation_tools/plan_authoring.py
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - template/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md
  - tests/smoke.sh
  - CHANGELOG.md
  - scripts/project_workflow/native_review_inputs.py
  - template/.project-agent-workflow/scripts/native_review_inputs.py
  - tests/fixtures/plan-authoring/revision-source.json
  - tests/fixtures/plan-authoring/revision-successor.json
task_types:
  - planning_docs
  - template_workflow
  - task_worktrees
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"The existing schema4 transaction and verifier accept a two-file addition and retain source acceptance. An offline checked-entry probe composed existing authoring.lifecycle_lock with unchanged reconstruction.execute, accepted the normal case and refused changed validation, requirements and scope loss.","kind":"existing_mechanism"}
  - {"evidence":"Existing checked authoring supplies requirement coverage, rendered witnesses and shared reservations. Existing schema4 promotion, retained-worktree publication and necessity-1 successor admission preserve dirty bytes and stopped history without changing the pinned controller or adopting another control version.","kind":"existing_mechanism"}
completion_conditions:
  - Checked revision inputs retain approved requirement text and ownership, acceptance, safety decisions, completion witnesses and mandatory validation while mapping newly necessary exact files to the same requirement.
  - Changed requirements, weakened validation, altered authority or protected content and stale source/input/head refuse before a plan transaction; proposals never grant product write or acceptance authority.
  - One-source one-successor schema4 reconstruction retains dirty bytes and history, and the accepted entry verifies the approval and contract from another managed checkout without prior conversation.
  - Root, generated and Copier-updated consumers expose equivalent checked revision and restoration behavior without weakening existing authoring, mandatory lint or smoke.
preservation_scope:
  - none
context_files:
  - references/orchestration.md
  - docs/agent/delegation-policy.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - A checked same-requirement scope addition preserves the original requirement text and mappings, every acceptance and safety condition, mandatory validation, owner reservation and original source bytes outside the declared revision while using only existing authoring, schema4, shared reservations and execution history.
  - Unapproved requirement deletion, validation relaxation, protected-content loss, external destination/permission/payment changes and stale or substituted inputs refuse without publishing a plan or granting code-write, review-clearance, acceptance or controller-adoption authority.
  - Root, generated and Copier-updated entrypoints provide equivalent checked revision and retained-contract verification; original input, source and owner-authorization references remain recoverable from another managed checkout without prior conversation, invented approval, erased history or new authority.
validation_witness_schema: 1
integration_gates:
  - Publish this checked active plan before implementation and admit it only after Plan447 is accepted, archived and locally published. Use serial parent-direct necessity-1 with the existing canonical reviewer registry and immutable adopted controller.
  - Before either named extra fixture file is created, establish its necessity for real consumer inputs, record scope_drift, keep the source canonically stopped and preserve the dirty product snapshot; create and publish a fully promoted schema4 successor through existing adopted authority. Do not shrink any source condition.
  - The successor owns final integration, exact-target independent review and unchanged focused/lint/smoke validation. No old successful capture, synthetic receipt or candidate control may clear the final target.
  - After managed local publication, exercise the accepted entry and current-work in another managed checkout and a genuinely separate read-only session. Preserve missing sources and remaining global Issue40 obligations; this is not operational adoption or GitHub publication.
checked_summary_ja: 要求を保った2ファイル追加を正式改訂から復元まで通す。

## Decisions

- Reuse plan_authoring.py and existing root/generated entrypoints, the normal checked requirement coverage and renderer, schema4 contracts, shared ID reservations, canonical execution history, review packets, manifests and genuine receipts. Add no second ledger, approval receipt or controller.
- The narrow entry takes retained original authoring input, successor authoring input and the stopped Tier2 source. Preserve requirement IDs/text/condition/acceptance ownership and safety decisions; permit only necessary added exact paths assigned to existing requirements, with byte-bound stale-input checks and retained original source instructions.
- Keep source/input digests in existing generated Validation Notes and the existing contract; they are correspondence evidence, not owner authentication or semantic proof. Preserve raw inputs through the existing private artifact/manifest path. Missing originals stop only dependent effects.
- Use one-source one-successor schema4 reconstruction for this path. Keep source stop, dirty snapshots, unknown consumption and all findings. Do not use Tier1 reconstruction, a new ID, worktree, ledger or edited policy to reset an existing stop.
- The initial scope authorizes eight existing files only. The requested live two-file-addition example will add tests/fixtures/plan-authoring/revision-source.json and tests/fixtures/plan-authoring/revision-successor.json only through a formally published successor, with identical requirements, acceptance, safety and mandatory validation.
- Candidate authoring behavior is exercised offline only before acceptance. The actual root transition uses unchanged adopted reconstruction and parent-verified checked rendering and original records; candidate control never authorizes its own installation.
- Keep root and template libraries aligned and expose the existing generated shell wrapper. Preserve absent-field output for ordinary authoring; add explicit generated Tier2/preservation input only where needed for this established reconstruction schema.
- Keep all12 Issue40 acceptance items and other Issue requirements outstanding outside this bounded unit. Do not adopt another controller, send to an unapproved destination, create credentials, change payment or perform remote push, posts, PRs, merge or release.

## Tasks

- [ ] Implement checked revision and retained-contract verification in the existing authoring library and generated wrapper, preserving standard authoring and source instructions.
- [ ] Exercise early normal/refusal cases offline, determine the two consumer fixture additions, and formally publish an unchanged-requirement promoted successor before writing either new fixture file.
- [ ] Complete root/generated boundary regressions with the two admitted fixture files and exercise actual root, generated and Copier-updated consumers.
- [ ] Obtain genuine independent review of the complete final product target and run every declared focused and authoritative command in the own locked environment; preserve every failure and necessary correction.
- [ ] Record observed work and burden, update documentation/changelog, commit the accepted product, archive through supported lifecycle tools and publish only the exact local task branch.
- [ ] Restore original approval, requirement bindings, stopped history and current accepted state from another managed checkout and a separate read-only session; retire only this task’s temporary resources.

## Validation Notes

- Owner instruction in the current conversation: 「提案の方針で開発を進める。」 The attached directive explicitly requests this formal two-file scope-addition path and distinguishes local acceptance/publication from GitHub, release and operational adoption. No new external effect or controller adoption is authorized.
- Unnumbered decision audit and observed feasibility remain under .agent-artifacts/issue40 in the bound direct task. The earlier hypothesis that a pinned-control edit was necessary was not established; additive checked-entry evidence proved a composition with unchanged reconstruction. No implementation, product review or acceptance is claimed by this authoring input.
- The initial scope is intentionally the pre-revision boundary of the requested live example, not a claim that its two extra files are already authorized or an accidental discovery. The future successor must retain these exact requirement, condition, acceptance and mandatory-validation bytes. The actual source/successor authoring inputs and private state, not a chat summary, will be retained.
- Main outer transcript and hook originals are not observed. Native session manifests, exact source/contract bytes and parent-owned actual command captures must remain distinguishable from fixture observations. Plan counts, review counts and synthetic success are not productivity proof.
- Parent-checked reconstruction inputs (correspondence only, not authority): {"necessity":"The native caller pair needs scope admission. Initial filtered focused syntax was refused by the existing reconstruction allowlist, so use its full test script including both original classes. Keep every requirement/condition/acceptance/safety byte and both authoritative commands; retain the refusal and old method as history.","owner_continuation_authorization":"\u63d0\u6848\u306e\u65b9\u91dd\u3067\u958b\u767a\u3092\u9032\u3081\u308b\u3002","schema_version":1,"source_authoring_input_digest":"sha256:ae95633b43e4caafb921acfe426a00a36308cdca8548f609b60ec85884a86eae","source_head":"214123d9d709f04f6603c06fb0fae500816a89b6","source_plan":"docs/plan/active/476-preserve-approved-requirements-in-scope-additions.md","source_plan_digest":"sha256:b78c1a1a6b20b68329e37dfdeade2fc3cc0e73d31dab08a01c2148f4c4424767","successor_authoring_input_digest":"sha256:c8d4ed17a256b51a5b367a7e510eca79582d0c423cb51833d051b804918a446b","validation_method":"stronger_full_suite_after_observed_allowlist_refusal"}
- Checked scope revision inputs (correspondence only, not authority): {"necessity":"Retain the normal source and additive two-file declarations as root, generated and Copier consumer fixtures while preserving their approved requirement, commands, safety and execution history.","owner_continuation_authorization":"提案の方針で開発を進める。","schema_version":1,"source_authoring_input_digest":"sha256:c8d4ed17a256b51a5b367a7e510eca79582d0c423cb51833d051b804918a446b","source_head":"4aed2dc03beb20daaffa93a91df2de289510e7d7","source_plan":"docs/plan/active/477-preserve-approved-scope-with-native-review-inputs.md","source_plan_digest":"sha256:98b693b573690af6ea5c8333619890fb32ded065865b8cf664044394941b1cf0","successor_authoring_input_digest":"sha256:2fa9f561cb1c0aa36af5b2b282601de0458b38f503b0b34ef0dbb97e3dfa6bdf"}
