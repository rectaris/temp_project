# Reject duplicate explicit input files in the shared harness comparison CLI

status: checked
primary_invariant: One shared advisory comparison invocation rejects ambiguous repeated protocol flags and repeated physical explicit input files before stdout, including aliases/cross-role reuse; distinct same-byte files, valid ordinary/paired output, all bounds, coverage and existing decision authority remain unchanged. No transactional input snapshot or new control permission is claimed.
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
  - {"evidence":"Actual unchanged root and shipped-source comparison CLIs returned0 for the same explicit evidence file supplied twice and the same ordering-attestation file supplied twice. The governing evaluation specification line11 requires duplicated inputs to refuse. Observation sha256:4db26af3c89ec53dc09ee9d3d370ec2bab58e4a9562dccf1e6c25ebe6f24bc3b retains explicit synthetic input and actual output.","kind":"reproduced_defect"}
  - {"evidence":"Additional actual root calls returned0 for a repeated --protocol flag, a dot-path evidence alias and an actual hard-link alias. Observation sha256:fc60d1426aa0f9c31aa609d58a2a3c6dde3161c923b5e7530778c35b22cfbca0. Owned temporary data was removed; no provider call or product change occurred during reproduction.","kind":"reproduced_defect"}
  - {"evidence":"Root wrapper delegates to the one installed comparator; the existing bounded reader already uses os/stat and64-file,8MiB/input,256KiB/output limits. Existing comparison fixtures launch actual CLIs, and the existing Copier harness exercises fresh and all supported update consumers. Evaluator arguments use distinct per-run files; profile recomputes through the actual shared CLI.","kind":"existing_mechanism"}
completion_conditions:
  - The shared CLI refuses repeated protocol options and duplicate physical explicit files, including aliases and cross-role reuse, before stdout; distinct same-byte files and valid ordinary/paired outputs retain their existing behavior and all bounds.
  - The unchanged profile consumer still recomputes and binds the ordinary comparison output without weakening declared source, evidence or adoption conditions; no historical experiment or accepted report is rewritten.
completion_witness_map:
  - {"condition_sha256":"sha256:871b1d808e010369d86bb61b14b2d3bbcf07dcc0a9e8563a6e5fbf80f313e020","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:8956545fa012e30010ac3837ef1af1ffde627fbd06abb7ac2c57a3c3bf0aaa9e","witness":"python3 tests/test-harness-profiles.py"}
write_scope:
  - template/.project-agent-workflow/scripts/compare-harness-runs.py
  - tests/test-harness-comparison.py
  - tests/copier-update.sh
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - docs/agent/spec-index.yaml
  - docs/agent/delegation-policy.json
  - scripts/compare-harness-runs.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_verification.py
  - template/.project-agent-workflow/scripts/check-harness-profile.py
  - tests/fixtures/orchestration/copier-update-source-inventory.txt
  - docs/plan/checked/2026/10/16-31/516-cover-managed-checked-repair-history-restoration.md
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_HARNESS_PROFILES.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-harness-comparison.py
  - python3 tests/test-harness-profiles.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Shared comparison CLI rejects repeated protocol flags and duplicate explicit physical inputs before stdout, including aliases and cross-role reuse, while distinct same-byte files and valid report bytes/decisions remain unchanged. Existing tests and real fresh/update consumers prove the boundary; exact-target independent review and original focused/full validation pass.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:0e3bc38e7c541910fe83ea1197bbd786e338059c3646bb06beff8745fc0cac41","stage":"focused","witness":"python3 tests/test-harness-comparison.py"}
checked_summary_ja: 比較CLIで同じ入力ファイルの重複指定を拒否する

## Decisions

