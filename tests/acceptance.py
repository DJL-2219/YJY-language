"""Run with: python tests/acceptance.py <interpreter command and arguments>."""
from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import sys
import tempfile


@dataclass(frozen=True)
class Case:
    name: str
    source: str
    output: str = ""
    input_text: str = ""
    error_line: int = 0


CASES = [
    Case("F1 arithmetic", "print(-7 / 3); print(-7 % 3); print(2 + 3 * 4);", "-2\n-1\n14\n"),
    Case("F1 large integer", "print(99999999999999999999 + 1);", "100000000000000000000\n"),
    Case("F1 short circuit", "print(false && missing); print(true || missing);", "false\ntrue\n"),
    Case("F1 equality", "let a = []; print(a == a); print(a == []); print(1 == true);", "true\nfalse\nfalse\n"),
    Case("F2 shared fields", "let a = [{n: 1}]; let b = a[0]; b.n = 4; print(a[0].n);", "4\n"),
    Case("F3 unicode input", 'let s = read(); print(s + "!"); print(len(s)); print(int(read()));', "林🌱!\n2\n-8\n", "林🌱\n-8\n"),
    Case("F3 return values", "let a = []; print(push(a, 7)); print(print(a[0]));", "true\n7\ntrue\n"),
    Case("F4 snapshot", "let a = [1, 2]; each a -> x { print(x); a[1] = 9; push(a, 0); }", "1\n2\n"),
    Case("F4 empty", "each [] -> x { print(x); }"),
    Case("F4 while and branch", "let n = 2; while n > 0 { if n == 2 { print(n); } else { print(0); } n = n - 1; }", "2\n0\n"),
    Case("F5 recursion", "print(f(5)); fn f(n) { if n == 0 { return 1; } return n * f(n - 1); }", "120\n"),
    Case("F5 scope", "let x = 1; fn f() { x = 2; if true { let x = 3; print(x); } } print(f()); print(x);", "3\nfalse\n2\n"),
    Case("F6 bounds after output", "print(2);\nlet a = [];\nprint(a[0]);", "2\n", error_line=3),
]

for name, statement in [
    ("syntax", "let x = ;"), ("undefined", "print(missing);"),
    ("type", "if 1 {}"), ("arity", "print(len());"),
    ("negative index", "print([1][-1]);"), ("field", "print({x: 1}.y);"),
    ("zero divisor", "print(1 / 0);"), ("integer conversion", 'print(int("2a"));'),
    ("end of input", "read();"), ("top-level return", "return true;"),
    ("duplicate field", "let x = {a: 1, a: 2};"),
    ("duplicate parameter binding", "fn f(x) { let x = 3; } f(1);"),
]:
    CASES.append(Case("F6 " + name, "# first line\n" + statement, error_line=2))


def check(case, command, script):
    script.write_text(case.source, encoding="utf-8")
    result = subprocess.run([*command, str(script)], input=case.input_text,
                            capture_output=True, encoding="utf-8", timeout=5)
    if result.stdout != case.output:
        return f"stdout {result.stdout!r}, expected {case.output!r}"
    if case.error_line:
        if result.returncode == 0:
            return "expected nonzero exit status"
        if not re.search(rf"(?<![0-9]){case.error_line}(?![0-9])", result.stderr):
            return f"missing line {case.error_line} in stderr {result.stderr!r}"
    elif result.returncode != 0:
        return f"exit {result.returncode}, stderr {result.stderr!r}"
    return ""


def main(command):
    if not command:
        print(__doc__, file=sys.stderr)
        return 2
    failures = 0
    with tempfile.TemporaryDirectory() as directory:
        script = Path(directory) / "case.yjy"
        for case in CASES:
            try:
                failure = check(case, command, script)
            except subprocess.TimeoutExpired:
                failure = "timed out"
            except OSError as error:
                print(error, file=sys.stderr)
                return 2
            if failure:
                failures += 1
                print(f"FAIL {case.name}: {failure}")
    print(f"{len(CASES) - failures}/{len(CASES)} passed")
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
