from ast_nodes import Number, Binary


class ConstantFolding:

    def __init__(self):
        self.folded_count = 0

    def fold_expression(self, node):

        if isinstance(node, Number):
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

                else:
                    return node

                if not -2147483648 <= result <= 2147483647:
                    return node

                self.folded_count += 1

                return Number(result, line=node.line)
            
        return node