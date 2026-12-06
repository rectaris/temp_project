#!/usr/bin/env python3
"""Behavior tests for the bounded shell function table."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from project_workflow import shell_functions  # noqa: E402
from project_workflow.shell_functions import (  # noqa: E402
    FunctionTable,
    ShellFunctionError,
    derive,
)
from project_workflow.shell_lexical import project  # noqa: E402


class FunctionTableSupportTest(unittest.TestCase):
    def table(self, source: str) -> FunctionTable:
        return derive(project(source))

    def names(self, source: str) -> tuple[str, ...]:
        return self.table(source).names

    def assert_rejected(self, source: str, expected: str) -> None:
        with self.assertRaises(ShellFunctionError) as raised:
            self.table(source)
        self.assertIn(expected, str(raised.exception))


class AcceptedDeclarationTest(FunctionTableSupportTest):
    def test_unique_top_level_declarations_form_the_table(self) -> None:
        source = "a() {\n  echo x\n}\nb() { echo y; }\na\n"
        table = self.table(source)
        self.assertEqual(table.names, ("a", "b"))
        self.assertEqual(len(table), 2)
        self.assertIn("a", table)
        self.assertNotIn("missing", table)
        self.assertIs(table.get("missing"), None)
        self.assertEqual([declaration.name for declaration in table], ["a", "b"])

    def test_declaration_records_its_exact_name_and_brace_span(self) -> None:
        source = "outer() {\n  inner_call arg\n}\ntrailing\n"
        declaration = self.table(source)["outer"]
        self.assertEqual(declaration.name_token.text, "outer")
        self.assertEqual(declaration.open_brace.text, "{")
        self.assertEqual(declaration.close_brace.text, "}")
        self.assertEqual(declaration.start.line, 1)
        self.assertEqual(declaration.end.line, 3)
        self.assertEqual(
            [token.text for token in declaration.body],
            ["\n", "inner_call", "arg", "\n"],
        )

    def test_brace_in_argument_position_does_not_close_the_body(self) -> None:
        declaration = self.table("f() { echo } ; }\n")["f"]
        self.assertEqual(
            [token.text for token in declaration.body], ["echo", "}", ";"]
        )
        self.assertEqual(declaration.close_brace.start.column, 16)

    def test_missing_name_raises_key_error(self) -> None:
        with self.assertRaises(KeyError):
            self.table("a() { :; }\n")["b"]

    def test_derivation_requires_checked_lexical_records(self) -> None:
        with self.assertRaises(ShellFunctionError):
            derive("a() { :; }\n")  # type: ignore[arg-type]

    def test_body_compound_commands_do_not_leave_the_declaration(self) -> None:
        source = (
            "f() {\n"
            "  for value in 1 2; do echo $value; done\n"
            "  while read line; do echo $line; done\n"
            "  if test -n x; then echo y; else echo z; fi\n"
            "  case $1 in (a) echo a;; b) echo b;; esac\n"
            "  { echo grouped; }\n"
            "  ( echo subshell )\n"
            "}\n"
            "g() { :; }\n"
        )
        self.assertEqual(self.names(source), ("f", "g"))

    def test_top_level_case_and_loops_do_not_declare_functions(self) -> None:
        self.assertEqual(self.names("case x in (a) b;; c) d;; esac\n"), ())
        self.assertEqual(self.names("for i in 1 2; do echo $i; done\n"), ())
        self.assertEqual(self.names("{ a; }\nf() { :; }\n"), ("f",))

    def test_top_level_records_exclude_function_bodies_and_blocks(self) -> None:
        table = self.table("f() {\n  hidden\n}\nvisible\nif x; then blocked; fi\n")
        self.assertEqual([token.text for token in table.top_level], ["visible"])

    def test_prefixes_and_redirections_do_not_break_derivation(self) -> None:
        source = "A=1 B=2 >out 2>&1 command arg\nf() { :; }\n"
        self.assertEqual(self.names(source), ("f",))

    def test_declaration_after_a_line_continuation_is_accepted(self) -> None:
        source = "f() \\\n{\n  :\n}\n"
        self.assertEqual(self.names(source), ("f",))

    def test_declaration_separated_by_a_comment_is_accepted(self) -> None:
        self.assertEqual(self.names("f() # note\n{\n  :\n}\n"), ("f",))
        self.assertEqual(self.names("f()\n{\n  :\n}\n"), ("f",))

    def test_case_arms_are_tracked_without_declaring_functions(self) -> None:
        self.assertEqual(self.names("case x in (p) a;; q) b;; esac\n"), ())
        self.assertEqual(self.names("case x in a|b) c;; *) d;; esac\n"), ())
        self.assertEqual(self.names("case x in esac\n"), ())
        source = (
            "f() {\n"
            "  case $1 in\n"
            "    a|b) case $2 in (c) x ;; esac ;;\n"
            "    *) y ;;\n"
            "  esac\n"
            "}\n"
            "g() { :; }\n"
        )
        self.assertEqual(self.names(source), ("f", "g"))

    def test_a_select_loop_is_rejected_naming_the_loop(self) -> None:
        for source in (
            "select dest in one two; do\n  printf %s \"$dest\"\n  break\ndone\n",
            "command select dest in one; do :; done\n",
        ):
            with self.subTest(source=source):
                self.assert_rejected(source, "`select` loop")

    def test_a_command_lookup_runs_no_rejected_command(self) -> None:
        # `command -v` and `command -V` only print a description of the
        # named command, so a lookup of `select` or `eval` runs neither.
        # A redirection written before the name, numbered or not, only
        # redirects the description the lookup prints.
        for source in (
            "command -v select\n",
            "command -V select\n",
            "command -v eval\n",
            "command -v >/dev/null select\n",
            "command >/dev/null -v select\n",
            "command -v 2>/dev/null select\n",
            "command -v 2>/dev/null eval\n",
            "command 2>/dev/null -v select\n",
            "f() {\n  command -v select\n}\n",
            "f() {\n  command -v >/dev/null select\n}\n",
            "f() {\n  command -v 2>/dev/null select\n}\n",
        ):
            with self.subTest(source=source):
                self.assertEqual(self.names(source), ("f",) if source.startswith("f()") else ())

    def test_a_launcher_option_operand_runs_no_rejected_command(self) -> None:
        # The word an option of a transparent prefix takes as its operand
        # names no command: `env -u select printf` runs `printf`, because
        # `select` is the name `-u` removes from the environment, and
        # `exec -a select printf` runs `printf` under the name `select`.
        for source in (
            "env -u select printf %s ok\n",
            "env --unset select printf %s ok\n",
            "env -uselect printf %s ok\n",
            "exec -a select printf %s ok\n",
            "exec -aselect printf %s ok\n",
            "env -u eval printf %s ok\n",
            "f() {\n  env -u select printf %s ok\n}\n",
        ):
            with self.subTest(source=source):
                self.assertEqual(self.names(source), ("f",) if source.startswith("f()") else ())

    def test_a_command_after_a_launcher_option_operand_is_still_rejected(
        self,
    ) -> None:
        # Once the option's operand is consumed, the next word is the
        # command the prefix runs, so a loop written there is a loop.
        self.assert_rejected(
            "env -u FOO select dest in one; do :; done\n",
            "`select` loop",
        )
        self.assert_rejected(
            "env select dest in one; do :; done\n",
            "`select` loop",
        )

    def test_an_attached_split_string_supplies_the_command(self) -> None:
        # The string attached to `env`'s split-string option supplies the
        # command the prefix runs, so the word after the option is that
        # command's argument: `env -Sprintf select` prints `select`, it
        # opens no `select` loop, in either spelling of the option.
        for source in (
            "env -Sprintf select\n",
            "env --split-string=printf select\n",
            "f() {\n  env -Sprintf select\n}\n",
        ):
            with self.subTest(source=source):
                self.assertEqual(self.names(source), ("f",) if source.startswith("f()") else ())

    def test_a_separate_split_string_supplies_the_command_after_its_options(
        self,
    ) -> None:
        # A split string written as the following word is read as its own
        # words: its environment options and their operands come first,
        # and the first word after them is the command the prefix runs.
        # `env -S "-u FOO printf" select` runs `printf` with `select` as
        # its argument, so it opens no `select` loop, in either spelling
        # of the option.
        for source in (
            'env -S "-u FOO printf" select\n',
            'env --split-string "-u FOO printf" select\n',
            'env -S "FOO=bar printf" select\n',
            'f() {\n  env -S "-u FOO printf" select\n}\n',
        ):
            with self.subTest(source=source):
                self.assertEqual(self.names(source), ("f",) if source.startswith("f()") else ())

    def test_a_separate_split_string_naming_a_rejected_command_is_rejected(
        self,
    ) -> None:
        # The command a separate split string supplies is the command
        # `env` runs, even when environment options precede it inside the
        # string, so a string naming a rejected command is rejected.
        self.assert_rejected('env -S "select dest" x\n', "`select` loop")
        self.assert_rejected('env -S "-u FOO eval" x\n', "dynamic `eval` command")

    def test_a_separate_split_string_without_a_command_keeps_the_following_word(
        self,
    ) -> None:
        # A split string of only environment options supplies no command,
        # so the word written after it is the command the prefix runs:
        # an ordinary command there is accepted, and a loop written there
        # is still a loop.
        self.assertEqual(self.names('env -S "-u FOO" printf select\n'), ())
        self.assert_rejected(
            'env -S "-u FOO" select dest in one; do :; done\n',
            "`select` loop",
        )

    def test_a_whitespace_only_attached_split_string_supplies_no_command(
        self,
    ) -> None:
        # A split string of only whitespace splits into no words, so it
        # supplies no command and raises nothing: the word written after
        # the option is the command the prefix runs, and a word after
        # that is its argument, in either spelling of the option.
        for source in (
            "env -S' ' printf select\n",
            "env --split-string=' ' printf select\n",
        ):
            with self.subTest(source=source):
                self.assertEqual(self.names(source), ())

    def test_a_command_after_a_whitespace_only_split_string_is_still_rejected(
        self,
    ) -> None:
        # The whitespace-only string supplies no command, so a loop
        # written after the option is the command the prefix runs.
        self.assert_rejected(
            "env -S' ' select dest in one; do :; done\n",
            "`select` loop",
        )

    def test_an_attached_split_string_naming_a_rejected_command_is_rejected(
        self,
    ) -> None:
        # The attached string's first word is the command `env` runs, so
        # a string naming a rejected command is rejected attached, too.
        self.assert_rejected("env -Sselect dest in one; do :; done\n", "`select` loop")
        self.assert_rejected("env --split-string=eval x\n", "dynamic `eval` command")

    def test_a_quoted_split_string_operand_is_one_word(self) -> None:
        # `env` splits its string with its own quoting, so the operand
        # of `-u` in `"-u 'FOO select BAR' printf"` is the single word
        # `FOO select BAR` and `printf` is the command the string
        # supplies: the `select` inside the quotes is operand text, not
        # a loop, in the separate and attached spellings alike.
        for source in (
            'env -S "-u \'FOO select BAR\' printf" ok\n',
            'env --split-string "-u \'FOO select BAR\' printf" ok\n',
            'env "-S-u \'FOO select BAR\' printf" ok\n',
            'env --split-string="-u \'FOO select BAR\' printf" ok\n',
            'env -S "-u \\"FOO select BAR\\" printf" ok\n',
        ):
            with self.subTest(source=source):
                self.assertEqual(self.names(source), ())

    def test_a_quoted_command_inside_a_split_string_is_still_rejected(
        self,
    ) -> None:
        # Quoting inside the string groups words without hiding the
        # command they spell: a command name assembled from quoted
        # pieces, or written inside quotes of its own, is the command
        # `env` runs and is rejected as before.
        self.assert_rejected("env -S \"s'elect' dest\" x\n", "`select` loop")
        self.assert_rejected("env -S \"'eval' x\" y\n", "dynamic `eval` command")
        self.assert_rejected(
            "env -S \"-u 'FOO BAR' select\" x\n",
            "`select` loop",
        )

    def test_a_separator_escape_ends_the_word_it_stands_in(self) -> None:
        # Outside quotes, `\_` is an argument separator in `env`'s own
        # splitting, not part of a word: `printf\_` supplies `printf`,
        # so the word after the option is its argument, and inside the
        # string an option's operand ends where the separator stands,
        # so the word after it is the command the string supplies.
        self.assertEqual(self.names("env -S 'printf\\_' select\n"), ())
        self.assert_rejected(
            'env -S "-u a\\_select printf" x\n',
            "`select` loop",
        )

    def test_a_separator_escape_inside_double_quotes_is_a_space(self) -> None:
        # Inside double quotes, `\_` reads as a space inside the word,
        # so the quoted text is one operand of `-u` and the word after
        # it is the command the string supplies.
        self.assert_rejected(
            'env -S "-u \\"FOO\\_BAR\\" select" x\n',
            "`select` loop",
        )
        self.assertEqual(
            self.names('env -S "-u \\"FOO\\_BAR\\" printf" ok\n'),
            (),
        )

    def test_a_hash_escape_is_a_word_character(self) -> None:
        # `\#` reads as a hash inside the word it stands in, not as the
        # comment an unquoted `#` at a word's start would open, so the
        # string still supplies `printf` and the word after the option
        # is its argument.
        self.assertEqual(self.names("env -S 'printf \\#foo' select\n"), ())
        self.assertEqual(self.names("env -S 'printf a\\#b' select\n"), ())

    def test_a_split_string_ending_on_an_option_takes_its_operand_from_the_following_words(
        self,
    ) -> None:
        # A split string that ends with an option still owing its
        # operand takes that operand from the words written after the
        # string, as `env` takes it from its remaining arguments:
        # `env -S '-u' select printf` removes `select` from the
        # environment and runs `printf`, in the separate and attached
        # spellings alike. The word after the operand is the command,
        # and a loop written there is still a loop.
        self.assertEqual(self.names("env -S '-u' select printf\n"), ())
        self.assertEqual(self.names('env "-S-u" select printf\n'), ())
        self.assert_rejected(
            "env -S '-u' printf select dest in one; do :; done\n",
            "`select` loop",
        )

    def test_a_nested_split_string_at_the_end_of_a_split_string(self) -> None:
        # A split string that ends with a nested split-string option
        # takes its string from the words written after it, and that
        # string supplies the command the prefix runs.
        self.assertEqual(self.names("env -S '-S' printf select\n"), ())
        self.assert_rejected("env -S '-S' select dest\n", "`select` loop")

    def test_an_escaped_quote_inside_single_quotes_does_not_close_the_string(
        self,
    ) -> None:
        # Inside single quotes `env` still reads `\'` and `\\` as the
        # character they escape, so `'FOO\' select BAR'` is one word
        # holding a quote — the operand of `-u` — and the string
        # supplies `printf`; the word written after the option is that
        # command's argument, not a loop of its own.
        self.assertEqual(
            self.names("env -S \"-u 'FOO\\' select BAR' printf\" select\n"),
            (),
        )

    def test_every_documented_whitespace_separates_split_string_words(self) -> None:
        # `env` treats carriage returns, vertical tabs, and form feeds
        # as word separators in a split string, like spaces, tabs, and
        # newlines, so each of these strings supplies `printf` after
        # the `-u` option and its operand, and the word written after
        # the option is that command's argument.
        for separator in ("\r", "\v", "\f"):
            self.assertEqual(
                self.names(f"env -S '-u FOO{separator}printf' select\n"),
                (),
            )

    def test_an_unambiguous_long_option_abbreviation_takes_its_operand(self) -> None:
        # GNU programs accept an abbreviation of a long option when it
        # matches exactly one of them, so `--un` is `--unset` and the
        # word after it is that option's operand, not the command:
        # `env --un select printf` runs `printf`. The abbreviation of
        # `--split-string` supplies its string the same way.
        self.assertEqual(self.names("env --un select printf\n"), ())
        self.assertEqual(self.names("env --sp printf select\n"), ())
        self.assert_rejected(
            "env --un printf select dest in one; do :; done\n",
            "`select` loop",
        )

    def test_an_expansion_in_a_split_strings_arguments_keeps_its_command(self) -> None:
        # A `${NAME}` expansion is replaced by its value as one word,
        # so a string whose command stands before the expansion still
        # supplies that command, and the word written after the option
        # is its argument: `env -S 'printf %s ${HOME}' select` runs
        # `printf`. An expansion in command position names a command
        # this reader cannot know, and the words after it are that
        # command's arguments, not a command of their own.
        self.assertEqual(self.names("env -S 'printf %s ${HOME}' select\n"), ())
        self.assertEqual(self.names("env -S '${HOME}' select dest\n"), ())

    def test_a_word_of_nothing_but_unquoted_expansions_may_supply_no_word(self) -> None:
        # An unset variable expands to nothing, so a word of nothing
        # but unquoted expansions may not stand in the arguments at
        # all: whether `-u` in `-u ${NAME} select printf` takes the
        # expansion or `select` as its operand cannot be known, and
        # the reading settles nothing. A quoted expansion always
        # supplies its word, so there `select` is the command.
        self.assertEqual(
            self.names("env -S '-u ${NAME} select printf' ok\n"),
            (),
        )
        self.assert_rejected(
            "env -S '-u \"${NAME}\" select printf' ok\n",
            "`select` loop",
        )

    def test_an_expansion_in_an_option_name_leaves_the_scan_unknown(self) -> None:
        # An expansion standing in an option's name leaves which
        # option it is unknown, so the string settles no command and
        # the word written after the option is not read as one:
        # `env -S '-${OPT} printf' select` may run `printf` through an
        # option this reader cannot name.
        self.assertEqual(self.names("env -S '-${OPT} printf' select\n"), ())
        self.assertEqual(self.names("env -S '--${OPT} printf' select\n"), ())

    def test_a_numbered_redirection_launches_no_lookup_by_itself(self) -> None:
        # The descriptor and its redirection are consumed, but the word
        # after them keeps its own role: a `select` written there without
        # a lookup option is a loop, and an `eval` behind a plain prefix
        # still runs.
        self.assert_rejected(
            "command 2>/dev/null select dest in one; do :; done\n",
            "`select` loop",
        )
        self.assert_rejected("builtin 2>/dev/null eval\n", "dynamic `eval` command")

    def test_command_preceding_a_subshell_is_not_a_declaration(self) -> None:
        self.assertEqual(self.names("if ( x ); then y; fi\nf() { :; }\n"), ("f",))


class RejectedDeclarationTest(FunctionTableSupportTest):
    def test_duplicate_declaration_is_rejected(self) -> None:
        self.assert_rejected("a() { :; }\na() { :; }\n", "duplicate function declaration")

    def test_nested_declaration_is_rejected(self) -> None:
        self.assert_rejected("a() {\n  b() { :; }\n}\n", "not at the top level")
        self.assert_rejected("{ a() { :; }; }\n", "not at the top level")
        self.assert_rejected("( a() { :; } )\n", "not at the top level")

    def test_conditional_and_loop_enclosed_declarations_are_rejected(self) -> None:
        self.assert_rejected("if x; then a() { :; }; fi\n", "not at the top level")
        self.assert_rejected("while x; do a() { :; }; done\n", "not at the top level")
        self.assert_rejected("for i in 1; do a() { :; }; done\n", "not at the top level")
        self.assert_rejected("case x in (p) a() { :; };; esac\n", "not at the top level")

    def test_piped_and_listed_declarations_are_rejected(self) -> None:
        self.assert_rejected("x | a() { :; }\n", "not a complete top-level command")
        self.assert_rejected("x && a() { :; }\n", "not a complete top-level command")
        self.assert_rejected("x || a() { :; }\n", "not a complete top-level command")
        self.assert_rejected("! a() { :; }\n", "not a complete top-level command")

    def test_declaration_inside_a_command_substitution_is_rejected(self) -> None:
        self.assert_rejected("x=$(a() { :; })\n", "not at the top level")
        self.assert_rejected(
            "cat <<EOF\n$(a() { :; })\nEOF\n", "not at the top level"
        )

    def test_command_prefixes_leave_no_eval_unchecked(self) -> None:
        # `command`, `builtin`, and `time` run `eval` in the current shell.
        # `exec`, `env`, and `nohup` cannot, and are conservative over-rejection.
        for source in (
            "command eval 'g() { :; }'\n",
            "builtin eval 'g() { :; }'\n",
            "time eval 'g() { :; }'\n",
            "time command eval 'g() { :; }'\n",
            "command command eval 'g() { :; }'\n",
            "command -p eval 'g() { :; }'\n",
            "env FOO=1 eval 'g() { :; }'\n",
            "exec eval 'g() { :; }'\n",
            "nohup eval 'g() { :; }'\n",
            "f() {\n  command eval 'g() { :; }'\n}\n",
            "x=$(command eval 'g() { :; }')\n",
        ):
            with self.subTest(source=source):
                self.assert_rejected(source, "dynamic `eval` command")

    def test_a_function_may_be_named_after_a_command_prefix(self) -> None:
        self.assertEqual(self.names("env() { echo hi; }\nf() { :; }\n"), ("env", "f"))
        self.assertEqual(self.names("command() { :; }\ntime() { :; }\n"), ("command", "time"))

    def test_declaration_after_a_line_operator_newline_is_rejected(self) -> None:
        for source in (
            "cat |\nf() { :; }\n",
            "cat |\n\n\nf() { :; }\n",
            "cat | \\\nf() { :; }\n",
            "false &&\nf() { :; }\n",
            "true ||\nf() { :; }\n",
            "a | b |\nf() { :; }\n",
        ):
            with self.subTest(source=source):
                self.assert_rejected(source, "not a complete top-level command")

    def test_a_completed_list_still_permits_a_later_declaration(self) -> None:
        for source in (
            "a | b\nf() { :; }\n",
            "cat;\nf() { :; }\n",
            "case x in (a) b;; esac\nf() { :; }\n",
            "if x; then y; fi\nf() { :; }\n",
            "a &\nf() { :; }\n",
        ):
            with self.subTest(source=source):
                self.assertEqual(self.names(source), ("f",))

    def test_transparent_prefix_still_accepts_an_ordinary_command(self) -> None:
        self.assertEqual(self.names("command ls -l\nf() { :; }\n"), ("f",))
        self.assertEqual(self.names("env FOO=1 printf x\nf() { :; }\n"), ("f",))

    def test_subshell_terminated_declaration_is_rejected(self) -> None:
        self.assert_rejected(
            "f() { :; } | cat\n", "not a complete top-level command"
        )
        self.assert_rejected("f() { :; } &\n", "not a complete top-level command")
        self.assert_rejected(
            "cat | f() { :; }\n", "not a complete top-level command"
        )

    def test_asynchronous_and_or_list_declaration_is_rejected(self) -> None:
        # `&` makes the whole and-or list run in a subshell, so the declaration
        # never reaches the current shell even though `&&` follows the body.
        for source in (
            "f() { :; } && ls &\n",
            "f() { :; } || ls &\n",
            "f() { :; } && a && b &\n",
            "f() { :; } && a | b &\n",
            "f() { :; } &&\nls &\n",
            "f() { :; } >o && ls &\n",
            "f() { :; } && ls &\ng() { :; }\n",
            "f() { :; } && { a; b; } &\n",
            "f() { :; } && (a) &\n",
            "f() { :; } && case x in a) b;; esac &\n",
            "f() { :; } && if x; then y; fi &\n",
        ):
            with self.subTest(source=source):
                self.assert_rejected(source, "not a complete top-level command")

    def test_current_shell_terminated_declaration_is_accepted(self) -> None:
        self.assertEqual(self.names("f() { :; } >log 2>&1\ng() { :; }\n"), ("f", "g"))
        self.assertEqual(self.names("f() { :; } && g\n"), ("f",))
        self.assertEqual(self.names("f() { :; }"), ("f",))
        self.assertEqual(self.names("f() { :; } && h"), ("f",))
        self.assertEqual(self.names("f() { :; } && true ;\n"), ("f",))
        self.assertEqual(self.names("f() { :; } && ls | cat\n"), ("f",))
        self.assertEqual(self.names("f() { :; } ; true &\n"), ("f",))
        self.assertEqual(self.names("f() { :; } ; { a; b; } &\n"), ("f",))
        self.assertEqual(self.names("true &\nf() { :; }\n"), ("f",))
        self.assertEqual(self.names("f() { :; }\ng() { :; } && h\n"), ("f", "g"))
        # An `&` nested inside a compound command does not make the list async.
        self.assertEqual(self.names("f() { :; } && { a & }\n"), ("f",))
        self.assertEqual(self.names("f() { :; } && if x; then y & fi\n"), ("f",))
        self.assertEqual(self.names("f() { :; } && ( a & )\n"), ("f",))

    def test_hidden_regions_inside_expansions_are_walked(self) -> None:
        for source in (
            'x="$(eval z)"\n',
            "x=${y:-$(eval z)}\n",
            "x=$(( $(eval z) ))\n",
            'x="prefix $(outer $(eval z))"\n',
            "cat <<EOF\n${y:-$(eval z)}\nEOF\n",
        ):
            with self.subTest(source=source):
                self.assert_rejected(source, "dynamic `eval` command")

    def test_hidden_declarations_inside_expansions_are_rejected(self) -> None:
        for source in (
            'x="$(g() { :; })"\n',
            "x=${y:-$(g() { :; })}\n",
            "x=$(outer $(g() { :; }))\n",
        ):
            with self.subTest(source=source):
                self.assert_rejected(source, "not at the top level")

    def test_dynamic_command_words_are_reported_not_silently_trusted(self) -> None:
        table = self.table(
            '"$root/run.sh" arg\n$cmd other\nf() { $inner; }\nx=$(command $nested arg)\n'
        )
        self.assertEqual(
            [token.text for token in table.dynamic_commands],
            ['"$root/run.sh"', "$cmd", "$inner", "$nested"],
        )
        self.assertFalse(table.is_fully_resolved)
        resolved = self.table("literal arg\nf() { :; }\n")
        self.assertEqual(resolved.dynamic_commands, ())
        self.assertTrue(resolved.is_fully_resolved)

    def test_a_quoted_equals_sign_makes_a_command_word_not_an_assignment(self) -> None:
        # bash, bash --posix, dash, and busybox ash all agree on this split:
        # the `=` must be unquoted for the word to be an assignment.
        for source in (
            '"a"=1 arg\n',
            "'a'=1 arg\n",
            'a"="1 arg\n',
            "a'='1 arg\n",
            'a"x"=1 arg\n',
            "a\\=1 arg\n",
            "a$e=1 arg\n",
        ):
            with self.subTest(source=source):
                table = self.table(source)
                self.assertEqual(len(table.top_level), 1)
                self.assertEqual(table.top_level[0].start.column, 1)
        unquoted = self.table("a=1 arg\n").top_level
        self.assertEqual(len(unquoted), 1)
        self.assertEqual(unquoted[0].start.column, 5)
        continued = self.table("a\\\n=1 arg\nf() { :; }\n")
        self.assertEqual(continued.names, ("f",))
        self.assertEqual([token.text for token in continued.top_level], ["arg"])

    def test_assignment_prefixes_are_not_command_words(self) -> None:
        table = self.table('src=$1\nrel=${path#./}\na=b=c\nf() { :; }\n')
        self.assertEqual(table.names, ("f",))
        self.assertEqual(table.dynamic_commands, ())
        self.assertEqual(table.top_level, ())

    def test_dynamic_declaration_paths_are_rejected(self) -> None:
        self.assert_rejected('eval "a() { :; }"\n', "dynamic `eval` command")
        self.assert_rejected("x=$(eval y)\n", "dynamic `eval` command")
        self.assert_rejected("cat <<EOF\n$(eval y)\nEOF\n", "dynamic `eval` command")
        self.assert_rejected("f() {\n  eval y\n}\n", "dynamic `eval` command")
        self.assert_rejected("function a { :; }\n", "`function` keyword declaration")

    def test_split_declaration_is_rejected(self) -> None:
        self.assert_rejected("a(\n)\n{ :; }\n", "is not a function declaration")
        self.assert_rejected("a (\n) { :; }\n", "is not a function declaration")

    def test_non_brace_body_is_rejected(self) -> None:
        self.assert_rejected("a() ( echo x )\n", "function body must be a brace group")
        self.assert_rejected("a()\n", "function body must be a brace group")
        self.assert_rejected("a() if x; then y; fi\n", "function body must be a brace group")

    def test_non_literal_or_invalid_name_is_rejected(self) -> None:
        self.assert_rejected('"$name"() { :; }\n', "exact literal name")
        self.assert_rejected("a-b() { :; }\n", "exact literal name")
        self.assert_rejected("if() { :; }\n", "unexpected `}`")

    def test_unterminated_structures_are_rejected(self) -> None:
        self.assert_rejected("a() {\n  echo x\n", "function body is not terminated")
        self.assert_rejected("if x; then y\n", "unterminated `fi` block")
        self.assert_rejected("a() { :; }\n)\n", "unbalanced closing parenthesis")

    def test_rejection_reports_an_exact_source_position(self) -> None:
        with self.assertRaises(ShellFunctionError) as raised:
            self.table("a() { :; }\nb() {\n  c() { :; }\n}\n")
        self.assertEqual(raised.exception.position.line, 3)
        self.assertEqual(raised.exception.position.column, 3)


class SuppliedScriptTest(FunctionTableSupportTest):
    def test_repository_scripts_derive_a_unique_table(self) -> None:
        expected = {
            "tests/smoke.sh": "run_root_python",
            "scripts/context-compress.sh": "usage",
            "tests/lib-copier.sh": "run_copier",
            "scripts/lint-project-workflow.sh": "check_hook_activation",
            "tests/copier-update.sh": "cleanup",
        }
        for relative, name in expected.items():
            with self.subTest(relative=relative):
                table = derive(project((ROOT / relative).read_bytes()))
                self.assertIn(name, table)
                self.assertEqual(len(set(table.names)), len(table.names))

    def test_scripts_without_declarations_derive_an_empty_table(self) -> None:
        for relative in ("tests/copier-minimum.sh",):
            with self.subTest(relative=relative):
                self.assertEqual(derive(project((ROOT / relative).read_bytes())).names, ())

    def test_copier_fixture_declares_its_helpers_at_the_top_level(self) -> None:
        fixture = (ROOT / "tests/copier-update.sh").read_bytes()
        table = derive(project(fixture))
        self.assertIn("run_pr_refresh_case", table)
        self.assertIn("run_comparison_input_case", table)
        self.assertEqual(len(set(table.names)), len(table.names))

    def test_module_never_executes_or_imports_the_supplied_script(self) -> None:
        text = (ROOT / "scripts/project_workflow/shell_functions.py").read_text(
            encoding="utf-8"
        )
        for forbidden in ("subprocess", "os.system", "importlib", "exec(", "eval("):
            self.assertNotIn(forbidden, text)
        self.assertNotIn("shell_lexical.project", text)
        self.assertNotIn("def project", text)

    def test_derivation_is_deterministic(self) -> None:
        source = "a() {\n  echo $(inner)\n}\nb() { :; }\n"
        first = self.table(source)
        second = self.table(source)
        self.assertEqual(first.names, second.names)
        self.assertEqual(first.declarations, second.declarations)


if __name__ == "__main__":
    unittest.main()