- One Tier1 indivisible acceptance, serial parent-direct and exactly four existing product paths. Accepted516 is checked, locally published and retired. Preserve adopted necessity-1 Git7501/B2, canonical registry, known/unknown consumption, eight retained obligations and non-runnable478. No writable worker or control adoption.
- Keep the single template comparator as the implementation and the existing root wrapper unchanged. Add no alternate engine, source loader, module, inventory or schema. Existing installed delivery registrations already include the selected files.
- Reject more than one --protocol occurrence instead of argparse silently keeping the last. Keep the valid returned Namespace.protocol scalar, existing required/choice semantics and the64-file/at-least-one-observation gates.
- Use one small bounded per-invocation explicit-file identity check with existing os/stat before report construction; refuse repeated paths, aliases, hard links and cross-role physical reuse. Do not deduplicate content hashes: distinct files with equal bytes and shared digest bindings remain legitimate. Retain the existing descriptor-based nonfollowing regular-file/content reader and limits.
- The identity preflight is not a transactional multi-file snapshot or guarantee against concurrent mutation/namespace replacement; grant no new effect or authorization. Do not introduce global/context-local reader state, descriptor/content caches or public parser-API injection solely to implement this local explicit-list contract. If a stronger boundary is shown necessary, retain the finding and stop before out-of-scope writes.
- Add focused behavioral regression to the existing consumer tests with actual file paths and real CLI. Assert refusal before stdout and valid same-byte-file behavior, not diagnostic wording, source text, forwarding or mocks. Keep actual same-input before/after output captures separate from permanent tests.
- Extend the existing actual Copier fresh/update installed-consumer harness. A copied-script generated-layout result alone is not delivery proof. Retain every supported lane, project-owned preservation behavior and mandatory validator; no live downstream update.
- Ordinary JSON/text and paired elapsed descriptions for valid identical inputs must keep existing bytes, coverage, failures/censoring and decisions. Existing profile recomputation and evaluator CLI arguments stay unchanged; historical frozen experiment digests are not rewritten to hide comparator drift.
- Use the existing full comparison and profile focused commands and unchanged scripts/lint-project-workflow.sh plus tests/smoke.sh through the exact task-owned locked environment. Main owns all implementation, actual captures, native exact-target clearance, validation, granular commits and publication.
- Decision audit and real reproduced feasibility stay outside numbered plans. Publish the authored plan before product edits; original authoring/evidence inputs are private0600. Preserve original native account context for the adapter. On closing preserve every old Validation Notes byte and append final evidence, complete/archive normally, then separately publish/retire and update Issue15/17. No push, PR/merge/release, deployment, payment or controller self-adoption.

## Tasks

- [x] Publish the checked bounded plan and prepare its exact task checkout after accepted516 without reopening prior sources.
- [x] Repair only the existing comparison explicit-input uniqueness predicate and its existing behavioral/installed-consumer tests; exercise actual same-input before/after CLI and update the existing changelog after smoke proof.
- [x] Obtain genuine final-target independent clearance and pass both unchanged declared focused and mandatory commands in the task-owned locked environment, including actual fresh/update consumers, then accept the matching product commit.
- [x] Append exact proof without rewriting old Validation Notes, complete/archive normally and commit the closing transaction. Later managed source publication/retirement and Issue updates are separate actions, not completed promises.

## Validation Notes

