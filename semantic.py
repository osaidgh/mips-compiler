"""Semantic analysis: scopes, types, function signatures and MIPS storage."""

from dataclasses import dataclass
from ast_nodes import (
    VarDecl, Function, Block, Assign, Update, Print, ExprStmt, If,
    While, For, Return, Empty, Var, Index, Number, Unary, Binary,
    Ternary, Call,
)


class SemanticError(Exception):
    pass


@dataclass
class Symbol:
    name: str
    size: int | None
    offset: int | None = None


class SemanticAnalyzer:

    def analyze(self, program):
        self.globals = {}
        self.functions = {}
        self.scopes = [self.globals]
        self.function = None
        self.frame_size = 0

        # Collect globals and function signatures.
        for item in program.items:

            if isinstance(item, (VarDecl, Function)):

                if (
                    item.name in self.globals
                    or item.name in self.functions
                ):
                    self.error(
                        item,
                        f'Duplicate global name: {item.name}'
                    )

                if isinstance(item, Function):
                    self.functions[item.name] = item

                else:
                    self.check_size(item)

                    item.symbol = Symbol(
                        item.name,
                        item.size
                    )

                    self.globals[item.name] = item.symbol

        if 'main' in self.functions and self.functions['main'].params:
            self.error(
                self.functions['main'],
                'main must have no parameters'
            )

        # Analyze top-level statements.
        self.scopes.append({})

        for item in program.items:

            if isinstance(item, VarDecl):
                self.check_initializer(item)

            elif not isinstance(item, Function):
                self.statement(item)

        program.frame_size = self.frame_size

        self.scopes.pop()

        # Analyze functions.
        for fn in self.functions.values():

            self.function = fn
            self.frame_size = 0
            self.scopes = [self.globals, {}]

            if len(fn.params) > 8000:
                self.error(fn, 'Too many function parameters')

            for i, name in enumerate(fn.params):

                offset = 8 + 4 * (len(fn.params) - 1 - i)

                self.define(
                    Symbol(name, None, offset),
                    fn,
                    line=fn.param_lines[i] if i < len(fn.param_lines) else None,
                )

            for stmt in fn.body.statements:
                self.statement(stmt)

            fn.frame_size = self.frame_size

        self.function = None
        self.scopes = [self.globals]

        return program

    @staticmethod
    def error(node, message, *, line=None):

        if line is None:
            line = getattr(node, 'line', None)

        if line is not None:
            message = f'Line {line}: {message}'

        raise SemanticError(message)

    def check_size(self, node):

        if node.size is not None and not 1 <= node.size <= 1_000_000:
            self.error(
                node,
                f'Invalid array size for {node.name}'
            )

    def define(self, symbol, node, *, line=None):

        if symbol.name in self.scopes[-1]:
            self.error(
                node,
                f'Duplicate declaration: {symbol.name}',
                line=line,
            )

        self.scopes[-1][symbol.name] = symbol

    def lookup(self, node):

        for scope in reversed(self.scopes):

            if node.name in scope:
                return scope[node.name]

        self.error(
            node,
            f'Undeclared variable: {node.name}'
        )

    def check_initializer(self, node):

        if node.initializer is not None:

            if node.size is not None:
                self.error(
                    node,
                    'Array initializers are not supported; '
                    'assign elements individually'
                )

            self.expression(node.initializer)

    def scoped(self, node):

        self.scopes.append({})

        try:
            self.statement(node)

        finally:
            self.scopes.pop()

    def statement(self, node):

        if isinstance(node, Block):

            self.scopes.append({})

            try:
                for stmt in node.statements:
                    self.statement(stmt)

            finally:
                self.scopes.pop()

        elif isinstance(node, VarDecl):

            self.check_size(node)

            self.frame_size += 4 * (node.size or 1)

            if self.frame_size > 32000:
                self.error(
                    node,
                    'Local stack frame exceeds 32000 bytes'
                )

            node.symbol = Symbol(
                node.name,
                node.size,
                -self.frame_size
            )

            self.define(node.symbol, node)
            self.check_initializer(node)

        elif isinstance(node, Assign):

            self.lvalue(node.target)
            self.expression(node.value)

        elif isinstance(node, Update):

            self.lvalue(node.target)

        elif isinstance(node, Print):

            self.expression(node.expr)

        elif isinstance(node, ExprStmt):

            self.expression(
                node.expr,
                allow_void=True
            )

        elif isinstance(node, If):

            self.expression(node.condition)
            self.scoped(node.yes)

            if node.no is not None:
                self.scoped(node.no)

        elif isinstance(node, While):

            self.expression(node.condition)
            self.scoped(node.body)

        elif isinstance(node, For):

            self.scopes.append({})

            try:

                if node.init is not None:
                    self.statement(node.init)

                if node.condition is not None:
                    self.expression(node.condition)

                if node.update is not None:
                    self.statement(node.update)

                self.scoped(node.body)

            finally:
                self.scopes.pop()

        elif isinstance(node, Return):

            if self.function is None:
                self.error(
                    node,
                    'return outside a function'
                )

            if (
                self.function.return_type == 'void'
            ) != (node.value is None):

                self.error(
                    node,
                    f'Invalid return in {self.function.name}'
                )

            if node.value is not None:
                self.expression(node.value)

        elif not isinstance(node, Empty):

            self.error(
                node,
                f'Unsupported statement: {type(node).__name__}'
            )

    def lvalue(self, node):

        if not isinstance(node, (Var, Index)):
            self.error(
                node,
                'Assignment target must be a variable or array element'
            )

        self.expression(node)

    @staticmethod
    def literal_index(node):

        if isinstance(node, Number):
            return node.value

        if (
            isinstance(node, Unary)
            and node.op in ('+', '-')
            and isinstance(node.operand, Number)
        ):
            return (
                node.operand.value
                if node.op == '+'
                else -node.operand.value
            )

        return None

    def expression(self, node, allow_void=False):

        if isinstance(node, Number):

            if not -2147483648 <= node.value <= 2147483647:
                self.error(
                    node,
                    'Integer literal outside signed 32-bit range'
                )

        elif isinstance(node, (Var, Index)):

            node.symbol = self.lookup(node)

            if isinstance(node, Index):

                if node.symbol.size is None:
                    self.error(
                        node,
                        f'{node.name} is not an array'
                    )

                self.expression(node.index)

                index = self.literal_index(node.index)

                if (
                    index is not None
                    and not 0 <= index < node.symbol.size
                ):
                    self.error(
                        node,
                        f'Array index out of range: {node.name}'
                    )

            elif node.symbol.size is not None:

                self.error(
                    node,
                    f'Array {node.name} requires an index'
                )

        elif isinstance(node, Unary):

            self.expression(node.operand)

        elif isinstance(node, Binary):

            self.expression(node.left)
            self.expression(node.right)

        elif isinstance(node, Ternary):

            self.expression(node.condition)
            self.expression(node.yes)
            self.expression(node.no)

        elif isinstance(node, Call):

            if any(
                node.name in scope
                for scope in self.scopes
            ):
                self.error(
                    node,
                    f'{node.name} is a variable, not a function'
                )

            fn = self.functions.get(node.name)

            if fn is None:
                self.error(
                    node,
                    f'Unknown function: {node.name}'
                )

            if len(fn.params) != len(node.args):
                self.error(
                    node,
                    f'{node.name} expects {len(fn.params)} arguments'
                )

            if fn.return_type == 'void' and not allow_void:
                self.error(
                    node,
                    f'Void function {node.name} used as a value'
                )

            for arg in node.args:
                self.expression(arg)

        else:
            self.error(
                node,
                f'Unsupported expression: {type(node).__name__}'
            )
