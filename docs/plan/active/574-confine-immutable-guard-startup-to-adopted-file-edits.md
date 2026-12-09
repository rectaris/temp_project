# Confine immutable guard startup to adopted serial file edits

status: in_progress
predecessor_plans:
  - docs/plan/checked/2026/11/16-31/575-bind-independent-repair-through-contract-successor-lifecycle.md
  - docs/plan/checked/2026/11/16-31/577-preserve-existing-target-through-serial-startup-refusal.md
primary_invariant: Adopted serial file edits select immutable target guard/control from existing parent custody and the exact published source before candidate callbacks, while ordinary command, direct, legacy/unadopted, grouped and lifecycle authority retains its original protocol; the stopped source requirements and validation remain unchanged.
task_types:
  - planning_docs
  - security
  - task_worktrees
  - template_workflow
  - read_only_delegation
review_class: A
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: low
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual source36ef original hooks299 exited1 at legacy local-import diagnostic after checker0; remaining commands unrun. Output sha256:4886dca95dea0ec253e2cd1ac78aef6a300f03c9b5f400b3e46d7fd2aece8110. Published baseline guard replaced working-tree guard and caused primary refusal; no rerun.","kind":"reproduced_defect"}
  - {"evidence":"Fresh genuine native High source diagnosis was admitted0; parent confirmed exact hooks1/one invariant, then existing classification repair_required. Observation sha256:500ec84a13a4138fd24786e4977726dcae4eec95f38bedab7eeac960f1c7e49b; source remains stopped, not cleared.","kind":"existing_mechanism"}
  - {"evidence":"Root/fresh immutable-startup counterfactual4 each passed without skips, fake-kind/fake-Git/deleted-guard/non-primary-source cases and real protected bytes intact. Root observation2154f26129fa275ebe5a7cfb69c527711b92eab626e65e1dc425dfd97731d64e; installed081a1d2907704e39089ea6770301f2b7d0c459a219d43fc2d5aa37467060a6c6. Not repair clearance.","kind":"bounded_prototype"}
  - {"evidence":"Accepted baseline retains the shared legacy guard loader and separate file-edit entry. A private adopted-file-only loader can reuse exact existing custody/source policy/Git code and C verification without changing frozen control. Source repair_plan gate0; classified six paths and original mandatory2 unchanged.","kind":"existing_mechanism"}
  - {"evidence":"Original metadata plans-only1 exposed versioned source573 deferral rejection; full metadata lint/smoke unrun. Owner-authorized mirrored procedure c790c66a8f388b6c7bc7ea9eb4329afba029274a is independently assessed and validated0/0, normally published/retired. Existing source reader and owned two-role transport prove bounded feasibility, not this repair acceptance.","kind":"existing_mechanism"}
completion_conditions:
  - Root/template hook correspondence remains enforced by the existing registered checker without a new module, command matcher or validation allowlist.
  - The original shared command loader and every existing direct/legacy/unadopted normal/refusal case retain their actual protocol; the original failed hook test stays unchanged and passes.
  - Only adopted serial file edits use exact parent source custody and immutable published control before candidate guard/group callbacks; guard fake-kind/fake-Git/deletion refuses without candidate execution, valid targets and actual non-primary source remain supported.
  - Actual Root, fresh generated and every supported real updated installed file-bootstrap consumer proves normal/refusal behavior while preserving project-owned product, policy, configuration, plan history and original validation.
completion_witness_map:
  - {"condition_sha256":"sha256:bd04e4c15d7453253bc3b2e6d73cfe6a86aa4cab17e4c8a7dddde6cedba8632c","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:04da53d9c456096dc063884b03f78da2fba8f1dc3b8817085be793edc47a7ed6","witness":"python3 tests/test-hooks.py"}
  - {"condition_sha256":"sha256:9605ebc51f0308ed25d1c5d0fba1ceb61fbcedbca19286d887829dfd7b8f5caf","witness":"python3 tests/test-plan-execution-state.py"}
  - {"condition_sha256":"sha256:b34a0ae6cdd61905a62b903a2d80d16d1447e56484a2fd53f40568016becc218","witness":"tests/copier-update.sh --require-copier"}
