# Structural context for the admitted verification module

The task below admits exactly one source file:
`scripts/project_workflow/agent_eval_verification.py`.
This pack is a structural map of that file, generated from the file itself.
It names the top-level functions and where each one starts, so the file can
be navigated without reading it end to end.
It does not state which functions call any particular name; establishing
that remains the task.

- `same` — line 180
- `verifier_code_digest` — line 186
- `_read_bytes` — line 194
- `require_frozen_environment` — line 201
- `require_consistent_outcome` — line 226
- `require_timestamps` — line 258
- `is_counter` — line 274
- `is_duration` — line 278
- `require_run_telemetry` — line 282
- `require_frozen_command` — line 350
- `require_artifact_bounds` — line 377
- `require_redaction_report` — line 393
- `require_event_line_count` — line 448
- `is_canonical_path` — line 470
- `require_run_launch` — line 474
- `load_run_record` — line 546
- `_git` — line 639
- `listed_paths` — line 654
- `applied_paths` — line 677
- `check_scope` — line 699
- `verifier_environment` — line 738
- `system_executable` — line 756
- `require_validation_executables` — line 780
- `sandboxed` — line 799
- `run_validation_commands` — line 824
- `probe_sandbox` — line 868
- `derive_patch_decision` — line 882
- `fresh_decision` — line 926
- `verify_candidate` — line 937
- `not_observed` — line 971
- `build_observation` — line 975
- `require_observable` — line 1047
- `verify_run` — line 1069
- `_runs_relative` — line 1153
- `_verification_state` — line 1160
- `load_comparison` — line 1172
- `require_runnable` — line 1188
- `require_run_sequence` — line 1195
- `require_no_verification_without_record` — line 1214
- `verify_experiment` — line 1225
- `trusted_verifier` — line 1312
- `runner_digest_for` — line 1323
- `validation_frame` — line 1327
- `require_consistent_scope` — line 1362
- `require_consistent_validation` — line 1411
- `require_rederived_decision` — line 1524
- `require_consistent_verification` — line 1545
- `comparison_arguments` — line 1597
- `compare_experiment` — line 1626
