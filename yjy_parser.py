"""YJY v0.1 lexer and recursive-descent parser."""
from dataclasses import dataclass
import re


class LanguageError(Exception):
    def __init__(self, line, message):
        super().__init__(f"第 {line} 行：{message}")


BUILTINS = {"read", "print", "int", "len", "push"}
KEYWORDS = set("fn let if else while each return true false".split())
TOKEN = re.compile(
    r'(?P<space>\s+)|(?P<comment>\#[^\n]*)|(?P<number>[0-9]+)|'
    r'(?P<name>[A-Za-z_][A-Za-z_0-9]*)|(?P<string>"(?:[^"\\\n]|\\["\\n])*")|'
    r'(?P<symbol>->|==|!=|<=|>=|&&|\|\||[(){}\[\].,:;=+*/%<>!-])'
)
PRECEDENCE = {op: rank for rank, ops in enumerate(
    ["||", "&&", "== !=", "< <= > >=", "+ -", "* / %"], start=1
) for op in ops.split()}


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int


def lex(source):
    position, line = 0, 1
    while position < len(source):
        match = TOKEN.match(source, position)
        if not match:
            reason = "字符串未闭合或转义不合法" if source[position] == '"' else f"非法字符 {source[position]!r}"
            raise LanguageError(line, reason)
        kind, value = match.lastgroup, match.group()
        if kind not in {"space", "comment"}:
            if kind == "symbol" or (kind == "name" and value in KEYWORDS | BUILTINS):
                kind = value
            yield Token(kind, value, line)
        position = match.end()
        line += value.count("\n")
    yield Token("EOF", "", line)


@dataclass(frozen=True)
class Node:
    kind: str
    line: int
    args: tuple


class Parser:
    def __init__(self, source):
        self.tokens = lex(source)
        self.current = next(self.tokens)

    def take(self):
        token = self.current
        self.current = next(self.tokens)
        return token

    def expect(self, kind):
        if self.current.kind != kind:
            raise LanguageError(self.current.line, f"需要 {kind}，实际为 {self.current.kind}")
        return self.take()

    def accept(self, kind):
        if self.current.kind == kind:
            self.take()
            return True
        return False

    def items(self, end, parse_item):
        result = []
        if self.current.kind != end:
            result.append(parse_item())
            while self.accept(","):
                result.append(parse_item())
        self.expect(end)
        return result

    def program(self):
        statements = []
        while self.current.kind != "EOF":
            if self.current.kind == "fn":
                line = self.take().line
                name = self.expect("name").value
                self.expect("(")
                params = self.items(")", lambda: self.expect("name"))
                statements.append(Node("fn", line, (name, params, self.block())))
            else:
                statements.append(self.statement())
        return statements

    def block(self):
        self.expect("{")
        body = []
        while not self.accept("}"):
            body.append(self.statement())
        return body

    def statement(self):
        kind, line = self.current.kind, self.current.line
        if self.accept("if"):
            condition = self.expression()
            yes = self.block()
            no = self.block() if self.accept("else") else []
            return Node(kind, line, (condition, yes, no))
        if self.accept("while"):
            return Node(kind, line, (self.expression(), self.block()))
        if self.accept("each"):
            values = self.expression()
            self.expect("->")
            return Node(kind, line, (values, self.expect("name").value, self.block()))
        if self.accept("let"):
            name = self.expect("name").value
            self.expect("=")
            args = (name, self.expression())
        elif self.accept("return"):
            args = (self.expression(),)
        elif kind == "name" or kind in BUILTINS:
            start = self.take()
            if self.accept("("):
                args = (self.call(start),)
                kind = "invoke"
            else:
                target = self.selectors(self.variable(start))
                self.expect("=")
                args = (target, self.expression())
                kind = "assign"
        else:
            raise LanguageError(line, f"此处需要语句，实际为 {kind}")
        self.expect(";")
        return Node(kind, line, args)

    def expression(self, minimum=1):
        token = self.current
        if token.kind in {"!", "-"}:
            self.take()
            left = Node("unary", token.line, (token.kind, self.expression(7)))
        else:
            left = self.selectors(self.primary())
        while PRECEDENCE.get(self.current.kind, 0) >= minimum:
            op = self.take()
            right = self.expression(PRECEDENCE[op.kind] + 1)
            left = Node("binary", op.line, (op.kind, left, right))
        return left

    def selectors(self, base):
        while self.current.kind in {"[", "."}:
            selector = self.take()
            if selector.kind == "[":
                index = self.expression()
                self.expect("]")
                base = Node("index", selector.line, (base, index))
            else:
                base = Node("field", selector.line, (base, self.expect("name").value))
        return base

    def variable(self, token):
        if token.kind != "name":
            raise LanguageError(token.line, f"内置函数 {token.value} 需要调用")
        return Node("var", token.line, (token.value,))

    def call(self, token):
        return Node("call", token.line, (token.value, self.items(")", self.expression)))

    def field(self):
        name = self.expect("name")
        self.expect(":")
        return name, self.expression()

    def primary(self):
        if self.current.kind == "EOF":
            raise LanguageError(self.current.line, "文件结束前缺少表达式")
        token = self.take()
        kind = token.kind
        if kind == "(":
            expr = self.expression()
            self.expect(")")
            return expr
        if kind == "[":
            return Node("array", token.line, (self.items("]", self.expression),))
        if kind == "{":
            return Node("record", token.line, (self.items("}", self.field),))
        if kind == "name" or kind in BUILTINS:
            if self.accept("("):
                return self.call(token)
            return self.variable(token)
        if kind == "number":
            value = int(token.value)
        elif kind == "string":
            value = re.sub(r'\\(.)', lambda m: "\n" if m[1] == "n" else m[1], token.value[1:-1])
        elif kind in {"true", "false"}:
            value = kind == "true"
        else:
            raise LanguageError(token.line, f"需要表达式，实际为 {kind}")
        return Node("literal", token.line, (value,))
