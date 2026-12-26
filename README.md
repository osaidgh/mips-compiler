# Mini-C to MIPS32 Compiler

This Python compiler translates a small, C-like integer language into MIPS32 assembly for the MARS simulator. It generates **unoptimized baseline code** for measuring the effects of future optimizations.

[Quick start](#quick-start) · [Command line](#command-line) · [Language](#language) · [Compiler design](#compiler-design) · [Diagnostics and limits](#diagnostics-and-limits) · [Testing](#testing) · [Team](#team)

## Quick start

Use **Python 3.10 or later** to compile programs and run the tests. The compiler uses only the Python standard library. To run the generated assembly, install a Java runtime and have a copy of the MARS simulator JAR available.

Run the commands below from the repository root.

### 1. Save the instructor's example

Copy this program into `tests/sample1.txt` and save it as UTF-8.

```c
int a[5];
int i;
int x = 3;
int y;

y = (x + 2) * 4;
for (i = 0; i < 5; i = i + 1) {
    a[i] = i * y;
}

print(a[4]);
```

### 2. Compile the program

```sh
python3 compiler.py tests/sample1.txt
```

The compiler creates `outputs/sample1_output.asm`. A successful compilation prints the output path. Run the assembly in MARS to see the program's output.

### 3. Run the assembly in MARS

Open `outputs/sample1_output.asm` in MARS, then select **Run → Assemble** followed by **Run → Go**. To use the terminal instead, replace `/path/to/Mars.jar` with the path to your JAR.

```sh
java -jar "/path/to/Mars.jar" nc sm outputs/sample1_output.asm
```

**Expected output**

```text
80
```

The expression `(3 + 2) * 4` sets `y` to 20. The loop stores `0, 20, 40, 60, 80` in the array, so the element at index 4 is 80.

## Command line

```text
python3 compiler.py SOURCE [-o OUTPUT] [--opt none]
```

| Argument | Behavior |
| --- | --- |
| `SOURCE` | Read a UTF-8 source file. |
| `-o OUTPUT`, `--output OUTPUT` | Write assembly to the specified path. The default is `outputs/<source_stem>_output.asm` relative to the working directory. |
| `--opt none` | Generate the baseline. Omitting this option gives byte-identical assembly. |
| `-h`, `--help` | Show usage and exit. |

Both commands below write the same assembly for the same input.

```sh
python3 compiler.py tests/sample1.txt -o outputs/sample1_output.asm
python3 compiler.py tests/sample1.txt -o outputs/sample1_output.asm --opt none
```

The only supported optimization mode is `none`. The CLI reserves `cf`, `alg`, `sr`, `uce` and `isel` for future work and rejects them in the current version.

## Language

### Required features

| Feature | Example | Behavior |
| --- | --- | --- |
| Integers and assignment | `int x = 3;` · `x = (x + 2) * 4 - 1;` | Declare one variable at a time. Parentheses override precedence. |
| Arrays | `int a[5];` · `a[i] = x;` · `print(a[i]);` | Fixed length, zero-based indexing and one word per element. |
| Conditions | `if (x >= 0) print(x);` | Supports `<`, `>`, `<=`, `>=`, `==` and `!=`. Zero is false. |
| Conditional expressions | `x = (a > b) ? a : b;` | Evaluate only the selected branch. |
| Loops | `while (i < 5) i = i + 1;` | Both `while` and `for` accept a single statement or a block. |
| Functions | `int twice(int n) { return n * 2; }` | A function can take integer arguments and return an integer to `main`. |
| Output | `print(twice(4));` | Print one integer followed by a newline. |

A program may contain top-level statements, function definitions, or both. Top-level statements run in source order. If the program defines `main`, the compiler calls it afterward. `main` takes no arguments.

### Extensions

- Use `//` for line comments and `/* ... */` for block comments.
- An `else` branch belongs to the nearest unmatched `if`.
- A `void` function can use a bare `return;`. Call it as a statement.
- `!` negates a condition. `&&` and `||` skip the right operand when the left operand determines the result.
- Signed division truncates toward zero. For example, `-10 / 3` yields `-3` and `-10 % 3` yields `-1`.
- Use postfix `i++` and `i--` as statements or loop updates. The parser rejects prefix updates such as `++i`.

In this example, `main` passes the larger of two numbers to a `void` function that prints `7`.

```c
int larger(int a, int b) {
    return a > b ? a : b;
}

void show(int value) {
    print(value);
    return;
}

int main() {
    show(larger(3, 7));
    return 0;
}
```

### Grammar

Brackets mark optional parts, braces mark repetition and quotes mark literal tokens. An `id` starts with an ASCII letter or underscore, followed by zero or more letters, digits or underscores. A `number` is a sequence of decimal digits.

```ebnf
program    = { function | statement } ;
function   = ("int" | "void") id "(" [ "void" | params ] ")" block ;
params     = "int" id { "," "int" id } ;
block      = "{" { statement } "}" ;
declaration = "int" id [ "[" number "]" | "=" expr ] ;

statement  = block | ";" | declaration ";" | simple ";"
           | "print" "(" expr ")" ";" | "return" [ expr ] ";"
           | "if" "(" expr ")" statement [ "else" statement ]
           | "while" "(" expr ")" statement
           | "for" "(" [ declaration | simple ] ";" [ expr ] ";"
                       [ simple ] ")" statement ;
simple     = target ( "=" expr | "++" | "--" ) | expr ;
target     = id [ "[" expr "]" ] ;

expr       = logicalOr [ "?" expr ":" expr ] ;
logicalOr  = logicalAnd { "||" logicalAnd } ;
logicalAnd = equality { "&&" equality } ;
equality   = relation { ("==" | "!=") relation } ;
relation   = sum { ("<" | ">" | "<=" | ">=") sum } ;
sum        = product { ("+" | "-") product } ;
product    = unary { ("*" | "/" | "%") unary } ;
unary      = ("!" | "+" | "-") unary | primary ;
primary    = number | target | id "(" [ expr { "," expr } ] ")" | "(" expr ")" ;
```

A block introduces a new scope. An inner declaration can shadow an outer name. A variable declared in a `for` initializer is visible through the loop body and update. The compiler rejects duplicate declarations in one scope.

## Compiler design

[`compiler.py`](compiler.py) runs four stages. For the assignment `y = (x + 2) * 4;`, the parser places the addition inside the multiplication. The generator reads `x` from memory, evaluates the expression in temporary registers and writes the result back to `y`.

| Stage | Implementation | Output |
| --- | --- | --- |
| Lexical analysis | [`lexer.py`](lexer.py) | Tokens with values, line numbers and columns. |
| Parsing | [`parser.py`](parser.py) and [`ast_nodes.py`](ast_nodes.py) | An abstract syntax tree (AST) with source locations for diagnostics. |
| Semantic analysis | [`semantic.py`](semantic.py) | A checked AST with resolved symbols, array sizes, stack offsets and frame sizes. |
| Code generation | [`codegen.py`](codegen.py) | MIPS32 assembly with global storage in `.data` and executable instructions in `.text`. |

The baseline keeps variables in memory. It loads constants with `li`, reads and writes words with `lw` and `sw`, and stores local variables in stack frames. Functions return values in `$v0`. Each `print` uses MARS syscall 1 for the integer and syscall 11 for the newline.

## Diagnostics and limits

A failed compilation exits with a nonzero status and writes the diagnostic to standard error. The compiler replaces the output file only after a successful write. If a compilation fails, an existing assembly file may still contain the previous program.

For example, compiling these two lines produces the diagnostic below.

```c
int a[2];
print(a);
```

```text
Compilation failed: Line 2: Array a requires an index
```

| Case | Current behavior |
| --- | --- |
| Integer range | The compiler checks literals against the signed 32-bit range of −2,147,483,648 to 2,147,483,647. Arithmetic can overflow at runtime. |
| Array bounds | The analyzer checks literal indices, including signed literals. The generated code accesses computed indices directly. Keep every index between zero and the array length minus one. |
| Zero divisors | Check the divisor before using `/` or `%`, for example `if (y != 0) print(x / y);`. The compiler emits an unguarded `div`. In MARS, a zero divisor can expose a previous result from `LO` or `HI`. Automatic detection and handling of division by zero are planned for a future update, after the individual optimization passes are complete. |
| Return paths | The analyzer checks each explicit `return` against the function type. An `int` function that reaches its closing brace falls through to a generated return value of zero. |

## Testing

Run the unit tests from the repository root.

```sh
python3 -B -m unittest discover -s tests -v
```

The suite covers the lexer, parser, semantic analyzer and code generator. For an end-to-end check, compile the [instructor's example](#quick-start) and run it in MARS. To verify baseline reproducibility, generate two separate files and compare their bytes.

```sh
python3 compiler.py tests/sample1.txt -o outputs/implicit.asm
python3 compiler.py tests/sample1.txt -o outputs/explicit.asm --opt none
python3 -c "import filecmp; print(filecmp.cmp('outputs/implicit.asm', 'outputs/explicit.asm', shallow=False))"
```

The comparison prints `True` when both files contain exactly the same bytes.

## Team

| Contributor | Responsibility |
| --- | --- |
| [Osaid](https://github.com/osaidgh) | Shared AST definitions, compiler integration and CLI |
| [Eman](https://github.com/emanqasemaz) | Lexical analysis |
| [Motaz](https://github.com/motazmomani443-dot) | Parsing and source locations |
| [Wesam](https://github.com/WesamAmro) | Semantic analysis and diagnostics |
| [Sewar](https://github.com/SEWARALBAKKAR) | MIPS code generation |
