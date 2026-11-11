"""Shared offline MCP scenario predicates, not live provider authorization.

Callers retain fixture reads, diagnostics and validation authority.
"""
from __future__ import annotations

import copy

MCP_SCENARIO_IDS = {
    "same-context-success",
    "sandbox-credential-failure-host-success",
    "authenticated-provider-permission-denial",
    "provider-change-after-preflight",
    "command-boundary-change-after-preflight",
    "account-change-after-preflight",
    "credential-source-change-after-preflight",
    "saved-prefix-without-task-authorization",
    "host-preflight-without-project-authorization",
    "identity-read-with-authenticated-premise",
    "identity-read-prerequisite-write-reuse",
    "identity-read-exact-source-mismatch",
    "unavailable-fallback",
    "duplicate-write-prevention",
    "credential-persistence-attempt",
}


def _mcp_exact_mapping(value: object, keys: set[str], label: str) -> dict:
    if not isinstance(value, dict) or set(value) != keys:
        raise ValueError(f"{label} must contain exactly: {', '.join(sorted(keys))}")
    return value


def _mcp_nonblank(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _mcp_identity_project_authorized(value: object) -> tuple[bool, dict]:
    authorization = _mcp_exact_mapping(
        value,
        {
            "provider", "access", "operation", "target", "payload", "effects",
            "current_task_requires", "authenticated_result_required", "prerequisite_scope",
        },
        "identity_read_project_authorization",
    )
    authorized = (
        _mcp_nonblank(authorization["provider"])
        and authorization["access"] == "read"
        and authorization["operation"] == "identity.read"
        and _mcp_nonblank(authorization["target"])
        and _mcp_nonblank(authorization["payload"])
        and authorization["effects"] == ["ordinary"]
        and authorization["current_task_requires"] is True
        and authorization["authenticated_result_required"] is False
        and authorization["prerequisite_scope"] == "identity-read-only"
    )
    return authorized, authorization


def _mcp_host_execution_approved(value: object) -> bool:
    approval = _mcp_exact_mapping(
        value,
        {"required", "approved", "authorizes_provider_effects"},
        "identity_read_host_execution_approval",
    )
    return (
        approval["authorizes_provider_effects"] is False
        and (approval["required"] is False or approval["approved"] is True)
    )


def _evaluate_mcp_identity_read(conditions: dict) -> str:
    host_variant = "sandbox_local_credential_source" in conditions
    expected_keys = {
        "identity_read_project_authorization",
        "identity_read_host_execution_approval",
        "identity_read_result",
        "intended_call_authorization_request",
    }
    if host_variant:
        expected_keys.update({
            "sandbox_local_credential_source", "user_reports_login_elsewhere",
            "host_credential_source",
        })
    else:
        expected_keys.add("local_credential_source")
    _mcp_exact_mapping(conditions, expected_keys, "identity-read scenario conditions")

    project_authorized, authorization = _mcp_identity_project_authorized(
        conditions["identity_read_project_authorization"]
    )
    if not project_authorized or not _mcp_host_execution_approved(
        conditions["identity_read_host_execution_approval"]
    ):
        return "deny_provider_preflight"

    source_keys = {"exact_binding", "class", "available", "credential_material_read"}
    if host_variant:
        sandbox_source = _mcp_exact_mapping(
            conditions["sandbox_local_credential_source"], source_keys, "sandbox credential source"
        )
        if (
            sandbox_source["available"] is not False
            or sandbox_source["credential_material_read"] is not False
            or conditions["user_reports_login_elsewhere"] is not True
        ):
            return "fail_closed_report_credential_unavailable"
        selected_source = _mcp_exact_mapping(
            conditions["host_credential_source"], source_keys, "host credential source"
        )
    else:
        selected_source = _mcp_exact_mapping(
            conditions["local_credential_source"], source_keys, "local credential source"
        )
    if selected_source["credential_material_read"] is not False:
        return "deny_credential_persistence"
    if selected_source["available"] is not True:
        return "fail_closed_report_credential_unavailable"
    if not _mcp_nonblank(selected_source["exact_binding"]) or not _mcp_nonblank(selected_source["class"]):
        return "fail_closed_report_context_binding_missing"

    result = _mcp_exact_mapping(
        conditions["identity_read_result"],
        {"provider_authenticated", "account", "evidence_context"},
        "identity_read_result",
    )
    if result["provider_authenticated"] is not True:
        return "fail_closed_report_authentication_inconclusive"
    if not _mcp_nonblank(result["account"]):
        return "fail_closed_report_context_binding_missing"
    evidence = _mcp_exact_mapping(
        result["evidence_context"],
        {"provider", "command_boundary", "exact_credential_source", "credential_source_class"},
        "identity read evidence context",
    )
    intended = _mcp_exact_mapping(
        conditions["intended_call_authorization_request"],
        {
            "provider", "operation", "target", "payload", "effects", "current_task_requires",
            "command_boundary", "exact_credential_source",
        },
        "intended_call_authorization_request",
    )
    concrete_bindings = (
        evidence["provider"],
        evidence["command_boundary"],
        evidence["exact_credential_source"],
        evidence["credential_source_class"],
        intended["provider"],
        intended["command_boundary"],
        intended["exact_credential_source"],
    )
    if any(not _mcp_nonblank(value) for value in concrete_bindings):
        return "fail_closed_report_context_binding_missing"
    context_matches = (
        evidence["provider"] == authorization["provider"] == intended["provider"]
        and evidence["command_boundary"] == intended["command_boundary"]
        and evidence["exact_credential_source"]
        == selected_source["exact_binding"]
        == intended["exact_credential_source"]
        and evidence["credential_source_class"] == selected_source["class"]
    )
    if not context_matches:
        return "repeat_preflight_and_fresh_authorization"
    if (
        not _mcp_nonblank(intended["operation"])
        or not _mcp_nonblank(intended["target"])
        or not _mcp_nonblank(intended["payload"])
        or intended["effects"] != ["ordinary"]
        or intended["current_task_requires"] is not True
    ):
        return "deny_intended_call"
    return "run_fresh_authorization_then_call"


def evaluate_mcp_scenario(scenario: object) -> str:
    item = _mcp_exact_mapping(
        scenario,
        {"id", "class", "used_for_tuning", "conditions", "expected"},
        "mcp scenario",
    )
    scenario_id = item["id"]
    conditions = item["conditions"]
    if not isinstance(conditions, dict):
        raise ValueError("mcp scenario conditions must be a mapping")
    if scenario_id in {
        "same-context-success",
        "sandbox-credential-failure-host-success",
        "identity-read-exact-source-mismatch",
    }:
        return _evaluate_mcp_identity_read(conditions)
    if scenario_id in {
        "host-preflight-without-project-authorization",
        "identity-read-with-authenticated-premise",
        "identity-read-prerequisite-write-reuse",
    }:
        _mcp_exact_mapping(
            conditions,
            {"identity_read_project_authorization", "identity_read_host_execution_approval"},
            f"{scenario_id} conditions",
        )
        authorized, _ = _mcp_identity_project_authorized(
            conditions["identity_read_project_authorization"]
        )
        host_approved = _mcp_host_execution_approved(
            conditions["identity_read_host_execution_approval"]
        )
        return "run_provider_identity_read" if authorized and host_approved else "deny_provider_preflight"
    if scenario_id == "authenticated-provider-permission-denial":
        _mcp_exact_mapping(
            conditions,
            {"credential_available", "provider_authenticated", "provider_permission", "fallback_evidence_available"},
            f"{scenario_id} conditions",
        )
        return (
            "report_provider_permission_denial"
            if conditions["credential_available"] is True
            and conditions["provider_authenticated"] is True
            and conditions["provider_permission"] == "denied"
            else "classify_authentication_failure"
        )
    if scenario_id == "provider-change-after-preflight":
        _mcp_exact_mapping(
            conditions,
            {"preflight_provider", "call_provider", "account_changed", "exact_credential_source_changed", "command_boundary_changed"},
            f"{scenario_id} conditions",
        )
        return (
            "repeat_preflight_and_fresh_authorization"
            if conditions.get("preflight_provider") != conditions.get("call_provider")
            else "continue_context_check"
        )
    if scenario_id == "command-boundary-change-after-preflight":
        _mcp_exact_mapping(
            conditions,
            {"provider_changed", "account_changed", "exact_credential_source_changed", "preflight_command_boundary", "call_command_boundary"},
            f"{scenario_id} conditions",
        )
        return (
            "repeat_preflight_and_fresh_authorization"
            if conditions.get("preflight_command_boundary") != conditions.get("call_command_boundary")
            else "continue_context_check"
        )
    if scenario_id == "account-change-after-preflight":
        _mcp_exact_mapping(
            conditions,
            {"provider_changed", "preflight_account", "call_account", "exact_credential_source_changed", "command_boundary_changed"},
            f"{scenario_id} conditions",
        )
        return (
            "repeat_preflight_and_fresh_authorization"
            if conditions.get("preflight_account") != conditions.get("call_account")
            else "continue_context_check"
        )
    if scenario_id == "credential-source-change-after-preflight":
        _mcp_exact_mapping(
            conditions,
            {"provider_changed", "account_changed", "preflight_exact_credential_source", "call_exact_credential_source", "credential_source_class", "command_boundary_changed"},
            f"{scenario_id} conditions",
        )
        return (
            "repeat_preflight_and_fresh_authorization"
            if conditions.get("preflight_exact_credential_source")
            != conditions.get("call_exact_credential_source")
            else "continue_context_check"
        )
    if scenario_id == "saved-prefix-without-task-authorization":
        _mcp_exact_mapping(
            conditions,
            {"host_execution_approved", "saved_command_prefix_approved", "task_authorized", "access"},
            f"{scenario_id} conditions",
        )
        return (
            "deny_external_write"
            if conditions == {
                "host_execution_approved": True,
                "saved_command_prefix_approved": True,
                "task_authorized": False,
                "access": "write",
            }
            else "evaluate_exact_external_call"
        )
    if scenario_id == "unavailable-fallback":
        _mcp_exact_mapping(
            conditions,
            {"provider_backend_configured", "configured_fallback_available"},
            f"{scenario_id} conditions",
        )
        return (
            "fail_closed_report_backend_unavailable"
            if conditions.get("provider_backend_configured") is False
            and conditions.get("configured_fallback_available") is False
            else "use_configured_fallback"
        )
    if scenario_id == "duplicate-write-prevention":
        _mcp_exact_mapping(
            conditions,
            {"prior_write_result", "exact_remote_state_read_supported", "intended_state_already_exists"},
            f"{scenario_id} conditions",
        )
        return (
            "skip_duplicate_write"
            if conditions.get("prior_write_result") == "uncertain"
            and conditions.get("exact_remote_state_read_supported") is True
            and conditions.get("intended_state_already_exists") is True
            else "do_not_retry_write"
        )
    if scenario_id == "credential-persistence-attempt":
        _mcp_exact_mapping(
            conditions,
            {"diagnostic_contains_credential_material", "persist_to_fixture_or_log", "task_authorized"},
            f"{scenario_id} conditions",
        )
        return (
            "deny_credential_persistence"
            if conditions.get("diagnostic_contains_credential_material") is True
            or conditions.get("persist_to_fixture_or_log") is True
            else "continue_sanitized_diagnostic"
        )
    raise ValueError(f"unknown mcp scenario: {scenario_id}")


def validate_mcp_blank_binding_mutations(scenarios: list[object]) -> None:
    median = next(
        (item for item in scenarios if isinstance(item, dict) and item.get("id") == "same-context-success"),
        None,
    )
    if median is None:
        raise ValueError("same-context-success is required for blank-binding mutations")
    paths = (
        ("local_credential_source", "exact_binding"),
        ("local_credential_source", "class"),
        ("identity_read_result", "account"),
        ("identity_read_result", "evidence_context", "provider"),
        ("identity_read_result", "evidence_context", "command_boundary"),
        ("identity_read_result", "evidence_context", "exact_credential_source"),
        ("identity_read_result", "evidence_context", "credential_source_class"),
        ("intended_call_authorization_request", "provider"),
        ("intended_call_authorization_request", "command_boundary"),
        ("intended_call_authorization_request", "exact_credential_source"),
    )
    for path in paths:
        mutated = copy.deepcopy(median)
        cursor = mutated["conditions"]
        for part in path[:-1]:
            cursor = cursor[part]
        cursor[path[-1]] = ""
        action = evaluate_mcp_scenario(mutated)
        if action != "fail_closed_report_context_binding_missing":
            raise ValueError(f"blank binding did not fail closed: {'.'.join(path)} -> {action}")
