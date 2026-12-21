import argparse
import sys
from pathlib import Path

from lexer import Lexer, LexerError
from parser import Parser, ParserError
from semantic import SemanticAnalyzer, SemanticError
from codegen import CodeGenerator, CodeGenError


def compile_source(source: str) -> str:
    tokens = Lexer(source).tokenize()

    ast = Parser(tokens).parse()

    checked_ast = SemanticAnalyzer().analyze(ast)

    assembly = CodeGenerator().generate(checked_ast)

    return assembly


def main(argv=None) -> int:
    cli = argparse.ArgumentParser(
        description="Compile mini-C to MIPS assembly"
    )

    cli.add_argument(
        "source",
        type=Path,
        help="Input source file"
    )

    cli.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output assembly file"
    )

    args = cli.parse_args(argv)

    output = args.output or (
        Path("outputs") / (args.source.stem + ".asm")
    )

    try:
        if args.source.resolve() == output.resolve():
            raise ValueError(
                "Input and output must be different files"
            )

        source = args.source.read_text(encoding="utf-8")

        assembly = compile_source(source)

        output.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        output.write_text(
            assembly,
            encoding="utf-8"
        )

    except (
        OSError,
        ValueError,
        LexerError,
        ParserError,
        SemanticError,
        CodeGenError
    ) as error:
        print(
            f"Compilation failed: {error}",
            file=sys.stderr
        )
        return 1

    print(f"Compilation successful: {output}")

    return 0


if __name__ == "__main__":
    sys.exit(main())