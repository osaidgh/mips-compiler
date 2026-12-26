import unittest

from lexer import Lexer
from parser import Parser, ParserError
from ast_nodes import (Program, Block, VarDecl, Function, Number, Var, Index,
                       Unary, Binary, Ternary, Call, Assign, Update, ExprStmt,
                       Print, If, While, For, Return, Empty)


def parse(source):
    return Parser(Lexer(source).tokenize()).parse()


class ParserTests(unittest.TestCase):
    def test_empty_program(self):
        self.assertEqual(parse(''), Program([]))

    def test_declaration_and_assignment(self):
        self.assertEqual(parse('int x = 5; x = 9;'), Program([
            VarDecl('x', initializer=Number(5)),
            Assign(Var('x'), Number(9)),
        ]))

    def test_precedence(self):
        self.assertEqual(parse('print(2 + 3 * 4);').items[0],
                         Print(Binary('+', Number(2), Binary('*', Number(3), Number(4)))))

    def test_parentheses_and_associativity(self):
        self.assertEqual(parse('print((2 + 3) * 4 - 1 - 2);').items[0],
                         Print(Binary('-', Binary('-', Binary('*', Binary('+', Number(2), Number(3)), Number(4)), Number(1)), Number(2))))

    def test_arrays(self):
        self.assertEqual(parse('int a[3]; a[1] = 7;'), Program([
            VarDecl('a', size=3), Assign(Index('a', Number(1)), Number(7)),
        ]))

    def test_if_else(self):
        self.assertEqual(parse('if (x > 0) {print(x);} else print(0);').items[0],
                         If(Binary('>', Var('x'), Number(0)), Block([Print(Var('x'))]), Print(Number(0))))

    def test_while(self):
        self.assertEqual(parse('while (x < 5) x++;').items[0],
                         While(Binary('<', Var('x'), Number(5)), Update(Var('x'), 1)))

    def test_for(self):
        self.assertEqual(parse('for (int i=0; i<3; i++) print(i);').items[0],
                         For(VarDecl('i', initializer=Number(0)), Binary('<', Var('i'), Number(3)), Update(Var('i'), 1), Print(Var('i'))))
        self.assertEqual(parse('for (;;) ;').items[0], For(None, None, None, Empty()))

    def test_functions_and_calls(self):
        self.assertEqual(parse('int add(int x, int y){return x+y;} print(add(2,3));'), Program([
            Function('add', ['x', 'y'], Block([Return(Binary('+', Var('x'), Var('y')))]), 'int'),
            Print(Call('add', [Number(2), Number(3)])),
        ]))
        self.assertEqual(parse('void f(void){return;} f();'), Program([
            Function('f', [], Block([Return(None)]), 'void'), ExprStmt(Call('f', [])),
        ]))

    def test_ternary(self):
        self.assertEqual(parse('print(x ? 1 : y ? 2 : 3);').items[0],
                         Print(Ternary(Var('x'), Number(1), Ternary(Var('y'), Number(2), Number(3)))))

    def test_logical_and_unary(self):
        self.assertEqual(parse('print(!x || y && -z);').items[0],
                         Print(Binary('||', Unary('!', Var('x')), Binary('&&', Var('y'), Unary('-', Var('z'))))))

    def test_syntax_errors(self):
        for source in ('int x = 5', 'print(1;', 'if (x) {', 'int a[2;',
                       'int f(int x,){return x;}', 'int x = ;', 'void x;',
                       'int f(){int g(){return 0;}}', 'print(1 ? 2);'):
            with self.subTest(source=source), self.assertRaises(ParserError):
                parse(source)

    def test_error_location(self):
        with self.assertRaisesRegex(ParserError, r'Line 2, column 9:'):
            parse('int x;\nprint(1+);')

    def test_parameter_and_body_lines(self):
        fn = parse('int f(int a,\n int b) {\n int x;\n return a +\n b;\n}').items[0]
        self.assertEqual(fn.line, 1)
        self.assertEqual(fn.param_lines, [1, 2])
        decl, result = fn.body.statements
        self.assertEqual(decl.line, 3)
        self.assertEqual(result.line, 4)
        self.assertEqual(result.value.left.line, 4)
        self.assertEqual(result.value.right.line, 5)

    def test_index_and_call_lines(self):
        stmt = parse('a[\n  1\n] =\n f(\n  x);').items[0]
        self.assertEqual(stmt.target.line, 1)
        self.assertEqual(stmt.target.index.line, 2)
        self.assertEqual(stmt.value.line, 4)
        self.assertEqual(stmt.value.args[0].line, 5)

    def test_decrement(self):
        self.assertEqual(parse('a[0]--;').items[0], Update(Index('a', Number(0)), -1))

    def test_adjacent_signs_in_arithmetic(self):
        self.assertEqual(parse('print(x--2);'), parse('print(x - (-2));'))
        self.assertEqual(parse('print(x++2);'), parse('print(x + (+2));'))
        self.assertEqual(parse('print(2*x--3*4);'), parse('print(2*x - (-3)*4);'))

    def test_reject_prefix_updates(self):
        for statement in ('++i;', '--i;', 'print(++i);', 'if (i) --i;', 'while (i) ++i;'):
            with self.subTest(statement=statement):
                with self.assertRaisesRegex(ParserError, r'Line 2, column \d+: prefix updates'):
                    parse('int i = 1;\n' + statement)

    def test_reject_prefix_for_update(self):
        for op in ('++', '--'):
            with self.subTest(op=op):
                with self.assertRaisesRegex(ParserError, r'Line 2, column 3: prefix updates'):
                    parse(f'for (int i=0; i<3;\n  {op}i) print(i);')


if __name__ == '__main__':
    unittest.main()
