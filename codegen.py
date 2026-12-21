
from ast_nodes import (
    Program, Block, VarDecl, Function, Number, Var, Index, Unary,
    Binary, Ternary, Call, Assign, Update, ExprStmt, Print, If,
    While, For, Return, Empty,
)


class CodeGenError(Exception):
    """Raised when an AST cannot be translated to MIPS."""


class CodeGenerator:
    def generate(self, program: Program) -> str:
        self.lines = []
        self.counter = 0
        self.return_label = None
        self.emit('.data', '.align 2')
        for node in program.items:
            if isinstance(node, VarDecl):
                storage = '.word 0' if node.size is None else f'.space {4 * node.size}'
                self.emit(f'g_{node.name}: {storage}')

        self.emit('', '.text', '.globl main', 'main:')
        self.prologue(self.frame_size(program))
        for node in program.items:
            if isinstance(node, VarDecl) and node.size is not None:
                self.zero_array(self.symbol(node))
        for node in program.items:
            if not isinstance(node, Function):
                self.statement(node)
        if any(isinstance(n, Function) and n.name == 'main' for n in program.items):
            self.ins('jal fn_main', 'nop')
        self.ins('li $v0, 10', 'syscall')
        for node in program.items:
            if isinstance(node, Function):
                self.function(node)
        return '\n'.join(self.lines) + '\n'

    @staticmethod
    def frame_size(node):
        if not hasattr(node, 'frame_size'):
            raise CodeGenError('Run semantic analysis before code generation (missing frame_size)')
        return node.frame_size

    @staticmethod
    def symbol(node):
        if not hasattr(node, 'symbol'):
            raise CodeGenError(f'Missing semantic symbol for {node.name}')
        return node.symbol

    def emit(self, *lines):
        self.lines.extend(lines)

    def ins(self, *lines):
        self.emit(*('    ' + line for line in lines))

    def label(self, prefix):
        self.counter += 1
        return f'L_{prefix}_{self.counter}'

    def mark(self, label):
        self.emit(label + ':')

    def jump(self, label):
        self.ins(f'j {label}', 'nop')

    def branch_zero(self, label):
        self.ins(f'beq $t0, $zero, {label}', 'nop')

    def push(self, reg='$t0'):
        self.ins('addiu $sp, $sp, -4', f'sw {reg}, 0($sp)')

    def pop(self, reg):
        self.ins(f'lw {reg}, 0($sp)', 'addiu $sp, $sp, 4')

    def prologue(self, frame_size):
        self.ins('addiu $sp, $sp, -8', 'sw $fp, 0($sp)',
                 'sw $ra, 4($sp)', 'move $fp, $sp')
        if frame_size:
            self.ins(f'addiu $sp, $sp, -{frame_size}')

    def function(self, node):
        self.mark(f'fn_{node.name}')
        self.return_label = self.label('return')
        self.prologue(self.frame_size(node))
        self.statement(node.body)
        self.ins('move $v0, $zero')  # Default return on fall-through.
        self.mark(self.return_label)
        self.ins('move $sp, $fp', 'lw $ra, 4($sp)', 'lw $fp, 0($sp)',
                 'addiu $sp, $sp, 8', 'jr $ra', 'nop')
        self.return_label = None

    def base_address(self, symbol):
        if symbol.offset is None:
            self.ins(f'la $t0, g_{symbol.name}')
        else:
            self.ins(f'addiu $t0, $fp, {symbol.offset}')

    def address(self, node):
        if isinstance(node, Var):
            self.base_address(self.symbol(node))
        elif isinstance(node, Index):
            self.expression(node.index)
            self.ins('sll $t0, $t0, 2')
            self.push()
            self.base_address(self.symbol(node))
            self.pop('$t1')
            self.ins('addu $t0, $t0, $t1')
        else:
            raise CodeGenError('Invalid assignment target')

    def zero_array(self, symbol):
        self.base_address(symbol)
        loop = self.label('zero_array')
        self.ins(f'li $t1, {symbol.size}')
        self.mark(loop)
        self.ins('sw $zero, 0($t0)', 'addiu $t0, $t0, 4',
                 'addiu $t1, $t1, -1', f'bne $t1, $zero, {loop}', 'nop')

    def statement(self, node):
        if isinstance(node, Block):
            for stmt in node.statements:
                self.statement(stmt)
        elif isinstance(node, VarDecl):
            symbol = self.symbol(node)
            if node.size is not None:
                if symbol.offset is not None:
                    self.zero_array(symbol)
            else:
                self.base_address(symbol)
                self.ins('sw $zero, 0($t0)')
                if node.initializer is not None:
                    self.push()
                    self.expression(node.initializer)
                    self.pop('$t1')
                    self.ins('sw $t0, 0($t1)')
        elif isinstance(node, Assign):
            self.address(node.target)
            self.push()
            self.expression(node.value)
            self.pop('$t1')
            self.ins('sw $t0, 0($t1)')
        elif isinstance(node, Update):
            self.address(node.target)
            self.ins('lw $t1, 0($t0)', f'addiu $t1, $t1, {node.delta}',
                     'sw $t1, 0($t0)')
        elif isinstance(node, Print):
            self.expression(node.expr)
            self.ins('move $a0, $t0', 'li $v0, 1', 'syscall',
                     'li $a0, 10', 'li $v0, 11', 'syscall')
        elif isinstance(node, ExprStmt):
            self.expression(node.expr)
        elif isinstance(node, If):
            other, end = self.label('else'), self.label('endif')
            self.expression(node.condition)
            self.branch_zero(other)
            self.statement(node.yes)
            self.jump(end)
            self.mark(other)
            if node.no is not None:
                self.statement(node.no)
            self.mark(end)
        elif isinstance(node, (While, For)):
            start, end = self.label('loop'), self.label('endloop')
            if isinstance(node, For) and node.init is not None:
                self.statement(node.init)
            self.mark(start)
            if node.condition is not None:
                self.expression(node.condition)
                self.branch_zero(end)
            self.statement(node.body)
            if isinstance(node, For) and node.update is not None:
                self.statement(node.update)
            self.jump(start)
            self.mark(end)
        elif isinstance(node, Return):
            if self.return_label is None:
                raise CodeGenError('Return outside a function')
            if node.value is not None:
                self.expression(node.value)
                self.ins('move $v0, $t0')
            else:
                self.ins('move $v0, $zero')
            self.jump(self.return_label)
        elif not isinstance(node, Empty):
            raise CodeGenError(f'Unsupported statement: {type(node).__name__}')

    def expression(self, node):
        if isinstance(node, Number):
            self.ins(f'li $t0, {node.value}')
        elif isinstance(node, (Var, Index)):
            self.address(node)
            self.ins('lw $t0, 0($t0)')
        elif isinstance(node, Unary):
            self.expression(node.operand)
            if node.op == '-':
                self.ins('subu $t0, $zero, $t0')
            elif node.op == '!':
                self.ins('sltiu $t0, $t0, 1')
            elif node.op != '+':
                raise CodeGenError(f'Unsupported unary operator: {node.op}')
        elif isinstance(node, Binary):
            if node.op in ('&&', '||'):
                self.logical(node)
                return
            self.expression(node.left)
            self.push()
            self.expression(node.right)
            self.pop('$t1')
            ops = {
                '+': ('addu $t0, $t1, $t0',),
                '-': ('subu $t0, $t1, $t0',),
                '*': ('mult $t1, $t0', 'mflo $t0'),
                '/': ('div $t1, $t0', 'mflo $t0'),
                '%': ('div $t1, $t0', 'mfhi $t0'),
                '<': ('slt $t0, $t1, $t0',),
                '>': ('slt $t0, $t0, $t1',),
                '<=': ('slt $t0, $t0, $t1', 'xori $t0, $t0, 1'),
                '>=': ('slt $t0, $t1, $t0', 'xori $t0, $t0, 1'),
                '==': ('xor $t0, $t1, $t0', 'sltiu $t0, $t0, 1'),
                '!=': ('xor $t0, $t1, $t0', 'sltu $t0, $zero, $t0'),
            }
            if node.op not in ops:
                raise CodeGenError(f'Unsupported binary operator: {node.op}')
            self.ins(*ops[node.op])
        elif isinstance(node, Ternary):
            other, end = self.label('ternary_else'), self.label('ternary_end')
            self.expression(node.condition)
            self.branch_zero(other)
            self.expression(node.yes)
            self.jump(end)
            self.mark(other)
            self.expression(node.no)
            self.mark(end)
        elif isinstance(node, Call):
            for arg in node.args:
                self.expression(arg)
                self.push()
            self.ins(f'jal fn_{node.name}', 'nop')
            if node.args:
                self.ins(f'addiu $sp, $sp, {4 * len(node.args)}')
            self.ins('move $t0, $v0')
        else:
            raise CodeGenError(f'Unsupported expression: {type(node).__name__}')

    def logical(self, node):
        short, end = self.label('short'), self.label('logical_end')
        self.expression(node.left)
        if node.op == '&&':
            self.branch_zero(short)
        else:
            self.ins(f'bne $t0, $zero, {short}', 'nop')
        self.expression(node.right)
        self.ins('sltu $t0, $zero, $t0')
        self.jump(end)
        self.mark(short)
        self.ins(f'li $t0, {int(node.op == "||")}')
        self.mark(end)
