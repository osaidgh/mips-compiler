"""Recursive-descent parser with precedence climbing for binary operators."""
from lexer import Token
from ast_nodes import (Program, Block, VarDecl, Function, Number, Var, Index,
                       Unary, Binary, Ternary, Call, Assign, Update, ExprStmt,
                       Print, If, While, For, Return, Empty)


class ParserError(Exception):
    pass


class Parser:
    PRECEDENCE = {'||': 1, '&&': 2, '==': 3, '!=': 3,
                  '<': 4, '<=': 4, '>': 4, '>=': 4,
                  '+': 5, '-': 5, '*': 6, '/': 6, '%': 6}

    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    @property
    def current(self):
        return self.tokens[self.pos]

    def at(self, kind):
        return self.current.type == kind

    def accept(self, kind):
        if self.at(kind):
            token = self.current
            self.pos += 1
            return token
        return None

    def error(self, message):
        t = self.current
        value = t.type if t.type == 'EOF' else t.value
        raise ParserError(f'Line {t.line}, column {t.column}: {message}; got {value!r}')

    def expect(self, kind):
        token = self.accept(kind)
        if token is None:
            self.error(f'expected {kind!r}')
        return token

    def parse(self):
        items = []
        while not self.at('EOF'):
            if self.at('INT') or self.at('VOID'):
                typ = self.current.value
                self.pos += 1
                name = self.expect('ID').value
                if self.accept('('):
                    params = []
                    if self.at('VOID'):
                        self.expect('VOID')
                    elif not self.at(')'):
                        while True:
                            self.expect('INT')
                            params.append(self.expect('ID').value)
                            if not self.accept(','):
                                break
                    self.expect(')')
                    items.append(Function(name, params, self.block(), typ))
                else:
                    if typ != 'int':
                        self.error('variables must have type int')
                    items.append(self.declaration_tail(name))
                    self.expect(';')
            else:
                items.append(self.statement())
        return Program(items)

    def declaration_tail(self, name):
        size = None
        initializer = None
        if self.accept('['):
            size = int(self.expect('NUMBER').value)
            self.expect(']')
        if self.accept('='):
            initializer = self.expression()
        return VarDecl(name, size, initializer)

    def declaration(self):
        self.expect('INT')
        return self.declaration_tail(self.expect('ID').value)

    def block(self):
        self.expect('{')
        statements = []
        while not self.at('}'):
            if self.at('EOF'):
                self.error('unclosed block')
            statements.append(self.statement())
        self.expect('}')
        return Block(statements)

    def statement(self):
        if self.at('{'):
            return self.block()
        if self.accept(';'):
            return Empty()
        if self.at('INT'):
            node = self.declaration()
        elif self.accept('PRINT'):
            self.expect('(')
            node = Print(self.expression())
            self.expect(')')
        elif self.accept('RETURN'):
            node = Return(None if self.at(';') else self.expression())
        elif self.accept('IF'):
            self.expect('(')
            condition = self.expression()
            self.expect(')')
            yes = self.statement()
            return If(condition, yes, self.statement() if self.accept('ELSE') else None)
        elif self.accept('WHILE'):
            self.expect('(')
            condition = self.expression()
            self.expect(')')
            return While(condition, self.statement())
        elif self.accept('FOR'):
            self.expect('(')
            init = None if self.at(';') else (self.declaration() if self.at('INT') else self.simple())
            self.expect(';')
            cond = None if self.at(';') else self.expression()
            self.expect(';')
            update = None if self.at(')') else self.simple()
            self.expect(')')
            return For(init, cond, update, self.statement())
        else:
            node = self.simple()
        self.expect(';')
        return node

    def simple(self):
        expr = self.expression()
        if self.accept('='):
            return Assign(expr, self.expression())
        if self.accept('++'):
            return Update(expr, 1)
        if self.accept('--'):
            return Update(expr, -1)
        return ExprStmt(expr)

    def expression(self):
        node = self.binary(1)
        if self.accept('?'):
            yes = self.expression()
            self.expect(':')
            node = Ternary(node, yes, self.expression())
        return node

    def binary(self, minimum):
        left = self.unary()
        while self.PRECEDENCE.get(self.current.type, 0) >= minimum:
            op = self.current.type
            self.pos += 1
            right = self.binary(self.PRECEDENCE[op] + 1)
            left = Binary(op, left, right)
        return left

    def unary(self):
        if self.current.type in ('+', '-', '!'):
            op = self.current.type
            self.pos += 1
            operand = self.unary()
            if op == '-' and isinstance(operand, Number) and operand.value == 2147483648:
                return Number(-2147483648)
            return Unary(op, operand)
        return self.primary()

    def primary(self):
        token = self.accept('NUMBER')
        if token:
            return Number(int(token.value))
        token = self.accept('ID')
        if token:
            name = token.value
            if self.accept('('):
                args = []
                if not self.at(')'):
                    while True:
                        args.append(self.expression())
                        if not self.accept(','):
                            break
                self.expect(')')
                return Call(name, args)
            if self.accept('['):
                index = self.expression()
                self.expect(']')
                return Index(name, index)
            return Var(name)
        if self.accept('('):
            node = self.expression()
            self.expect(')')
            return node
        self.error('expected expression')