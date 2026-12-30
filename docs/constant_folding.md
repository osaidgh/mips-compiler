# Constant folding for MIPS32

**Owner** Osaid Gharaibeh (@osaidgh) · **Flag** `--opt cf` · **Tested revision** `cc3722c`

Constant folding evaluates constant expressions during compilation. In the two programs below, it removed **76** and **70** assembly instructions while preserving every line printed by MARS.

[Implementation](../optimizations/cf.py) · [Compiler entry point](../compiler.py) · [Regression tests](../tests/test_cf.py) · [Reproduce the results](#reproduce-the-results)

## How the pass works

The compiler tokenizes and parses the source, checks its semantics, optionally folds the checked abstract syntax tree (AST), then generates MIPS32 assembly. Omitting the flag or using `--opt none` skips the pass. Semantic analysis runs first so an undeclared variable in an unreachable expression still produces a diagnostic.

1. `optimize` resets `folded_count` and visits each top-level item. It updates the tree in place.
2. `fold_statement` visits initializers, assignments, array updates, print statements, blocks, branches, loops, function bodies and returns. It preserves the surrounding statements and their storage information.
3. `fold_expression` visits operands before their parent. It replaces a supported unary or binary operation with a `Number` when its operands are numeric literals and the result is safe to represent. The new literal keeps the operator's source line.
4. For a ternary expression, the pass folds the condition first. A constant condition selects one arm. A variable condition keeps both arms and allows folding inside each one.

### Worked example

In [sample 1](../tests/sample1_cf.txt), the pass performs three folds in the initializer for `width`.

```text
(4 + 6) * (8 - 3)  →  10 * (8 - 3)  →  10 * 5  →  50
```

The baseline loads four literals, saves intermediate values on the stack and performs addition, subtraction and multiplication. The optimized expression needs only `li $t0, 50`. The store to `width` remains.

| Original expression | After folding | Reason |
|---|---|---|
| `((3 * 4) > (2 + 5)) ? (6 - 2) * 3 : 0` | `12` | The comparison is true, so the first arm supplies the result. |
| `value * (2 + 3) - (4 * 2)` | `value * 5 - 8` | The parameter is known only at runtime. |
| `scores[2 * 2]` | `scores[4]` | The array access still reads memory. |
| `width * height` | `width * height` | This pass does not propagate values across statements. |

## Correctness and limits

For defined executions, each replaced subtree computes the same integer as the original. Literal leaves already have their runtime values. Once the operands of a pure operation have been replaced by equivalent literals, applying the target's arithmetic rules gives the same result at the parent. The following safeguards restrict when that reasoning applies.

- **Signed arithmetic.** Unary `+` and `-`, addition, subtraction and multiplication fold only when the result fits in the signed 32-bit range, −2,147,483,648 through 2,147,483,647. Otherwise the operation stays in the tree.
- **Division and remainder.** The quotient truncates toward zero. For dividend `a`, divisor `b` and quotient `q`, the remainder is `a - q * b`. Thus `-7 / 3` gives `-2` and `-7 % 3` gives `-1`. The pass leaves a zero divisor and the pair `INT_MIN, -1` to the runtime. It adds no runtime guard.
- **Truth values.** All six comparisons, logical negation, AND and OR produce exactly 0 or 1. Binary logical operations require two literal operands. Remaining logical expressions retain the generator's short-circuit behavior.
- **Side effects.** The pass simplifies call arguments and array indices without executing calls or reading memory. A constant ternary discards only the arm that runtime evaluation would skip. Ordinary `if` statements and loops retain their control flow.

A program such as `int x = 3; print((x + 2) * 4);` has no foldable arithmetic subtree. Replacing `x` with its initializer would require a separate constant propagation analysis.

## Measurements

| Program | Folds | Baseline instructions | CF instructions | Removed | Reduction | MARS output in both runs, one value per line |
|---|---:|---:|---:|---:|---:|---|
| [1 · Arithmetic and selection](../tests/sample1_cf.txt) | 12 | [162](../outputs/constant-folding/01-before/sample1_output.asm) | [86](../outputs/constant-folding/02-after/sample1_output_cf.asm) | 76 | 46.91% | 50, 60, 3000, 2988 |
| [2 · Functions, arrays and loops](../tests/sample2_cf.txt) | 11 | [345](../outputs/constant-folding/01-before/sample2_output.asm) | [275](../outputs/constant-folding/02-after/sample2_output_cf.asm) | 70 | 20.29% | 12, 22, 78 |

**Folds** count successful unary and binary replacements plus constant ternary selections during one pass. Each nested operation counts separately. A loop body is visited once regardless of its runtime iteration count.

**Instructions removed** equal baseline lines minus optimized lines. Count each assembly instruction or pseudo-instruction once. Exclude comments, blank lines, labels and directives. For example, the four global declarations in sample 1, including `g_width: .word 0`, contribute zero instructions. **Reduction** equals 100 × instructions removed ÷ baseline instructions. This measures static assembly size. Execution time and dynamic instruction counts require separate measurements.

Sample 1 removes most of the arithmetic in two initializers and eliminates a ternary branch. Sample 2 achieves nearly as many folds, but function calls, array accesses and loop control still account for much of its larger baseline. These results cover the two linked programs. A group-wide correctness check must also compare every other team sample.

## Reproduce the results

Run from the repository root with Python 3.10 or later and Java. Set `MARS_JAR` to the local MARS JAR path. These commands use temporary files and leave the checked-in assembly unchanged.

```sh
export MARS_JAR="/path/to/Mars.jar"
python3 -B -m unittest discover -s tests -p 'test_cf.py' -v
python3 -B -m unittest discover -s tests
```

The following check compiles both modes through the CLI, verifies the saved assembly, compares MARS output byte for byte and recalculates the table. It reads the fold counter from a separate pass over a fresh checked tree.

```sh
python3 -B - <<'PY'
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from lexer import Lexer
from parser import Parser
from semantic import SemanticAnalyzer
from optimizations.cf import ConstantFolding


def instruction_count(assembly):
    count = 0
    for line in assembly.splitlines():
        code = line.split("#", 1)[0].split(":")[-1].strip()
        if code and not code.startswith("."):
            count += 1
    return count


saved = Path("outputs/constant-folding")
modes = [("none", "01-before", ""), ("cf", "02-after", "_cf")]
with TemporaryDirectory() as tmp:
    for n in (1, 2):
        source = Path(f"tests/sample{n}_cf.txt")
        tree = Parser(Lexer(source.read_text(encoding="utf-8")).tokenize()).parse()
        folder = ConstantFolding()
        folder.optimize(SemanticAnalyzer().analyze(tree))
        counts, outputs = [], []
        for mode, directory, suffix in modes:
            asm = Path(tmp) / f"sample{n}_output{suffix}.asm"
            subprocess.run([sys.executable, "-B", "compiler.py", str(source),
                            "--opt", mode, "-o", str(asm)], check=True)
            reference = saved / directory / asm.name
            if asm.read_bytes() != reference.read_bytes():
                raise RuntimeError(f"Assembly differs from {reference}")
            counts.append(instruction_count(asm.read_text(encoding="utf-8")))
            outputs.append(subprocess.check_output(
                ["java", "-jar", os.environ["MARS_JAR"], "nc", "sm", str(asm)],
                timeout=30))
        expected = {1: [50, 60, 3000, 2988], 2: [12, 22, 78]}
        if outputs[0] != outputs[1] or list(map(int, outputs[0].split())) != expected[n]:
            raise RuntimeError(f"Unexpected MARS output for sample {n}")
        before, after = counts
        removed = before - after
        print(f"Sample {n}: {folder.folded_count} folds, {before} -> {after}, "
              f"{removed} removed ({100 * removed / before:.2f}%), MARS OK")
PY
```
