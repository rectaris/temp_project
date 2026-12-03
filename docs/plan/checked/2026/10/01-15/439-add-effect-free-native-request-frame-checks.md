# Add effect-free native request frame checks

status: checked
primary_invariant: Parsing and matching untrusted native observations never grants or performs an edit; native authenticity and the complete plan438 gate remain separately required.
task_types:
  - template_workflow
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
standing_continuation_authorization: 自由に進めて良い。こちらの承諾を取らずとも進めてよい。
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Current test-validation-tools.py imports bounded test domains once; copier_inventory.py derives compile sources and exact generated inventory; check-copier-template.py enforces mirrored module pairs. Existing commands already admit these witnesses.","kind":"existing_mechanism"}
  - {"evidence":"Fixed Codex commit 01fc69f4026735edfdf6789820549727a4867b11 exports hook run ids/entries and dynamic callId/arguments. Pure fixture inputs need no native process. The schema parser retains type:string; provider acceptance remains outside this offline implementation.","kind":"existing_mechanism"}
  - {"evidence":"The exact seven-path scope contains one new pure module, its byte-identical installed copy, one new test domain and four bounded registrations. Ownership already covers .project-agent-workflow/**; no ownership or command allowlist change is needed.","kind":"mechanical_transformation"}
completion_conditions:
  - Strict bounded frame and payload parsing rejects duplicate keys, malformed encodings, unsupported types and overflow before returning any observation.
  - The same pure payload parser binds exact decoded UTF-8 string bytes without canonicalization; object wrappers and raw-model-byte proof claims are refused.
  - Fresh root context and every fixed synchronous hook receipt bind each admitted operation to its exact callId, full run.id, final input digest and allow/no-rewrite claim.
  - Missing, duplicate, foreign, contradictory, overdue and locally reversed correlation records reject the whole finite interval; interleaved operations never use a latest-event rule.
  - Collection never completes from a prefix or turn notification; finish requires all declared end-record components, exact raw stream digest and complete operation/hook counts.
  - Import and all public calls perform no I/O, callbacks, native execution or edits; outputs contain observations only and cannot grant writing even with forged closure claims.
  - One registered domain executes the normal and counterexample corpus against root and generated modules, checks zero effects and preserves all existing aggregate test classes.
  - The existing Copier checker enforces the new source/generated inventory entries, byte-identical module pair and current update-fixture distribution; deletion, mismatch or omitted distribution rejects.