- The user requests autonomous reduction of remaining Issue functions and unknowns with Orca supervision. Main independently reproduced this actual comparator defect after read-only helper advice; source516 is accepted and retired. Repair only the existing predicate, not unrelated statistics/resource functionality or controller behavior.
- Decision audit is retained outside active plans as issue15-duplicate-input-decision-audit.txt. Exact before CLI captures and the bounded interpretation are retained under parent external evidence; all offline synthetic data and provider/causal/adoption limits remain explicit.
- Source is checked516 publication22ddd54a29258f640bdaf3dd3b7b4f36e23442e3. Actual post-retirement current-work restored accepted516, eight retained obligations, cumulative corrections80/diagnoses8/formal reviews128/reconstructions5/requests139 and unknown historical consumption. No held source, account/provider, payment or permission was changed.
- The first provisional authoring check refused a self-declared overlap between writable shared comparator and readonly context_files before any plan write. Retain original input and actual refusal; the corrected input removes only that redundant context entry, not any accepted protected input, requirement, product scope or validation command.
- Before publication, the parent corrected one provisional feasibility sentence: the real existing product CLI did run, while no provider call or product change occurred. Earlier private authoring inputs and check outputs are retained; this factual correction changes no requirement, scope, acceptance, witness or reserved plan identity.
- 製品は4つの宣言済みpathだけを変更した`220915c3e06fb6b157b4ae51d4542282e5b60803`で受け入れた。
  最終対象は`sha256:4949354285db61b2a2d8c21d7710607a05cebdd231bce36aded6472fb883829a`で、共有実装はtemplate側の一つの比較器を保持している。
- 実際の旧CLIで重複指定の受理を再現し、追加した永続回帰は修正前に7件失敗、修正後に比較85件すべてが通過した。
  同じ入力bytesによる有効なJSON／textの40出力は完全一致し、別ファイルの同一内容を許す2経路と、root／配布側の不正入力14件のstdoutなし拒否を実CLIで確認した。
  最初の再生では親がJSON key順を変えて入力bytesを変えたため、原本の入力digestを照合して回復した別証拠を使い、失敗した再生を隠していない。
- 独立レビューの初回Medium／Lowはそのまま記録した。
  Mediumのindex解釈は実ファイルの役割と旧CLIのexit0に一致しなかったため、誤ったindexへの変更ではなくattestationの役割を名前で明示した。
  Lowの日本語行分割も同じscope内で修正し、補正1回の後、新しい実sessionの最終レビューは指摘なしだった。
  レビュー要求3回にはruntime前の証拠binding不足による失敗1回を含み、正式レビュー2回や過去の既知／未知の消費をリセットしていない。
- 最終対象の宣言済みfocusedは比較85件、profile18件がexit0だった。
  元の`uv run --locked scripts/lint-project-workflow.sh`と`uv run --locked tests/smoke.sh`も当該task環境で変更せず実行し、両方のexit0を正規台帳へ記録した。
  出力digestは順に`sha256:3d0e2fe1798d9dd607f699627ff782416058f32ac7ca88fae29494e71f8293d8`、`sha256:1d653f12f201c63343368231eccb7d19755a65e4f4014a49f4e4c2c3d0541d6e`で、製品受入eventは`sha256:21d95eb610c9e92a7aabcc7a38985cda3536785c39cea2937c5e731eb84ae7f7`である。
- 補正後の実Copierはroot、fresh、対応7更新先の入力同一性のpassed表示と最終`copier update test passed`まで737.04秒で到達した。
  生出力と根拠は`checker-517-ordinary-installed-consumers02.json`に保持し、保存されなかった別個の数値process statusは補っていない。
  project-ownedの方針・履歴保持と既存migrationの検証を削除せず、実下流への更新も行っていない。
- 先行するprefix付き早期診断は、親が作ったcacheと隔離childの実cacheが異なる既存fixtureで失敗した。
  通常contextの成功でこの失敗を解決済みにせず、実cacheの対照probeと、同じ不変条件を使う別の既存fixtureの失敗を別証拠として保持した。
  production guardは変更せず、別taskでの限定修正候補に分離した。
- 呼出し側の短いdeadline、未対応の試験selector、CLIの必須event-id不足、再生serializationの誤りなどの親の追加負担も外部証拠に残した。
  合成入力の成功、要求profileや実レビューを、provider側のモデル同一性、cgroup／warm cache、不確実性推定、実OpenCode比較、実作業の効率改善、Issue全体の完了へ読み替えない。
- この追記は旧Validation Notesの全bytesを保持した完了transactionであり、sourceへの管理反映、checkout／一時branchの退役、Issue15／17の更新は後続の実操作として別に確認する。
