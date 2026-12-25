"""Turns the formulas of home/*.py into JavaScript, so that the page works everything out by itself and no formula is written twice.

It knows the plain Python that the modules in MODULES keep to: functions, classes, lists, dictionaries with text as keys, comprehensions, f-strings.
It refuses what it does not know. page/runtime.js holds what Python has built in. tests/test_engine.py compares both on many houses.

    python3 -m home.translate            writes page/engine.js
"""
import ast
import json
from pathlib import Path

from .catalog import CATALOG
from .joint_table import JOINTS

HOME = Path(__file__).parent
PAGE = HOME.parent / "page"
FILE = PAGE / "engine.js"
MODULES = ("reading", "joints", "kit", "stays_put", "weather", "services", "fire", "moves", "cost", "permission", "spec", "settings", "best", "answers", "proof", "fem", "whole", "shape")
RESERVED = set("case new var function default this switch delete typeof void with class const let static enum export super extends package private public interface implements protected arguments eval".split())
MATH = {**{n: "Math." + n for n in "sqrt hypot sin cos tan asin acos atan2 exp log ceil floor".split()}, "pi": "Math.PI", "radians": "P.radians"}
BUILT_IN = {"len": "P.len", "sum": "P.sum", "abs": "Math.abs", "round": "P.round", "int": "P.int", "float": "Number", "str": "String", "sorted": "P.sorted", "reversed": "P.reversed", "enumerate": "P.enumerate",
            "zip": "P.zip", "range": "P.range", "any": "P.any", "all": "P.all", "list": "P.each"}
METHODS = {"append": "push", "index": "indexOf", "split": "split", "startswith": "startsWith", "endswith": "endsWith", "lower": "toLowerCase", "upper": "toUpperCase", "replace": "replaceAll"}
OF_OBJECT = {"items": "Object.entries", "values": "Object.values", "keys": "Object.keys"}
OPERATORS = {ast.Add: ("+", 12), ast.Sub: ("-", 12), ast.Mult: ("*", 13), ast.Div: ("/", 13), ast.Pow: ("**", 14)}
COMPARE = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}
YES_OR_NO = {"any", "all", "isinstance", "bool"}


def signatures():
    """The parameters of every function, method and class, to put named arguments in their places: by module, and all together. And the names that are methods and nothing else."""
    every, by_module, classes, methods, fields = {}, {}, set(), set(), set()
    for name in ("numbers", *MODULES):
        mine = by_module[name] = {}
        for node in ast.walk(ast.parse((HOME / f"{name}.py").read_text(encoding="utf-8"))):
            if isinstance(node, ast.ClassDef):
                classes.add(node.name)
                start = next((f for f in node.body if isinstance(f, ast.FunctionDef) and f.name == "__init__"), None)
                mine[node.name] = [a.arg for a in start.args.args[1:]] if start else []
                methods |= {f.name for f in node.body if isinstance(f, ast.FunctionDef)}
            elif isinstance(node, ast.FunctionDef) and node.name != "__init__":
                mine[node.name] = [a.arg for a in node.args.args if a.arg != "self"]
            elif isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
                fields.add(node.attr)
        for function, parameters in mine.items():
            if every.setdefault(function, parameters) != parameters:
                every[function] = None                          # two modules share the name: from a third, only without named arguments
    return every, by_module, classes, methods - fields


