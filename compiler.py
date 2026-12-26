import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from lexer import Lexer, LexerError
from parser import Parser, ParserError
from semantic import SemanticAnalyzer, SemanticError
from codegen import CodeGenerator, CodeGenError


def compile_source(source: str) -> str:
    tokens = Lexer(source).tokenize()

    ast = Parser(tokens).parse()
    
    checked_ast = SemanticAnalyzer().analyze(ast)
    return CodeGenerator().generate(checked_ast)


def write_assembly(output: Path, assembly: str) -> None:
    """Replace the output only after the complete assembly has been written."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp_dir:
        temp_path = Path(temp_dir) / "program.asm"
        temp_path.write_text(assembly, encoding="utf-8")
        temp_path.replace(output)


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
        help="Output file (default: outputs/<source_stem>_output.asm)"
    )

    cli.add_argument(
        "--opt",
        choices=("none",),
        default="none",
        help="Optimization mode (default: none, unoptimized MIPS)"
    )

    args = cli.parse_args(argv)

