# Discover the public OpenCode Go model list into a machine-local catalog and report model ids added or removed since the previous discovery

status: deferred
completion_deferred_reason: The owner prioritized Plan 306 on 2026-10-06 after the delegated-cloud execution stopped with an unresolved Medium finding and no installed route-budget supplement; preserve the exact patch and execution evidence without reopening or resetting the stopped run.
primary_invariant: Discovery reads only the fixed public OpenCode Go model list without any credential after an exact per-call authorization, admits only bounded exact model ids, and changes nothing except one machine-local catalog outside the repository.
task_types:
  - harness_evaluation
  - external_services
  - security
review_class: B
human_design_required: no
human_approval_status: not_required
implementation_tier: 2
implementation_risk: high
implementation_ambiguity: ordinary
plan_purpose: implementation
feasibility_evidence:
  - {"evidence":"An unauthenticated GET of https://opencode.ai/zen/go/v1/models on 2026-10-02 returned application/json shaped as object list with 43 data entries, each holding only id, object, created and owned_by; every created value was the same 1790951838, so the list carries no release date, protocol, price or data-use metadata.","kind":"bounded_prototype"}
  - {"evidence":"The OpenCode Go documentation at https://opencode.ai/docs/go names https://opencode.ai/zen/go/v1/models as the source of the full model list and assigns each model to a chat/completions, responses or messages endpoint in a separate table.","kind":"existing_mechanism"}
  - {"evidence":"SPEC_EXTERNAL_SERVICES.md authorizes for service opencode_go only inference.chat_completions at the fixed chat/completions URL, so listing needs its own documented read operation and exact target; require_typesafe_root_only in check-copier-template.py is the existing pattern for a root-only external-service rule.","kind":"existing_mechanism"}
  - {"evidence":"opencode_go_transport.validate_model is the existing exact model-id check, scripts/agent-eval.py dispatches subcommands through one argparse entrypoint, and python3 tests/test-agent-eval.py is an allowlisted focused witness run by lint-project-workflow.sh.","kind":"existing_mechanism"}
completion_conditions:
  - agent-eval.py models discover authorizes opencode_go read models.list for exactly https://opencode.ai/zen/go/v1/models, then sends one GET with no credential, cookie or proxy; it refuses a redirect, a non-200 status, a body over 1 MiB, a shape other than a list object with a data array, a duplicate or inexact id and over 256 entries, and a denied authorization sends nothing.
  - Discovery atomically replaces one mode-0600 catalog under the machine-local state directory outside every repository, recording each id with its first-seen and last-seen times and the SHA-256 of the fetched body, and prints the ids added and removed since the previous catalog; any refusal leaves the previous catalog byte-identical.
  - Root SPEC_EXTERNAL_SERVICES.md documents the root-only operation models.list with read access, ordinary effect, the exact list URL and no credential, check-copier-template.py refuses a generated external-service file that names models.list, and evals/README.md documents discover.
  - agent_eval_models.py is registered in the root source inventory and nothing under template/ changes.
completion_witness_map:
  - {"condition_sha256":"sha256:071f4027c5c9eef5debd42cf0f822b366f3983048b8dc778decc520d8242ae75","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:3dbcc5ed9908eb2cf59438bd950cf63407e069300bdbe207a203eddc9a076341","witness":"python3 tests/test-agent-eval.py"}
  - {"condition_sha256":"sha256:0a2c32fe098d4c3238a1c9124505226ee774db06d0fb421c74dff43773e7e79c","witness":"python3 scripts/check-copier-template.py"}
  - {"condition_sha256":"sha256:a3a85c4ee96412c1dec5b8e27558ce47ad08d29453c9536c994c8db8738512fb","witness":"python3 scripts/check-copier-template.py"}
write_scope:
  - scripts/agent-eval.py
  - scripts/project_workflow/agent_eval_models.py
  - tests/test-agent-eval.py
  - scripts/project_workflow/copier_inventory.py
  - scripts/check-copier-template.py
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - evals/README.md
preservation_scope:
  - none
context_files:
  - AGENTS.md
  - scripts/AGENTS.md
  - tests/AGENTS.md
  - scripts/project_workflow/opencode_go_backend.py
  - scripts/project_workflow/opencode_go_transport.py
  - docs/plan/checked/2026/09/16-31/389-run-read-only-capabilities-through-opencode-v2-api.md
  - scripts/check-external-service-policy.py
  - docs/plan/checked/2026/10/01-15/413-connect-read-only-evaluation-runtime.md
required_specs:
  - docs/agent/SPEC_HARNESS_EVALUATION.md
  - docs/agent/SPEC_EXTERNAL_SERVICES.md
  - docs/agent/SPEC_SECURITY.md
  - docs/agent/SPEC_AGENT_LOGGING.md
  - docs/agent/SPEC_PLAN_WORKFLOW.md
  - docs/agent/SPEC_USER_COMMUNICATION.md
  - docs/agent/SPEC_JAPANESE_TECH_WRITING.md
focused_validation:
  - python3 tests/test-agent-eval.py
  - python3 scripts/check-copier-template.py
validation:
  - scripts/lint-project-workflow.sh
  - tests/smoke.sh
