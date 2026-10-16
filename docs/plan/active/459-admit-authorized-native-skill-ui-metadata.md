# Admit owner-authorized native skill UI metadata as bounded source data

status: in_progress
primary_invariant: Native skill UI admission accepts only explicitly authorized tracked regular UI-only source data and never widens process, private configuration, execution or acceptance authority.
task_types:
  - template_workflow
  - security
  - read_only_delegation
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Accepted native admission5dc9640 with --task-authorized actually refuses .codex/skills/sequential-plan-orchestrator/agents/openai.yaml with exit2 and no helper execution; existing UI says bounded worker despite adopted necessity-1 parent_direct.","kind":"reproduced_defect"}
  - {"evidence":"The own locked environment already pins PyYAML6.0.3; composing the actual three-field UI file using SafeLoader nodes succeeded without constructors or emitting its body. Existing tracking and no-follow bounded reads are reusable.","kind":"bounded_prototype"}
  - {"evidence":"Owner explicitly selected native-only UI-data admission, preserving private/process/model/write boundaries and separate exact-version operational adoption. Source454 is accepted/checked/local-published at0b51aed, so a normal fresh plan/execution can follow without any bootstrap or stopped-run reopening.","kind":"existing_mechanism"}
completion_conditions:
  - Actual root/generated and versioned Copier-updated native CLI resolution admits only explicitly selected authorized tracked regular literal skill agents/openai.yaml inputs containing a bounded interface mapping with the three existing nonempty string UI fields; parsing composes inert nodes and emits no body.
  - Missing authorization, untracked/symlink/special/replaced/oversized/invalid inputs and duplicate/unknown/runtime/secret keys or tags/types are refused without helper execution, state or repository mutation; ordinary Markdown/public native behavior and every process exclusion stay unchanged.
  - The existing production alignment checker enforces mirrored root/generated code and scoped policy, preserving existing distribution/update inventory registration and no new registry.
  - All selected existing changed-file checks remain valid and no new registry, evidence/lifecycle format, authentication, dependency, model/profile setting or external-write authority is introduced.
completion_witness_map:
  - {"condition_sha256":"sha256:79b91a5be71f87e6ec06ba5ea0426cb006174b4265d1c83b5e4503b88f9ddea5","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:3116a873d9e0b61ffea3e248af281aa941718068eff27b65beeefcc9c663188a","witness":"python3 tests/test-sandboxed-plan-worker.py"}
  - {"condition_sha256":"sha256:c864881a1c7208f3c86b9c4bb7dc6c7ea7ed293eea5da8a1eabbd7b161563a55","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:efa9de35c0ec128324f2f8888addfef6411d3cc5184ea19dbee19a0cab665663","witness":"python3 scripts/validate-changes.py --all"}
write_scope:
  - scripts/project_workflow/worker_backends.py
  - template/.project-agent-workflow/scripts/worker_backends.py
  - scripts/run-read-only-worker.py
  - template/.project-agent-workflow/scripts/run-read-only-worker.py
  - tests/opencode_go_helpers.py
  - references/orchestration.md
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - pyproject.toml
  - docs/agent/capability-registry.json
  - docs/agent/delegation-policy.json
  - scripts/check-yaml.py
  - tests/test-sandboxed-plan-worker.py
required_specs:
  - .agents/skills/capability-delegate/SKILL.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_CONTEXT_COMPRESSION.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-sandboxed-plan-worker.py
  - python3 scripts/check-copier-template.py
  - python3 scripts/validate-changes.py --all
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Native read-only UI source admission works through root/generated and versioned Copier-updated CLI: explicit authorization, tracked/no-follow bounded UI-only bytes, adversarial refusal and nonmutation hold; existing Markdown/public inputs and process/private exclusions remain unchanged. Resolution grants no invocation or review/validation/acceptance/adoption authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:fb05c1430d8d413a1ee0c5a24a99335c6ba7a3ff0e736b24821953442a42ae34","stage":"focused","witness":"python3 tests/test-sandboxed-plan-worker.py"}
checked_summary_ja: 認可済みnativeレビュー用のskill UI情報読取りを実装

## Decisions

- Use ordinary prospective necessity-1 serial parent-direct admission after checked454; no held32 execution exists and no historical stop, maintenance exception or new registry is used.
- Classify Tier2 because this changes a source-data security boundary; parent implements and obtains independent native exact-target review. Do not modify the adopted controller closure or its6076197 pin.
- Extend only literal .codex/skills/<skill>/agents/openai.yaml with explicit task authorization, existing tracking/no-follow reads and bounded UI-only inert SafeLoader nodes. Keep Markdown admission and process normalization/snapshots unchanged.
- Accept only interface display_name, short_description and default_prompt nonempty string fields. Refuse unknown/duplicate/runtime/secret fields, other tags/types and malformed/oversized structures; never construct YAML objects or print raw parser/source bodies.
- Use already declared pinned PyYAML lazily for this optional class; unavailable parsing is refusal, never a broadened fallback or a dependency for ordinary native inputs.
- Test candidate UI admission only in offline fixtures. Real pending32 data remains refused until this product is reviewed, validated, accepted, locally published and the owner separately selects its exact accepted version.
- Preserve accepted454/455, all historical stops/candidates/cumulative observations and unknown consumption. Add no model call, named-profile guarantee, write, push, PR, remote merge, release, authentication or payment authority.

## Tasks

- [ ] Extend the existing native path/byte admission and mirrored policy for the bounded UI-only class; preserve all other input and authority boundaries.
- [ ] Exercise actual root/generated CLI normal/counterexample and nonmutation behavior, existing Markdown/process regressions and real disposable installed/update consumers.
- [ ] Obtain genuine independent exact-target review, run every declared focused and both unchanged mandatory suites, then commit and record acceptance of the exact product; completion, archive and managed publication are separate mandatory closing gates.
- [ ] Keep exact-version operational selection as a separate post-publication owner boundary; neither claim adoption nor apply candidate admission to pending32.

## Validation Notes

- Owner selected native限定のUIデータ読取り改修を認可 on the exact UI-only proposal; full quotation and scope are retained outside numbered plans in .agent-artifacts/native-ui-admission/owner-authorization.txt. This authorizes implementation, not candidate operational use.
- The dedicated decision audit and actual refusal/prototype originals stay in .agent-artifacts/native-ui-admission; no root UI source bodies, credentials or raw logs enter this plan.
- Issue32 remains unimplemented and unnumbered in its own authoring task; it is not split, dropped or accepted here. Source33 product1350b355 and checked/local closure0b51aed stay complete and are not rerun or reopened.
- No remote publication or additional payment is part of this task. Parent retains requirement interpretation, scope, validation acceptance, commits, archive and managed local publication.
