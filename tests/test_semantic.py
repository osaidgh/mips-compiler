"""Check semantic rules on hand-built ASTs and parsed source programs."""
import unittest
from ast_nodes import (
    Program, VarDecl, Number, Var, Index, Assign, Block, Print, Function,
    Return, Call, ExprStmt, Binary, Unary, Ternary, For, Update, While, If, Empty,
)
from semantic import SemanticAnalyzer, SemanticError
from lexer import Lexer
from parser import Parser


def analyze(*items):
    return SemanticAnalyzer().analyze(Program(list(items)))


class SemanticTests(unittest.TestCase):
    def test_valid_assignment(self):
        decl = VarDecl('x', initializer=Number(5))
        target = Var('x')
        tree = analyze(decl, Assign(target, Number(9)), Print(Var('x')))
        self.assertIs(target.symbol, decl.symbol)
        self.assertIsNone(decl.symbol.offset)
        self.assertEqual(tree.frame_size, 0)

    def test_valid_array(self):
        decl = VarDecl('a', size=3)
        target = Index('a', Number(2))
        analyze(decl, Assign(target, Number(7)), Print(Index('a', Number(0))))
        self.assertIs(target.symbol, decl.symbol)
        self.assertEqual(target.symbol.size, 3)

    def test_undeclared_variable(self):
        with self.assertRaisesRegex(SemanticError, 'Undeclared variable: y'):
            analyze(Print(Var('y')))

    def test_duplicate_global(self):
        with self.assertRaisesRegex(SemanticError, 'Duplicate global name: x'):
            analyze(VarDecl('x'), VarDecl('x'))

    def test_duplicate_local(self):
        with self.assertRaisesRegex(SemanticError, 'Duplicate declaration: x'):
            analyze(Block([VarDecl('x'), VarDecl('x')]))

    def test_shadowing(self):
        global_x, local_x = VarDecl('x'), VarDecl('x')
        inner, outer = Var('x'), Var('x')
        tree = analyze(global_x, Block([local_x, Print(inner)]), Print(outer))
        self.assertIs(inner.symbol, local_x.symbol)
        self.assertIs(outer.symbol, global_x.symbol)
        self.assertEqual(local_x.symbol.offset, -4)
        self.assertEqual(tree.frame_size, 4)

    def test_scope_escape(self):
        with self.assertRaisesRegex(SemanticError, 'Undeclared variable: x'):
            analyze(Block([VarDecl('x')]), Print(Var('x')))

    def test_array_requires_index(self):
        with self.assertRaisesRegex(SemanticError, 'Array a requires an index'):
            analyze(VarDecl('a', size=3), Print(Var('a')))

    def test_scalar_cannot_be_indexed(self):
        with self.assertRaisesRegex(SemanticError, 'x is not an array'):
            analyze(VarDecl('x'), Print(Index('x', Number(0))))

    def test_array_bounds(self):
        for index in (Number(3), Number(-1), Unary('-', Number(1))):
            with self.subTest(index=index):
                with self.assertRaisesRegex(SemanticError, 'Array index out of range'):
                    analyze(VarDecl('a', size=3), Print(Index('a', index)))

    def test_invalid_array_size(self):
        with self.assertRaisesRegex(SemanticError, 'Invalid array size'):
            analyze(VarDecl('a', size=0))

    def test_array_initializer(self):
        with self.assertRaisesRegex(SemanticError, 'Array initializers are not supported'):
            analyze(VarDecl('a', size=3, initializer=Number(1)))

    def test_valid_function_and_offsets(self):
        x, y = Var('x'), Var('y')
        local = VarDecl('z', initializer=Binary('+', x, y))
        fn = Function('add', ['x', 'y'], Block([local, Return(Var('z'))]), 'int')
        analyze(Print(Call('add', [Number(2), Number(3)])), fn)
        self.assertEqual(x.symbol.offset, 12)
        self.assertEqual(y.symbol.offset, 8)
        self.assertEqual(local.symbol.offset, -4)
        self.assertEqual(fn.frame_size, 4)

    def test_unknown_function(self):
        with self.assertRaisesRegex(SemanticError, 'Unknown function: f'):
            analyze(Print(Call('f', [])))

    def test_argument_count(self):
        fn = Function('f', ['x'], Block([Return(Var('x'))]), 'int')
        with self.assertRaisesRegex(SemanticError, 'f expects 1 arguments'):
            analyze(fn, Print(Call('f', [])))

    def test_void_call_statement(self):
        analyze(Function('f', [], Block([Return(None)]), 'void'), ExprStmt(Call('f', [])))

    def test_void_value(self):
        fn = Function('f', [], Block([Return(None)]), 'void')
        with self.assertRaisesRegex(SemanticError, 'Void function f used as a value'):
            analyze(fn, Print(Call('f', [])))

    def test_return_outside_function(self):
        with self.assertRaisesRegex(SemanticError, 'return outside a function'):
            analyze(Return(Number(1)))

    def test_invalid_return(self):
        for typ, value in [('int', None), ('void', Number(1))]:
            with self.subTest(typ=typ):
                with self.assertRaisesRegex(SemanticError, 'Invalid return in f'):
                    analyze(Function('f', [], Block([Return(value)]), typ))

    def test_invalid_assignment_target(self):
        with self.assertRaisesRegex(SemanticError, 'Assignment target'):
            analyze(Assign(Number(1), Number(2)))

    def test_for_scope(self):
        loop = For(VarDecl('i', initializer=Number(0)), Binary('<', Var('i'), Number(3)),
                   Update(Var('i'), 1), Print(Var('i')))
        self.assertEqual(analyze(loop).frame_size, 4)
        with self.assertRaisesRegex(SemanticError, 'Undeclared variable: i'):
            analyze(loop, Print(Var('i')))

    def test_conditionals_and_while(self):
        analyze(VarDecl('x'), If(Var('x'), Print(Ternary(Var('x'), Number(1), Number(0)))),
                While(Var('x'), Empty()))

    def test_duplicate_parameter(self):
        with self.assertRaisesRegex(SemanticError, 'Duplicate declaration: x'):
            analyze(Function('f', ['x', 'x'], Block([]), 'int'))

    def test_integer_range(self):
        analyze(Print(Number(-2147483648)), Print(Number(2147483647)))
        with self.assertRaisesRegex(SemanticError, 'Integer literal outside'):
            analyze(Print(Number(2147483648)))

    def test_optional_line_number(self):
        expr = Var('missing')
        expr.line = 7
        with self.assertRaisesRegex(SemanticError, 'Line 7: Undeclared variable: missing'):
            analyze(Print(expr))

    def test_source_error_lines(self):
        cases = [
            ('int x;\nprint(y);', 2, 'Undeclared variable: y'),
            ('int a[2];\nprint(\n a);', 3, 'Array a requires an index'),
            ('int x;\n\nint x;', 3, 'Duplicate global name: x'),
            ('int f(){\n int a;\n int a;\n}', 3, 'Duplicate declaration: a'),
            ('int f(int x,\n int x){return x;}', 2, 'Duplicate declaration: x'),
            ('// top level\nreturn 1;', 2, 'return outside a function'),
            ('int a[2];\nprint(a[2]);', 2, 'Array index out of range: a'),
            ('int f(){\n return\n missing();\n}', 3, 'Unknown function: missing'),
            ('print(\n2147483648);', 2, 'Integer literal outside signed 32-bit range'),
        ]
        for source, line, message in cases:
            with self.subTest(source=source):
                tree = Parser(Lexer(source).tokenize()).parse()
                with self.assertRaises(SemanticError) as caught:
                    SemanticAnalyzer().analyze(tree)
                self.assertEqual(str(caught.exception), f'Line {line}: {message}')


if __name__ == '__main__':
    unittest.main()