completion_witness_map:
  - {"condition_sha256":"sha256:d0f049258669910b95065eea491979f01d2cdc0cc6bfb0c4d7028a9674254bbc","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:9eb85a7f4e993fba0444bce5b1738f735ede5f85868ba9f4742780681c061207","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:f771f156b9e47959b50596fc2143b84f48bcccd8d08eef65e0396139b592c4c6","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:6ae1b72a87ac3d9600f0b2f2f1d0579f1ee2c6838e412d777e897fb5cc40356b","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:e5a730805b7e063940e84c771efd68bfabc8e182eea9f946af9b67efba95986e","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:25f2a4c560ad142016a86f57be16bf4977cd75a3f52b40f20c3b157aeb4d4271","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:557e360100bb75182f4b62554a8feb2cda530d78d60d2f8c14af5eb7f3e86b81","witness":"python3 tests/test-validation-tools.py"}
  - {"condition_sha256":"sha256:b0dd875f2e16bad383345a12872e3e7da059f977102763c5ab0a220295c47d87","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/project_workflow/native_request_frames.py
  - template/.project-agent-workflow/scripts/native_request_frames.py
  - tests/validation_tools/native_request_frames.py
  - tests/test-validation-tools.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
preservation_scope:
  - none
context_files:
  - docs/plan/active/438-integrate-fixed-authority-native-evidence-gate.md
  - scripts/project_workflow/parent_authority.py
  - template/.project-agent-workflow/scripts/parent_authority.py
  - scripts/plan_validation_commands.py
  - scripts/AGENTS.md
  - tests/AGENTS.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-validation-tools.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - An effect-free bounded collector parses exact payload strings and correlates every admitted request with every fixed hook observation, rejecting incomplete or conflicting intervals and returning no edit authority.
  - The offline normal and adversarial corpus establishes the declared parsing, correlation and zero-effect behavior for both root and generated modules without claiming native or OS authenticity.
  - Existing Copier mechanisms register and distribute the new module and enforce its root/generated byte equality and current update-fixture presence through the admitted checker.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:28f63d9a789c1df4ece34e69611cd25ee1613decbe776db8e48a23872fe69a01","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:e89f32a135b12c8dc9edd8d6886ffa4405a4fc1329041b22b0f5fcd1298f6640","stage":"focused","witness":"python3 tests/test-validation-tools.py"}
  - {"acceptance_sha256":"sha256:0a8f0bc13b989fed8107bed2212e34a9e8aa68a00f6e42171082c20f89c69419","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
integration_gates:
  - This is an independent offline prerequisite, not a plan438 successor or a native evidence substitution. Preserve its deferred status, four acceptance items, seven conditions and complete before-first-product-edit native/OS gate.
  - Use only the existing installed serial authority, task-bound worktree, parent-direct external ledger, exact-target adversarial preflight and independent review; do not use this new parser to authorize its own implementation or acceptance.
  - The implementation is separately authorized only after formal task-bound plan authoring/publication. This temporary input authorizes no repository write, native execution, model call or edit API connection.
checked_summary_ja: native要求の解析・照合を行う副作用のないmoduleを追加する。

## Decisions

- Implement only parse_payload, decode_frame, new_state, observe and finish as pure APIs. Allow only dataclasses/enum/hashlib/json/re/typing imports; prohibit I/O, callbacks, runtime imports and native/model execution.
- Use a decoded top-level arguments string with exact inner keys version, nonce, operationId, request. Digest exact UTF-8 content, use recursive duplicate rejection and fixed size/depth/count/numeric limits; request remains opaque operation data.
- Keep a fresh root session/thread/turn context, one exact dynamic tool, nonempty known synchronous hook set and no rewriting. Match all receipts per operation; never split run.id, conflate RPC id with callId or select the latest event.
- Require started before its completed record and all its receipts before a dynamic request. Allow independent hooks to complete in any relative order and multiple operations to interleave; any missing/duplicate/conflicting tuple fails the interval.
- Before authentic reception stop and complete drain, produce neither write candidates nor any preparation/staging effect. finish returns matching_observations only, and supplied closure Booleans do not prove authentic transport or OS facts.
- Keep native registration/body trust, provider string-schema admission, genuine reception/drain, worker product RO, credential/descriptor isolation, current target revalidation and full operation target enforcement outside this plan.
- Do not reinterpret a binding original outer-JSON duplicate prohibition. Native Value conversion loses that spelling; maintain the unresolved requirement until separately established grammar and evidence permit a decision.
- Use bounded parent-direct implementation: this exact scope reaches parent-owned validation registration and a dot-prefixed generated counterpart, so the writable sequential runner cannot accept it. No new worker exception is authorized.
- Add only the new domain imports, source/generated inventory entries, one mirrored byte check and the new template path in the current update fixture inventory. Preserve existing cases, fixtures, ownership and admitted commands.
- Use API limits: frame 1048576 bytes, payload 262144, receipt 8192, stream 16777216, frames 4096, operations 64, hooks 8, JSON depth 32, values 16384, ASCII identifiers 128 bytes, source path 4096 bytes, deadline 60000ms and integer magnitude at most 9007199254740991. Reject malformed Unicode, duplicate decoded keys, non-integer number tokens and all missing or extra envelope fields.
- The receipt has exactly version, sessionId, turnId, toolUseId, toolName, nonce, operationId, finalInputDigest, verdict, rewrote. Require version 1, allow and false; nonce is 32 lowercase hexadecimal digits. Use native preToolUse/command/sync/warning wire values, exact expected source metadata and full fixed run-prefix equality. Accept unrelated bounded notifications only as non-evidence in the raw stream hash; unknown server requests reject.
- Use the retained API-CONTRACT.json and COUNTEREXAMPLES.json in /tmp/plan438-offline-client-plan-input-20261005 as implementation inputs; copy their behavior into the scoped module docstrings and test literals rather than adding a repository document. All 42 designed cases are prospective until executed. Never use a supplied end-record Boolean as an authenticated permission.
- Before the first product write, establish the ordinary fresh read-only reviewer route through the installed execution-ledger probe. Use the installed change_reviewer profile unchanged (Sol/high), one initial review and one bounded rereview per epoch, the existing cumulative four-review bound and the exact standing owner quotation for eligible continuations only. No native/VM experiments, provider exception, credential/config change or review substitution is authorized.

## Tasks

- [x] Freeze API-CONTRACT.json and COUNTEREXAMPLES.json content into module docstrings and test literals before implementation; preserve their exact semantic contract and prospective-only/native-unproven labels.
- [x] Implement p1 and copy exact accepted bytes to p2. Add no transport startup, configuration access, mutation callback, response sender, parent API capability or operation executor.
- [x] Implement p3 with one imported domain. Run the same valid and invalid corpus for each layout, sentinel-check zero effects, validate all receipts and interleaved operations, and retain explicit forged-closure/outer-byte limitations.
- [x] Register p3 classes once in p4; add bounded p5/p6/p7 registrations and prove module deletion/mismatch/distribution omission reject without removing existing validations.
- [x] Parent-review the exact diff and invariants, run declared focused checks, then run the unchanged authoritative suite once in the task worktree locked environment; follow existing diagnosis/stop rules on failure.
- [x] Commit and publish only the accepted scoped change through existing serial authority, preserving deferred plan438 bytes and recording offline-only completion evidence. Leave genuine native and OS connection to separately admitted work.

## Validation Notes

- This independent offline prerequisite preserves every plan438 acceptance item, completion condition and integration gate. Plan438 remains deferred; this plan neither resumes its stopped ledgers nor claims any native/OS proof.
- The authoring check computes structural correspondence and digests, not behavioral witness adequacy. Parent review must confirm that each focused witness enforces its named predicate.
- Top-level string schema handling is supported statically by fixed Codex commit 01fc69f4026735edfdf6789820549727a4867b11; actual provider acceptance remains unproven. Native raw argument duplicates and authenticated drain cannot be recovered/proved by this offline collector.
- Three shared registration paths overlap plan438. Serial publication and current-source revalidation are required; distinct new module paths do not authorize parallel numbered implementation.
- The owner has authorized normal task-bound authoring, bounded offline development and local dev publication; push, PR, native/VM execution and safety-authority expansion remain outside this task. The accepted user instruction is retained verbatim as standing_continuation_authorization.
- The standing quotation records the owner instruction relayed on 2026-10-05 through source thread 01a0f22a-9feb-70df-bb3e-a64d900f302c. It authorizes only eligible existing same-plan continuations, not external model egress or a review-budget reset.

- Offline implementation evidence (2026-10-06): the seven product paths preserve all three acceptance items, eight completion conditions and existing validation authority. The reviewed product target is `b5db4631c9141cf6459be8da5c7bfed04342975894685fe102d36de75c09c822`; its baseline-to-candidate patch SHA-256 is `53efddd9b176cff096d81aa1496ec456df8e980d789baf33186f1dc751c58863`. Root/generated module bytes are identical. No native, provider, hook-body or OS authenticity is established by these fixtures.
- Focused validation ran in the managed task worktree's locked `.venv`: `python3 tests/test-validation-tools.py` passed 504 methods (the new domain has nine methods, the original 42 case IDs plus regression mutations); `python3 scripts/check-copier-template.py` exited 0. Exact-target process results and stdout/stderr hashes are retained in `/tmp/plan439-one-time-correction-1-20261006/FOCUSED-RESULTS.json`. Limited Ruff also exited 0 with actual output under `STATIC-RESULTS.json`.
- Independent cloud review first found one Medium and one Low in the original candidate. The bounded same-scope correction added direct envelope-kind rejection and printable operationId space coverage. The independent rereview returned `REVIEW-VERDICT: none`, with no unresolved High/Medium/Low, for this exact target. Its public result SHA-256 is `4e61782bd786420652a98e2aaf9a1b14039456a25718c3e1a42adb1e5eda0d93` at `/tmp/plan439-independent-review-20261006/REVIEW-CORRECTION1.md`. Reviewer thread `01a10f67-51f5-77d0-826b-ab8ab889c0a6` and turn `01a10f74-af77-7530-9cb5-17fd9b1337c7` are parent-reported public task provenance, not a native session proof; the reviewer itself reported runtime identity/model/effort as not_observed.
- The unchanged authoritative commands `scripts/lint-project-workflow.sh` and `tests/smoke.sh` each ran once for this acceptable product target in the managed task worktree's activated locked `.venv` and exited 0. Their exact command/environment/exit/output evidence is `/tmp/plan439-one-time-correction-1-20261006/authoritative/RESULTS.json`, SHA-256 `9e0a58e955d2781bbcd36ee3b5c4cad398e7ca3a413ec90899af05375d65b1bb`.
- One-time owner adoption for plan439 only: the owner replied verbatim 「提案の方針で進めよ。」 to the proposal to implement this plan once with independent cloud review, exact diff/target, real tests and owner adoption instead of unavailable native initial packet, inheritance-zero and same-session transcript machine evidence. The public instruction was relayed on 2026-10-06 from source thread `01a0f22a-9feb-70df-bb3e-a64d900f302c`. This specific instruction supersedes this plan's ordinary native review-route procedure for this implementation alone; it records no ordinary review-route success, formal native receipt, native/OS proof or retroactive ledger event. Actual runtime/provider model and effort remain not_observed where public evidence is absent.
- The one-time adoption record is `/tmp/plan439-one-time-correction-1-20261006/authoritative/ADOPTION.json`, content digest `42227b0b9481d594b8528d9bb2044812a786a659634909ef0284f784d6e9932b`. It binds this product target, independent public result, actual focused/authoritative evidence and owner quotation, and cannot authorize another target/plan or replenish a review budget. Common normative rules, historical ledgers/stops, plan434/435 and the deferred plan438 bytes remain unchanged. Plan438 still requires its complete native/OS gate before any product edit; caller freshness/closure claims and matching_observations grant no write authority.
- Completion and local integration use only the existing managed direct-task worktree, complete/finalize scripts, staged-tree commit gate and checked fast-forward publication journal. This lifecycle record remains provisional until its accepted same-task commit is actually published to local dev and the task worktree/temporary branch are absent; no push or PR is authorized.
