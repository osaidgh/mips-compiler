from ast_nodes import Number, Binary, Unary

class ConstantFolding:

    def __init__(self):
        self.folded_count = 0

    def fold_expression(self, node):

        if isinstance(node, Number):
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