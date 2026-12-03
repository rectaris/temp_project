# Separate later execution-state alignment checks without changing admission or byte semantics

status: checked
primary_invariant: Existing later execution-state byte, mode and diagnosis/registry/checkpoint marker checks become independently inspectable in the same root-only checker at their original call position; earlier normalized-text admission checks, all predicates, diagnostics/order, generated inputs and authority remain unchanged.
task_types:
  - template_workflow
  - planning_docs
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 1
implementation_risk: ordinary
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"The existing checker block1872-1892 owns later execution-state byte/mode equality and diagnosis/reviewer/checkpoint markers; its three local names occur only there. It follows authoring and precedes worker routing. Root checker has no generated counterpart.","kind":"existing_mechanism"}
  - {"evidence":"Six actual CLI counterexamples on the accepted checker bytes distinguish earlier normalized text parity from later byte/mode/marker checks. CRLF/LF passes the earlier text comparison but fails later bytes; an authoring defect wins before that later byte check.","kind":"existing_mechanism"}
  - {"evidence":"Move exactly the complete later block into one same-file require function and call it at the original position. Keep direct read_text semantics, byte/mode predicates, every marker/message and all earlier admission checks; no module/import or generated edit is needed.","kind":"mechanical_transformation"}
completion_conditions:
  - The existing later execution-state block has one dedicated same-file function called at its original position; actual aligned success and six refusal/precedence cases retain exact old diagnostics and normalized-text versus byte behavior, with unchanged earlier checks and generated inputs.