acceptance:
  - Listing the available OpenCode Go models needs no credential and writes nothing to any repository.
  - New and removed model ids since the previous discovery are reported exactly, and a failed discovery never changes the catalog.
  - The list operation is documented and usable only in this repository, and generated projects gain no model-listing rule.
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"sha256:da38728fa33bf9157acaa7387f734d806f149117ffc4773e01b8d5b6930c66cb","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:878171d22d49c3800d00832afb85a58157f8a8017fa73554f9e8872049d1b8ac","stage":"focused","witness":"python3 tests/test-agent-eval.py"}
  - {"acceptance_sha256":"sha256:ff86782a4d81df47ad05943281dea48738b3bc9232b03582efb3583b64f4b95f","stage":"focused","witness":"python3 scripts/check-copier-template.py"}
integration_gates:
  - docs/plan/checked/2026/10/01-15/413-connect-read-only-evaluation-runtime.md must reach a checked archive before this plan starts, because both plans change scripts/agent-eval.py and tests/test-agent-eval.py.
checked_summary_ja: OpenCode Go の公開のモデル一覧を取得してこの機械だけの一覧に保存し、前回からの追加と削除を報告する。

## Decisions

- Keep the whole model-evaluation series root-only like the agent-eval controller; the generated template gains nothing.
- Use only the public list endpoint without the plan credential, because it answered without authentication; the catalog proves only what the gateway lists, not what the subscription admits, and the plan says so in the README.
- Store the catalog under ~/.local/state/project-agent-workflow/model-catalog/opencode-go.json with a lock, never under the repository, and inject the state root and the fetcher in tests.
- Treat the fetched body as untrusted: bounded bytes, strict JSON with duplicate-key refusal, exact shape, exact ids; ignore created because it is not a release date.

- Serialize schema-1 catalog rows for currently present ids only; preserve first_seen for continuing ids and start a new observed period after removal and reappearance. Store UTC second-resolution timestamps and exact fetched-body SHA-256 for each row.
- Refuse corrupt prior state, timestamp regression, symlinked state/catalog/lock paths, unsafe target ownership or permissions, and state inside any Git repository. Acquire the catalog lock before reading prior bytes and retain it through replacement, with a five-second wait bound.
- Finish parsing, prior-state validation, diff calculation, serialization, temporary-file write and file fsync before atomic replacement. Successful replacement commits discovery; perform no failure-producing directory fsync after it. State only atomic visibility, not power-loss durability, and distinguish later output failure from discovery refusal.

## Tasks

- [ ] Before product edits, resolve every predecessor to its checked archive, prepare the parent-direct execution ledger with the reviewer and continuation registries, and record the review-route check.
- [ ] Add the models.list section to root SPEC_EXTERNAL_SERVICES.md and its root-only template guard.
- [ ] Implement discover with the authorization call, bounded fetch, strict parsing, atomic catalog and diff output.
- [ ] Add fake-fetcher cases for success, additions and removals, redirect, status error, oversize, malformed and duplicate entries, invalid ids, denied authorization and unchanged catalog on failure; document discover in evals/README.md.
- [ ] Record a passing exact-target adversarial preflight, obtain independent review of the exact in-scope patch through a fresh read-only reviewer, run the focused checks and the unchanged authoritative suites once, then commit and publish through manage-plan-worktrees.py without pushing.

## Validation Notes

- Owner instruction on 2026-10-02, 「提案の方針でプランを作成せよ。」, adopted the proposed design: detect new OpenCode Go model ids on a daily schedule on this machine, measure only unmeasured model and suite combinations within a budget, record scores as a repository ledger that reaches dev only through a pull request the owner merges, and auto-select only for the read-only repository_exploration capability.
- The owner did not set a budget. This plan series uses the conservative committed defaults of two repetitions, two new models and eight runs per day, which the owner changes in evals/model-scoring.json.

- On 2026-10-06 the owner approved the proposed delegated-cloud review trust boundary for plans 425 through 428 with 「提案の方針で進めよ。承認を求めず開発を進めて良い。」; the question and response identifiers are Sentinel_79adcbb16e3c81919e1ef66bdf042053 and Sentinel_6c7bdc0a67f08191b67c36b95f250c65. Select it only through a new parent owner-selection record and the installed plan440 gates. Default native mode, old stopped ledgers and the consumed installation/plan439 exceptions remain unchanged.
- Previous preparation at /tmp/plan425-start-readiness-20261006-o6y2z4jo contains source hashes, 92 future case recipes and actual offline primitive probes. It ran zero product tests and created no execution ledger, review reservation or product patch. Recheck it against the current task source; its former native-route blocker is historical, not a substitute for the new route check.
- This plan authorizes offline implementation and synthetic validation. No live provider/list/model call, credential read or copy, authentication or OS reconfiguration, push, PR or release is included in this execution.

- On 2026-10-06 the owner selected 「Plan 306 を優先」. The exact unapplied product patch remains preserved at `/tmp/plan425-cloud-execution-20261006-z05z9edz/PATCH-1.diff` with SHA-256 `73245cc5ed10189ea848f702dd8d75b2aea18a02ad7fc6ef3b048392f9bcef5c`; its external ledgers, registries, review evidence, and handoff remain in that directory. The stopped task worktree was retired only after `git diff --full-index --binary` matched that digest. No Plan 425 product byte was published.