class Module:
    def __init__(self, name, known):
        every, by_module, self.classes, self.methods = known
        self.name, self.signatures = name, {**every, **by_module[name]}
        self.tree = ast.parse((HOME / f"{name}.py").read_text(encoding="utf-8"))
        self.lines, self.depth, self.temp = [], 1, 0

    def stop(self, node, why):
        raise SyntaxError(f"home/{self.name}.py, line {getattr(node, 'lineno', '?')}: {why}. home/translate.py does not know this; write it more plainly")

    def put(self, text):
        self.lines.append("  " * self.depth + text)

    # ---- statements
    def translate(self):
        exports = []
        for node in self.tree.body:
            if isinstance(node, ast.ImportFrom) and node.module == "math":
                for a in node.names:
                    self.put(f"const {a.asname or a.name} = {MATH[a.name]};")
            elif isinstance(node, ast.ImportFrom) and node.level == 1:
                if node.module is None:
                    for a in node.names:
                        self.put(f"const {a.asname or a.name} = M.{a.name};")
                else:
                    self.put(f"const {{{', '.join(a.name + (': ' + a.asname if a.asname else '') for a in node.names)}}} = M.{node.module};")
            elif isinstance(node, ast.FunctionDef):
                self.function(node, "function " + self.named(node.name))
                exports.append(node.name)
            elif isinstance(node, ast.ClassDef):
                self.a_class(node)
                exports.append(node.name)
            elif isinstance(node, ast.Assign):
                self.put(f"const {self.target(node.targets[0])} = {self.value(node.value, 2)};")
                exports += [n.id for n in ast.walk(node.targets[0]) if isinstance(n, ast.Name)]
            elif not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)):
                self.stop(node, f"a {type(node).__name__} outside of functions")
        self.put(f"return {{{', '.join(exports)}}};")
        return f"M.{self.name} = (() => {{\n" + "\n".join(self.lines) + "\n})();\n"

    def named(self, name):
        return name + "_" if name in RESERVED else name

    def parameters(self, args, method=False):
        if args.vararg or args.kwarg or args.kwonlyargs:
            self.stop(args.args[0] if args.args else args, "a * among parameters")
        names, gap = args.args[1:] if method else args.args, len(args.args) - len(args.defaults)
        out = []
        for a in names:
            i = args.args.index(a)
            out.append(self.named(a.arg) + (f" = {self.value(args.defaults[i - gap], 2)}" if i >= gap else ""))
        return ", ".join(out)

    def locals_of(self, node):
        """Names a function gives a value to, without those inside nested functions and comprehensions."""
        out = []

        def walk(n):
            if isinstance(n, (ast.Lambda, ast.ListComp, ast.GeneratorExp, ast.DictComp, ast.SetComp)):
                return
            if isinstance(n, ast.FunctionDef):
                out.append(n.name)
                return
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                out.append(n.id)
            for child in ast.iter_child_nodes(n):
                walk(child)
        for n in node.body:
            walk(n)
        mine = {a.arg for a in node.args.args}
        return [n for n in dict.fromkeys(out) if n not in mine and n != "_"]

    def body(self, node, start=()):
        self.depth += 1
        names = self.locals_of(node)
        if names:
            self.put(f"let {', '.join(self.named(n) for n in names)};")
        for line in start:
            self.put(line)
        self.block(node.body)
        self.depth -= 1

    def function(self, node, head, end="", method=False):
        self.put(f"{head}({self.parameters(node.args, method)}) {'=> ' if end else ''}{{")
        self.body(node)
        self.put("}" + end)

    def a_class(self, node):
        self.put(f"class {node.name} {{")
        self.depth += 1
        for f in node.body:
            if isinstance(f, ast.FunctionDef):
                self.function(f, "constructor" if f.name == "__init__" else f.name, method=True)
            elif not isinstance(f, ast.Expr):
                self.stop(f, "something besides functions in a class")
        self.depth -= 1
        self.put("}")

    def block(self, body):
        for node in body:
            getattr(self, "do_" + type(node).__name__, lambda n: self.stop(n, type(n).__name__))(node)

    def indented(self, body):
        self.depth += 1
        self.block(body)
        self.depth -= 1

    def do_Expr(self, node):
        if not isinstance(node.value, ast.Constant):
            self.put(self.value(node.value, 1) + ";")

    def do_Pass(self, node):
        pass

    def do_Break(self, node):
        self.put("break;")

    def do_Continue(self, node):
        self.put("continue;")

    def do_Return(self, node):
        self.put(f"return {self.value(node.value, 1)};" if node.value else "return;")

    def do_FunctionDef(self, node):
        self.function(node, f"{self.named(node.name)} = ", end=";")

    def do_Assign(self, node):
        self.put(" = ".join([self.target(t) for t in node.targets] + [self.value(node.value, 2)]) + ";")

    def do_AugAssign(self, node):
        if isinstance(node.value, (ast.List, ast.ListComp)) or type(node.op) not in OPERATORS:
            self.stop(node, "this short form")
        self.put(f"{self.target(node.target)} {OPERATORS[type(node.op)][0]}= {self.value(node.value, 2)};")

    def do_If(self, node, head="if"):
        self.put(f"{head} ({self.test(node.test)}) {{")
        self.indented(node.body)
        if len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If):
            self.do_If(node.orelse[0], "} else if")
            return
        if node.orelse:
            self.put("} else {")
            self.indented(node.orelse)
        self.put("}")

    def do_While(self, node):
        self.put(f"while ({self.test(node.test)}) {{")
        self.indented(node.body)
        self.put("}")

    def do_For(self, node):
        if node.orelse:
            self.stop(node, "else after a loop")
        it = node.iter
        if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range" and isinstance(node.target, ast.Name):
            args = [self.value(a, 2) for a in it.args]
            low, high, step = ("0", args[0], "1") if len(args) == 1 else (args[0], args[1], args[2] if len(args) > 2 else "1")
            self.temp += 1
            i, end = "i" + str(self.temp) if node.target.id == "_" else self.named(node.target.id), f"end{self.temp}"
            own = f"let {i} = {low}, {end} = {high}" if node.target.id == "_" else f"{i} = {low}, {end} = {high}"
            if node.target.id != "_":
                self.put(f"let {end};")
            self.put(f"for ({own}; {i} {'>' if step.startswith('-') else '<'} {end}; {i} += {step}) {{")
        else:
            self.put(f"for ({'const ' if isinstance(node.target, ast.Name) and node.target.id == '_' else ''}{self.target(node.target)} of {self.listed(it)}) {{")
        self.indented(node.body)
        self.put("}")

    def do_Raise(self, node):
        if not (isinstance(node.exc, ast.Call) and node.exc.func.id == "ValueError"):
            self.stop(node, "this error")
        self.put(f"throw new Error({self.value(node.exc.args[0], 2)});")

    def do_Try(self, node):
        self.put("try {")
        self.indented(node.body)
        self.put("} catch {")
        self.indented(node.handlers[0].body)
        self.put("}")

    # ---- where a value goes
    def target(self, node):
        if isinstance(node, (ast.Tuple, ast.List)):
            return "[" + ", ".join("" if isinstance(t, ast.Name) and t.id == "_" else self.target(t) for t in node.elts) + "]"
        if isinstance(node, ast.Subscript) and self.negative(node.slice):
            box = self.value(node.value, 18)
            return f"{box}[{box}.length - {node.slice.operand.value}]"
        return self.value(node, 18)

    # ---- values. `least`: how tightly the place around it binds; a looser expression gets brackets
    def value(self, node, least=0):
        text, binds = getattr(self, "of_" + type(node).__name__, lambda n: self.stop(n, type(n).__name__))(node)
        return f"({text})" if binds < least else text

    def test(self, node, least=0):
        """A condition: an empty list is a no in Python, but a yes in JavaScript."""
        if isinstance(node, ast.BoolOp):
            sign, binds = ("&&", 5) if isinstance(node.op, ast.And) else ("||", 4)
            text = f" {sign} ".join(self.test(v, binds + 1) for v in node.values)
            return f"({text})" if binds < least else text
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return "!" + self.test(node.operand, 15)
        if self.yes_or_no(node):
            return self.value(node, least)
        return f"P.truthy({self.value(node, 2)})"

    def yes_or_no(self, node):
        if isinstance(node, ast.Call):
            return isinstance(node.func, ast.Name) and node.func.id in YES_OR_NO or isinstance(node.func, ast.Attribute) and node.func.attr in ("startswith", "endswith")
        return isinstance(node, ast.Compare) or isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not) or isinstance(node, ast.Constant) and isinstance(node.value, bool) \
            or isinstance(node, ast.BoolOp) and all(self.yes_or_no(v) for v in node.values)

    def negative(self, node):
        return isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)

    def listed(self, node):
        """Something to walk through: a dictionary gives its keys."""
        if isinstance(node, (ast.List, ast.Tuple, ast.ListComp, ast.GeneratorExp)) or isinstance(node, ast.Call) and (isinstance(node.func, ast.Name) and node.func.id in BUILT_IN or isinstance(node.func, ast.Attribute) and node.func.attr in OF_OBJECT):
            return self.value(node, 18)
        return f"P.each({self.value(node, 2)})"

    def of_Name(self, node):
        return "this" if node.id == "self" else self.named(node.id), 20

    def of_Constant(self, node):
        v = node.value
        if v is None or v is True or v is False:
            return {None: "null", True: "true", False: "false"}[v], 20
        return json.dumps(v, ensure_ascii=False) if isinstance(v, str) else repr(v), 20

    def of_Attribute(self, node):
        if node.attr in self.methods:                           # in JavaScript it would forget whose method it is
            self.stop(node, f"the method {node.attr} passed on without being called; write lambda x: y.{node.attr}(x)")
        return f"{self.value(node.value, 18)}.{node.attr}", 18

    def of_List(self, node):
        return "[" + ", ".join(self.value(v, 2) for v in node.elts) + "]", 20

    of_Tuple = of_List

    def of_Starred(self, node):
        return "..." + self.listed(node.value), 20

    def of_Dict(self, node):
        parts = []
        for k, v in zip(node.keys, node.values):
            if k is None:
                parts.append("..." + self.value(v, 2))
            elif isinstance(k, ast.Constant) and isinstance(k.value, str):
                parts.append(f"{json.dumps(k.value, ensure_ascii=False)}: {self.value(v, 2)}")
            else:
                parts.append(f"[{self.value(k, 2)}]: {self.value(v, 2)}")
        return "({" + ", ".join(parts) + "})", 20

    def of_Subscript(self, node):
        box, at = self.value(node.value, 18), node.slice
        if isinstance(at, ast.Slice):
            low, high = [self.value(v, 2) if v else "undefined" for v in (at.lower, at.upper)]
            if at.step:
                return f"P.slice({box}, {low}, {high}, {self.value(at.step, 2)})", 18
            return f"{box}.slice({low}{', ' + high if at.upper else ''})" if at.lower or at.upper else f"{box}.slice()", 18
        if self.negative(at):
            return f"{box}.at({self.value(at)})", 18
        if any(self.negative(n) for n in ast.walk(at)):
            return f"P.item({box}, {self.value(at, 2)})", 18
        if isinstance(at, ast.Constant) and isinstance(at.value, str) and at.value.isidentifier():
            return f"{box}.{at.value}", 18
        return f"{box}[{self.value(at)}]", 18

    def of_BinOp(self, node):
        if any(isinstance(v, (ast.ListComp, ast.List)) for v in (node.left, node.right)) and isinstance(node.op, ast.Add):
            self.stop(node, "+ between lists; write [*a, *b]")
        if isinstance(node.op, ast.Mult) and isinstance(node.left, ast.List):
            return f"P.rep({self.value(node.left, 2)}, {self.value(node.right, 2)})", 18
        if isinstance(node.op, ast.FloorDiv):
            return f"Math.floor({self.value(node.left, 13)} / {self.value(node.right, 14)})", 18
        if isinstance(node.op, ast.Mod):
            return f"P.mod({self.value(node.left, 2)}, {self.value(node.right, 2)})", 18
        if type(node.op) not in OPERATORS:
            self.stop(node, f"the sign {type(node.op).__name__}")
        sign, binds = OPERATORS[type(node.op)]
        if sign == "**":
            return f"{self.value(node.left, 16)} ** {self.value(node.right, 14)}", binds
        return f"{self.value(node.left, binds)} {sign} {self.value(node.right, binds + 1)}", binds

    def of_UnaryOp(self, node):
        if isinstance(node.op, ast.Not):
            return self.test(node), 15
        inner = self.value(node.operand, 15)
        return ("- " if inner.startswith("-") else "-") + inner if isinstance(node.op, ast.USub) else inner, 15

    def of_BoolOp(self, node):
        if self.yes_or_no(node):
            return self.test(node), 5 if isinstance(node.op, ast.And) else 4
        which, out = "P.and" if isinstance(node.op, ast.And) else "P.or", self.value(node.values[-1], 2)
        for v in reversed(node.values[:-1]):
            out = f"{which}({self.value(v, 2)}, () => {out})"
        return out, 18

    def of_Compare(self, node):
        parts, left = [], node.left
        for op, right in zip(node.ops, node.comparators):
            a, b = self.value(left, 11), self.value(right, 11)
            if type(op) in COMPARE:
                parts.append((f"{a} {COMPARE[type(op)]} {b}", 10))
            elif isinstance(op, (ast.Is, ast.IsNot)):
                eq = "==" if isinstance(op, ast.Is) else "!="
                parts.append((f"{a} {eq} null" if b == "null" else f"{a} {eq}= {b}", 9))
            elif isinstance(op, (ast.In, ast.NotIn)):
                parts.append(("!" * isinstance(op, ast.NotIn) + f"P.has({self.value(right, 2)}, {self.value(left, 2)})", 15))
            elif isinstance(left, ast.Constant) or isinstance(right, ast.Constant):
                parts.append((f"{a} {'===' if isinstance(op, ast.Eq) else '!=='} {b}", 9))
            else:
                parts.append(("!" * isinstance(op, ast.NotEq) + f"P.same({self.value(left, 2)}, {self.value(right, 2)})", 15))
            left = right
        return parts[0] if len(parts) == 1 else (" && ".join(p for p, _ in parts), 5)

    def of_IfExp(self, node):
        return f"{self.test(node.test, 4)} ? {self.value(node.body, 2)} : {self.value(node.orelse, 2)}", 3

    def of_Lambda(self, node):
        inner = self.value(node.body, 2)
        return f"({self.parameters(node.args)}) => {inner}", 2

    def of_JoinedStr(self, node):
        out = ""
        for v in node.values:
            if isinstance(v, ast.Constant):
                out += v.value.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${").replace("\n", "\\n")
            elif v.conversion != -1:
                self.stop(node, "a conversion in an f-string")
            elif v.format_spec:
                out += "${P.format(" + self.value(v.value, 2) + ", " + json.dumps(v.format_spec.values[0].value) + ")}"
            else:
                out += "${" + self.value(v.value) + "}"
        return f"`{out}`", 20

    # ---- comprehensions: one map, flatMap or filter for each part
    def comprehension(self, generators, inner):
        g, rest = generators[0], generators[1:]
        out, name = self.listed(g.iter), f"({self.target(g.target)})"
        for c in g.ifs:
            out += f".filter({name} => {self.test(c)})"
        return f"{out}.flatMap({name} => {self.comprehension(rest, inner)})" if rest else out if inner == self.target(g.target) and isinstance(g.target, ast.Name) and g.ifs else f"{out}.map({name} => {inner})"

    def of_ListComp(self, node):
        return self.comprehension(node.generators, self.value(node.elt, 2)), 18

    of_GeneratorExp = of_ListComp

    def of_DictComp(self, node):
        return f"Object.fromEntries({self.comprehension(node.generators, f'[{self.value(node.key, 2)}, {self.value(node.value, 2)}]')})", 18

    # ---- calls
    def arguments(self, node, name):
        args = [self.value(a, 2) for a in node.args]
        if node.keywords:
            order = self.signatures.get(name)
            if not order or any(isinstance(a, ast.Starred) for a in node.args):
                self.stop(node, f"named arguments for {name}")
            given = {k.arg: self.value(k.value, 2) for k in node.keywords}
            if None in given or not set(given) <= set(order):
                self.stop(node, f"{name} has no parameter {', '.join(str(k) for k in set(given) - set(order))}")
            for parameter in order[len(args):]:
                args.append(given.pop(parameter, "undefined"))
            while args[-1] == "undefined":
                args.pop()
        return ", ".join(args)

    def of_Call(self, node):
        f = node.func
        if isinstance(f, ast.Name):
            name, named = f.id, {k.arg: self.value(k.value, 2) for k in node.keywords}
            if name in ("min", "max"):
                if len(node.args) > 1 or isinstance(node.args[0], ast.Starred):
                    return f"Math.{name}({self.arguments(node, name)})", 18
                rest = [named.get("key", "undefined"), named.get("default", "undefined")]
                while rest and rest[-1] == "undefined":
                    rest.pop()
                return f"P.{name}({', '.join([self.value(node.args[0], 2), *rest])})", 18
            if name == "sorted":
                return f"P.sorted({', '.join([self.value(node.args[0], 2), named.get('key', 'undefined'), named.get('reverse', 'false')])})", 18
            if name == "isinstance":
                return f"P.is({self.value(node.args[0], 2)}, {json.dumps(node.args[1].id)})", 18
            if name == "int" and len(node.args) == 2:
                return f"P.hex({self.arguments(node, name)})", 18
            if name == "bool":
                return self.test(node.args[0]), 4
            if name in BUILT_IN:
                return f"{BUILT_IN[name]}({self.arguments(node, name)})", 18
            if name in ("set", "dict", "tuple", "print", "open", "map", "filter", "next", "iter", "getattr"):
                self.stop(node, f"{name}()")
            return f"{'new ' if name in self.classes else ''}{self.named(name)}({self.arguments(node, name)})", 18
        if isinstance(f, ast.Attribute):
            name = f.attr
            if name == "join" and isinstance(f.value, ast.Constant):
                return f"{self.value(node.args[0], 18)}.join({self.value(f.value, 2)})", 18
            box = self.value(f.value, 18)
            if name in OF_OBJECT and not node.args:
                return f"{OF_OBJECT[name]}({box})", 18
            if name in ("get", "setdefault", "extend"):
                return f"P.{name}({box}, {self.arguments(node, name)})", 18
            if name == "update":
                return f"Object.assign({box}, {self.arguments(node, name)})", 18
            return f"{box}.{METHODS.get(name, name)}({self.arguments(node, name)})", 18
        return f"{self.value(f, 18)}({self.arguments(node, '')})", 18


def engine():
    """The whole of page/engine.js: the runtime, the tables, the two fast loops, and every module in turn."""
    known = signatures()
    read = lambda name: (PAGE / name).read_text(encoding="utf-8")
    data = lambda value: json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return "\n".join([
        "// Written by home/translate.py from home/*.py, catalog.toml and home/joints.json. Do not edit it: change those, then run python3 -m home.translate",
        "// Engine.kit.Kit, Engine.spec.calculate, Engine.whole.House and so on are the Python functions of the same names.",
        "const Engine = (() => {", read("runtime.js").rstrip(), "const M = {};",
        f"M.catalog = {{CATALOG: {data(CATALOG)}}};",
        f"M.joint_table = {{JOINTS: {data(JOINTS)}, solved() {{ throw new Error('this joint is not in the table: python3 check.py can solve it'); }}}};",
        read("numbers.js").rstrip(), *[Module(name, known).translate() for name in MODULES],
        "return M;", "})();", "if (typeof module !== 'undefined') module.exports = Engine;", ""])


def write():
    """page/engine.js, if a formula, a price or a joint has changed since."""
    text = engine()
    if not FILE.exists() or FILE.read_text(encoding="utf-8") != text:
        FILE.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    write()
    print(f"{FILE.relative_to(HOME.parent)} ({FILE.stat().st_size / 1024:.0f} KB)")
