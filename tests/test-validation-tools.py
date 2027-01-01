#!/usr/bin/env python3
"""Aggregate entrypoint for validation-tool test domains."""

from __future__ import annotations

import unittest

from validation_tools.changes import ValidateChangesTest
from validation_tools.execution_state_core import (
    DelegatedWriteTrialTest,
    HistoryReplayTest,
    NecessityExecutionTest,
    SpecificationAliasTest,
    StandingDelegatedWriteTest,
)
from validation_tools.external import RootExternalServicePolicyTest
from validation_tools.generated import (
    GeneratedCiTest,
    LegacyExternalServiceMigrationTest,
    SecurityStaticCheckTest,
)
from validation_tools.plan import PlanValidationCommandsTest
from validation_tools.parent_authority import ParentAuthorityTest
from validation_tools.member_snapshots import MemberSnapshotsTest
from validation_tools.native_request_frames import NativeRequestFramesTest
from validation_tools.native_review_inputs import NativeReviewInputsTest
from validation_tools.publication_preflight import PublicationPreflightTest
from validation_tools.process_runtime import ProcessRuntimeTest
from validation_tools.pr_review_intake import PrReviewIntakeTest
from validation_tools.python_lint import PythonLintTest
from validation_tools.plan_authoring import PlanAuthoringInRepositoryTest, PlanAuthoringTest
from validation_tools.release_skill import (
    ReleaseRunbookExampleTest,
    ReleaseSkillDetectionTest,
    ReleaseSkillStructureTest,
)
from validation_tools.selector_agreement import SelectorAgreementTest
from validation_tools.smoke_source import SmokeCopySelectionTest, SmokeSourceTest
from opencode_go_helpers import (
    OpenCodeGoConfigurationTests,
    OpenCodeGoSandboxTests,
    ReadOnlyEvidenceTests,
    ReadOnlyInputSnapshotTests,
    ReadOnlyInvocationTests,
    ReadOnlyLayoutTests,
    ReadOnlyResolutionTests,
    RealOpenCodeConformanceTests,
)
from opencode_go_transport import (
    AuthorizationGateTests,
    BoundaryConfigurationTests,
    BudgetTests,
    CredentialBoundaryTests,
    OrdinaryInferencePathTests,
    ProcessLifetimeTests,
    RequestAdmissionTests,
    SandboxedCredentialIsolationTests,
    UpstreamOutcomeTests,
)
from validation_tools.worker_backend_registry import WorkerBackendRegistryTests
from validation_tools.worktrees import (
    ManagedPlanWorktreesTest,
    ParentDirectMemberHandoffTest,
    PlanIdentifierReservationTest,
    TaskPublicationTest,
    TaskWorktreeGuardTest,
)


if __name__ == "__main__":
    unittest.main()
