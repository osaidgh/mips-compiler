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
        self.tokens = tokens.copy()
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
                name = self.expect('ID')
                if self.accept('('):
                    params = []
                    param_lines = []
                    if self.at('VOID'):
                        self.expect('VOID')
                    elif not self.at(')'):
                        while True:
                            self.expect('INT')
                            param = self.expect('ID')
                            params.append(param.value)
                            param_lines.append(param.line)
                            if not self.accept(','):
                                break
                    self.expect(')')
                    items.append(Function(
                        name.value, params, self.block(), typ,
                        line=name.line, param_lines=param_lines,
                    ))
                else:
                    if typ != 'int':
                        self.error('variables must have type int')
                    items.append(self.declaration_tail(name))
                    self.expect(';')
            else:
                items.append(self.statement())
        return Program(items)

    def declaration_tail(self, name: Token):
        size = None
        initializer = None
        if self.accept('['):
            size = int(self.expect('NUMBER').value)
            self.expect(']')
        if self.accept('='):
            initializer = self.expression()
        return VarDecl(name.value, size, initializer, line=name.line)

    def declaration(self):
        self.expect('INT')
        return self.declaration_tail(self.expect('ID'))

    def block(self):
        opening = self.expect('{')
        statements = []
        while not self.at('}'):
            if self.at('EOF'):
                self.error('unclosed block')
            statements.append(self.statement())
        self.expect('}')
        return Block(statements, line=opening.line)

    def statement(self):
        line = self.current.line
        if self.at('{'):
            return self.block()
        if self.accept(';'):
            return Empty(line=line)
        if self.at('INT'):
            node = self.declaration()
        elif self.accept('PRINT'):
            self.expect('(')
            node = Print(self.expression(), line=line)
            self.expect(')')
        elif self.accept('RETURN'):
            value = None if self.at(';') else self.expression()
            node = Return(value, line=line)
        elif self.accept('IF'):
            self.expect('(')
            condition = self.expression()
            self.expect(')')
            yes = self.statement()
            no = self.statement() if self.accept('ELSE') else None
            return If(condition, yes, no, line=line)
        elif self.accept('WHILE'):
            self.expect('(')
            condition = self.expression()
            self.expect(')')
            return While(condition, self.statement(), line=line)
        elif self.accept('FOR'):
            self.expect('(')
            init = None if self.at(';') else (self.declaration() if self.at('INT') else self.simple())
            self.expect(';')
            cond = None if self.at(';') else self.expression()
            self.expect(';')
            update = None if self.at(')') else self.simple()
            self.expect(')')
            return For(init, cond, update, self.statement(), line=line)
        else:
            node = self.simple()
        self.expect(';')
        return node

    def simple(self):
        line = self.current.line
        expr = self.expression()
        if self.accept('='):
            return Assign(expr, self.expression(), line=line)
        if self.accept('++'):
            return Update(expr, 1, line=line)
        if self.accept('--'):
            return Update(expr, -1, line=line)
        return ExprStmt(expr, line=line)

    def expression(self):
        node = self.binary(1)
        question = self.accept('?')
        if question:
            yes = self.expression()
            self.expect(':')
            node = Ternary(node, yes, self.expression(), line=question.line)
        return node

    def binary(self, minimum):
        left = self.unary()
        while True:
            op = self.current
            kind = op.type
            if kind in ('++', '--'):
                if self.tokens[self.pos + 1].type in (';', ')', 'EOF'):
                    return left  # Leave the postfix update for simple().
                kind = kind[0]

            precedence = self.PRECEDENCE.get(kind, 0)
            if precedence < minimum:
                return left

            if kind != op.type:
                # In x--2, consume the binary minus and keep the unary minus.
                self.tokens[self.pos] = Token(kind, kind, op.line, op.column + 1)
            else:
                self.pos += 1
            right = self.binary(precedence + 1)
            left = Binary(kind, left, right, line=op.line)

    def unary(self):
        if self.current.type in ('++', '--'):
            self.error('prefix updates are unsupported; use a postfix update such as i++ or i--')
        if self.current.type in ('+', '-', '!'):
            op = self.current
            self.pos += 1
            operand = self.unary()
            if op.type == '-' and isinstance(operand, Number) and operand.value == 2147483648:
                return Number(-2147483648, line=op.line)
            return Unary(op.type, operand, line=op.line)
        return self.primary()

    def primary(self):
        token = self.accept('NUMBER')
        if token:
            return Number(int(token.value), line=token.line)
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
                return Call(name, args, line=token.line)
            if self.accept('['):
                index = self.expression()
                self.expect(']')
                return Index(name, index, line=token.line)
            return Var(name, line=token.line)
        if self.accept('('):
            node = self.expression()
            self.expect(')')
            return node
        self.error('expected expression')
