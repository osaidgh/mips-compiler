
import re
from dataclasses import dataclass


class LexerError(Exception):
    """Raised when the source contains an invalid token."""


@dataclass(frozen=True)
class Token:
    type: str
    value: str | int | None
    line: int
    column: int


KEYWORDS = {
    "int": "INT",
    "void": "VOID",
    "if": "IF",
    "else": "ELSE",
    "while": "WHILE",
    "for": "FOR",
    "return": "RETURN",
    "print": "PRINT",
}


TOKEN_PATTERN = re.compile(
    r"(?P<WHITESPACE>[ \t\n\f\v]+)"
    r"|(?P<LINE_COMMENT>//[^\n]*)"
    r"|(?P<BLOCK_COMMENT>/\*[\s\S]*?\*/)"
    r"|(?P<UNCLOSED_COMMENT>/\*)"
    r"|(?P<NUMBER>[0-9]+)"
    r"|(?P<ID>[a-zA-Z_][a-zA-Z0-9_]*)"
    r"|(?P<SYMBOL>==|!=|<=|>=|\+\+|--|&&|\|\||[=+*/%!<>?():;,{}\[\]-])"
    r"|(?P<INVALID>.)"
)


class Lexer:
    def __init__(self, source: str):
        self.source = source.replace(
            "\r\n", "\n"
        ).replace("\r", "\n")

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []

        line = 1
        column = 1

        for match in TOKEN_PATTERN.finditer(self.source):
            kind = match.lastgroup
            text = match.group()

            if kind == "UNCLOSED_COMMENT":
                raise LexerError(
                    f"Unterminated block comment "
                    f"at line {line}, column {column}"
                )

            if kind == "INVALID":
                raise LexerError(
                    f"Unexpected character {text!r} "
                    f"at line {line}, column {column}"
                )

            if kind == "NUMBER":
                try:
                    value = int(text)
                except ValueError as exc:
                    raise LexerError(
                        f"Invalid integer "
                        f"at line {line}, column {column}"
                    ) from exc

                tokens.append(
                    Token("NUMBER", value, line, column)
                )

            elif kind == "ID":
                token_type = KEYWORDS.get(text, "ID")

                tokens.append(
                    Token(token_type, text, line, column)
                )

            elif kind == "SYMBOL":
                tokens.append(
                    Token(text, text, line, column)
                )

            # Update position, including ignored comments
            # and whitespace.
            newline_count = text.count("\n")

            if newline_count:
                line += newline_count
                column = len(text.rsplit("\n", 1)[1]) + 1
            else:
                column += len(text)

        tokens.append(
            Token("EOF", None, line, column)
        )

        return tokens


def tokenize(source: str) -> list[Token]:
    return Lexer(source).tokenize()
