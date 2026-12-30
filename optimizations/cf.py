from ast_nodes import (
    Number, Binary, Unary, Ternary, Index, Call,
    Program, Block, VarDecl, Assign, Print, If, While, For,
    Function, Return, ExprStmt, Update,
)


class ConstantFolding:

    def __init__(self):
        self.folded_count = 0

    def fold_expression(self, node):

        if isinstance(node, Number):
            return node

        if isinstance(node, Index):
            node.index = self.fold_expression(node.index)
            return node

        if isinstance(node, Call):
            node.args = [self.fold_expression(arg) for arg in node.args]
            return node

        if isinstance(node, Ternary):

            node.condition = self.fold_expression(node.condition)

            if isinstance(node.condition, Number):

                self.folded_count += 1

                if node.condition.value != 0:
                    return self.fold_expression(node.yes)

                return self.fold_expression(node.no)

            node.yes = self.fold_expression(node.yes)
            node.no = self.fold_expression(node.no)

            return node

        if isinstance(node, Unary):

            node.operand = self.fold_expression(node.operand)

            if isinstance(node.operand, Number):

                value = node.operand.value

                if node.op == '-':
                    result = -value

                elif node.op == '+':
                    result = value

                elif node.op == '!':
                    result = int(value == 0)

                else:
                    return node

                if not -2147483648 <= result <= 2147483647:
                    return node

                self.folded_count += 1

                return Number(result, line=node.line)

            return node

        if isinstance(node, Binary):

            node.left = self.fold_expression(node.left)
            node.right = self.fold_expression(node.right)

            if isinstance(node.left, Number) and isinstance(node.right, Number):

                left = node.left.value
                right = node.right.value
                if node.op == '+':
                    result = left + right

                elif node.op == '-':
                    result = left - right

                elif node.op == '*':
                    result = left * right
                elif node.op in ('/', '%'):

                    if right == 0:
                        return node

                    if left == -2147483648 and right == -1:
                        return node

                    quotient = abs(left) // abs(right)

                    if (left < 0) != (right < 0):
                        quotient = -quotient

                    if node.op == '/':
                        result = quotient

                    else:
                        result = left - quotient * right

                elif node.op == '<':
                    result = int(left < right)

                elif node.op == '>':
                    result = int(left > right)

                elif node.op == '<=':
                    result = int(left <= right)

                elif node.op == '>=':
                    result = int(left >= right)

                elif node.op == '==':
                    result = int(left == right)

                elif node.op == '!=':
                    result = int(left != right)
                elif node.op == '&&':
                    result = int(left != 0 and right != 0)

                elif node.op == '||':
                    result = int(left != 0 or right != 0)

                else:
                    return node

                if not -2147483648 <= result <= 2147483647:
                    return node

                self.folded_count += 1

                return Number(result, line=node.line)

        return node

    def optimize(self, program: Program) -> Program:
        self.folded_count = 0
        for statement in program.items:
            self.fold_statement(statement)
        return program

    def fold_statement(self, node):
        if isinstance(node, Block):
            for statement in node.statements:
                self.fold_statement(statement)

        elif isinstance(node, VarDecl):
            if node.initializer is not None:
                node.initializer = self.fold_expression(node.initializer)

        elif isinstance(node, Function):
            self.fold_statement(node.body)

        elif isinstance(node, Return):
            if node.value is not None:
                node.value = self.fold_expression(node.value)

        elif isinstance(node, (Assign, Update)):
            if isinstance(node.target, Index):
                self.fold_expression(node.target)
            if isinstance(node, Assign):
                node.value = self.fold_expression(node.value)

        elif isinstance(node, (Print, ExprStmt)):
            node.expr = self.fold_expression(node.expr)

        elif isinstance(node, If):
            node.condition = self.fold_expression(node.condition)
            self.fold_statement(node.yes)
            if node.no is not None:
                self.fold_statement(node.no)

        elif isinstance(node, While):
            node.condition = self.fold_expression(node.condition)
            self.fold_statement(node.body)

        elif isinstance(node, For):
            if node.init is not None:
                self.fold_statement(node.init)
            if node.condition is not None:
                node.condition = self.fold_expression(node.condition)
            if node.update is not None:
                self.fold_statement(node.update)
            self.fold_statement(node.body)
