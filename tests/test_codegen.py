"""Unit tests for codegen, independent of lexer/parser/semantic implementation.

ASTs are annotated with the same storage metadata produced by semantic.py.
These tests verify emitted assembly, not execution in MARS.
"""
import re
import unittest
from types import SimpleNamespace

from ast_nodes import (
    Program, Block, VarDecl, Function, Number, Var, Index, Unary,
    Binary, Ternary, Call, Assign, Update, ExprStmt, Print, If,
    While, For, Return, Empty,
)
from codegen import CodeGenerator, CodeGenError


def annotated(node, offset=None, size=None):
    node.symbol = SimpleNamespace(name=node.name, offset=offset, size=size)
    return node


def program(*items, frame_size=0):
    node = Program(list(items))
    node.frame_size = frame_size
    return node


def function(name, params, statements, frame_size=0):
    node = Function(name, params, Block(statements), 'int')
    node.frame_size = frame_size
    return node


class CodeGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.generator = CodeGenerator()

    def test_global_arithmetic_and_print(self):
        x = annotated(VarDecl('x', initializer=Number(5)))
        expr = Binary('+', annotated(Var('x')), Number(3))
        asm = self.generator.generate(program(x, Print(expr)))
        for expected in ('.data', 'g_x: .word 0', '.globl main',
                         'lw $t0, 0($t0)', 'addu $t0, $t1, $t0',
                         'sw $t0, 0($t1)', 'li $v0, 1',
                         'li $a0, 10', 'li $v0, 11', 'li $v0, 10'):
            self.assertIn(expected, asm)

    def test_array_read_and_write(self):
        a = annotated(VarDecl('a', size=3), size=3)
        target = annotated(Index('a', Number(1)), size=3)
        read = annotated(Index('a', Number(1)), size=3)
        asm = self.generator.generate(program(a, Assign(target, Number(7)), Print(read)))
        self.assertIn('g_a: .space 12', asm)
        self.assertEqual(asm.count('sll $t0, $t0, 2'), 2)
        self.assertIn('L_zero_array_', asm)
        self.assertIn('sw $t0, 0($t1)', asm)
        self.assertIn('lw $t0, 0($t0)', asm)

    def test_arithmetic_operators(self):
        ops = {'+': 'addu', '-': 'subu', '*': 'mult', '/': 'mflo', '%': 'mfhi'}
        for op, expected in ops.items():
            with self.subTest(op=op):
                asm = self.generator.generate(program(Print(Binary(op, Number(9), Number(3)))))
                self.assertIn(expected, asm)

    def test_all_comparisons(self):
        ops = {'<': 'slt $t0, $t1, $t0', '>': 'slt $t0, $t0, $t1',
               '<=': 'xori $t0, $t0, 1', '>=': 'xori $t0, $t0, 1',
               '==': 'sltiu $t0, $t0, 1', '!=': 'sltu $t0, $zero, $t0'}
        for op, expected in ops.items():
            with self.subTest(op=op):
                asm = self.generator.generate(program(Print(Binary(op, Number(2), Number(3)))))
                self.assertIn(expected, asm)

    def test_if_and_ternary(self):
        asm = self.generator.generate(program(
            If(Number(1), Print(Number(4)), Print(Number(5))),
            Print(Ternary(Number(0), Number(6), Number(7)))))
        for expected in ('L_else_', 'L_endif_', 'L_ternary_else_', 'L_ternary_end_', 'beq $t0, $zero,'):
            self.assertIn(expected, asm)

    def test_while_and_for(self):
        i = annotated(VarDecl('i', initializer=Number(0)))
        condition = Binary('<', annotated(Var('i')), Number(3))
        loop = While(condition, Update(annotated(Var('i')), 1))
        for_loop = For(Assign(annotated(Var('i')), Number(0)), condition,
                       Update(annotated(Var('i')), 1), Print(annotated(Var('i'))))
        asm = self.generator.generate(program(i, loop, for_loop))
        self.assertEqual(len(re.findall(r'^L_loop_\d+:$', asm, re.M)), 2)
        self.assertEqual(len(re.findall(r'^L_endloop_\d+:$', asm, re.M)), 2)
        self.assertIn('addiu $t1, $t1, 1', asm)

    def test_function_call_and_stack_frame(self):
        # Two arguments are pushed left-to-right: a at +12, b at +8.
        f = function('subtract', ['a', 'b'], [Return(Binary('-',
                     annotated(Var('a'), offset=12), annotated(Var('b'), offset=8)))])
        local = annotated(VarDecl('x', initializer=Call('subtract', [Number(9), Number(2)])), offset=-4)
        main = function('main', [], [local, Print(annotated(Var('x'), offset=-4)), Return(Number(0))], 4)
        asm = self.generator.generate(program(f, main))
        for expected in ('jal fn_main', 'fn_subtract:', 'jal fn_subtract',
                         'addiu $t0, $fp, 12', 'addiu $t0, $fp, 8',
                         'addiu $t0, $fp, -4', 'addiu $sp, $sp, 8',
                         'sw $ra, 4($sp)', 'lw $ra, 4($sp)', 'jr $ra'):
            self.assertIn(expected, asm)

    def test_local_array_and_shadowing(self):
        global_x = annotated(VarDecl('x'))
        local_x = annotated(VarDecl('x', initializer=Number(2)), offset=-4)
        a = annotated(VarDecl('a', size=2), offset=-12, size=2)
        asm = self.generator.generate(program(global_x, Block([local_x, a,
            Assign(annotated(Index('a', Number(1)), offset=-12, size=2), annotated(Var('x'), offset=-4))]),
            Print(annotated(Var('x'))), frame_size=12))
        self.assertIn('la $t0, g_x', asm)
        self.assertIn('addiu $t0, $fp, -4', asm)
        self.assertIn('addiu $t0, $fp, -12', asm)
        self.assertIn('L_zero_array_', asm)

    def test_short_circuit_and_unary(self):
        asm = self.generator.generate(program(Print(Binary('&&', Number(0), Number(1))),
            Print(Binary('||', Number(1), Number(0))), Print(Unary('!', Number(0))),
            Print(Unary('-', Number(5))), Print(Unary('+', Number(2)))))
        self.assertIn('beq $t0, $zero, L_short_', asm)
        self.assertIn('bne $t0, $zero, L_short_', asm)
        self.assertIn('sltiu $t0, $t0, 1', asm)
        self.assertIn('subu $t0, $zero, $t0', asm)

    def test_reuse_and_unique_labels(self):
        p = program(If(Number(1), Empty()), If(Number(0), Empty()))
        first = self.generator.generate(p)
        self.assertEqual(first, self.generator.generate(p))
        labels = re.findall(r'^(L_\w+):$', first, re.M)
        self.assertEqual(len(labels), len(set(labels)))

    def test_missing_semantic_metadata(self):
        with self.assertRaises(CodeGenError):
            self.generator.generate(Program([]))
        with self.assertRaises(CodeGenError):
            self.generator.generate(program(Print(Var('x'))))

    def test_unsupported_operator(self):
        with self.assertRaises(CodeGenError):
            self.generator.generate(program(Print(Binary('^', Number(1), Number(2)))))


if __name__ == '__main__':
    unittest.main()
