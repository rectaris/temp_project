# role-axes-measurement stage 0: eval environment repair and measurement preparation

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#184](https://github.com/rectaris/temp_project/pull/184), [#185](https://github.com/rectaris/temp_project/pull/185), [#186](https://github.com/rectaris/temp_project/pull/186)
- 完了日: 2026-12-18
- 結果: 完了

Stage: role-axes-measurement stage 0
Dates: 2026-12-18 .. 2026-12-18
Pull requests: #184, #185, #186

## Result

- The Codex backend could not reach its provider from the isolated run
  environment because the sandbox environment carried no proxy settings.
  Shared-network runs now receive the proxy settings with any userinfo
  removed; runs without a network and the version probe receive none.
  The value is never written to a run record, and the verifier accepts
  the forwarded proxy variable names for shared-network runs.
- Configuration definitions now declare a dedicated `provider` and a
  split `runtime.cli_name` / `runtime.cli_version`. The comparison
  specification and program accept `provider` as a dimension, and
  records frozen before the change keep their original shape when read.
- Experiment definitions for `role-axes-measurement` were added. The
  stage-1 exploration is split per comparison and case because the
  comparison program accepts at most 64 input files; the declared
  configurations, cases, repetitions and decision limits are unchanged.
- Unscored trial runs: all six Codex configurations completed end to
  end. The OpenCode Go configuration still fails at the start with the
  same recorded shape as Issue #48 (the native process exits before
  any upstream request), so it does not advance to stage 1.
- Billed cost is not recorded per run by either provider, so cost is
  not used for any judgment in this experiment. Observed model identity
  stays `not_observed`; observed runtime is recorded with the split
  `cli_name` / `cli_version`.

## Pull requests

- #184: proxy delivery to shared-network evaluation runs
- #185: provider and split runtime in configuration definitions,
  comparison specification and program
- #186: experiment definitions for role-axes-measurement
