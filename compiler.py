import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from lexer import Lexer, LexerError
from parser import Parser, ParserError
from semantic import SemanticAnalyzer, SemanticError
from codegen import CodeGenerator, CodeGenError
from optimizations.cf import ConstantFolding
# Import each new pass here once its module exists in optimizations/.
# AST passes: alg.py (algebraic simplification), uce.py (unreachable code elimination).
# Code generators: sr.py (strength reduction), isel.py (instruction selection).


def compile_source(source: str, opt: str = "none") -> str:
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse()
    checked_ast = SemanticAnalyzer().analyze(ast)
    # cf: fold constants in the checked AST before generating MIPS.
    if opt == "cf":
        checked_ast = ConstantFolding().optimize(checked_ast)
    # Add separate elif branches here, before the unknown-option check.
    # alg: simplify algebraic identities and update checked_ast.
    # uce: remove unreachable statements and update checked_ast.
    # sr: return MIPS from the strength reduction generator.
    # isel: return MIPS from the improved instruction selection generator.
    elif opt != "none":
        raise ValueError(f"Unknown optimization: {opt}")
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
        # Add alg, uce, sr and isel to choices and help as each branch is wired.
        choices=("none", "cf"),
        default="none",
        help="Optimization mode: none (default) or cf (constant folding)"
    )

    args = cli.parse_args(argv)

    output = args.output or Path("outputs") / f"{args.source.stem}_output.asm"

    try:
        if output.exists() and args.source.samefile(output):
            raise ValueError(
                "Input and output must be different files"
            )

        source = args.source.read_text(encoding="utf-8")

        assembly = compile_source(source, opt=args.opt)

        write_assembly(output, assembly)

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
