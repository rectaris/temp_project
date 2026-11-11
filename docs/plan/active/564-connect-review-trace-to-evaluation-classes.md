# Connect one frozen reviewer task to same-run static dynamic and aggregate evaluation evidence

status: in_progress
primary_invariant: For one frozen evaluation cell, independent static grading, controller-observed reviewer lifecycle/source-read/result evidence and existing comparison coverage concern that same subject; missing, unobserved or mismatched provenance never becomes a completed verified review, metric, adoption or new authority.
task_types:
  - harness_evaluation
  - planning_docs
  - security
  - user_communication
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: ordinary
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"Actual unchanged local CLI probe f61f6ceb: 2 read-only tasks x2 existing configurations x2 repetitions, all resolve/run/verify/compare/direct-comparator exit0; 8 independent grades, full coverage, byte-equal existing comparator and unchanged source. Original review trace fields are absent, not an imagined feature gap.","kind":"existing_mechanism"}
  - {"evidence":"Actual original native563 stdout c5be541e and ecf85a72 observation bind paired started/completed command_execution items41-44, successful finite sed ranges and byte-equal original source. Requested profile/provider model remain unobserved. This proves event shape and bounded derivation feasibility, not a different evaluation cell or reviewer-answer correctness.","kind":"existing_mechanism"}
  - {"evidence":"Existing parse_read_only_case/freeze_task/grade and read_only_outcome already freeze external finite gold, mount source read-only, retain 64KiB answer and grade only parent observations. Add one versioned bundle without rewriting historical manifest; new gold reuses the independently tested checkpoint-recovery baseline defect at batch.py8-9.","kind":"mechanical_transformation"}
  - {"evidence":"Existing verify/compare use bound typed execution evidence and hash raw events without parsing messages; keep that authority boundary. Existing compare_experiment invokes the unchanged shared comparator and supplies complete evidence. A selected Root-only class view can reuse those derived records and original aggregates without a second engine or generated runtime change.","kind":"existing_mechanism"}
completion_conditions:
  - 新しい単一review課題は、受入済みcheckpoint-recovery baselineのbatch.py原文を固定し、既存の有限gold形式でcallback失敗前の進捗更新という既知の欠陥を独立採点する。版を分けたmanifest/caseと1課題・既存2構成の固定実験を通常resolveへ接続し、古い2課題と凍結bytesを保持する。
  - 選択した同じrunだけに、既存controllerが得た起動/終了・session・対になる有限read argv/rangeとsource出力の対応、answerとeventsの原本参照を有界に記録する。自由文や任意shell解釈、指定profileやmodelの実行推測を使わない。
  - 未起動、missing session/read/result、completed JSONだけ、wrong item/session/cell/source/digest、失敗・timeout・model unavailableを実consumerで区別する。観測不能なbackendはunknownのまま、親証拠なしのレビュー完了やgrade合格を作らない。元のverifier raw-message非解析と独立性を保持する。
  - 選択的なRoot評価出力に、同じcellの静的採点根拠・dynamic原本、既存比較器の全roster/分母/反復集計を結び付ける。既存の採用結果、失敗/critical/timeout/未観測、上限と通常JSON/text/exitを維持し、既存値を再採点・重複計数しない。
  - 元の共有比較器の全試験と元入力の通常比較が不変で、評価ツールと新課題をRoot-onlyに保つ。新しい汎用telemetry、backend、ルーティング、model選択や生成先依存を追加しない。
  - Root-only課題と既存評価moduleのsource inventory/配置を既存Root/template検査に従って整合させる。存在しない生成側counterpartを追加せず、未確認の対応・元の必須検証と全安全条件を保持する。