completion_witness_map:
  - {"condition_sha256":"sha256:c7cf51f4d147fb70f686d8fe9e936e0162d4c2018db20e6f0bc3c318d54310a8","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/check-copier-template.py
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/plan-execution-state.py
  - template/.project-agent-workflow/scripts/plan-execution-state.py
  - docs/plan/checked/2026/10/16-31/512-separate-plan-authoring-alignment-checks.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - A representative state-alignment change maps to the extracted helper, its original-position call, unchanged diagnosis/reviewer/checkpoint specification and checker witness without unrelated worker code. Real success and six boundaries retain predicates, text/byte distinction, diagnostics/order, root/template inputs and all mandatory validation, with no new import, policy or authority.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:f1fed724f232762b2e174812a7ffb78da630e3f6b915272af61424b351893c17","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
checked_summary_ja: 実行状態スクリプトの照合処理を同じファイル内に分離する

## Decisions

- Tier1 serial parent-direct work has exactly one indivisible acceptance item and the two exact product paths. Plan512 is checked and locally published with its exact task retired. Preserve adopted necessity-1 Git7501, the existing reviewer registry, prior accepted history, unknown historical consumption and source478 non-runnable hold.
- Extract only scripts/check-copier-template.py1872-1892 into require_plan_execution_state_alignment, with one call after the authoring entrypoint check and before worker routing markers. Preserve every original statement and read_text newline behavior; no other checker or controller logic changes.
- Leave require_plan_admission_alignment and its earlier normalized UTF-8 parity and historical/prospective checks untouched. Actual CRLF/LF and competing-defect cases prove the earlier text comparison and later byte comparison are distinct, not obsolete duplicate checks to delete or merge.
- Keep the root-only checker root-only. Add no module, import, registration, compatibility path, generated-source edit, prohibition rule or test framework. Keep the already accepted authoring extraction and all generated installation/update inputs unchanged.
- Use the retained six pre-plan actual CLI refusals and accepted512 aligned checker capture as before evidence; exercise the changed actual checker for the same six boundaries and aligned success. Preserve exact exits/stdout/stderr and source hashes. These are throwaway behavioral fixtures, not permanent source-text or forwarding tests.
- Trace the selected helper and its call to the existing plan-workflow diagnosis, reviewer-registry and checkpoint requirements and unchanged focused checker command. Record only the bounded read set; human time, provider-only latency, billing and comparable productivity remain unknown.
- Main owns edits, validation captures, exact-target native review admission, acceptance, commits and publication. The requested Orca orchestrator supplied read-only scheduling advice; parent refined the next boundary using actual evidence and released its finished terminal. No nested or writable delegation applies to this parent-owned checker.
- Use only the verified bytecode-isolated accepted-Git7501 control materialization, with parent bytecode writes disabled and normal Python-B/minimal environment operations. Do not repair retained contaminated trees, adopt PR43-only controls, execute candidate controllers or change accounts/providers.
- Complete and archive through installed commands after accepting the exact reviewed and fully validated product commit. Managed source publication/retirement and evidence-backed Issue updates are parent post-completion operations, not plan checkboxes that claim future external effects. Publish once for this exact task; keep source acceptance and Issue closure evidence separate.
- After normal managed publication removes the exact task checkout/branch, update only demonstrated Issue16 subconditions and Issue17 observations, close an Issue only if every condition is proved, and reassess the next authorized requirement. No remote code push, PR, release, deployment, payment or controller self-adoption is inferred.

## Tasks

- [x] Publish this checked bounded implementation plan before product edits, then prepare its exact plan-bound task with adopted controls and preserve accepted512 history.
- [x] Extract the complete later execution-state block and its original-position call without changing any predicate, earlier gate or generated source; exercise the changed path and update the existing changelog after actual smoke proof.
- [x] Trace the representative maintenance read set, compare actual success and six boundaries, obtain genuine exact-target independent clearance, run all unchanged focused and mandatory commands and accept only the matching product commit.
- [x] Record exact acceptance and validation evidence, then complete/archive with the unchanged installed lifecycle commands. Keep later managed source publication/retirement and Issue edits outside these completion checkboxes.

## Validation Notes

- Owner requests autonomous reduction of remaining Issue features/unknowns using Orca supervision, truthful checkbox/completion updates and closure only on complete proof. This plan serves one new bounded implementation requirement, not an investigation or stopped-run retry.
- Decision audit is retained outside active plans at execution-state-checker-separation-decision-audit.txt under the parent external evidence root. Parent directly scoped the existing21-line block and observed six actual pre-plan CLI refusals; no source modification or new numbered investigation was needed.
- The accepted512 source code is unchanged by its checked-plan metadata commit979b5aabdded7c397bf77e69101c5e243a0333d7. Existing source refs, actual counterexample captures and unknown attribution are retained; the misleading initial authoring-before-state case label does not override its observed earlier controller-parity diagnostic.
- Ruff advertises no references capability and the actual LSP references request returned -32601. Known-symbol fallback shows the three selected local names only inside the selected block; no exported name is renamed or removed.
- The parent-owned canonical reviewer registry and necessity-1 policy remain in force. Provider-resolved model and named-profile execution must remain unknown unless actually observed; no model, fee, permission or refusal workaround is authorized.
- Authored and published `8ed3bca6be591f306b976478117c28fb13430415` only after both unchanged mandatory commands passed in its own direct-task checkout; that checkout and branch were retired before product writes. The structured check first rejected an unsupported draft kind, an overlong acceptance and a context/write overlap without repository writes; the final input digest is `sha256:a4988d812bdc36a9f3562ce340e081fd3cd05ee779ecd71c022ac6a5e787f330`.
- The product moves the complete existing block into `require_plan_execution_state_alignment` at1841-1862, with its sole call at1896 after authoring at1895. Main still invokes admission at4327 before worker alignment at4328. Original byte/mode/read_text predicates, marker order and messages remain unchanged; no module, import, generated source, registration or compatibility path was added.
- Matched minimal-environment Git-clone runs preserve all seven exact exits/stdout/stderr: aligned success; earlier text mismatch; later mode and marker failures; earlier controller-before-authoring precedence; CRLF/LF later byte mismatch; and authoring-before-later-byte precedence. The misleading original case label stays recorded with its actual earlier diagnostic. Before/after summaries and source hashes remain local; no cross-file atomicity or workload-comparison claim follows.
- The selected helper and its call trace actual byte/mode/marker cases to the unchanged Independent Repair Prerequisite specification and the existing reviewer-registry/checkpoint requirements in references/orchestration.md178-181, plus the same declared checker command. The bounded read-set record is `checker-513-representative-read-set.json`; it does not prove global source selection or reduced human time.
- A genuine native route observation and one exact-target independent source review were admitted through the unchanged canonical reviewer registry. The final verdict is none, with no product correction. Actual native process time is98.414 seconds; named-profile execution and provider-resolved model remain not_observed. Accepted512 ancestry, cumulative observations, unknown consumption and retained source478 obligations remain intact.
- Actual focused validation exited0 and was admitted once. Its wrapper retained an inherited foreign VIRTUAL_ENV warning; uv reported ignoring that value. The parent comparison assertion, not the checker, failed. The real capture and warning were preserved; a matched minimal-environment actual aligned run established exact checker output without filtering warnings, using --active or changing source. The full wrapper explicitly selected this task's venv.
- Both unchanged authoritative commands exited0 in this task's locked environment and their actual command sequence, output digests, time interval, genesis and target were admitted. Product `0b306f065f3eea098bbcfbaa8882026daa220a82` was then accepted for exact scoped target `sha256:4d66a6d23c321f83dc00342d997e71ab11f7320b26d75039cc013a85317253fd`. This closing transaction changes lifecycle records only; publication and Issue updates remain parent post-completion work.
- External evidence root is `/home/rectaris/.local/state/project-agent-workflow/executions/issue-orca-development-20261030`: `checker-513-execution.json`, `state-alignment-after-513-summary.json`, `checker-513-review01/receipt.json`, `checker-513-focused_validation-receipt.json` and `checker-513-authoritative_validation-receipt.json`. The seven-case summary digest is `sha256:32fd55d7aae14c8409384148e33e3b2999731a230ecde2f038b34a0730aaa327`.
- Separate read-only Issue17 work matched accepted392 application to405 against406's different pre-review scope-stop eligibility and accepted401, observed the original406 ledger digest unchanged and exercised the already available Copier candidate route. It updated only demonstrated lower subconditions, kept broad effects unchecked and did not rerun stopped work or create duplicate tooling. Product513 is not reported as published by those observations.
- Main retained all editing, validation admission, review acceptance and lifecycle ownership. The requested Orca scheduling helper had no write scope or descendants and its finished terminal was released; fleet enumeration showed no reclaimable tab. Only an ignored local feedback draft about the prior completion-order assumption was prepared, with template revision/attribution unknown; no tracked feedback record, remote code push, backend/payment change or control self-adoption occurred.