write_scope:
  - .project-agent-workflow/hooks/pre_tool_hardening_gate.py
  - template/.project-agent-workflow/hooks/pre_tool_hardening_gate.py
  - tests/test-plan-execution-state.py
  - tests/copier-update.sh
  - CHANGELOG.md
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - docs/plan/active/573-complete-serial-file-edit-scope-with-installed-caller-inputs.md
  - scripts/plan-execution-state.py
  - scripts/project_workflow/worktree_guard.py
  - scripts/parallel-plan-state.py
  - scripts/manage-plan-worktrees.py
  - scripts/run-sandboxed-plan-worker.py
  - template/.project-agent-workflow/scripts/security_rules.py
  - template/.project-agent-workflow/scripts/tool_command_context.py
  - tests/test-hooks.py
  - tests/hooks/gates.py
  - tests/hooks/support.py
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - references/orchestration.md
  - .agents/skills/capability-delegate/SKILL.md
focused_validation:
  - python3 scripts/check-copier-template.py
  - python3 tests/test-hooks.py
  - python3 tests/test-plan-execution-state.py
  - tests/copier-update.sh --require-copier
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - The existing checker proves Root/template hook correspondence; no new module, guard/controller, ledger, adoption/pin or matcher is introduced.
  - Ordinary command, direct, legacy/unadopted, grouped/session and lifecycle authority preserves its original behavior; no failing test deletion, weaker assertion or error-string special case.
  - Actual adopted serial file startup derives exact existing parent/source authority without executing mutable target guard/control first; drift rejects before candidate execution and correct non-primary/normal custody remains valid.
  - Root/fresh/all real update consumers exercise the bounded bootstrap and all original preservation assertions. This accepted prerequisite does not accept source573 scope/revision/effect work, clear its stopped run or complete an Issue.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:3d66422940ac998e2aa440236d3cfefe238a00141aafc52fce000ae00177f9f8","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
  - {"acceptance_sha256":"sha256:2f14bda1805a01c1c31a185ab05a8e1fac3ba72cdb0f643eb766c5d5bed9f30c","stage":"focused","witness":"python3 tests/test-hooks.py"}
  - {"acceptance_sha256":"sha256:1eaf70d07253843b447645ae6aef029d73ba99e7fb308c8be6ff99252cc0787f","stage":"focused","witness":"python3 tests/test-plan-execution-state.py"}
  - {"acceptance_sha256":"sha256:b1a1e703e9d8acba790832c480d256063f36e01dad1e34ab61c47021a9017c1a","stage":"focused","witness":"tests/copier-update.sh --require-copier"}
checked_summary_ja: 逐次ファイル編集の起動を分離し既存コマンドを保つ

## Decisions

- Tier2/classA/high-risk/low-ambiguity serial parent_direct independent repair only. Exact classified six paths and original authoritative2; no writable worker, frozen control/guard/policy/pin, owner/account/provider/payment/right or code push change.
- Keep shared guard_module and ordinary command loading at their original protocol. Put immutable target bootstrap behind the separate adopted serial file-edit path only; do not make canonical origin alone imply adoption or change legacy direct/unbound behavior.
- Reuse existing parent custody as data, exact source_ref and existing published policy/pin; do not infer bound source from candidate or primary HEAD, execute a mutable target guard to discover authority, add another ledger/source selector or manufacture defaults. Uncertain adopted authority refuses.
- Verify existing adopted frozen control/dependencies before target guard/session/group callbacks; compile immutable Git bytes with their real physical paths, never rebind C ROOT. Preserve original target/envelope/session and nonserial/lifecycle behavior.
- Implement the independently validatable bootstrap component against the accepted metadata baseline, not the whole retained source36ef scope-checker candidate. Reuse existing actual fixtures and add one meaningful registered guard-drift/non-primary regression for Root and installed consumers.
- Keep tests/hooks/gates.py and support.py read-only. Preserve the original legacy failure test and all existing assertions, no deletion/weakening or diagnostic pin workaround. Keep strict Copier source inventory/copy/stage and every original preservation check; add only the required template hook source input and explicit bootstrap case argv.
- Publish this unstarted repair and index as deferred while preserving source573 published bytes and canonical stopped execution. After the separate compatibility installation is accepted and operationally adopted within its actual owner scope, publish exact source573 deferral/predecessor and activate574 through supported provenance. Retire metadata authoring before the separate implementation checkout; require real schema8 independent_repair lineage, canonical registry and genuine original native route before product writes.
- The compatibility installation and its separately authorized publication-only transport are not this repair. Keep574 on its normal plan-bound C admission, independent-review, validation, acceptance and publication path; no direct-task implementation, borrowed receipt, old-run reopening or budget reset.
- Run unchanged static-first focused4, genuine exact-target independent clearing review/canonical registry admission, then original lint/smoke in the own locked environment. Retain every formal failure and diagnosis/classification; no count-only ceiling, history or unknown-consumption reset.
- Accept and scope-commit only the reviewed/validated actual repair product, then normal complete/archive/local publication and exact task/branch retirement. Preserve the Japanese summary. This is prerequisite acceptance only, no source implementation acceptance or Issue checkbox/closure.
- After checked repair publication, bind its exact accepted commit/archive and activate unchanged original573 only through supported checked-repair fresh admission. Keep stopped573/572/561/478 bytes, candidates, findings, counts and unknowns; source still owes original scope/revision/effect feature, full tests/review and normal publication. No stopped-run reopening.