completion_witness_map:
  - {"condition_sha256":"sha256:f57b16b1457cc63b9b107d43ec349c47347f340a39cec61fd781de3e7420cc0d","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:69595aa4effd450e42026676bd0e9af7eeb3fc9c32c7a38e438d0c3ed69c4880","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:515d0501f745f10cad939496c248574c0b099d7c9d67ba2d8614ad133111ab20","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:5022443654e5f7193f4f18bd30912b132d73bd29b1d5df508034c832945d0998","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:49b7609b5357ea02464621cb8a46f2b0d2e40ae67f5aa17b5b99676c01fcb3f8","witness":"python3 tests/test-harness-comparison.py"}
  - {"condition_sha256":"sha256:c9dddd49670245a04b75697f9680da84543f3a57872732a3827938dbeb214883","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_definitions.py
  - scripts/project_workflow/agent_eval_execution.py
  - scripts/project_workflow/agent_eval_verification.py
  - scripts/project_workflow/agent_eval_read_only.py
  - tests/test-agent-eval.py
  - evals/cases/read-only/read-only-reviewer-trace/case.json
  - evals/read-only-tasks/read-only-reviewer-trace/task.md
  - evals/read-only-tasks/read-only-reviewer-trace/acceptance.md
  - evals/read-only-tasks/read-only-reviewer-trace/rubric.json
  - evals/read-only-tasks/read-only-reviewer-trace/repository/batch.py
  - tests/fixtures/agent-eval-read-only/reviewer-trace-source-manifest.json
  - evals/experiments/codex-reviewer-trace-dev.json
  - evals/README.md
  - CHANGELOG.md
preservation_scope:
  - none
context_files:
  - docs/agent/delegation-policy.json
required_specs:
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_GIT_RETIREMENT.md
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_DECISION_AUDIT.md
  - docs/agent/SPEC_REFERENT_FIRST.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - references/orchestration.md
focused_validation:
  - python3 tests/test-agent-eval.py
  - python3 tests/test-harness-comparison.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - 既存の固定read-only課題・resolver・独立goldを再利用して、有界のレビュー課題を別の版で追加する。元の2課題・manifest・snapshot・実験と履歴を書き換えず、source/task/acceptance/rubricと同一case/configuration/repetitionをrunから独立verifyまで固定する。
  - 選択したレビュー課題で、要求した構成と親が実際に観測した起動・終了、runtime session、対応するread開始・結果、固定source/range、answerと原本digestを同じrunへ結び付ける。JSON回答・profile選択・自由文だけで完了を認定せず、未起動、欠測、timeout、利用不可とID/digest不一致を合格へ変換しない。
  - 既存agent-evalの選択的な出力で、独立した静的grade、同じrunの動的観測と原本参照、既存比較器の反復・全coverage・失敗・打切り・比較不能を分離して示す。第二のgrader/比較器、未知値の補完、二重計数や新しい採用判定を作らず、未指定のJSON/textと通常のcallerを維持する。
  - 既存CLIのresolve→run→verify→compareを、正常・欠落・偽装・不一致・timeout/利用不可の元条件の入力で通す。独立verifierは引き続き生のevents/messageを解析せず、親の有界な型付き観測とdigestを検査する。Root-only配布、既存backend、秘密情報・書込・権限境界、元の共有比較結果と必須検証を維持する。
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:e33afd3f572f96dbab0a3dec5b50aec75ea3123b9914076bfc2682e1060c5341","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:3df8ea2665b987560a5e9332dfdf6caffa18beae5964f00447e55eab52d57a38","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:6800353c44e957ce3983c2251e3922885841e9530c73be106e6df300c5f3d86b","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:be8d3753bf734b6ec280a002ef04e5ef51910a8fac11fe8375f86e20ba868222","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
checked_summary_ja: 同じ固定レビュー課題の起動・読取り・結果を既存の評価3区分へ接続する

## Decisions

- Tier2/ClassB ordinary risk/ambiguity. One whole Root-only feature, fifteen exact product paths, serial parent-direct ownership; no per-field helper plans or new tiny child completion checkboxes. This plan completes software integration, not an unobserved real-provider evaluation or all original Issue15 requirements.
- One frozen existing Evaluation Controller case/configuration/repetition and its original execution, bounded answer, independent verifier judgment, source evidence and existing comparison. Add a distinct versioned read-only reviewer case with independent finite gold from the current checkpoint-recovery baseline batch.py, not a fictitious evaluation cell converted from product563. Keep the old two-task source revision, manifest and examples immutable and readable without re-pinning.
- Reuse existing two codex-current run configurations and their declared model/settings in the new fixed experiment. No new model/profile selection, live provider prerequisite to code tests, or implicit guarantee that a named profile/provider model actually ran. Existing actual native563 proves event-shape/read correspondence only.
- Parent process start/exit, runtime session and paired finite source-read start/result events with bounded original source-range correspondence and the bound final answer for a selected read-only reviewer case. The existing controller alone derives these bounded parent observations. Support explicit finite cat/sed source argv forms against fixed admitted paths and source ranges, not arbitrary shell semantics or review prose. Preserve unsupported/missing observations as unknown and distinguish source-byte correspondence from complete OS-level IO/authentication.
- Maintain the existing independent-verifier boundary: it hashes raw events and never parses raw messages, reviewer narrative, hidden reasoning or secrets. Validate only selected typed parent observations, actual persisted artifact digests, frozen source/gold and exact run/case/configuration/repetition. A locally coherent operator record still does not authenticate real-world truth.
- Independent finite-gold outcome checks, same-run observed execution/read/result sources, and unchanged comparison-engine repetition/outcome/coverage/timeout/unavailable summaries. Do not insert raw event/command/answer bodies into the comparison report. The optional Root class view uses only bounded identities/refs and current telemetry plus independent check results; aggregate values and decisions come from the existing comparison engine without new arithmetic, success-only filtering, a duplicate ledger or adoption authority. Unselected output/exit remains unchanged.
- New cases on a backend that cannot expose the required lifecycle/read evidence must remain unknown/non-passing for review completion, not synthesize native telemetry or change that backend. Preserve existing Go/offline cases, warm/cold/balanced behavior and all secret, mount, write-scope and teardown boundaries; cgroup/OpenCode live comparison/Podman and account/config/payment effects stay out of scope.
- All fifteen paths are existing Root-only evaluator assets or the one new frozen Root fixture/experiment; no template counterpart exists or is created. Shared comparator, Harness Profile meaning, root/template policy, controller/adoption, write guard and validation authority stay unchanged. If inspection shows a truly required outside path, stop writes until normal checked scope revision, not a directory grant.
- The original Issue15 reviewer-trace/three-class condition reaches completion only with connected same-subject records and the required genuine observed reviewer/read evidence; accepted offline code or unrelated product review alone is insufficient. Actual model evaluation remains unnumbered and separately gated after publication under the existing eval guide. First resolve established Codex runtime/account/data/cost conditions without login/config/payment changes or trial requests; preserve missing facts and any service refusal. Code/full synthetic success alone cannot check the original real-review condition or claim provider/production/effect improvement.
- Main owns source/requirements, scope/naming/audit, implementation, actual smoke, independent review and validation acceptance, commits, archive, exact-source publication/retirement and Issue judgments. Orca is hierarchy/transport metadata only. No model/worker was dispatched for current feasibility; retain previous failed coordinator and unknown stop information, old478/542 refusals,521 diagnosis,559 candidate/Medium and all cumulative/unknown history without reroute or reset.

## Tasks

- [ ] Restore this published plan, all original Issue15/14 trace conditions, accepted policy/control, existing source probe and bounded native event-shape evidence. Verify exact source, write scope, completion witnesses and retained stopped history before implementation; do not repeat authoring, resume old runs or relabel actual product563 as a frozen evaluation cell.
- [ ] Prepare exact plan checkout and serial parent-direct external execution with the accepted necessity policy and canonical reviewer registry. Freeze original normal/refusal CLI and historical2 bundle digests. Resolve any actual required counterpart/consumer scope gap through checked authoring before product edits.
- [ ] Add the one frozen review bundle and external finite gold using existing checkpoint-recovery baseline bytes, a distinct supported version and existing2 run configurations. Keep gold outside evaluated sources and old2 manifest/snapshots unchanged; do not add a new scorer, model choice, generic reader/backend or public authority label.
- [ ] Extend only the selected reviewer-cell observer and independent grading/verification connection. Record actual bounded process/session/read start-result/source-range/answer correspondence from the existing controller, after existing redaction, and pass only typed parent evidence to the verifier. Preserve raw-message non-parsing, unknowns, exact cell/digest validation and unsupported-backend uncertainty.
- [ ] Connect the selected Root-only static/dynamic/aggregate view through existing agent-eval compare and its unchanged shared engine, reusing already verified data and original coverage/outcome totals. Prove normal and missing/forged/wrong-ID/digest/timeout/unavailable paths through actual CLI, with old JSON/text and current consumer behavior preserved.
- [ ] After actual changed-path smoke, update existing eval guide and changelog. Obtain genuine exact-final-code independent native clearance and run every full focused and original mandatory command in this checkout own locked environment; formal validation failure enters diagnosis_required before repair classification.
- [ ] Accept and commit only the exact cleared/validated code, complete/archive and managed-publish to exact source dev, retire own checkout/branch/record and prove published normal/selected consumers. Actual provider evaluation is a separate bounded unnumbered operation after its existing permission/data/cost/runtime preflight; do not spend or infer approval from this code plan.
- [ ] Before any original Issue15 checkbox update, distinguish accepted complete software integration, synthetic runtime proof, required genuine observed same-cell review/read, empirical comparison and other unfinished original conditions. Continue separately authorized actual evaluation without repeating refusal, and update only conditions whose whole evidence is present; never close Issue15 from code or helper completion.

## Validation Notes
