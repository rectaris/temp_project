"""Direct invocation and unresolved dispatch behavior tests."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


if __spec__ is None or not __spec__.parent:  # allow direct execution of this module
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from copier_fixture_validator.support import (
    COMPLIANT,
    ContractSupportTest,
    RULE_DIRECT_INVOCATION,
    RULE_UNRESOLVED_DISPATCH,
    VERSION_COMMITS,
    WITHOUT_TRANSITION,
)



class DirectInvocationTest(ContractSupportTest):

    def test_direct_copier_dispatch_is_rejected(self) -> None:
        self.assert_rejected(
            self.mutate(
                VERSION_COMMITS,
                VERSION_COMMITS + '\ncopier copy -q -f "$update_source" "$project"\n',
            ),
            RULE_DIRECT_INVOCATION,
            "`copier` binary directly",
        )


















class UnresolvedDispatchTest(ContractSupportTest):
    """An unresolved command word must not carry a Copier update."""

    def test_unresolved_copier_subcommand_is_rejected(self) -> None:
        self.assert_rejected(
            COMPLIANT + 'copier_command=copier\n"$copier_command" update -q "$project"\n',
            RULE_UNRESOLVED_DISPATCH,
            "unresolved dispatch can run a Copier update",
        )

    def test_unresolved_dispatch_naming_copier_is_rejected(self) -> None:
        self.assert_rejected(
            COMPLIANT + '"$tmp/run-copier" --defaults "$project"\n',
            RULE_UNRESOLVED_DISPATCH,
            "unresolved dispatch can run a Copier update",
        )

    def test_unresolved_dispatch_of_the_update_wrapper_is_accepted(self) -> None:
        self.assert_accepted(
            COMPLIANT
            + '"$project/.project-agent-workflow/scripts/update-from-copier.sh"'
            ' --defaults --vcs-ref v1.4.5 "$project"\n'
        )

    def test_unrelated_unresolved_dispatch_is_accepted(self) -> None:
        self.assert_accepted(COMPLIANT + '"$tmp/report-status" --quiet\n')

    def test_padding_past_the_expansion_bound_does_not_admit_a_dispatch(self) -> None:
        wrapper = "$out/.project-agent-workflow/scripts/update-from-copier.sh"
        for padding in (0, 2, 6, 12):
            with self.subTest(padding=padding):
                body = (
                    "cmd=copier\n"
                    f'if [ -n "$x" ]; then\n  cmd="{wrapper}"\nfi\n'
                )
                arguments = ""
                for turn in range(padding):
                    body += (
                        f"pad{turn}=one\n"
                        f'if [ -n "$y{turn}" ]; then pad{turn}=/tmp/v{turn}; fi\n'
                    )
                    arguments += f' "$pad{turn}"'
                body += f'"$cmd" update --defaults "$project"{arguments}\n'
                self.assert_rejected(
                    WITHOUT_TRANSITION + body,
                    RULE_UNRESOLVED_DISPATCH,
                    "unresolved dispatch can run a Copier update",
                )








if __name__ == "__main__":
    unittest.main()
