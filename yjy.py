"""Run a UTF-8 YJY program with python yjy.py path/to/program.yjy."""
from collections import ChainMap
import operator
from pathlib import Path
import re
import sys

from yjy_parser import LanguageError, Parser


INTEGER_OPS = {
    "+": operator.add, "-": operator.sub, "*": operator.mul,
    "<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
}
ARITY = {"read": 0, "print": 1, "int": 1, "len": 1, "push": 2}


def require(value, expected, node):
    if type(value) is not expected:
        names = {int: "整数", bool: "布尔值", str: "字符串", list: "数组", dict: "结构"}
        raise LanguageError(node.line, f"需要{names[expected]}")
    return value


class Returned(Exception):
    def __init__(self, value, line):
        self.value = value
        self.line = line


class Interpreter:
    def __init__(self):
        self.globals = ChainMap({})
        self.functions = {}

    def run(self, program):
        for node in program:
            if node.kind == "fn":
                name, params, body = node.args
                if name in self.functions:
                    raise LanguageError(node.line, f"函数 {name} 重复声明")
                seen = set()
                for param in params:
                    if param.value in seen:
                        raise LanguageError(param.line, f"参数 {param.value} 重复声明")
                    seen.add(param.value)
                self.functions[name] = ([p.value for p in params], body)
        try:
            self.execute(program, self.globals)
        except Returned as result:
            raise LanguageError(result.line, "函数外不能执行 return") from None

    def execute(self, body, env):
        for node in body:
            kind, args = node.kind, node.args
            if kind == "let":
                name, expr = args
                if name in env.maps[0]:
                    raise LanguageError(node.line, f"{name} 重复声明")
                env[name] = self.eval(expr, env)
            elif kind == "assign":
                target, expr = args
                container, key = self.location(target, env)
                container[key] = self.eval(expr, env)
            elif kind == "invoke":
                self.eval(args[0], env)
            elif kind == "return":
                raise Returned(self.eval(args[0], env), node.line)
            elif kind == "if":
                test, yes, no = args
                branch = yes if require(self.eval(test, env), bool, test) else no
                self.execute(branch, env.new_child())
            elif kind == "while":
                test, block = args
                while require(self.eval(test, env), bool, test):
                    self.execute(block, env.new_child())
            elif kind == "each":
                source, name, block = args
                snapshot = require(self.eval(source, env), list, source).copy()
                for value in snapshot:
                    self.execute(block, env.new_child({name: value}))

    def location(self, node, env):
        if node.kind == "var":
            name, = node.args
            for scope in env.maps:
                if name in scope:
                    return scope, name
            raise LanguageError(node.line, f"未定义变量 {name}")
        base, selector = node.args
        container = self.eval(base, env)
        if node.kind == "field":
            require(container, dict, node)
            if selector not in container:
                raise LanguageError(node.line, f"未知字段 {selector}")
            return container, selector
        key = require(self.eval(selector, env), int, node)
        require(container, list, node)
        if not 0 <= key < len(container):
            raise LanguageError(node.line, f"下标 {key} 越界")
        return container, key

    def eval(self, node, env):
        kind, args = node.kind, node.args
        if kind == "literal":
            return args[0]
        if kind in {"var", "index", "field"}:
            container, key = self.location(node, env)
            return container[key]
        if kind == "array":
            return [self.eval(item, env) for item in args[0]]
        if kind == "record":
            fields = {}
            for name, expr in args[0]:
                if name.value in fields:
                    raise LanguageError(name.line, f"重复字段 {name.value}")
                fields[name.value] = self.eval(expr, env)
            return fields
        if kind == "call":
            name, arguments = args
            values = [self.eval(arg, env) for arg in arguments]
            try:
                return self.call(name, values, node)
            except RecursionError:
                raise LanguageError(node.line, "调用嵌套过深") from None
        if kind == "unary":
            op, expr = args
            value = self.eval(expr, env)
            if op == "!":
                return not require(value, bool, node)
            return -require(value, int, node)
        op, lhs, rhs = args
        left = self.eval(lhs, env)
        if op == "&&":
            return require(left, bool, node) and require(self.eval(rhs, env), bool, node)
        if op == "||":
            return require(left, bool, node) or require(self.eval(rhs, env), bool, node)
        right = self.eval(rhs, env)
        if op in {"==", "!="}:
            if isinstance(left, (list, dict)):
                equal = left is right
            else:
                equal = type(left) is type(right) and left == right
            return equal if op == "==" else not equal
        if op == "+" and type(left) is str:
            return left + require(right, str, node)
        require(left, int, node)
        require(right, int, node)
        if op in INTEGER_OPS:
            return INTEGER_OPS[op](left, right)
        if right == 0:
            raise LanguageError(node.line, "除数为零")
        quotient = abs(left) // abs(right)
        if (left < 0) != (right < 0):
            quotient = -quotient
        return quotient if op == "/" else left - quotient * right

    def call(self, name, values, node):
        if name in self.functions:
            params, body = self.functions[name]
            arity = len(params)
        elif name in ARITY:
            arity = ARITY[name]
        else:
            raise LanguageError(node.line, f"未定义函数 {name}")
        if len(values) != arity:
            raise LanguageError(node.line, f"{name} 需要 {arity} 个参数，收到 {len(values)} 个")
        if name in self.functions:
            try:
                self.execute(body, self.globals.new_child(dict(zip(params, values))))
            except Returned as result:
                return result.value
            return False
        if name == "read":
            line = sys.stdin.readline()
            if not line:
                raise LanguageError(node.line, "输入提前结束")
            return line.removesuffix("\n")
        value = values[0]
        if name == "len":
            if type(value) not in (str, list):
                raise LanguageError(node.line, "len 需要数组或字符串")
            return len(value)
        if name == "int":
            if not re.fullmatch(r"-?[0-9]+", require(value, str, node)):
                raise LanguageError(node.line, "非法整数字符串")
            return int(value)
        if name == "push":
            require(value, list, node).append(values[1])
        elif name == "print":
            if type(value) not in (int, bool, str):
                raise LanguageError(node.line, "print 需要整数、字符串或布尔值")
            print(str(value).lower() if type(value) is bool else value)
        return True


def main(argv):
    if len(argv) != 1:
        print("用法：python yjy.py 程序.yjy", file=sys.stderr)
        return 2
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)
    parser = None
    try:
        source = Path(argv[0]).read_text(encoding="utf-8-sig")
        parser = Parser(source)
        Interpreter().run(parser.program())
    except RecursionError:
        print(f"第 {parser.current.line} 行：嵌套超过解释器限制", file=sys.stderr)
        return 1
    except (LanguageError, OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
