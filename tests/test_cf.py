"""Regression tests for constant folding and its compiler integration."""

import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from ast_nodes import Binary, Number, Unary
from compiler import compile_source, main
from lexer import Lexer
from optimizations.cf import ConstantFolding
from parser import Parser
from semantic import SemanticAnalyzer, SemanticError


def checked_tree(source):
    tree = Parser(Lexer(source).tokenize()).parse()
    return SemanticAnalyzer().analyze(tree)


class FoldingTests(unittest.TestCase):
    def setUp(self):
        self.cf = ConstantFolding()

    def assert_program(self, source, expected, count):
        tree = self.cf.optimize(checked_tree(source))
        self.assertEqual(tree, checked_tree(expected))
        self.assertEqual(self.cf.folded_count, count)

    def test_nested_arithmetic(self):
        self.assert_program('print((2+3)*(10-1));', 'print(45);', 3)

    def test_partial_folding_without_propagation(self):
        self.assert_program('int x=5; print(x+3*4);', 'int x=5; print(x+12);', 1)

    def test_source_line(self):
        expr = Binary('+', Number(2), Number(3), line=9)
        self.assertEqual(self.cf.fold_expression(expr).line, 9)

    def test_counter_resets_on_second_pass(self):
        tree = self.cf.optimize(checked_tree('print(2+2);'))
        self.assertEqual(self.cf.folded_count, 1)
        self.assertEqual(self.cf.optimize(tree), checked_tree('print(4);'))
        self.assertEqual(self.cf.folded_count, 0)

    def test_unary(self):
        self.assert_program('print(-(-3)); print(+4); print(!0); print(!5);',
                            'print(3); print(4); print(1); print(0);', 5)

    def test_comparisons(self):
        for op, results in [('<', '100'), ('>', '001'), ('<=', '110'),
                            ('>=', '011'), ('==', '010'), ('!=', '101')]:
            for x, result in enumerate(results):
                with self.subTest(op=op, x=x):
                    self.assert_program(f'print({x} {op} 1);', f'print({result});', 1)

    def test_logical_results_are_normalized(self):
        self.assert_program('print(3&&7); print(0||9); print(0&&5); print(0||0);',
                            'print(1); print(1); print(0); print(0);', 4)

    def test_signed_division_and_remainder(self):
        # MIPS truncates toward zero. The remainder follows the dividend.
        for a, b, q, r in [(7, 3, 2, 1), (-7, 3, -2, -1), (7, -3, -2, 1),
                           (-7, -3, 2, -1), (-2, 3, 0, -2), (0, 3, 0, 0)]:
            for op, expected in [('/', q), ('%', r)]:
                with self.subTest(a=a, b=b, op=op):
                    expr = Binary(op, Number(a), Number(b))
                    self.assertEqual(self.cf.fold_expression(expr), Number(expected))

    def test_unsafe_operations_remain_unfolded(self):
        low, high = -(2**31), 2**31 - 1
        for op, a, b in [('/', 7, 0), ('%', 7, 0), ('/', low, -1), ('%', low, -1),
                         ('+', high, 1), ('-', low, 1), ('*', high, 2)]:
            with self.subTest(op=op, a=a, b=b):
                expr = Binary(op, Number(a), Number(b))
                self.assertIs(self.cf.fold_expression(expr), expr)
        neg = Unary('-', Number(low))
        self.assertIs(self.cf.fold_expression(neg), neg)
        self.assertEqual(self.cf.folded_count, 0)

    def test_ternary_only_counts_selected_branch(self):
        self.assert_program('print((2>3)?9*9:4+5);', 'print(9);', 3)

    def test_variable_ternary(self):
        self.assert_program('int x; print(x?2+3:4*2);', 'int x; print(x?5:8);', 2)

    def test_if_preserves_both_branches(self):
        self.assert_program('if(1<2) print(3+4); else print(5*6);',
                            'if(1) print(7); else print(30);', 3)

    def test_while_and_block(self):
        self.assert_program('int i=1-1; while(i<1+2){i=i+(2-1);}',
                            'int i=0; while(i<3){i=i+1;}', 3)

    def test_for_all_parts(self):
        self.assert_program('int i; for(i=2-2;i<2+3;i=i+(1+1)) print(i*(2+1));',
                            'int i; for(i=0;i<5;i=i+2) print(i*3);', 4)

    def test_optional_for_parts(self):
        self.assert_program('for(;;) print(2+3);', 'for(;;) print(5);', 1)

    def test_array_read_write_and_update(self):
        self.assert_program('int a[5]; a[1+2]=3*4; a[2+1]++; print(a[6/2]);',
                            'int a[5]; a[3]=12; a[3]++; print(a[3]);', 4)

    def test_function_keeps_call_and_folds_arguments(self):
        self.assert_program('int f(int x){return x+3*4;} print(f(2+3));',
                            'int f(int x){return x+12;} print(f(5));', 2)

    def test_void_call_and_empty_return(self):
        self.assert_program('void f(int x){print(x);return;} f(1+2);',
                            'void f(int x){print(x);return;} f(3);', 1)


class CompilerIntegrationTests(unittest.TestCase):
    def test_semantics_checked_before_folding(self):
        with self.assertRaisesRegex(SemanticError, 'Line 2'):
            compile_source('int x;\nprint(1?4:missing);', opt='cf')

    def test_cli_default_none_and_cf(self):
        with TemporaryDirectory() as directory, redirect_stdout(StringIO()):
            source = Path(directory) / 'input.txt'
            source.write_text('print(4*5+2);', encoding='utf-8')
            output = Path(directory) / 'output.asm'

            def run(*flags):
                self.assertEqual(main([str(source), '-o', str(output), *flags]), 0)
                return output.read_text(encoding='utf-8')

            baseline = run()
            self.assertEqual(baseline, run('--opt', 'none'))
            optimized = run('--opt', 'cf')
            self.assertNotEqual(baseline, optimized)
            self.assertEqual(optimized, compile_source('print(22);'))


if __name__ == '__main__':
    unittest.main()
