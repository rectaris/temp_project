#!/usr/bin/env python3
"""Aggregate entrypoint for the Copier fixture validator test domains.

Every fixture the domains use is written in `copier_fixture_validator/support.py`.
The runtime candidate `tests/copier-update.sh` is never read as expected output and
is never executed, so the contract is proven against supplied bytes only.
"""

from __future__ import annotations

import unittest

from copier_fixture_validator.contract import (
    AcceptedFixtureTest,
    CommandLineTest,
    ModuleBoundaryTest,
    StructureRejectionTest,
    VersionCommitTest,
    VersionTagExistenceTest,
)
from copier_fixture_validator.inventory import (
    IndirectDispatchTest,
    InventoryDeclarationTest,
    InventoryRegionTest,
    OperandReadingTest,
    PositionalParameterTest,
)
from copier_fixture_validator.execution import (
    DirectInvocationTest,
    UnresolvedDispatchTest,
)
from copier_fixture_validator.grammar import (
    CommandShadowingTest,
    NameBindingTest,
    SourcedLibraryTest,
    UnacceptedCommandTest,
    WordGrammarTest,
)
from copier_fixture_validator.placement import (
    TrailingSeparatorDestinationTest,
)


if __name__ == "__main__":
    unittest.main()
