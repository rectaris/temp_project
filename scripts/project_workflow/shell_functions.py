"""Bounded unique top-level function table over checked lexical records.

The table consumes only the lexical records emitted by the checked bounded
shell lexical projection. It never re-tokenizes supplied bytes and never
executes, sources, or imports the supplied script. Every alternate, hidden, or
dynamic declaration path is rejected instead of producing a partial table.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator

from .shell_lexical import (
    COMMAND_SUBSTITUTION,
    COMMENT,
    CONTINUATION,
    LITERAL,
    HEREDOC_BODY,
    IO_NUMBER,
    LINE_CONTINUATION,
    NEWLINE,
    OPERATOR,
    WORD,
    LexicalProjection,
    Position,
    Segment,
    Token,
)


__all__ = [
    "FunctionDeclaration",
    "FunctionTable",
    "ShellFunctionError",
    "derive",
]


NAME_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
ASSIGNMENT_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")

REDIRECTION_OPERATORS = frozenset({"<", ">", ">>", "<<", "<<-", "<&", ">&", "<>", ">|"})
SEPARATOR_OPERATORS = frozenset({";", ";;", "&", "&&", "||", "|", "\n"})
IGNORED_KINDS = frozenset({COMMENT, LINE_CONTINUATION, HEREDOC_BODY})

BLOCK_OPENERS = {
    "{": "}",
    "if": "fi",
    "while": "done",
    "until": "done",
    "for": "done",
    "case": "esac",
}
BLOCK_CLOSERS = frozenset({"}", "fi", "done", "esac"})
COMMAND_PREFIX_WORDS = frozenset({"then", "else", "elif", "do", "!"})
RESERVED_WORDS = (
    frozenset(BLOCK_OPENERS)
    | BLOCK_CLOSERS
    | COMMAND_PREFIX_WORDS
    | frozenset({"in", "esac"})
)
REJECTED_COMMAND_WORDS = {
    "eval": "dynamic `eval` command",
    "function": "`function` keyword declaration",
    "select": "`select` loop",
}
TRANSPARENT_COMMAND_PREFIXES = frozenset(
    {"command", "builtin", "time", "exec", "env", "nohup"}
)
# The options of a transparent prefix that take the following word as
# their own operand, keyed by prefix as (short option letters, long
# option names). The operand names no command: `env -u select printf`
# runs `printf`, because `select` is the name `-u` removes from the
# environment. `env`'s split-string option is absent on purpose: its
# operand supplies the command the prefix runs, so that word keeps the
# command reading it would have without the option. A split string written
# attached to its option (`-Sprintf`, `--split-string=printf`) supplies
# that command from inside the option word itself instead, and a split
# string written as the following word is read as that word's own words:
# its environment options and their operands come first, and the first
# word after them is the command it supplies.
PREFIX_OPERAND_OPTIONS = {
    "env": (frozenset({"u", "C"}), frozenset({"--unset", "--chdir"})),
    "exec": (frozenset({"a"}), frozenset()),
    "time": (frozenset({"o", "f"}), frozenset({"--output", "--format"})),
}
LIST_CONTINUATION_OPERATORS = frozenset({"|", "&&", "||"})
DECLARATION_TERMINATORS = frozenset({";", "&&", "||", "\n"})


def _assignment_prefix(token: Token) -> str:
    """Return the leading text that can carry an assignment `=` in one word.

    bash, `bash --posix`, dash, and busybox ash agree that any quoting or
    escaping in the name portion makes the word a command word rather than an
    assignment, while a line continuation is removed before tokenization and
    leaves the assignment intact.
    """

    parts: list[str] = []
    for segment in token.segments:
        if segment.kind == CONTINUATION:
            continue
        if segment.kind != LITERAL:
            break
        parts.append(segment.value)
    return "".join(parts)


class ShellFunctionError(ValueError):
    """Raised when checked lexical records leave the accepted function subset."""

    def __init__(self, message: str, position: Position | None = None) -> None:
        self.position = position
        if position is None:
            super().__init__(message)
        else:
            super().__init__(f"line {position.line} column {position.column}: {message}")


@dataclass(frozen=True)
class FunctionDeclaration:
    """One accepted unique top-level function declaration."""

    name: str
    name_token: Token
    open_brace: Token
    close_brace: Token
    body: tuple[Token, ...]

    @property
    def start(self) -> Position:
        return self.name_token.start

    @property
    def end(self) -> Position:
        return self.close_brace.end


@dataclass(frozen=True)
class FunctionTable:
    """The unique top-level function declaration table of one supplied script."""

    declarations: tuple[FunctionDeclaration, ...]
    top_level: tuple[Token, ...]
    dynamic_commands: tuple[Token, ...] = ()
    """Command-position words whose dispatch target is not a literal name.

    A dynamic command word cannot be resolved without executing the script, so
    it is reported rather than silently trusted. A consumer that requires a
    fully resolved dispatch must treat a non-empty tuple as unresolved.
    """

    @property
    def names(self) -> tuple[str, ...]:
        """Return every declared function name in declaration order."""

        return tuple(declaration.name for declaration in self.declarations)

    @property
    def is_fully_resolved(self) -> bool:
        """Return whether every command dispatch in the script is a literal name.

        A consumer that requires the table to describe the whole script must
        assert this property; a false result means at least one command word is
        only resolvable by executing the script.
        """

        return not self.dynamic_commands

    def get(self, name: str) -> FunctionDeclaration | None:
        """Return the declaration for a name, or None when it is undeclared."""

        for declaration in self.declarations:
            if declaration.name == name:
                return declaration
        return None

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and self.get(name) is not None

    def __getitem__(self, name: str) -> FunctionDeclaration:
        declaration = self.get(name)
        if declaration is None:
            raise KeyError(name)
        return declaration

    def __iter__(self) -> Iterator[FunctionDeclaration]:
        return iter(self.declarations)

    def __len__(self) -> int:
        return len(self.declarations)


def derive(records: LexicalProjection) -> FunctionTable:
    """Derive the unique top-level function table from checked lexical records."""

    if not isinstance(records, LexicalProjection):
        raise ShellFunctionError("checked lexical records are required")
    walker = _Walker(records.tokens, top_level=True)
    walker.run()
    dynamic: list[Token] = list(walker.dynamic_commands)
    for region in _nested_regions(records.tokens):
        nested = _Walker(region, top_level=False)
        nested.run()
        dynamic.extend(nested.dynamic_commands)
    return FunctionTable(
        declarations=tuple(walker.declarations),
        top_level=tuple(walker.top_level_tokens),
        dynamic_commands=tuple(dynamic),
    )


def _nested_regions(tokens: tuple[Token, ...]) -> Iterator[tuple[Token, ...]]:
    for token in tokens:
        yield from _segment_regions(token.segments)


def _segment_regions(segments: tuple[Segment, ...]) -> Iterator[tuple[Token, ...]]:
    for segment in segments:
        if segment.kind == COMMAND_SUBSTITUTION:
            yield segment.tokens
            yield from _nested_regions(segment.tokens)
        yield from _segment_regions(segment.segments)


def _long_option_name(
    written_name: str, long_names: frozenset[str]
) -> str | None:
    """Return the long option a written name stands for, or None.

    GNU programs accept an abbreviation of a long option when it
    matches exactly one of them, so a written name also stands for the
    option it abbreviates unambiguously: `--un` stands for `--unset`.
    An exact spelling stands for itself, and a name that abbreviates
    several options, or none, stands for nothing this reader can name.
    """

    if written_name in long_names:
        return written_name
    if len(written_name) <= 2:
        return None
    matches = [name for name in long_names if name.startswith(written_name)]
    if len(matches) == 1:
        return matches[0]
    return None


def _prefix_option_takes_operand(prefix: str, written: str) -> bool:
    """Report whether one prefix option takes the following word as its operand.

    An option with its operand attached (`-uNAME`, `--unset=NAME`) takes
    no following word. A bundled short spelling is scanned from its
    first letter: the first operand-taking letter stops the scan, and
    the bundle takes a following word only when that letter is its last
    letter; any letters after it are that letter's attached operand.
    This mirrors the reading the Copier fixture validator applies to
    launcher options.
    """

    short_letters, long_names = PREFIX_OPERAND_OPTIONS.get(
        prefix, (frozenset(), frozenset())
    )
    if written.startswith("--"):
        name, separator, _attached = written.partition("=")
        if separator:
            return False
        return _long_option_name(name, long_names) is not None
    letters = written[1:]
    for index, letter in enumerate(letters):
        if letter in short_letters:
            return index == len(letters) - 1
    return False


def _split_string_attached(prefix: str, written: str) -> str | None:
    """Return the string an `env` split-string option carries attached, if any.

    `env -S` and `env --split-string` take a string the launcher splits
    into the words of the command it runs. Written with the string as the
    following word (`-S`, `--split-string`) the option carries nothing and
    this returns ``None``, as it does for every other option. Written with
    the string attached (`-Sprintf`, `--split-string=printf`) the string
    rides inside the option word, and its first word is the command the
    prefix runs. A bundled short spelling is scanned from its first
    letter, as for any operand-taking option: an earlier operand-taking
    letter takes the rest of the bundle as its own operand, so a split
    letter written after it is that operand's text, not an option.
    """

    if prefix != "env":
        return None
    if written.startswith("--"):
        name, separator, attached = written.partition("=")
        if (
            _long_option_name(name, frozenset({"--split-string"})) is None
            or not separator
        ):
            return None
        return attached
    operand_letters = PREFIX_OPERAND_OPTIONS.get(
        prefix, (frozenset(), frozenset())
    )[0]
    letters = written[1:]
    for index, letter in enumerate(letters):
        if letter == "S":
            if index == len(letters) - 1:
                return None
            return letters[index + 1 :]
        if letter in operand_letters:
            return None
    return None


def _split_string_is_separate(prefix: str, written: str) -> bool:
    """Report whether an `env` split-string option takes its string as the next word.

    This is the counterpart of `_split_string_attached`: the option is a
    split-string option, but its string is not attached to it, so the
    following word is the string. A bundled short spelling counts only
    when the split letter is the bundle's last letter, scanned as in
    `_split_string_attached`; a long spelling counts only without an
    attached `=string`.
    """

    if prefix != "env":
        return False
    if written.startswith("--"):
        return (
            _long_option_name(written, frozenset({"--split-string"}))
            is not None
        )
    operand_letters = PREFIX_OPERAND_OPTIONS.get(
        prefix, (frozenset(), frozenset())
    )[0]
    letters = written[1:]
    for index, letter in enumerate(letters):
        if letter == "S":
            return index == len(letters) - 1
        if letter in operand_letters:
            return False
    return False


_SPLIT_STRING_ESCAPES = {
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "v": "\v",
    "\\": "\\",
    "'": "'",
    '"': '"',
    "$": "$",
    "_": " ",
    "#": "#",
}


_EXPANSION_MARK = "\x00"

_VANISHING_WORD = "\x01"

_EXPANSION_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _expansion_end(text: str, index: int) -> int | None:
    """Return where the expansion at one `$` ends, or None when it is none.

    `env` supports only the `${NAME}` expansion, with a name of
    letters, digits, and underscores that does not start with a digit;
    any other `$` — a bare `$NAME`, an empty or unterminated brace, a
    name with other characters — is a string `env` refuses.
    """

    if index + 1 >= len(text) or text[index + 1] != "{":
        return None
    match = _EXPANSION_NAME.match(text, index + 2)
    if match is None:
        return None
    end = match.end()
    if end >= len(text) or text[end] != "}":
        return None
    return end + 1


def _split_string_words(text: str) -> list[str] | None:
    """Split one `env -S` string into the words `env` itself reads.

    `env` splits the string with rules of its own, not the shell's and
    not plain whitespace. Spaces, tabs, newlines, carriage returns,
    vertical tabs, and form feeds separate words outside quotes.
    Single quotes group literally; the only
    escapes read inside them are `\\'` and `\\\\`, which read as the
    character they escape there as elsewhere. Double quotes group,
    with escapes still read inside them. An unquoted backslash reads
    the escape that follows
    it, and `\\c` ends the string where it stands. An unquoted `#` at
    the start of a word comments out the rest of the string. An
    unquoted `\\_` is an argument separator, as a plain space is,
    while inside double quotes it reads as a space inside the word.
    A plain whitespace split breaks a quoted operand such as
    `'FOO select BAR'` into pieces and mistakes one piece for the
    command the string supplies. A `${NAME}` expansion is replaced by
    its value as one word, never split again, so it is read as
    `_EXPANSION_MARK` standing in the word it appears in: the word's
    place and its literal parts stay known, and only a reading that
    would have to name that word is left unsettled. A word of nothing
    but unquoted expansions may supply no word at all, as an unset
    variable expands to nothing, so it is read as `_VANISHING_WORD`:
    whether it stands in the arguments at all is unknown. The result
    is ``None`` when `env` would refuse the string (an unknown
    escape, an unterminated quote, a trailing backslash, or a `$`
    that is not a `${NAME}` expansion).
    """

    words: list[str] = []
    current: list[str] | None = None
    solid = False
    quote: str | None = None
    index = 0
    while index < len(text):
        char = text[index]
        if quote is not None:
            if current is None:
                current = []
            if (
                quote == "'"
                and char == "\\"
                and index + 1 < len(text)
                and text[index + 1] in ("'", "\\")
            ):
                # Single quotes disable the escape sequences except
                # `\'` and `\\`, which read as the character they escape
                # even there, so an escaped quote does not close the
                # string: `'FOO\' select BAR'` is one word whose value
                # holds a quote, not a string that ends at the escape.
                current.append(text[index + 1])
                solid = True
                index += 2
                continue
            if char == quote:
                quote = None
                index += 1
                continue
            if quote == '"':
                if char == "$":
                    expansion = _expansion_end(text, index)
                    if expansion is None:
                        return None
                    current.append(_EXPANSION_MARK)
                    solid = True
                    index = expansion
                    continue
                if char == "\\":
                    if index + 1 >= len(text):
                        return None
                    escaped = _SPLIT_STRING_ESCAPES.get(text[index + 1])
                    if escaped is None:
                        return None
                    current.append(escaped)
                    solid = True
                    index += 2
                    continue
            current.append(char)
            solid = True
            index += 1
            continue
        if char in " \t\n\r\v\f":
            if current is not None:
                words.append("".join(current) if solid else _VANISHING_WORD)
                current = None
                solid = False
            index += 1
            continue
        if char == "#" and current is None:
            break
        if char in "'\"":
            if current is None:
                current = []
            quote = char
            solid = True
            index += 1
            continue
        if char == "$":
            expansion = _expansion_end(text, index)
            if expansion is None:
                return None
            if current is None:
                current = []
            current.append(_EXPANSION_MARK)
            index = expansion
            continue
        if char == "\\":
            if index + 1 >= len(text):
                return None
            following = text[index + 1]
            if following == "c":
                if current is not None:
                    words.append(
                        "".join(current) if solid else _VANISHING_WORD
                    )
                return words
            if following == "_":
                if current is not None:
                    words.append(
                        "".join(current) if solid else _VANISHING_WORD
                    )
                    current = None
                    solid = False
                index += 2
                continue
            escaped = _SPLIT_STRING_ESCAPES.get(following)
            if escaped is None:
                return None
            if current is None:
                current = []
            current.append(escaped)
            solid = True
            index += 2
            continue
        if current is None:
            current = []
        current.append(char)
        solid = True
        index += 1
    if quote is not None:
        return None
    if current is not None:
        words.append("".join(current) if solid else _VANISHING_WORD)
    return words


def _split_string_scan(words: list[str]) -> tuple[str | None, str | None]:
    """Scan the words of a split string for the command it supplies.

    The words are read as `env` reads the arguments its split produces:
    assignments and options come first, an option that takes an operand
    takes the following word with it, `--` ends the options, and the
    first word after them is the command the prefix runs. A nested
    split-string option splices its own string's words into the scan,
    as `env` splices them into its arguments. The first element of the
    result is that command, or ``None`` when the scan names none. The
    second element is ``None`` when the scan is complete, ``"operand"``
    when its last option still awaits the word it takes, ``"string"``
    when a nested split-string option ends the scan still awaiting its
    string, and ``"unknown"`` when a word the scan must step over is
    an expansion or a word that may not stand in the arguments at
    all, so which word the command is cannot be known; `env` takes an
    owed operand or string from the arguments written after the
    string, so a scan that ends owing either is not finished.
    """

    stream = list(words)
    index = 0
    while index < len(stream):
        word = stream[index]
        if word == _VANISHING_WORD:
            # Whether this word stands in the arguments at all is
            # unknown, so every word after it may stand one place
            # earlier than it is read here, and no reading is settled.
            return None, "unknown"
        if word == "--":
            if index + 1 < len(stream):
                following = stream[index + 1]
                if following == _VANISHING_WORD or _EXPANSION_MARK in following:
                    return None, "unknown"
                return following, None
            return None, None
        if ASSIGNMENT_PATTERN.match(word) is not None:
            index += 1
            continue
        if word.startswith("--"):
            name, separator, attached = word.partition("=")
            if _EXPANSION_MARK in name:
                # The option's name is an expansion, so which option
                # this is cannot be known; the scan is unknown, not
                # commandless, so command position does not reopen
                # for the words written after the string.
                return None, "unknown"
            resolved = _long_option_name(
                name,
                frozenset({"--unset", "--chdir", "--split-string"}),
            )
            if resolved in ("--unset", "--chdir"):
                if separator:
                    index += 1
                    continue
                if index + 1 < len(stream):
                    if stream[index + 1] == _VANISHING_WORD:
                        return None, "unknown"
                    index += 2
                    continue
                return None, "operand"
            if resolved == "--split-string":
                if separator:
                    nested = _split_string_words(attached)
                    if nested is None:
                        return None, None
                    stream[index : index + 1] = nested
                    continue
                if index + 1 < len(stream):
                    if stream[index + 1] == _VANISHING_WORD:
                        return None, "unknown"
                    nested = _split_string_words(stream[index + 1])
                    if nested is None:
                        return None, None
                    stream[index : index + 2] = nested
                    continue
                return None, "string"
            index += 1
            continue
        if word.startswith("-") and len(word) > 1:
            letters = word[1:]
            skip_next = False
            spliced = False
            for position, letter in enumerate(letters):
                if letter == _EXPANSION_MARK:
                    # The expansion stands where an option letter is
                    # read, so which option this word is cannot be
                    # known; an expansion after an operand or split
                    # letter is never reached, as that letter's own
                    # reading consumes the rest of the word first. The
                    # scan is unknown, not commandless, so command
                    # position does not reopen for the words written
                    # after the string.
                    return None, "unknown"
                if letter in ("u", "C"):
                    skip_next = position == len(letters) - 1
                    break
                if letter == "S":
                    attached = letters[position + 1 :]
                    if attached:
                        nested = _split_string_words(attached)
                        if nested is None:
                            return None, None
                        stream[index : index + 1] = nested
                        spliced = True
                        break
                    if index + 1 < len(stream):
                        if stream[index + 1] == _VANISHING_WORD:
                            return None, "unknown"
                        nested = _split_string_words(stream[index + 1])
                        if nested is None:
                            return None, None
                        stream[index : index + 2] = nested
                        spliced = True
                        break
                    return None, "string"
            if spliced:
                continue
            if skip_next:
                if index + 1 < len(stream):
                    if stream[index + 1] == _VANISHING_WORD:
                        return None, "unknown"
                    index += 2
                    continue
                return None, "operand"
            index += 1
            continue
        if _EXPANSION_MARK in word:
            # The word in command position is an expansion or carries
            # one, so the command it names cannot be known, but its
            # place is: the scan reports it as unknown rather than
            # commandless, so the words after it are not read as a
            # command of their own.
            return None, "unknown"
        return word, None
    return None, None


class _Walker:
    """Single pass over one record sequence at a fixed nesting level."""

    def __init__(self, tokens: tuple[Token, ...], *, top_level: bool) -> None:
        self.tokens = tokens
        self.top_level = top_level
        self.index = 0
        self.blocks: list[str] = []
        self.expect_command = True
        self.declaration_allowed = True
        self.skip_redirection_target = False
        self.declarations: list[FunctionDeclaration] = []
        self.declared: dict[str, FunctionDeclaration] = {}
        self.top_level_tokens: list[Token] = []
        self.dynamic_commands: list[Token] = []
        self.list_continuation = False
        self.pending_declaration: Token | None = None
        self.pending_depth = 0
        self.loop_variable_pending = False
        self.case_arm: list[bool] = []
        self.function_depth = 0

    def fail(self, message: str, token: Token | None) -> ShellFunctionError:
        return ShellFunctionError(message, token.start if token is not None else None)

    def significant(self, start: int, *, skip_newlines: bool = False) -> int | None:
        cursor = start
        while cursor < len(self.tokens):
            kind = self.tokens[cursor].kind
            if kind in IGNORED_KINDS or (skip_newlines and kind == NEWLINE):
                cursor += 1
                continue
            return cursor
        return None

    def in_case_pattern(self) -> bool:
        return bool(self.case_arm) and self.case_arm[-1] and self.blocks[-1] == "esac"

    def run(self) -> None:
        while self.index < len(self.tokens):
            token = self.tokens[self.index]
            if token.kind in IGNORED_KINDS:
                self.index += 1
                continue
            if token.kind == NEWLINE:
                if not self.in_case_pattern():
                    self.expect_command = True
                    self.declaration_allowed = not self.list_continuation
                    if not self.list_continuation:
                        self.clear_pending_declaration()
                self.skip_redirection_target = False
                self.index += 1
                continue
            if token.kind == IO_NUMBER:
                self.index += 1
                continue
            if token.kind == OPERATOR:
                self.handle_operator(token)
                continue
            self.handle_word(token)
        if self.blocks:
            raise self.fail(
                f"unterminated `{self.blocks[-1]}` block",
                self.tokens[-1] if self.tokens else None,
            )

    def handle_operator(self, token: Token) -> None:
        text = token.text
        # An operator after `for` opens the arithmetic form instead, so no
        # loop variable name follows it.
        self.loop_variable_pending = False
        self.list_continuation = text in LIST_CONTINUATION_OPERATORS
        if text == "&" and self.pending_declaration is not None:
            if len(self.blocks) == self.pending_depth:
                raise self.fail(
                    "function declaration is not a complete top-level command",
                    self.pending_declaration,
                )
        if text in (";", ";;"):
            self.clear_pending_declaration()
        if self.in_case_pattern():
            if text in ("(", "|"):
                self.index += 1
                return
            if text == ")":
                self.case_arm[-1] = False
                self.expect_command = True
                self.declaration_allowed = False
                self.index += 1
                return
            raise self.fail(f"unsupported case pattern operator `{text}`", token)
        if text in SEPARATOR_OPERATORS and text.startswith(";;") and self.blocks and self.blocks[-1] == "esac":
            self.case_arm[-1] = True
            self.expect_command = False
            self.skip_redirection_target = False
            self.index += 1
            return
        if text in REDIRECTION_OPERATORS:
            self.skip_redirection_target = True
            self.index += 1
            return
        if text in SEPARATOR_OPERATORS:
            self.expect_command = True
            self.declaration_allowed = text not in LIST_CONTINUATION_OPERATORS
            self.skip_redirection_target = False
            self.index += 1
            return
        if text == "(":
            self.blocks.append(")")
            self.expect_command = True
            self.declaration_allowed = False
            self.index += 1
            return
        if text == ")":
            if self.blocks and self.blocks[-1] == ")":
                self.blocks.pop()
            elif "esac" not in self.blocks:
                raise self.fail("unbalanced closing parenthesis", token)
            self.expect_command = False
            self.index += 1
            return
        raise self.fail(f"unsupported operator `{text}`", token)

    def handle_word(self, token: Token) -> None:
        self.list_continuation = False
        if self.skip_redirection_target:
            self.skip_redirection_target = False
            self.index += 1
            return
        value = token.literal_value
        if self.in_case_pattern():
            if value == "esac":
                self.close_block(token, "esac")
                self.case_arm.pop()
                self.expect_command = False
            self.index += 1
            return
        if not self.expect_command:
            if (
                value == "in"
                and self.case_arm
                and not self.case_arm[-1]
                and self.blocks
                and self.blocks[-1] == "esac"
            ):
                self.case_arm[-1] = True
            self.index += 1
            return
        if self.loop_variable_pending:
            # The word a `for` head binds is a variable name, not a command,
            # whatever it spells: `for select in ...` runs no `select` loop.
            # A `select` written where a command itself stands is still
            # rejected below, because no loop head precedes it.
            self.loop_variable_pending = False
            self.index += 1
            self.expect_command = False
            return
        if value is not None and value in REJECTED_COMMAND_WORDS:
            raise self.fail(f"unsupported {REJECTED_COMMAND_WORDS[value]}", token)
        if (
            value is not None
            and value in TRANSPARENT_COMMAND_PREFIXES
            and not self.is_declaration_start()
        ):
            lookup = value == "command" and self.command_lookup_follows()
            self.index += 1
            self.skip_prefix_arguments(value)
            if lookup:
                self.consume_lookup_operand()
            return
        if value in BLOCK_CLOSERS:
            self.close_block(token, value)
            if value == "esac":
                self.case_arm.pop()
            self.index += 1
            self.expect_command = False
            return
        if value in BLOCK_OPENERS:
            self.blocks.append(BLOCK_OPENERS[value])
            if value == "for":
                self.loop_variable_pending = True
            if value == "case":
                self.case_arm.append(False)
                self.expect_command = False
            else:
                self.expect_command = True
            self.declaration_allowed = False
            self.index += 1
            return
        if value in COMMAND_PREFIX_WORDS:
            self.index += 1
            self.expect_command = True
            self.declaration_allowed = False
            return
        if self.is_declaration_start():
            self.accept_declaration(token, value)
            return
        if ASSIGNMENT_PATTERN.match(_assignment_prefix(token)):
            self.index += 1
            return
        if value is None:
            self.dynamic_commands.append(token)
        if self.top_level and not self.blocks and not self.function_depth:
            self.top_level_tokens.append(token)
        self.index += 1
        self.expect_command = False

    def past_redirection(self, cursor: int) -> int | None:
        """Return the first significant index after a redirection and its target.

        A redirection written between a prefix and the word it governs, as
        in `command -v >/dev/null select`, changes no reading: the operator
        and the target it names are consumed together, so the word after
        them keeps the role it would have had without the redirection. A
        descriptor written before the operator, as in `2>/dev/null`,
        belongs to the redirection it numbers, so the reading may start at
        the descriptor instead. Anything else written at the cursor is no
        redirection, and nothing is past it.
        """

        token = self.tokens[cursor]
        if token.kind == IO_NUMBER:
            operator = self.significant(cursor + 1)
            if operator is None:
                return None
            cursor = operator
            token = self.tokens[cursor]
        if token.kind != OPERATOR or token.text not in REDIRECTION_OPERATORS:
            return None
        target = self.significant(cursor + 1)
        if target is None:
            return None
        return self.significant(target + 1)

    def command_lookup_follows(self) -> bool:
        """Report whether this `command` word only looks the next name up.

        `command -v name` and `command -V name` print a description of the
        named command and run nothing, so the name they write is queried
        rather than invoked. Any other option written for `command`, an
        option end written before a lookup option, and a lookup option
        written for any other prefix launch what follows instead. A
        redirection written between the options and the name, with any
        descriptor that numbers it, changes nothing, because it only
        redirects the description the lookup prints. This mirrors the
        reading the Copier fixture validator applies.
        """

        cursor = self.significant(self.index + 1)
        while cursor is not None:
            candidate = self.tokens[cursor]
            if candidate.kind == OPERATOR and candidate.text not in REDIRECTION_OPERATORS:
                return False
            if candidate.kind in (OPERATOR, IO_NUMBER):
                cursor = self.past_redirection(cursor)
                continue
            if candidate.kind != WORD:
                return False
            value = candidate.literal_value
            if value is None or not value.startswith("-"):
                return False
            if value == "--":
                return False
            if "v" in value[1:] or "V" in value[1:]:
                return True
            cursor = self.significant(cursor + 1)
        return False

    def consume_lookup_operand(self) -> None:
        """Skip the name a `command -v` or `command -V` lookup queries.

        The queried name is an operand, not a command, whatever it spells:
        `command -v select` runs no `select` loop. Words written after it
        are the lookup's own arguments, so command position ends here. A
        redirection written before the name, with any descriptor that
        numbers it, is consumed with its target first, so the name after
        it is still the queried one.
        """

        cursor = self.significant(self.index)
        while cursor is not None:
            past = self.past_redirection(cursor)
            if past is None:
                break
            cursor = past
        if cursor is None or self.tokens[cursor].kind != WORD:
            return
        self.index = cursor + 1
        self.expect_command = False

    def read_split_string(self, text: str, token: Token) -> bool:
        """Read one split string an `env` option carries, as `env` reads it.

        The string's own scan settles the command it supplies, and a
        rejected word supplied as that command is rejected here. A scan
        that ends still owing an operand, or the string of a nested
        split-string option, takes that word from the words written
        after the option, as `env` takes it from its remaining
        arguments, and the reading continues behind it: behind an
        operand the scan of the prefix resumes, and a nested string is
        read as this one was. The result reports whether the string
        settled the command the prefix runs.
        """

        while True:
            words = _split_string_words(text)
            if words is None:
                return False
            supplied, pending = _split_string_scan(words)
            if supplied is not None:
                if supplied in REJECTED_COMMAND_WORDS:
                    raise self.fail(
                        f"unsupported {REJECTED_COMMAND_WORDS[supplied]}",
                        token,
                    )
                self.expect_command = False
                return True
            if pending == "unknown":
                # The command is an expansion: its name cannot be
                # known, but its place is, so the words written after
                # the option are its arguments, not a command of
                # their own.
                self.expect_command = False
                return True
            if pending is None:
                return False
            following = self.take_prefix_word()
            if following is None:
                return False
            if pending == "operand":
                return False
            text = following.literal_value
            if text is None:
                return False
            token = following

    def skip_prefix_arguments(self, prefix: str) -> None:
        """Keep command position across a transparent prefix such as `command`.

        Only `command`, `builtin`, and `time` can actually run the `eval`
        builtin in the current shell. `exec`, `env`, and `nohup` are included
        as conservative over-rejection because they cost nothing and remove a
        whole class of reader doubt. An option of the prefix that takes the
        following word as its operand takes that word with it, so the
        operand is never read as the command the prefix runs.
        """

        while True:
            cursor = self.significant(self.index)
            if cursor is None:
                return
            candidate = self.tokens[cursor]
            if candidate.kind in (OPERATOR, IO_NUMBER):
                past = self.past_redirection(cursor)
                if past is None:
                    return
                self.index = past
                continue
            if candidate.kind != WORD:
                return
            value = candidate.literal_value
            if value is None:
                return
            if not value.startswith("-") and ASSIGNMENT_PATTERN.match(value) is None:
                return
            self.index = cursor + 1
            if value.startswith("-"):
                attached = _split_string_attached(prefix, value)
                if attached:
                    # The command the prefix runs is the one the attached
                    # string supplies, so the words written after the
                    # option are that command's arguments, not a command
                    # of their own: `env -Sprintf select` prints `select`,
                    # it opens no `select` loop. A rejected word supplied
                    # as that command is still rejected, as it is written
                    # separately. A string that supplies no command (only
                    # whitespace, options, or assignments) leaves the word
                    # written after the option as the command the prefix
                    # runs, and the scan continues to it as for any other
                    # option.
                    if self.read_split_string(attached, candidate):
                        return
                elif _split_string_is_separate(prefix, value):
                    # The string is the following word, and it is read as
                    # its own words rather than discarded as one more
                    # option: `env -S "-u FOO printf" select` runs
                    # `printf`, because the string's `-u` takes `FOO` and
                    # `printf` is the command it supplies, so `select` is
                    # that command's argument. A string that supplies no
                    # command leaves the following word in command
                    # position, as an attached string does.
                    operand = self.take_prefix_word()
                    if operand is None:
                        return
                    supplied_text = operand.literal_value
                    if supplied_text is None:
                        return
                    if self.read_split_string(supplied_text, operand):
                        return
            if value.startswith("-") and _prefix_option_takes_operand(prefix, value):
                self.consume_prefix_operand()

    def take_prefix_word(self) -> Token | None:
        """Consume and return the next word of a prefix, or None when there is none.

        A redirection written before the word is consumed with its
        target first, as everywhere else a prefix is read.
        """

        cursor = self.significant(self.index)
        while cursor is not None:
            past = self.past_redirection(cursor)
            if past is None:
                break
            cursor = past
        if cursor is None or self.tokens[cursor].kind != WORD:
            return None
        self.index = cursor + 1
        return self.tokens[cursor]

    def consume_prefix_operand(self) -> None:
        """Skip the word a prefix option takes as its own operand.

        The operand names no command, whatever it spells: in
        `env -u select printf` the name `select` is what `-u` removes
        from the environment, and `printf` is the command that runs. A
        redirection written before the operand is consumed with its
        target first, as everywhere else a prefix is read.
        """

        cursor = self.significant(self.index)
        while cursor is not None:
            past = self.past_redirection(cursor)
            if past is None:
                break
            cursor = past
        if cursor is None or self.tokens[cursor].kind != WORD:
            return
        self.index = cursor + 1

    def close_block(self, token: Token, value: str | None) -> None:
        if not self.blocks or self.blocks[-1] != value:
            raise self.fail(f"unexpected `{value}`", token)
        self.blocks.pop()

    def is_declaration_start(self) -> bool:
        opener = self.significant(self.index + 1)
        if opener is None:
            return False
        candidate = self.tokens[opener]
        return candidate.kind == OPERATOR and candidate.text == "("

    def accept_declaration(self, token: Token, value: str | None) -> None:
        opener = self.significant(self.index + 1)
        assert opener is not None
        closer = self.significant(opener + 1)
        if closer is None or self.tokens[closer].text != ")":
            raise self.fail(
                "word followed by an open parenthesis is not a function declaration",
                token,
            )
        if value is None or NAME_PATTERN.fullmatch(value) is None:
            raise self.fail("function name must be an exact literal name", token)
        if value in RESERVED_WORDS:
            raise self.fail("function name must not be a reserved word", token)
        if not self.top_level or self.blocks or self.function_depth:
            raise self.fail("function declaration is not at the top level", token)
        if not self.declaration_allowed:
            raise self.fail(
                "function declaration is not a complete top-level command", token
            )
        body_start = self.significant(closer + 1, skip_newlines=True)
        if body_start is None or self.tokens[body_start].literal_value != "{":
            raise self.fail("function body must be a brace group", token)
        if value in self.declared:
            raise self.fail(f"duplicate function declaration `{value}`", token)
        open_brace = self.tokens[body_start]
        close_index = self.consume_function_body(body_start)
        close_brace = self.tokens[close_index]
        self.reject_subshell_termination(close_index)
        declaration = FunctionDeclaration(
            name=value,
            name_token=token,
            open_brace=open_brace,
            close_brace=close_brace,
            body=tuple(self.tokens[body_start + 1:close_index]),
        )
        self.declarations.append(declaration)
        self.declared[value] = declaration
        self.pending_declaration = token
        self.pending_depth = len(self.blocks)
        self.index = close_index + 1
        self.expect_command = False

    def clear_pending_declaration(self) -> None:
        """Release a declaration once its and-or list ends in the current shell."""

        if self.pending_declaration is not None and len(self.blocks) == self.pending_depth:
            self.pending_declaration = None

    def reject_subshell_termination(self, close_index: int) -> None:
        """Reject a declaration a real shell would evaluate in a subshell."""

        cursor = self.significant(close_index + 1)
        while cursor is not None:
            follower = self.tokens[cursor]
            if follower.kind == IO_NUMBER:
                cursor = self.significant(cursor + 1)
                continue
            if follower.kind == OPERATOR and follower.text in REDIRECTION_OPERATORS:
                target = self.significant(cursor + 1)
                cursor = None if target is None else self.significant(target + 1)
                continue
            if follower.kind == NEWLINE or (
                follower.kind == OPERATOR and follower.text in DECLARATION_TERMINATORS
            ):
                return
            raise self.fail(
                "function declaration is not a complete top-level command", follower
            )

    def consume_function_body(self, body_start: int) -> int:
        saved_blocks = self.blocks
        saved_expect = self.expect_command
        self.blocks = []
        self.expect_command = True
        self.function_depth += 1
        self.index = body_start + 1
        try:
            while self.index < len(self.tokens):
                token = self.tokens[self.index]
                if (
                    not self.blocks
                    and self.expect_command
                    and token.kind == WORD
                    and token.literal_value == "}"
                ):
                    return self.index
                if token.kind in IGNORED_KINDS:
                    self.index += 1
                    continue
                if token.kind == NEWLINE:
                    self.expect_command = True
                    self.skip_redirection_target = False
                    self.index += 1
                    continue
                if token.kind == IO_NUMBER:
                    self.index += 1
                    continue
                if token.kind == OPERATOR:
                    self.handle_operator(token)
                    continue
                self.handle_word(token)
            raise self.fail(
                "function body is not terminated",
                self.tokens[body_start],
            )
        finally:
            self.function_depth -= 1
            self.blocks = saved_blocks
            self.expect_command = saved_expect