## Tasks

- [ ] Publish this checked repair plan non-runnable with original source573 bytes/history retained; after the accepted compatibility prerequisite, normally publish the exact source573 deferral/link and574 activation, validate that metadata and retire its author task before repair implementation.
- [ ] Prepare a separate exact task and real independent_repair execution/registry/native route; keep original shared command/legacy loader and introduce adopted-file-only immutable startup within the six paths, plus meaningful Root/installed guard-drift/source regression and bounded changelog.
- [ ] Exercise the real registered changed case, unchanged focused4 and Root/fresh/all-seven updated consumer/preservation checks; obtain genuine exact-target independent clearance and both original mandatory commands unchanged in the own locked environment.
- [ ] Scope-commit actual accepted repair product, record canonical implementation_accepted and normal completion/archive/local publication/retirement; leave source573 whole acceptance and original Issue conditions unfulfilled by the auxiliary component.
- [ ] Report actual proof and preservation, with no code push or new operational adoption; parent subsequently resumes source573 only from exact checked repair proof through a fresh run and completes its original remaining requirements.

## Validation Notes

- Source36ef checker0/hooks1,299 tests/one legacy local-import failure; state/Copier and original authoritative2 were unrun. Original capture output4886dca95dea0ec253e2cd1ac78aef6a300f03c9b5f400b3e46d7fd2aece8110 retained; no old-test confirmation rerun.
- Fresh original native High source diagnosis admitted0; parent confirmation dca5ffee54e4ac649461ce905583a55a88b2a8e5872fe613ebc932d50d051680 and unchanged-boundary classification500ec84a13a4138fd24786e4977726dcae4eec95f38bedab7eeac960f1c7e49b stop source573. Diagnosis did not execute repository code or inspect raw logs; no write bypass was observed.
- Actual immutable startup Root/fresh counterfactual4 passed with synthetic/offline fixture authority and unchanged real state/journal/registry/owner bytes, not a provider review or this repair target proof. Prior registered source2 passed but missed legacy command behavior; preserve that limit.
- Source actual binary six-path36ef candidate is preserved with matching canonical hash; stopped source573/572 ledgers/journals and all old receipt/knownunknown history remain immutable. This repair authoring uses a distinct exact direct task, own locked environment prepared once, and source repair_plan permission0.
- Full parent decision audit remains outside active plans; this plan records executable accepted decisions only. Do not replace actual required sources/complete diff with summaries or load raw native runtime/account/private logs.
- Read the whole migration guardian before any v1.4.5 Copier step. Use only task-owned uv run --locked validation; retained approved2.0.15 enters validation-child PATH only if existing immutable fixtures require it, never native/global PATH or host2.2.7.
- Root source573 five completion/acceptance conditions, scope6, safety, focused4 and authoritative2 remain unchanged. Canonical repair_validation contains authoritative lint/smoke only; focused commands remain separately declared, never validation authority or auxiliary Issue completion.
- Original authoring plans-only1 rejected the versioned573 in_progress-to-deferred transition; output sha256:d061f8aa506510c32f6d2bf1ed2fb7bf574fab220c7a038ff08ce08c02df01d1 and parent/independent source assessments remain retained. Do not rerun it to confirm failure, relabel573 as unstarted or relax the original validation.
- Actual bounded owner approval and separate one-use publication-only transport approval are retained outside the repository. Mirrored conditional policy c790c66a8f388b6c7bc7ea9eb4329afba029274a passed original lint/smoke0/0 after independent exact-target assessment, then normally published with its own checkout/branch absent. It adopts no controller and accepts neither574 nor573.
- Original three-file author draft is preserved at observation8cb7b74c64a7967a8258925a6187d5ecfce21e126b959e3d057705b341a177b0. Same task normally adopted c790 by fast-forward with all draft hashes intact; only its own provisional573 lifecycle fields are restored before deferred574/separate installation metadata admission. Original36ef source candidate/state/journal and all known/unknown consumption remain unchanged.
- Compatibility575 accepted product d8f0a30ffbeb177444863114f0a624292c85b209 and checked closing bdb62ec6ca58a5fbba03cfdb1a4522f99a9e0a5a are actually published to local dev; both implementation and publication-only checkouts/branches are retired. Exact publication/preservation proof sha256:145fcf18d81712cd49a7e7383f8b6b4f7b29d5359e40e079da498f0c0641d12e. The publication-only transport is consumed and grants no repair implementation authority.
- The separate project-owned pin-only adoption commit cdcc55d6fe216e7fb2ffdbd8f7d025a57c9f4f23 passed both original lint/smoke commands, then normally published and retired. Actual published adopted policy and physical control closure verify0 against d8f0a30ffbeb177444863114f0a624292c85b209; proof sha256:52d0e258a3c6dce28de5fe75376a775209bff38e8e92e83302d4e362c26f4d41. Generated owner approval, account/model/permissions and validation authority remain unchanged.
- Accepted575 officially published source573 documentary deferral and574 predecessor through the reviewed typed operation; historical verification passed0. This metadata activation changes no source requirement, acceptance, candidate, custody, canonical repair_required/High finding, raw journal or current pointer. It does not initialize574: publish and retire this exact metadata author, then obtain the real plan-bound independent_repair/native route before product writes.
- The first activation-metadata lint exited1 because the active-form575 predecessor remained unresolved for in_progress; smoke was unrun. Failure channels/input are retained in sha256:dfe97b9bdaa2ba381cfaa9f5ba913c5f213bd1511d92d3f92e33e656b8a8dfcb. Independent source/output diagnosis confirmed the exact canonical checked-path invariant, sha256:f34476f121ff77e5dc2c57aba6e017b18b05ca37184640c70cc83d1972b9d89c; named native/provider identity was unobserved, not a C receipt. Parent disposition sha256:5d8a88f48cb94878314e0cd866f7ef6d7bf07a8630edf484c8ea10915828c524 permits only this unpublished metadata correction to the same actual checked575 prerequisite and this honest note. No requirement, validation, product, source stop or execution authority changed; corrected metadata still requires both original suites and normal publication/author retirement.
- Actual original native route was restored after owner login and normal same-owner lease renewal; exact parent route admission0 and existing execution gate0 are retained. No account/profile/home substitution or new source ledger was used.
- Original574 focused prefix on exact target8904d18e5193b949d5be68ed4edba3d4aa69a197ab38ba9a32542137de3f000b: template checker0, unchanged hooks0, C tests1; Copier and authoritative2 unrun. Actual444 tests reported six subcase failures in one new regression at line14718 expecting preexisting allowed.txt absent. Canonical diagnosis_required was recorded before inspection, proof46f668dc211bba8e63529b2ac4015b6fb079850807aaabc90bd18e636a27421e.
- Genuine independent original native diagnosis states Medium and confirms that the shared fixture creates/commits allowed.txt. Correct no-edit evidence preserves its existing bytes/mode; deletion could wrongly satisfy absence. Parent confirmed the same failed operation/invariant, proof066ebd7d81c4e20ca5b1e72f4bb65f0d264b057702c40ffa1f223ac60b3e8a74, then recorded one independently bounded four-path fixture repair, proof1101213cc24c1085d2a1179eab3eb1fdcbb3d234928807a1cf51700903c92ef0. The old run remains repair_required; no correction, test skip, validation narrowing or acceptance occurred.
- That separate fixture repair must include the pending root/template startup hook as the necessary dependency of the newly corrected regression and its changelog, while original574 retains the real Copier caller/inventory integration. The original six-path requirements, completion/acceptance/witnesses, focused4, authoritative2 and Japanese summary stay unchanged. No auxiliary repair accepts source573 or the Issue.
- A distinct disposable real-C feasibility sequence accepted/checked subrepair C and fresh repair B but refused original A resumption1 with no new A state, retaining both stopped states/journals. Proof179983c678f7feda36040663d5bc3a2b531b1709ac7444bb702e2f1a8c23ceb1 is offline fixture evidence, not actual574/573 admission or service proof. C and R both require the original direct repair link and do not yet recognize that same repair completed through a checked resumption.
- Fresh exact owner approval3814771181b1bd842168ee3c25e25e8401d9de7f9dd563714239b6a4b827bc8f authorizes a separate ten-path C/R/spec/test/changelog first installation, a separately validated project-only adoption pin and, only if necessary, a newly bound once-only no-edit publication transport. The earlier575 transport remains consumed. This approved maintenance changes no original source requirement or stopped evidence and is not574 implementation, its classified fixture repair, a synthetic C receipt or a source budget reset.
- Repair-recognition576 product095623755927d4abc85b582acbd2a168c2ccf03c and checked closing8f057bd6af8da9f8824bfaeeb0a0cbbc8df6a2f1 passed original focused4/full2 and exact independent review, then were normally published with both exact owned checkouts/branches retired. Separate project-only pin61434f68910f63d06f370392bf46e614039b3d0a passed its own exact byte/value proof and original lint/smoke, was independently reviewed, normally published/retired and changed no generated approval or source acceptance; proof4d6b74d3b000e97ca618a0ed47a274d9212087dd54560be999e1695ea7635ee8.
- Original source eligibility was checked in its actual held574 checkout with its unchanged admission-bound controller, gate0c89a8e989ec6f888fc8bc202f714c6e632a2653a0db998ede050a16a88cfcabc. The earlier SourceRoot invocation1 remains retained as wrong target/custody context, not a diagnostic-placement defect or authority to fabricate a correction. Only the same task/owner expired resource lease was normally renewed638ba9; its old exact bytes remain retained, while original state/journal/plan/index/candidate and eighteen protected files stayed unchanged. No stopped run restarted.
- The shared allocator's checked577 plan is only the separately classified Hook pair, corrected existing-target bytes/mode regression and CHANGELOG. Its own future execution must use adopted0956237/current published policy and canonical original source/registry/history through normal independent_repair admission; source eligibility and metadata grant no product permission. Existing update fixture inventory omits both Hook files, so577 explicitly leaves actual new-case Root/fresh/all-seven caller/inventory integration in this original six-path574 scope. Preserve every strict copy/stage/preservation assertion and every original574/573 acceptance, native finding, cumulative observation and unknown; no intermediate plan or ordinary metadata success completes an Issue.
- Actual accepted/checked577 now satisfies original574 through the existing adopted4344 shared checked-repair API at published policy79b111409ef25f76d523c9053da69d8e502a9bc5; strict source1d2837/repair ed90e8 identity, history and exact checked archive proof0 is sha256:e6ea3569d121691bf6abb3bdd5e153892b83eb900e2c4105442c5e2196bc41c1. R correctly refused its versioned-successor-only metadata operation before effects: ordinary independent574 has no reconstruction contract. Existing repository-role verification0 and original native clear/confirmed source assessment sha256:92321f9965bde6cd05d819eda5bff4d8de85dc98095d7099da9bb70f13f331fc support only the ordinary source-plan/index return under Independent Repair Prerequisite. Preserve checked575, every original requirement/scope/witness/validation/task word and all old stopped state/journal/candidate/custody/index evidence; this metadata authoring changes none of them and creates no baseline or C execution. Validate, independently review, normally publish and retire this exact metadata task before any supported source574 custody transition and genuine fresh checked_repair_resume admission. Complete original574 actual caller/inventory Root/fresh/all-seven checks, focused4/full2, canonical independent review and normal acceptance/publication before source573; neither this note nor auxiliary proof accepts either source or completes an Issue.
- Fresh original574 execution13bddadc retained actual unchanged focused4 statuses0/0/0/1 on target6e9a35b3; canonical diagnosis_required preceded failure inspection. Root selected9 passed; fresh installed group-init failed before member/hook at test14905 because actual routed workflow exceeds generic65536-byte read. Parent bounded current-reader prooff1ff27bf and genuine independent Medium review admitted9aa22dbf agree on the cause; the reviewer did not execute validation or observe generated runtime bytes. Parent combined actual capture/source reproduction and source review to record confirmed diagnosis68171c79, then canonical single-invariant repair_required495e80f3 with original6scope/conditions/focused4/full2 unchanged. This ordinary published status/index annotation changes no held checkout, candidate, pointer, stopped record, owner, registry or source573 bytes; actual append-only classification and old journal prefix remain retained. Fresh explicit ownere02d1087 approves only a separate five-file group required-spec reader maintenance development/local publication, not operational adoption, oldrun reopening, Source574/573 acceptance or Issue completion. All-seven updated selected9 witnesses and original authoritative2 remain unobserved for this failed target.
- Wiring integration for the remaining 574 scope was reproduced on current main and integrated through the normal pull-request route at the owner's direction (2026-12-06). The serial-publication case in tests/copier-update.sh now registers all three serial file-edit startup cases (guard-drift refusal, promisor-fetch refusal, adopted group/session route) for the Root and fresh consumers, and the Copier source inventory now carries both root and template pre_tool_hardening_gate.py paths; the shard runner ranges in tests/copier-update-shard.sh moved +4 lines as a mechanical follow-along to the fixture edit. Targeted reproduction on current main: the 13 named serial-publication tests pass in root mode and in fresh installed mode under the recorded trial environment (PPA Git 2.56.1, single-mount tmpfs TMPDIR); the three accepted-maintenance members fail only under this VM's stock Git 2.43.0, which the authority wrapper refuses for lack of --no-lazy-fetch. Fixture validator 613 tests and the template checker pass. This note records wiring integration only: plan 574 remains deferred with its completion_deferred_reason unchanged, the separate five-file group required-spec reader maintenance remains an outstanding prerequisite for the plan's own acceptance path, and neither 574 nor source 573 is accepted or completed by this integration.
- Restoration to in_progress follows the genuinely verified accepted maintenance correspondence sha256:67f6a3ec452ad6ad41b4a42bf1446387b5687c907eb76d8bcf58839efcb76bf0 for the retained repair stop: the separate group required-spec reader maintenance was developed, independently reviewed and operationally adopted through Issues #91 and #103 (specification and implementation published, adoption pin advanced to 27dcfa7315252c3c923ec2bc419efe356a2e5d9b), the generation-2 native review was accepted and established the correspondence without resuming the source. Every original requirement, scope, safety condition, focused4 and authoritative2 validation and the stopped execution 13bddadc with its failed validation remain unchanged; this documentary restoration changes only the status fields and this note. The owner approved this restoration and the genuine fresh accepted_maintenance_resume admission on 2026-12-09. No old run reopens and neither source 573 nor any Issue is accepted or completed by this restoration.
- Owner interpretation recorded 2026-12-09: completion condition 4 and acceptance 4 name every supported real updated installed consumer, so their text is read literally. The wiring-integration note above recorded the serial-publication registration as Root and fresh only; this execution closes that gap by registering the same three serial file-edit startup cases (guard-drift refusal, promisor-fetch refusal, adopted group/session route) for the six updated consumers whose update completes (the two v1.4.1-to-v1.4.2 updates, the clean v1.2.2-to-v1.2.3 wrapper update, the v1.4.1 wrapper self-update, the v1.4.5-to-v9.9.9 update and the v1.4.4-to-v1.4.5 transition) in tests/copier-update.sh. The v1.2.2-to-v1.2.3 conflict fixture is excluded: its update is refused by design, that refusal is already proven, and it has no updated consumer to exercise. The registration block is appended at the fixture tail so no shard section range or anchor in tests/copier-update-shard.sh moves; the block is exercised by the full fixture run that the focused witness names. No requirement, scope, witness or validation command changes.
