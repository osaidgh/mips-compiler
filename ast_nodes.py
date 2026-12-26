from dataclasses import dataclass, field


@dataclass(kw_only=True)
class Node:
    line: int | None = field(default=None, compare=False)


@dataclass
class Program(Node):
    items: list


@dataclass
class Block(Node):
    statements: list


@dataclass
class VarDecl(Node):
    name: str
    size: int | None = None
    initializer: Node | None = None


@dataclass
class Function(Node):
    name: str
    params: list[str]
    body: Block
    return_type: str
    param_lines: list[int] = field(
        default_factory=list,
        kw_only=True,
        compare=False
    )


@dataclass
class Number(Node):
    value: int


@dataclass
class Var(Node):
    name: str


@dataclass
class Index(Node):
    name: str
    index: Node


@dataclass
class Unary(Node):
    op: str
    operand: Node


@dataclass
class Binary(Node):
    op: str
    left: Node
    right: Node


@dataclass
class Ternary(Node):
    condition: Node
    yes: Node
    no: Node


@dataclass
class Call(Node):
    name: str
    args: list


@dataclass
class Assign(Node):
    target: Node
    value: Node


@dataclass
class Update(Node):
    target: Node
    delta: int


@dataclass
class ExprStmt(Node):
    expr: Node


@dataclass
class Print(Node):
    expr: Node


@dataclass
class If(Node):
    condition: Node
    yes: Node
    no: Node | None = None


@dataclass
class While(Node):
    condition: Node
    body: Node


@dataclass
class For(Node):
    init: Node | None
    condition: Node | None
    update: Node | None
    body: Node


@dataclass
class Return(Node):
    value: Node | None


@dataclass
class Empty(Node):
    pass
