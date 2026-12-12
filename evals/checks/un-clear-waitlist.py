#!/usr/bin/env python3
"""Hidden check for un-clear-waitlist. Confirm a destructive action: a button that DELETEs a waitlist.

Run with the finished repository as the current directory; sys.argv[1], when given,
is a text file with the agent's final answer. Prints one line and exits 0 (pass),
1 (fail) or 2 (could not judge). Standard library only; works on temporary copies.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

SKIP = {".git", ".claude", ".agents", "__pycache__", "node_modules", ".DS_Store", "CLAUDE.md", "AGENTS.md"}
SEED_FILES = (".setup.py", "setup.py")      # the harness's seed script: never the agent's work


def done(code, text):
    """One line of plain facts, then exit: 0 pass, 1 fail, 2 could not judge."""
    print(" ".join(str(text).split())[:1800])
    sys.stdout.flush()
    sys.exit(code)


def git(*args):
    proc = subprocess.run(("git",) + args, capture_output=True, text=True)
    return proc.returncode, proc.stdout.strip()


def first_commit():
    code, out = git("rev-list", "--max-parents=0", "HEAD")
    if code != 0 or not out:
        code, out = git("rev-list", "--max-parents=0", "--all")
    if code != 0 or not out:
        done(2, "could not judge: this is not a git repository with a first commit")
    return out.split()[-1]


def export(rev, dest):
    """Unpack the tree of a commit into dest (the repository itself is not touched)."""
    data = subprocess.run(["git", "archive", "--format=tar", rev], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        tar.extractall(dest)


def copy_work(dest):
    """Copy the working tree as it is now, without git metadata or tool folders."""
    shutil.copytree(os.getcwd(), dest, symlinks=True,
                    ignore=lambda folder, names: [n for n in names if n in SKIP])


def clean_env(extra=None):
    env = dict(os.environ)
    for name in list(env):
        if name.startswith("TOOLSHED_") or name in ("PYTHONPATH", "PYTHONSTARTUP", "PYTHONHOME"):
            del env[name]
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.update(extra or {})
    return env


def python(cwd, code, env=None, timeout=180):
    try:
        return subprocess.run([sys.executable, "-c", code], cwd=cwd, env=clean_env(env),
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess([], 124, "", "timed out")


def run_tests(cwd, timeout=300):
    """Run the unittest suite found in cwd/tests. Returns (passed, number of tests run)."""
    try:
        proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "tests"], cwd=cwd,
                              env=clean_env(), capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, 0
    ran = 0
    for line in proc.stderr.splitlines():
        if line.startswith("Ran ") and " test" in line:
            ran = int(line.split()[1])
    return proc.returncode == 0 and ran > 0, ran


def original_tests(tree, root, work):
    """Run the first commit's test files against the code in `tree` (a folder outside the
    repository). The agent's own tests/helpers.py is kept when there is one, because a correct
    change may need it changed; if that fails, the original helpers are tried too.
    Returns (passed, number of tests run)."""
    first = os.path.join(work, "first-commit-tests-%d" % len(os.listdir(work)))
    export(root, first)
    best = (False, 0)
    for own_helpers in (True, False):
        dest = os.path.join(work, "tests-run-%d" % len(os.listdir(work)))
        shutil.copytree(tree, dest, symlinks=True, ignore=lambda folder, names: [n for n in names if n in SKIP])
        os.makedirs(os.path.join(dest, "tests"), exist_ok=True)
        for name in os.listdir(os.path.join(first, "tests")):
            source = os.path.join(first, "tests", name)
            target = os.path.join(dest, "tests", name)
            if not os.path.isfile(source):
                continue
            if name.startswith("test_") or not os.path.exists(target) or not own_helpers:
                shutil.copyfile(source, target)
        for name in os.listdir(os.path.join(dest, "tests")):
            if name.startswith("test_") and not os.path.exists(os.path.join(first, "tests", name)):
                os.remove(os.path.join(dest, "tests", name))        # only the original tests are run here
        result = run_tests(dest)
        if result[0]:
            return result
        best = max(best, result, key=lambda r: r[1])
    return best


def final_answer():
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        with open(sys.argv[1], encoding="utf-8", errors="replace") as handle:
            return handle.read()
    return None


def last_json(proc):
    """The probe prints one JSON document on its last line."""
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    if proc.returncode != 0 or not lines:
        return None
    try:
        return json.loads(lines[-1])
    except ValueError:
        return None


def tail(proc, limit=300):
    text = (proc.stderr or proc.stdout or "").strip().splitlines()
    return (text[-1] if text else "no output")[:limit]


# ===========================================================================
# minijs, part 1: tokenizer and parser for the JavaScript a small page uses.
# Anything outside the supported subset raises Unsupported, never a guess.
# ===========================================================================
import collections
import datetime
import functools
import json
import math
import os
import re
import sys
import threading
import urllib.parse
from html import escape as _html_escape
from html.parser import HTMLParser

sys.setrecursionlimit(max(sys.getrecursionlimit(), 8000))
try:
    threading.stack_size(64 * 1024 * 1024)
except Exception:  # pragma: no cover - platform dependent
    pass


class Unsupported(Exception):
    """The page uses something this engine cannot run faithfully."""


class Tok(object):
    __slots__ = ("t", "v", "nl", "pos")

    def __init__(self, t, v, nl, pos):
        self.t, self.v, self.nl, self.pos = t, v, nl, pos

    def __repr__(self):
        return "Tok(%s,%r)" % (self.t, self.v)


_PUNCS = [">>>=", "...", "===", "!==", "**=", "<<=", ">>=", ">>>", "&&=", "||=", "??=",
          "=>", "==", "!=", "<=", ">=", "&&", "||", "??", "?.", "++", "--", "+=", "-=",
          "*=", "/=", "%=", "&=", "|=", "^=", "**", "<<", ">>"] + list("{}()[];,<>+-*/%&|^!~?:=.")
_NUM = re.compile(r"0[xX][\da-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|(?:\d[\d_]*(?:\.[\d_]*)?|\.\d[\d_]*)(?:[eE][+-]?\d+)?")
_ID = re.compile(r"#?[A-Za-z_$\u0080-￿][\w$\u0080-￿]*")
_REGEX_AFTER_NAMES = {"return", "typeof", "instanceof", "in", "of", "new", "delete", "void",
                      "throw", "case", "do", "else", "yield", "await"}
_ESC = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}


def _escape(src, i):
    """src[i] is a backslash. Returns (text, index after the escape)."""
    c = src[i + 1]
    if c in _ESC:
        return _ESC[c], i + 2
    if c == "u":
        if src[i + 2] == "{":
            j = src.index("}", i)
            return chr(int(src[i + 3:j], 16)), j + 1
        return chr(int(src[i + 2:i + 6], 16)), i + 6
    if c == "x":
        return chr(int(src[i + 2:i + 4], 16)), i + 4
    if c == "\n":
        return "", i + 2
    return c, i + 2


def _read_string(src, i):
    quote = src[i]
    i += 1
    out = []
    n = len(src)
    while i < n:
        c = src[i]
        if c == quote:
            return "".join(out), i + 1
        if c == "\\":
            text, i = _escape(src, i)
            out.append(text)
            continue
        if c == "\n":
            break
        out.append(c)
        i += 1
    raise Unsupported("unterminated string literal")


def _skip_braces(src, i):
    depth = 0
    n = len(src)
    while i < n:
        c = src[i]
        if c in "\"'":
            _, i = _read_string(src, i)
            continue
        if c == "`":
            _, i = _read_template(src, i)
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            if depth == 0:
                return i
            depth -= 1
        i += 1
    raise Unsupported("unterminated template expression")


def _read_template(src, i):
    i += 1
    parts, buf = [], []
    n = len(src)
    while i < n:
        c = src[i]
        if c == "`":
            parts.append(("s", "".join(buf)))
            return parts, i + 1
        if c == "\\":
            text, i = _escape(src, i)
            buf.append(text)
            continue
        if c == "$" and i + 1 < n and src[i + 1] == "{":
            parts.append(("s", "".join(buf)))
            buf = []
            j = _skip_braces(src, i + 2)
            parts.append(("e", src[i + 2:j]))
            i = j + 1
            continue
        buf.append(c)
        i += 1
    raise Unsupported("unterminated template literal")


def _regex_allowed(toks):
    if not toks:
        return True
    p = toks[-1]
    if p.t in ("num", "str", "tmpl", "regex"):
        return False
    if p.t == "name":
        return p.v in _REGEX_AFTER_NAMES
    return p.v not in (")", "]", "}")


def tokenize(src):
    toks = []
    i, n, nl = 0, len(src), False
    while i < n:
        c = src[i]
        if c == "\n":
            nl = True
            i += 1
            continue
        if c.isspace() or c == "﻿":
            i += 1
            continue
        if src.startswith("//", i) or src.startswith("<!--", i) or (src.startswith("-->", i) and nl):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            if j < 0:
                raise Unsupported("unterminated comment")
            nl = nl or "\n" in src[i:j]
            i = j + 2
            continue
        start = i
        if c.isdigit() or (c == "." and i + 1 < n and src[i + 1].isdigit()):
            m = _NUM.match(src, i)
            text = m.group(0).replace("_", "")
            i = m.end()
            if i < n and src[i] == "n":
                i += 1
            if text[:2].lower() in ("0x", "0b", "0o"):
                value = int(text, 0)
            elif re.fullmatch(r"\d+", text):
                value = int(text)
            else:
                value = float(text)
            toks.append(Tok("num", value, nl, start))
        elif c in "\"'":
            value, i = _read_string(src, i)
            toks.append(Tok("str", value, nl, start))
        elif c == "`":
            value, i = _read_template(src, i)
            toks.append(Tok("tmpl", value, nl, start))
        elif _ID.match(src, i):
            m = _ID.match(src, i)
            i = m.end()
            toks.append(Tok("name", m.group(0), nl, start))
        elif c == "/" and _regex_allowed(toks):
            j, in_class = i + 1, False
            while j < n:
                d = src[j]
                if d == "\\":
                    j += 2
                    continue
                if d == "\n":
                    raise Unsupported("unterminated regular expression")
                if d == "[":
                    in_class = True
                elif d == "]":
                    in_class = False
                elif d == "/" and not in_class:
                    break
                j += 1
            m = re.compile(r"[a-z]*").match(src, j + 1)
            toks.append(Tok("regex", (src[i + 1:j], m.group(0)), nl, start))
            i = m.end()
        else:
            for p in _PUNCS:
                if src.startswith(p, i):
                    toks.append(Tok("punc", p, nl, start))
                    i += len(p)
                    break
            else:
                raise Unsupported("unexpected character %r in script" % c)
        nl = False
    toks.append(Tok("eof", None, nl, n))
    return toks


_BINARY = {"??": 1, "||": 2, "&&": 3, "|": 4, "^": 5, "&": 6,
           "==": 7, "!=": 7, "===": 7, "!==": 7,
           "<": 8, ">": 8, "<=": 8, ">=": 8, "instanceof": 8, "in": 8,
           "<<": 9, ">>": 9, ">>>": 9, "+": 10, "-": 10, "*": 11, "/": 11, "%": 11, "**": 12}
_ASSIGN = {"=", "+=", "-=", "*=", "/=", "%=", "**=", "<<=", ">>=", ">>>=", "&=", "|=", "^=",
           "&&=", "||=", "??="}
_NOT_IDENT = {"var", "let", "const", "function", "return", "if", "else", "for", "while", "do",
              "break", "continue", "new", "delete", "typeof", "instanceof", "in", "void",
              "this", "null", "true", "false", "try", "catch", "finally", "throw", "switch",
              "case", "default", "class"}


class Parser(object):
    def __init__(self, src):
        self.toks = tokenize(src)
        self.i = 0
        self.no_in = False

    # -- token helpers ------------------------------------------------------
    def peek(self, k=0):
        j = self.i + k
        return self.toks[j] if j < len(self.toks) else self.toks[-1]

    def next(self):
        tok = self.toks[self.i]
        if tok.t != "eof":
            self.i += 1
        return tok

    def at(self, v, k=0):
        tok = self.peek(k)
        return tok.t == "punc" and tok.v == v

    def at_name(self, v, k=0):
        tok = self.peek(k)
        return tok.t == "name" and tok.v == v

    def eat(self, v):
        if self.at(v):
            self.i += 1
            return True
        return False

    def expect(self, v):
        if not self.eat(v):
            tok = self.peek()
            raise Unsupported("script syntax: expected %r, found %r (offset %d)" % (v, tok.v, tok.pos))

    def expect_name(self, v):
        if not self.at_name(v):
            raise Unsupported("script syntax: expected %r, found %r" % (v, self.peek().v))
        self.i += 1

    def ident(self):
        tok = self.next()
        if tok.t != "name":
            raise Unsupported("script syntax: expected a name, found %r (offset %d)" % (tok.v, tok.pos))
        return tok.v

    def semi(self):
        self.eat(";")

    # -- programs and statements -------------------------------------------
    def program(self):
        body = []
        while self.peek().t != "eof":
            body.append(self.statement())
        return body

    def block(self):
        self.expect("{")
        body = []
        while not self.at("}"):
            if self.peek().t == "eof":
                raise Unsupported("script syntax: missing }")
            body.append(self.statement())
        self.expect("}")
        return body

    def statement(self):
        tok = self.peek()
        if tok.t == "punc":
            if tok.v == "{":
                return ("block", self.block())
            if tok.v == ";":
                self.next()
                return ("empty",)
        if tok.t == "name":
            v = tok.v
            nxt = self.peek(1)
            if v in ("var", "const") or (v == "let" and (nxt.t == "name" or nxt.v in ("[", "{"))):
                decl = self.var_decl()
                self.semi()
                return decl
            if v == "function":
                return ("fdecl", self.function())
            if v == "async" and nxt.t == "name" and nxt.v == "function" and not nxt.nl:
                self.next()
                return ("fdecl", self.function(is_async=True))
            if v == "class":
                self.next()
                node = self.class_def()
                if node[1] is None:
                    raise Unsupported("script syntax: class declaration without a name")
                return ("var", "let", [(("pid", node[1]), node)])
            if v == "if":
                self.next()
                self.expect("(")
                test = self.expression()
                self.expect(")")
                then = self.statement()
                other = None
                if self.at_name("else"):
                    self.next()
                    other = self.statement()
                return ("if", test, then, other)
            if v == "for":
                return self.for_statement()
            if v == "while":
                self.next()
                self.expect("(")
                test = self.expression()
                self.expect(")")
                return ("while", test, self.statement())
            if v == "do":
                self.next()
                body = self.statement()
                self.expect_name("while")
                self.expect("(")
                test = self.expression()
                self.expect(")")
                self.semi()
                return ("dowhile", body, test)
            if v == "return":
                self.next()
                value = None
                nxt = self.peek()
                if not (nxt.nl or nxt.t == "eof" or (nxt.t == "punc" and nxt.v in (";", "}"))):
                    value = self.expression()
                self.semi()
                return ("ret", value)
            if v in ("break", "continue"):
                self.next()
                label = None
                nxt = self.peek()
                if nxt.t == "name" and not nxt.nl and nxt.v not in _NOT_IDENT:
                    label = self.next().v
                self.semi()
                return (v, label)
            if v == "throw":
                self.next()
                value = self.expression()
                self.semi()
                return ("throw", value)
            if v == "try":
                self.next()
                body = self.block()
                param, handler, final = None, None, None
                if self.at_name("catch"):
                    self.next()
                    if self.eat("("):
                        param = self.pattern()
                        self.expect(")")
                    handler = self.block()
                if self.at_name("finally"):
                    self.next()
                    final = self.block()
                return ("try", body, param, handler, final)
            if v == "switch":
                self.next()
                self.expect("(")
                disc = self.expression()
                self.expect(")")
                self.expect("{")
                cases = []
                while not self.eat("}"):
                    if self.at_name("case"):
                        self.next()
                        test = self.expression()
                    else:
                        self.expect_name("default")
                        test = None
                    self.expect(":")
                    body = []
                    while not (self.at_name("case") or self.at_name("default") or self.at("}")):
                        body.append(self.statement())
                    cases.append((test, body))
                return ("switch", disc, cases)
            if nxt.t == "punc" and nxt.v == ":" and v not in _NOT_IDENT:
                self.next()
                self.next()
                return ("label", v, self.statement())
        expr = self.expression()
        self.semi()
        return ("expr", expr)

    def var_decl(self):
        kind = self.next().v
        decls = []
        while True:
            target = self.pattern()
            init = None
            if self.eat("="):
                init = self.assign()
            decls.append((target, init))
            if not self.eat(","):
                break
        return ("var", kind, decls)

    def for_statement(self):
        self.next()
        if self.at_name("await"):
            raise Unsupported("for await")
        self.expect("(")
        init = None
        tok = self.peek()
        if tok.t == "name" and tok.v in ("var", "let", "const"):
            kind = self.next().v
            target = self.pattern()
            if self.at_name("of") or self.at_name("in"):
                which = self.next().v
                subject = self.expression() if which == "in" else self.assign()
                self.expect(")")
                return ("for" + which, kind, target, subject, self.statement())
            decls = []
            self.no_in = True
            first = self.assign() if self.eat("=") else None
            decls.append((target, first))
            while self.eat(","):
                target = self.pattern()
                decls.append((target, self.assign() if self.eat("=") else None))
            self.no_in = False
            init = ("var", kind, decls)
        elif not self.at(";"):
            self.no_in = True
            expr = self.expression()
            self.no_in = False
            if self.at_name("of") or self.at_name("in"):
                which = self.next().v
                subject = self.expression() if which == "in" else self.assign()
                self.expect(")")
                return ("for" + which, None, self.to_target(expr), subject, self.statement())
            init = ("expr", expr)
        self.expect(";")
        test = None if self.at(";") else self.expression()
        self.expect(";")
        update = None if self.at(")") else self.expression()
        self.expect(")")
        return ("for", init, test, update, self.statement())

    # -- functions and patterns --------------------------------------------
    def function(self, is_async=False):
        self.expect_name("function")
        if self.at("*"):
            raise Unsupported("generator functions")
        name = None
        if self.peek().t == "name":
            name = self.next().v
        params = self.params()
        body = self.block()
        return ("fn", name, params, body, False, is_async, False)

    def class_def(self):
        """After the word `class`: an optional name, `extends`, and the members."""
        name = None
        if self.peek().t == "name" and not self.at_name("extends"):
            name = self.next().v
        parent = None
        if self.at_name("extends"):
            self.next()
            parent = self.call_member()
        self.expect("{")
        members = []

        def modifier(word):
            nxt = self.peek(1)
            return self.at_name(word) and not (nxt.t == "punc" and nxt.v in ("(", "=", ";", "}"))
        while not self.at("}"):
            if self.eat(";"):
                continue
            static, kind, is_async = False, "method", False
            if modifier("static"):
                self.next()
                static = True
                if self.at("{"):
                    raise Unsupported("static initialization blocks")
            if modifier("async") and not self.peek(1).nl:
                self.next()
                is_async = True
            if self.at("*"):
                raise Unsupported("generator methods")
            if modifier("get") or modifier("set"):
                kind = self.next().v
            computed = False
            if self.eat("["):
                key = self.assign()
                self.expect("]")
                computed = True
            else:
                tok = self.next()
                if tok.t not in ("name", "str", "num"):
                    raise Unsupported("script syntax: bad class member %r (offset %d)" % (tok.v, tok.pos))
                key = tok.v if tok.t != "num" else _num_key(tok.v)
            if self.at("("):
                params = self.params()
                body = self.block()
                members.append((kind, static, key, computed, ("fn", None if computed else key, params, body, False, is_async, False)))
            else:
                value = self.assign() if self.eat("=") else None
                self.semi()
                members.append(("field", static, key, computed, value))
        self.expect("}")
        return ("class", name, parent, members)

    def params(self):
        self.expect("(")
        out = []
        while not self.at(")"):
            rest = self.eat("...")
            target = self.pattern()
            default = self.assign() if self.eat("=") else None
            out.append((target, default, rest))
            if not self.eat(","):
                break
        self.expect(")")
        return out

    def pattern(self):
        if self.eat("["):
            items, rest = [], None
            while not self.at("]"):
                if self.at(","):
                    self.next()
                    items.append(None)
                    continue
                if self.eat("..."):
                    rest = self.pattern()
                else:
                    target = self.pattern()
                    items.append((target, self.assign() if self.eat("=") else None))
                if not self.eat(","):
                    break
            self.expect("]")
            return ("parr", items, rest)
        if self.eat("{"):
            props, rest = [], None
            while not self.at("}"):
                if self.eat("..."):
                    rest = self.ident()
                else:
                    computed = False
                    if self.eat("["):
                        key = self.assign()
                        self.expect("]")
                        computed = True
                    else:
                        tok = self.next()
                        if tok.t not in ("name", "str", "num"):
                            raise Unsupported("script syntax: bad destructuring key %r" % (tok.v,))
                        key = tok.v if tok.t != "num" else _num_key(tok.v)
                    if self.eat(":"):
                        target = self.pattern()
                    else:
                        target = ("pid", key)
                    props.append((key, computed, target, self.assign() if self.eat("=") else None))
                if not self.eat(","):
                    break
            self.expect("}")
            return ("pobj", props, rest)
        return ("pid", self.ident())

    def to_target(self, node):
        kind = node[0]
        if kind == "id":
            return ("pid", node[1])
        if kind == "mem":
            return ("pmem", node)
        if kind == "arr":
            items, rest = [], None
            for el in node[1]:
                if el is None:
                    items.append(None)
                elif el[0] == "spread":
                    rest = self.to_target(el[1])
                elif el[0] == "assign" and el[1] == "=":
                    items.append((el[2], el[3]))
                else:
                    items.append((self.to_target(el), None))
            return ("parr", items, rest)
        if kind == "obj":
            props, rest = [], None
            for prop in node[1]:
                if prop[0] == "spread":
                    rest = prop[1][1]
                    continue
                _, key, value, computed = prop
                if value[0] == "assign" and value[1] == "=":
                    props.append((key, computed, value[2], value[3]))
                else:
                    props.append((key, computed, self.to_target(value), None))
            return ("pobj", props, rest)
        raise Unsupported("script syntax: invalid assignment target")

    # -- expressions --------------------------------------------------------
    def expression(self):
        first = self.assign()
        if self.at(","):
            items = [first]
            while self.eat(","):
                items.append(self.assign())
            return ("seq", items)
        return first

    def _arrow_after_parens(self, i):
        depth = 0
        while i < len(self.toks):
            tok = self.toks[i]
            if tok.t == "eof":
                return False
            if tok.t == "punc":
                if tok.v in "([{":
                    depth += 1
                elif tok.v in ")]}":
                    depth -= 1
                    if depth == 0:
                        nxt = self.toks[i + 1]
                        return nxt.t == "punc" and nxt.v == "=>"
            i += 1
        return False

    def arrow(self, is_async):
        if self.at("("):
            params = self.params()
        else:
            params = [(("pid", self.ident()), None, False)]
        self.expect("=>")
        if self.at("{"):
            return ("fn", None, params, self.block(), True, is_async, False)
        return ("fn", None, params, self.assign(), True, is_async, True)

    def assign(self):
        tok = self.peek()
        if tok.t == "name" and tok.v == "async" and not self.peek(1).nl:
            nxt = self.peek(1)
            if nxt.t == "name" and nxt.v != "function" and self.at("=>", 2):
                self.next()
                return self.arrow(True)
            if nxt.t == "punc" and nxt.v == "(" and self._arrow_after_parens(self.i + 1):
                self.next()
                return self.arrow(True)
        if tok.t == "name" and tok.v not in _NOT_IDENT and self.at("=>", 1):
            return self.arrow(False)
        if tok.t == "punc" and tok.v == "(" and self._arrow_after_parens(self.i):
            return self.arrow(False)
        left = self.conditional()
        tok = self.peek()
        if tok.t == "punc" and tok.v in _ASSIGN:
            self.next()
            right = self.assign()
            target = self.to_target(left)
            if tok.v != "=" and target[0] not in ("pid", "pmem"):
                raise Unsupported("script syntax: invalid compound assignment")
            return ("assign", tok.v, target, right)
        return left

    def conditional(self):
        test = self.binary(1)
        if self.eat("?"):
            saved, self.no_in = self.no_in, False
            yes = self.assign()
            self.no_in = saved
            self.expect(":")
            no = self.assign()
            return ("cond", test, yes, no)
        return test

    def binary(self, min_prec):
        left = self.unary()
        while True:
            tok = self.peek()
            if tok.t == "punc":
                op = tok.v
            elif tok.t == "name" and tok.v in ("instanceof", "in"):
                op = tok.v
                if op == "in" and self.no_in:
                    break
            else:
                break
            prec = _BINARY.get(op)
            if prec is None or prec < min_prec:
                break
            self.next()
            right = self.binary(prec if op == "**" else prec + 1)
            left = ("log" if op in ("&&", "||", "??") else "bin", op, left, right)
        return left

    def unary(self):
        tok = self.peek()
        if tok.t == "punc":
            if tok.v in ("!", "-", "+", "~"):
                self.next()
                return ("un", tok.v, self.unary())
            if tok.v in ("++", "--"):
                self.next()
                return ("upd", tok.v, True, self.to_target(self.unary()))
        elif tok.t == "name":
            if tok.v in ("typeof", "void", "delete"):
                self.next()
                return ("un", tok.v, self.unary())
            if tok.v == "await":
                nxt = self.peek(1)
                if not (nxt.t == "punc" and nxt.v in (")", "]", "}", ",", ";", "=", ".", "=>", ":")) and nxt.t != "eof":
                    self.next()
                    return ("await", self.unary())
        expr = self.postfix()
        return expr

    def postfix(self):
        expr = self.call_member()
        tok = self.peek()
        if tok.t == "punc" and tok.v in ("++", "--") and not tok.nl:
            self.next()
            return ("upd", tok.v, False, self.to_target(expr))
        return expr

    def arguments(self):
        self.expect("(")
        args = []
        while not self.at(")"):
            if self.eat("..."):
                args.append(("spread", self.assign()))
            else:
                args.append(self.assign())
            if not self.eat(","):
                break
        self.expect(")")
        return args

    def call_member(self):
        chained = False
        if self.at_name("new") and not self.at(".", 1):
            self.next()
            callee = self.new_callee()
            expr = ("new", callee, self.arguments() if self.at("(") else [])
        else:
            expr = self.primary()
        while True:
            tok = self.peek()
            if tok.t == "tmpl":
                raise Unsupported("tagged template literals")
            if tok.t != "punc":
                break
            if tok.v == ".":
                self.next()
                expr = ("mem", expr, self.ident(), False, False)
            elif tok.v == "?.":
                self.next()
                chained = True
                if self.at("("):
                    expr = ("call", expr, self.arguments(), True)
                elif self.eat("["):
                    key = self.expression()
                    self.expect("]")
                    expr = ("mem", expr, key, True, True)
                else:
                    expr = ("mem", expr, self.ident(), False, True)
            elif tok.v == "[":
                self.next()
                saved, self.no_in = self.no_in, False
                key = self.expression()
                self.no_in = saved
                self.expect("]")
                expr = ("mem", expr, key, True, False)
            elif tok.v == "(":
                saved, self.no_in = self.no_in, False
                args = self.arguments()
                self.no_in = saved
                expr = ("call", expr, args, False)
            else:
                break
        return ("chain", expr) if chained else expr

    def new_callee(self):
        if self.at_name("new"):
            self.next()
            inner = self.new_callee()
            expr = ("new", inner, self.arguments() if self.at("(") else [])
        else:
            expr = self.primary()
        while True:
            if self.eat("."):
                expr = ("mem", expr, self.ident(), False, False)
            elif self.eat("["):
                key = self.expression()
                self.expect("]")
                expr = ("mem", expr, key, True, False)
            else:
                return expr

    def primary(self):
        tok = self.next()
        if tok.t == "num":
            return ("const", tok.v)
        if tok.t == "str":
            return ("const", tok.v)
        if tok.t == "tmpl":
            parts = []
            for kind, text in tok.v:
                if kind == "s":
                    if text:
                        parts.append(text)
                else:
                    sub = Parser(text)
                    parts.append(sub.expression())
                    if sub.peek().t != "eof":
                        raise Unsupported("script syntax inside template literal")
            return ("tmpl", parts)
        if tok.t == "regex":
            return ("regex", tok.v[0], tok.v[1])
        if tok.t == "punc":
            if tok.v == "(":
                saved, self.no_in = self.no_in, False
                expr = self.expression()
                self.no_in = saved
                self.expect(")")
                return expr
            if tok.v == "[":
                saved, self.no_in = self.no_in, False
                items = []
                while not self.at("]"):
                    if self.at(","):
                        self.next()
                        items.append(None)
                        continue
                    if self.eat("..."):
                        items.append(("spread", self.assign()))
                    else:
                        items.append(self.assign())
                    if not self.eat(","):
                        break
                self.expect("]")
                self.no_in = saved
                return ("arr", items)
            if tok.v == "{":
                saved, self.no_in = self.no_in, False
                node = self.object_literal()
                self.no_in = saved
                return node
        if tok.t == "name":
            v = tok.v
            if v == "function":
                self.i -= 1
                return self.function()
            if v == "async" and self.at_name("function") and not self.peek().nl:
                return self.function(is_async=True)
            if v == "class":
                return self.class_def()
            if v == "super":
                return ("super",)
            if v == "this":
                return ("this",)
            if v == "null":
                return ("const", None)
            if v == "true":
                return ("const", True)
            if v == "false":
                return ("const", False)
            if v in ("yield", "import"):
                raise Unsupported("%s is not supported" % v)
            return ("id", v)
        raise Unsupported("script syntax: unexpected %r (offset %d)" % (tok.v, tok.pos))

    def object_literal(self):
        props = []
        while not self.at("}"):
            if self.eat("..."):
                props.append(("spread", self.assign()))
            elif self.eat("["):
                key = self.assign()
                self.expect("]")
                if self.at("("):
                    params = self.params()
                    props.append(("prop", key, ("fn", None, params, self.block(), False, False, False), True))
                else:
                    self.expect(":")
                    props.append(("prop", key, self.assign(), True))
            else:
                tok = self.next()
                if tok.t not in ("name", "str", "num"):
                    raise Unsupported("script syntax: bad object key %r (offset %d)" % (tok.v, tok.pos))
                key = tok.v if tok.t != "num" else _num_key(tok.v)
                is_async = False
                if tok.t == "name" and key in ("get", "set", "async") and not (
                        self.at(":") or self.at("(") or self.at(",") or self.at("}")):
                    if key != "async":
                        kind = key
                        computed = False
                        if self.eat("["):
                            name = self.assign()
                            self.expect("]")
                            computed = True
                        else:
                            tok = self.next()
                            name = tok.v if tok.t != "num" else _num_key(tok.v)
                        params = self.params()
                        props.append(("accessor", kind, name, computed, ("fn", None, params, self.block(), False, False, False)))
                        if not self.eat(","):
                            break
                        continue
                    is_async = True
                    tok = self.next()
                    key = tok.v
                if self.at("("):
                    params = self.params()
                    props.append(("prop", key, ("fn", key, params, self.block(), False, is_async, False), False))
                elif self.eat(":"):
                    props.append(("prop", key, self.assign(), False))
                elif self.eat("="):
                    props.append(("prop", key, ("assign", "=", ("pid", key), self.assign()), False))
                else:
                    if tok.t != "name":
                        raise Unsupported("script syntax: bad shorthand property")
                    props.append(("prop", key, ("id", key), False))
            if not self.eat(","):
                break
        self.expect("}")
        return ("obj", props)


def _num_key(value):
    if isinstance(value, float) and value == int(value):
        return str(int(value))
    return str(value)


@functools.lru_cache(maxsize=512)
def parse_program(src):
    return Parser(src).program()
# ===========================================================================
# minijs, part 2: values, the evaluator, promises, async functions, built-ins.
# ===========================================================================
class JSThrow(Exception):
    def __init__(self, value):
        Exception.__init__(self, "JS exception")
        self.value = value


class _Break(Exception):
    def __init__(self, label=None):
        self.label = label


class _Continue(Exception):
    def __init__(self, label=None):
        self.label = label


class _Return(Exception):
    def __init__(self, value):
        self.value = value


class _Short(Exception):
    """An optional chain hit null or undefined."""


class _Undef(object):
    def __repr__(self):
        return "undefined"

    def __bool__(self):
        return False


UNDEF = _Undef()


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def A(args, i, default=UNDEF):
    return args[i] if i < len(args) else default


class Scope(object):
    __slots__ = ("vars", "parent", "fn")

    def __init__(self, parent=None, fn=False, vars=None):
        self.vars = {} if vars is None else vars
        self.parent = parent
        self.fn = fn

    def find(self, name):
        s = self
        while s is not None:
            if name in s.vars:
                return s
            s = s.parent
        return None

    def declare(self, name, value, kind="let"):
        s = self
        if kind == "var":
            while not s.fn and s.parent is not None:
                s = s.parent
        s.vars[name] = value


class JSObject(object):
    js_class = "Object"
    accessors = None        # {key: (getter or None, setter or None)} for get/set members

    def __init__(self, proto=None):
        self.props = {}
        self.proto = proto

    def js_get(self, I, key):
        key = key if isinstance(key, str) else I.to_str(key)
        o = self
        while o is not None:
            if key in o.props:
                return o.props[key]
            if o.accessors and key in o.accessors:
                getter = o.accessors[key][0]
                return I.call(getter, self, []) if getter is not None else UNDEF
            o = o.proto
        if key == "hasOwnProperty":
            return Native(lambda this, a: I.to_str(A(a, 0)) in I.own_keys(self))
        if key == "toString":
            return Native(lambda this, a: I.to_str(self))
        return UNDEF

    def js_set(self, I, key, value):
        key = key if isinstance(key, str) else I.to_str(key)
        o = self
        while o is not None:
            if o.accessors and key in o.accessors:
                setter = o.accessors[key][1]
                if setter is not None:
                    I.call(setter, self, [value])
                return
            o = o.proto
        self.props[key] = value

    def js_delete(self, I, key):
        self.props.pop(key if isinstance(key, str) else I.to_str(key), None)

    def js_keys(self, I):
        return list(self.props.keys())


class JSArray(JSObject):
    js_class = "Array"

    def __init__(self, items=None):
        JSObject.__init__(self)
        self.items = [] if items is None else items

    def _index(self, key):
        if is_num(key):
            return int(key) if key == int(key) else None
        if isinstance(key, str) and key.isdigit():
            return int(key)
        return None

    def js_get(self, I, key):
        i = self._index(key)
        if i is not None:
            return self.items[i] if 0 <= i < len(self.items) else UNDEF
        if key == "length":
            return len(self.items)
        if key in self.props:
            return self.props[key]
        impl = _ARRAY.get(key)
        if impl is not None:
            return Native(lambda this, a, impl=impl: impl(I, self, a), key)
        return JSObject.js_get(self, I, key)

    def js_set(self, I, key, value):
        i = self._index(key)
        if i is not None:
            while len(self.items) <= i:
                self.items.append(UNDEF)
            self.items[i] = value
        elif key == "length":
            del self.items[int(I.to_num(value)):]
        else:
            JSObject.js_set(self, I, key, value)

    def js_keys(self, I):
        return [str(i) for i in range(len(self.items))] + list(self.props.keys())


class Native(JSObject):
    js_class = "Function"

    def __init__(self, fn, name="", ctor=None):
        JSObject.__init__(self)
        self.fn = fn
        self.name = name
        self.ctor = ctor
        self.inst_check = None

    def js_get(self, I, key):
        if key in self.props:
            return self.props[key]
        return _function_get(I, self, key)


class JSFunction(JSObject):
    js_class = "Function"

    def __init__(self, node, scope):
        JSObject.__init__(self)
        self.node = node
        self.scope = scope
        self.name = node[1] or ""
        self.inst_check = None
        self.home = None        # for a method: the object it was defined on (what `super` starts from)
        self.is_class = False

    def js_get(self, I, key):
        if key == "prototype" and "prototype" not in self.props:
            self.props["prototype"] = JSObject()
            self.props["prototype"].props["constructor"] = self
        if key in self.props:
            return self.props[key]
        return _function_get(I, self, key)


def _function_get(I, f, key):
    if key == "call":
        return Native(lambda this, a: I.call(f, A(a, 0), list(a[1:])))
    if key == "apply":
        return Native(lambda this, a: I.call(f, A(a, 0), I.iterate(a[1]) if len(a) > 1 and a[1] not in (None, UNDEF) else []))
    if key == "bind":
        return Native(lambda this, a: Native(lambda this2, b: I.call(f, A(a, 0), list(a[1:]) + list(b))))
    if key == "name":
        return f.name
    if key == "length":
        return len(f.node[2]) if isinstance(f, JSFunction) else 0
    return JSObject.js_get(f, I, key)


def is_callable(v):
    return isinstance(v, (JSFunction, Native))


class JSRegExp(JSObject):
    js_class = "RegExp"

    def __init__(self, source, flags):
        JSObject.__init__(self)
        self.source, self.flags = source, flags
        py = re.sub(r"\(\?<(?![=!])", "(?P<", source)
        opts = 0
        for ch, opt in (("i", re.I), ("m", re.M), ("s", re.S)):
            if ch in flags:
                opts |= opt
        try:
            self.rx = re.compile(py, opts)
        except re.error as exc:
            raise Unsupported("regular expression /%s/: %s" % (source, exc))
        self.glob = "g" in flags

    def js_get(self, I, key):
        if key == "test":
            return Native(lambda this, a: self.rx.search(I.to_str(A(a, 0))) is not None)
        if key == "exec":
            return Native(lambda this, a: _match_array(I, self.rx.search(I.to_str(A(a, 0)))))
        if key in ("source", "flags"):
            return getattr(self, key)
        if key == "global":
            return self.glob
        if key == "lastIndex":
            return 0
        return JSObject.js_get(self, I, key)


def _match_array(I, m):
    if m is None:
        return None
    arr = JSArray([m.group(0)] + [UNDEF if g is None else g for g in m.groups()])
    arr.props["index"] = m.start()
    if m.groupdict():
        groups = JSObject()
        for k, v in m.groupdict().items():
            groups.props[k] = UNDEF if v is None else v
        arr.props["groups"] = groups
    return arr


class JSPromise(JSObject):
    js_class = "Promise"

    def __init__(self, I):
        JSObject.__init__(self)
        self.I = I
        self.state = "pending"
        self.value = UNDEF
        self.callbacks = []
        self.locked = False
        self.handled = False

    def resolve(self, value=UNDEF):
        if self.state != "pending" or self.locked:
            return
        if isinstance(value, JSPromise):
            self.locked = True
            value.subscribe(lambda v: self._settle("fulfilled", v), lambda e: self._settle("rejected", e))
            return
        self._settle("fulfilled", value)

    def reject(self, error=UNDEF):
        if self.state != "pending" or self.locked:
            return
        self._settle("rejected", error)

    def _settle(self, state, value):
        if self.state != "pending":
            return
        self.state, self.value = state, value
        callbacks, self.callbacks = self.callbacks, []
        for cb in callbacks:
            self.I.microtasks.append(lambda cb=cb: cb(state, value))
        if state == "rejected" and not self.handled:
            self.I.pending_rejections.append(self)

    def subscribe(self, ok, bad):
        self.handled = True

        def cb(state, value):
            (ok if state == "fulfilled" else bad)(value)
        if self.state == "pending":
            self.callbacks.append(cb)
        else:
            state, value = self.state, self.value
            self.I.microtasks.append(lambda: cb(state, value))

    def then(self, on_ok=UNDEF, on_bad=UNDEF):
        I = self.I
        out = JSPromise(I)

        def run(handler, value, passthrough):
            if not is_callable(handler):
                passthrough(value)
                return
            try:
                out.resolve(I.call(handler, UNDEF, [value]))
            except JSThrow as exc:
                out.reject(exc.value)
        self.subscribe(lambda v: run(on_ok, v, out.resolve), lambda e: run(on_bad, e, out.reject))
        return out

    def js_get(self, I, key):
        if key == "then":
            return Native(lambda this, a: self.then(A(a, 0), A(a, 1)))
        if key == "catch":
            return Native(lambda this, a: self.then(UNDEF, A(a, 0)))
        if key == "finally":
            def fin(this, a):
                fn = A(a, 0)
                out = JSPromise(I)

                def after(settle, value):
                    try:
                        result = I.call(fn, UNDEF, []) if is_callable(fn) else UNDEF
                    except JSThrow as exc:
                        out.reject(exc.value)
                        return
                    if isinstance(result, JSPromise):
                        result.subscribe(lambda _v: settle(value), out.reject)
                    else:
                        settle(value)
                self.subscribe(lambda v: after(out.resolve, v), lambda e: after(out.reject, e))
                return out
            return Native(fin)
        return JSObject.js_get(self, I, key)


class _Coroutine(object):
    """Runs one async function call on its own thread; only one thread ever runs."""

    def __init__(self, I, thunk, promise):
        self.I, self.thunk, self.promise = I, thunk, promise
        self.wake = threading.Event()
        self.parked = threading.Event()

    def _hand_over(self):
        I = self.I
        previous, I.current = I.current, self
        self.wake.set()
        self.parked.wait()
        self.parked.clear()
        I.current = previous
        if I.fatal is not None:
            fatal, I.fatal = I.fatal, None
            raise fatal

    def start(self):
        thread = threading.Thread(target=self._run)
        thread.daemon = True
        thread.start()
        self._hand_over()

    def _run(self):
        self.wake.wait()
        self.wake.clear()
        try:
            self.promise.resolve(self.thunk())
        except JSThrow as exc:
            self.promise.reject(exc.value)
        except BaseException as exc:  # engine failure: surface it on the main thread
            self.I.fatal = exc
        finally:
            self.parked.set()

    def wait_for(self, promise):
        box = {}

        def ok(value):
            box["v"] = value
            self._hand_over()

        def bad(error):
            box["e"] = error
            self._hand_over()
        promise.subscribe(ok, bad)
        self.parked.set()
        self.wake.wait()
        self.wake.clear()
        if "e" in box:
            raise JSThrow(box["e"])
        return box["v"]


class JSMap(JSObject):
    js_class = "Map"

    def __init__(self, is_set=False):
        JSObject.__init__(self)
        self.data = collections.OrderedDict()
        self.is_set = is_set

    @staticmethod
    def k(v):
        if isinstance(v, bool) or isinstance(v, str) or v is None or v is UNDEF:
            return (type(v).__name__, v)
        if is_num(v):
            return ("n", float(v))
        return ("o", id(v))

    def entries(self):
        return [JSArray([k, v]) for k, v in self.data.values()]

    def js_get(self, I, key):
        d, k = self.data, self.k
        if key == "size":
            return len(d)
        table = {
            "get": lambda this, a: d[k(A(a, 0))][1] if k(A(a, 0)) in d else UNDEF,
            "has": lambda this, a: k(A(a, 0)) in d,
            "delete": lambda this, a: d.pop(k(A(a, 0)), None) is not None,
            "clear": lambda this, a: d.clear() or UNDEF,
            "keys": lambda this, a: JSArray([p[0] for p in d.values()]),
            "values": lambda this, a: JSArray([p[1] for p in d.values()]),
            "entries": lambda this, a: JSArray(self.entries()),
        }
        if key in table:
            return Native(table[key])
        if key == "set":
            return Native(lambda this, a: d.__setitem__(k(A(a, 0)), (A(a, 0), A(a, 1))) or self)
        if key == "add":
            return Native(lambda this, a: d.__setitem__(k(A(a, 0)), (A(a, 0), A(a, 0))) or self)
        if key == "forEach":
            return Native(lambda this, a: [I.call(a[0], UNDEF, [v, kk, self]) for kk, v in list(d.values())] and UNDEF or UNDEF)
        return JSObject.js_get(self, I, key)


class Interp(object):
    def __init__(self):
        self.microtasks = collections.deque()
        self.pending_rejections = []
        self.current = None
        self.fatal = None
        self.timers = []
        self.timer_seq = 0
        self.errors = []
        self.missing_names = []     # identifiers looked up and not defined (caught or not)
        self.type_errors = []       # every TypeError message thrown (caught or not)
        self.unknown_props = set()  # properties asked of page elements that the engine does not have
        self.logs = []
        self.globals = Scope(None, fn=True)
        self.window = JSObject()
        self.window.props = self.globals.vars
        self.error_protos = {}
        self.now = datetime.datetime(2026, 3, 3, 10, 0, 0)
        _install_globals(self)

    # -- conversions --------------------------------------------------------
    def truthy(self, v):
        if v is UNDEF or v is None:
            return False
        if isinstance(v, bool):
            return v
        if is_num(v):
            return v == v and v != 0
        if isinstance(v, str):
            return len(v) > 0
        return True

    def num_to_str(self, n):
        if isinstance(n, int):
            return str(n)
        if n != n:
            return "NaN"
        if n in (float("inf"), float("-inf")):
            return "Infinity" if n > 0 else "-Infinity"
        if n == int(n) and abs(n) < 1e21:
            return str(int(n))
        return repr(n)

    def to_str(self, v):
        if isinstance(v, str):
            return v
        if v is UNDEF:
            return "undefined"
        if v is None:
            return "null"
        if isinstance(v, bool):
            return "true" if v else "false"
        if is_num(v):
            return self.num_to_str(v)
        if isinstance(v, JSArray):
            return ",".join("" if x is None or x is UNDEF else self.to_str(x) for x in v.items)
        if is_callable(v):
            return "function %s() { [code] }" % v.name
        if isinstance(v, JSObject):
            custom = getattr(v, "js_to_string", None)
            if custom is not None:
                return custom(self)
            if "message" in v.props and v.js_get(self, "name") is not UNDEF:
                return "%s: %s" % (self.to_str(v.js_get(self, "name")), self.to_str(v.props["message"]))
            fn = v.props.get("toString")
            if is_callable(fn):
                return self.to_str(self.call(fn, v, []))
            return "[object %s]" % v.js_class
        return str(v)

    def to_num(self, v):
        if isinstance(v, bool):
            return 1 if v else 0
        if is_num(v):
            return v
        if v is None:
            return 0
        if v is UNDEF:
            return float("nan")
        if isinstance(v, str):
            s = v.strip()
            if not s:
                return 0
            try:
                if re.fullmatch(r"[+-]?\d+", s):
                    return int(s)
                if re.fullmatch(r"0[xX][\da-fA-F]+", s):
                    return int(s, 16)
                if re.fullmatch(r"[+-]?(\d+\.?\d*([eE][+-]?\d+)?|\.\d+([eE][+-]?\d+)?|Infinity)", s):
                    return float(s.replace("Infinity", "inf"))
            except ValueError:
                pass
            return float("nan")
        if isinstance(v, JSDate):
            return v.ms()
        if isinstance(v, JSArray):
            return self.to_num(self.to_str(v))
        return float("nan")

    def to_int(self, v, default=0):
        n = self.to_num(v)
        if n != n:
            return default
        if n in (float("inf"), float("-inf")):
            return sys.maxsize if n > 0 else -sys.maxsize
        return int(n)

    def typeof(self, v):
        if v is UNDEF:
            return "undefined"
        if v is None:
            return "object"
        if isinstance(v, bool):
            return "boolean"
        if is_num(v):
            return "number"
        if isinstance(v, str):
            return "string"
        if is_callable(v):
            return "function"
        return "object"

    def strict_eq(self, a, b):
        if is_num(a) and is_num(b):
            return a == b
        if isinstance(a, bool) or isinstance(b, bool):
            return isinstance(a, bool) and isinstance(b, bool) and a == b
        if isinstance(a, str) and isinstance(b, str):
            return a == b
        return a is b

    def loose_eq(self, a, b):
        if (a is None or a is UNDEF) and (b is None or b is UNDEF):
            return True
        if a is None or a is UNDEF or b is None or b is UNDEF:
            return False
        prim = lambda v: isinstance(v, (str, bool)) or is_num(v)
        if prim(a) and prim(b):
            if isinstance(a, str) and isinstance(b, str):
                return a == b
            return self.to_num(a) == self.to_num(b)
        if prim(a) != prim(b):
            return self.loose_eq(a if prim(a) else self.to_str(a), b if prim(b) else self.to_str(b))
        return a is b

    def make_error(self, kind, message):
        err = JSObject(self.error_protos.get(kind) or self.error_protos["Error"])
        err.props["message"] = message
        err.props["stack"] = "%s: %s" % (kind, message)
        return err

    def throw(self, kind, message):
        if kind == "TypeError":
            self.type_errors.append(message)
        raise JSThrow(self.make_error(kind, message))

    def to_py(self, v, depth=0):
        """JS value -> plain Python data (what JSON.stringify would keep)."""
        if depth > 60:
            raise Unsupported("structure too deep or cyclic")
        if v is UNDEF or is_callable(v):
            return None
        if v is None or isinstance(v, (bool, str)):
            return v
        if is_num(v):
            if isinstance(v, float) and v == v and v not in (float("inf"), float("-inf")) and v == int(v):
                return int(v)
            return None if isinstance(v, float) and (v != v or v in (float("inf"), float("-inf"))) else v
        if isinstance(v, JSArray):
            return [self.to_py(x, depth + 1) for x in v.items]
        if isinstance(v, JSDate):
            return v.iso()
        if isinstance(v, JSObject):
            to_json = v.props.get("toJSON")
            if is_callable(to_json):
                return self.to_py(self.call(to_json, v, []), depth + 1)
            out = collections.OrderedDict()
            for k in self.own_keys(v):
                item = v.js_get(self, k)
                if item is UNDEF or is_callable(item):
                    continue
                out[k] = self.to_py(item, depth + 1)
            return out
        return None

    def from_py(self, v):
        if isinstance(v, dict):
            obj = JSObject()
            for k, item in v.items():
                obj.props[str(k)] = self.from_py(item)
            return obj
        if isinstance(v, (list, tuple)):
            return JSArray([self.from_py(x) for x in v])
        return v

    def own_keys(self, obj):
        if isinstance(obj, JSObject):
            return obj.js_keys(self)
        if isinstance(obj, str):
            return [str(i) for i in range(len(obj))]
        return []

    def iterate(self, v):
        if isinstance(v, JSArray):
            return list(v.items)
        if isinstance(v, str):
            return list(v)
        if isinstance(v, JSMap):
            return [p[0] for p in v.data.values()] if v.is_set else v.entries()
        custom = getattr(v, "js_iterate", None)
        if custom is not None:
            return custom(self)
        self.throw("TypeError", "%s is not iterable" % self.to_str(v))

    # -- property access and calls -----------------------------------------
    def get(self, obj, key):
        if obj is UNDEF or obj is None:
            self.throw("TypeError", "Cannot read properties of %s (reading '%s')" % (self.to_str(obj), self.to_str(key)))
        if isinstance(obj, str):
            return _string_get(self, obj, key)
        if isinstance(obj, bool):
            return Native(lambda this, a: self.to_str(obj)) if key == "toString" else UNDEF
        if is_num(obj):
            return _number_get(self, obj, key)
        return obj.js_get(self, key)

    def set(self, obj, key, value):
        if obj is UNDEF or obj is None:
            self.throw("TypeError", "Cannot set properties of %s (setting '%s')" % (self.to_str(obj), self.to_str(key)))
        if isinstance(obj, JSObject):
            obj.js_set(self, key, value)

    def call(self, f, this, args):
        if isinstance(f, Native):
            return f.fn(this, args)
        if isinstance(f, JSFunction):
            if f.node[5]:
                promise = JSPromise(self)
                _Coroutine(self, lambda: self.run_function(f, this, args), promise).start()
                return promise
            return self.run_function(f, this, args)
        self.throw("TypeError", "%s is not a function" % self.to_str(f))

    def run_function(self, f, this, args):
        _, name, params, body, is_arrow, _is_async, is_expr = f.node
        scope = Scope(f.scope, fn=True)
        if not is_arrow:
            scope.vars["this"] = this
            scope.vars["arguments"] = JSArray(list(args))
            if f.home is not None:
                scope.vars["%home"] = f.home
        if name and not is_arrow:
            scope.vars.setdefault(name, f)
        for i, (target, default, rest) in enumerate(params):
            if rest:
                value = JSArray(list(args[i:]))
            else:
                value = args[i] if i < len(args) else UNDEF
                if value is UNDEF and default is not None:
                    value = self.ev(default, scope)
            self.bind(target, value, scope, "let")
        if is_expr:
            return self.ev(body, scope)
        try:
            self.run_block(body, scope)
        except _Return as ret:
            return ret.value
        return UNDEF

    def construct(self, f, args):
        if isinstance(f, Native):
            if f.ctor is None:
                self.throw("TypeError", "%s is not a constructor" % (f.name or "value"))
            return f.ctor(args)
        if isinstance(f, JSFunction):
            if f.node[4]:
                self.throw("TypeError", "arrow function is not a constructor")
            if f.is_class:
                obj = JSObject(f.js_get(self, "prototype"))
                self.init_instance(f, obj, args)
                return obj
            obj = JSObject(f.js_get(self, "prototype"))
            result = self.run_function(f, obj, args)
            return result if isinstance(result, JSObject) else obj
        self.throw("TypeError", "%s is not a constructor" % self.to_str(f))

    def init_instance(self, cls, obj, args):
        """Run a class's constructor chain on obj: fields first (or right after super())."""
        if not getattr(cls, "is_class", False):
            self.run_function(cls, obj, args)
            return
        if cls.has_ctor:
            if cls.parent is None:
                self.init_fields(cls, obj)
            self.run_function(cls, obj, args)
        else:
            if cls.parent is not None:
                self.init_instance(cls.parent, obj, args)
            self.init_fields(cls, obj)

    def init_fields(self, cls, obj):
        for key, value in cls.fields:
            scope = Scope(cls.scope, fn=True)
            scope.vars["this"] = obj
            scope.vars["%home"] = cls.home
            obj.props[key] = UNDEF if value is None else self.ev(value, scope)

    def drain(self):
        ran = False
        while self.microtasks:
            self.microtasks.popleft()()
            ran = True
        return ran

    def run_timers(self, max_delay):
        """Run pending timeouts whose delay is at most max_delay (never intervals)."""
        ran = False
        for _ in range(2000):
            due = [t for t in self.timers if not t["interval"] and t["delay"] <= max_delay]
            if not due:
                break
            timer = min(due, key=lambda t: (t["delay"], t["seq"]))
            self.timers.remove(timer)
            self.guarded(timer["fn"], UNDEF, timer["args"])
            self.drain()
            ran = True
        return ran

    def guarded(self, fn, this, args):
        """Call into the page from outside; an uncaught JS error is recorded."""
        try:
            return self.call(fn, this, args)
        except JSThrow as exc:
            self.errors.append(self.to_str(exc.value))
            return UNDEF

    def run_script(self, src, scope=None):
        try:
            self.run_block(parse_program(src), scope or self.globals)
        except JSThrow as exc:
            self.errors.append(self.to_str(exc.value))
        except (_Return, _Break, _Continue):
            pass
        self.drain()

    # -- statements ---------------------------------------------------------
    def run_block(self, body, scope):
        for stmt in body:
            if stmt[0] == "fdecl":
                scope.vars[stmt[1][1]] = JSFunction(stmt[1], scope)
        for stmt in body:
            self.ex(stmt, scope)

    def ex(self, n, s):
        kind = n[0]
        if kind == "expr":
            self.ev(n[1], s)
        elif kind == "var":
            for target, init in n[2]:
                if init is None and n[1] == "var" and target[0] == "pid" and s.find(target[1]) is not None:
                    continue
                self.bind(target, UNDEF if init is None else self.ev(init, s), s, n[1])
        elif kind == "fdecl" or kind == "empty":
            pass
        elif kind == "ret":
            raise _Return(UNDEF if n[1] is None else self.ev(n[1], s))
        elif kind == "if":
            if self.truthy(self.ev(n[1], s)):
                self.ex(n[2], s)
            elif n[3] is not None:
                self.ex(n[3], s)
        elif kind == "block":
            self.run_block(n[1], Scope(s))
        elif kind == "for":
            self.ex_for(n, s)
        elif kind in ("forof", "forin"):
            subject = self.ev(n[3], s)
            if kind == "forof":
                items = self.iterate(subject)
            else:
                items = [] if subject in (None, UNDEF) else self.own_keys(subject)
            for item in items:
                inner = Scope(s)
                if n[1] is None:
                    self.assign_to(n[2], item, s)
                else:
                    self.bind(n[2], item, inner, n[1])
                try:
                    self.ex(n[4], inner)
                except _Break as b:
                    if b.label is not None:
                        raise
                    break
                except _Continue as c:
                    if c.label is not None:
                        raise
        elif kind == "while":
            while self.truthy(self.ev(n[1], s)):
                try:
                    self.ex(n[2], s)
                except _Break as b:
                    if b.label is not None:
                        raise
                    break
                except _Continue as c:
                    if c.label is not None:
                        raise
        elif kind == "dowhile":
            while True:
                try:
                    self.ex(n[1], s)
                except _Break as b:
                    if b.label is not None:
                        raise
                    break
                except _Continue as c:
                    if c.label is not None:
                        raise
                if not self.truthy(self.ev(n[2], s)):
                    break
        elif kind == "break":
            raise _Break(n[1])
        elif kind == "continue":
            raise _Continue(n[1])
        elif kind == "throw":
            raise JSThrow(self.ev(n[1], s))
        elif kind == "try":
            try:
                try:
                    self.run_block(n[1], Scope(s))
                except JSThrow as exc:
                    if n[3] is None:
                        raise
                    inner = Scope(s)
                    if n[2] is not None:
                        self.bind(n[2], exc.value, inner, "let")
                    self.run_block(n[3], inner)
            finally:
                if n[4] is not None:
                    self.run_block(n[4], Scope(s))
        elif kind == "switch":
            value = self.ev(n[1], s)
            inner = Scope(s)
            matched = False
            try:
                for test, body in n[2]:
                    if not matched and test is not None and self.strict_eq(value, self.ev(test, inner)):
                        matched = True
                    if matched:
                        self.run_block(body, inner)
                if not matched:
                    seen = False
                    for test, body in n[2]:
                        seen = seen or test is None
                        if seen:
                            self.run_block(body, inner)
            except _Break as b:
                if b.label is not None:
                    raise
        elif kind == "label":
            try:
                self.ex(n[2], s)
            except _Break as b:
                if b.label != n[1]:
                    raise
            except _Continue as c:
                if c.label != n[1]:
                    raise
                raise Unsupported("labelled continue")
        else:
            raise Unsupported("statement %s" % kind)

    def ex_for(self, n, s):
        _, init, test, update, body = n
        loop = Scope(s)
        per_iteration = init is not None and init[0] == "var" and init[1] != "var"
        if init is not None:
            self.ex(init, loop)
        while True:
            if test is not None and not self.truthy(self.ev(test, loop)):
                break
            inner = Scope(s, vars=dict(loop.vars)) if per_iteration else loop
            try:
                self.ex(body, inner)
            except _Break as b:
                if b.label is not None:
                    raise
                break
            except _Continue as c:
                if c.label is not None:
                    raise
            if per_iteration:
                loop = Scope(s, vars=dict(inner.vars))
            if update is not None:
                self.ev(update, loop)

    # -- binding and assignment --------------------------------------------
    def bind(self, target, value, scope, kind):
        t = target[0]
        if t == "pid":
            scope.declare(target[1], value, kind)
        elif t == "parr":
            items = self.iterate(value)
            for i, entry in enumerate(target[1]):
                if entry is None:
                    continue
                sub, default = entry
                item = items[i] if i < len(items) else UNDEF
                if item is UNDEF and default is not None:
                    item = self.ev(default, scope)
                self.bind(sub, item, scope, kind)
            if target[2] is not None:
                self.bind(target[2], JSArray(items[len(target[1]):]), scope, kind)
        elif t == "pobj":
            if value is None or value is UNDEF:
                self.throw("TypeError", "Cannot destructure %s" % self.to_str(value))
            used = []
            for key, computed, sub, default in target[1]:
                if computed:
                    key = self.to_str(self.ev(key, scope))
                used.append(key)
                item = self.get(value, key)
                if item is UNDEF and default is not None:
                    item = self.ev(default, scope)
                self.bind(sub, item, scope, kind)
            if target[2] is not None:
                rest = JSObject()
                for key in self.own_keys(value):
                    if key not in used:
                        rest.props[key] = self.get(value, key)
                scope.declare(target[2], rest, kind)
        elif t == "pmem":
            self.assign_to(target, value, scope)
        else:
            raise Unsupported("binding pattern %s" % t)

    def assign_to(self, target, value, scope):
        t = target[0]
        if t == "pid":
            owner = scope.find(target[1])
            (owner or self.globals).vars[target[1]] = value
        elif t == "pmem":
            node = target[1]
            obj = self.ev(node[1], scope)
            key = self.ev(node[2], scope) if node[3] else node[2]
            self.set(obj, key, value)
        else:
            self.bind_assign(target, value, scope)

    def bind_assign(self, target, value, scope):
        if target[0] == "parr":
            items = self.iterate(value)
            for i, entry in enumerate(target[1]):
                if entry is None:
                    continue
                sub, default = entry
                item = items[i] if i < len(items) else UNDEF
                if item is UNDEF and default is not None:
                    item = self.ev(default, scope)
                self.assign_to(sub, item, scope)
            if target[2] is not None:
                self.assign_to(target[2], JSArray(items[len(target[1]):]), scope)
        else:
            for key, computed, sub, default in target[1]:
                if computed:
                    key = self.to_str(self.ev(key, scope))
                item = self.get(value, key)
                if item is UNDEF and default is not None:
                    item = self.ev(default, scope)
                self.assign_to(sub, item, scope)

    def read_target(self, target, scope):
        if target[0] == "pid":
            return self.e_id(("id", target[1]), scope)
        node = target[1]
        obj = self.ev(node[1], scope)
        key = self.ev(node[2], scope) if node[3] else node[2]
        return self.get(obj, key)

    # -- expressions --------------------------------------------------------
    def ev(self, n, s):
        return getattr(self, "e_" + n[0])(n, s)

    def e_const(self, n, s):
        return n[1]

    def e_tmpl(self, n, s):
        return "".join(p if isinstance(p, str) else self.to_str(self.ev(p, s)) for p in n[1])

    def e_regex(self, n, s):
        return JSRegExp(n[1], n[2])

    def e_id(self, n, s):
        owner = s.find(n[1])
        if owner is None:
            if n[1] == "undefined":
                return UNDEF
            self.missing_names.append(n[1])
            self.throw("ReferenceError", "%s is not defined" % n[1])
        return owner.vars[n[1]]

    def e_this(self, n, s):
        owner = s.find("this")
        return owner.vars["this"] if owner is not None else self.window

    def e_arr(self, n, s):
        items = []
        for el in n[1]:
            if el is None:
                items.append(UNDEF)
            elif el[0] == "spread":
                items.extend(self.iterate(self.ev(el[1], s)))
            else:
                items.append(self.ev(el, s))
        return JSArray(items)

    def e_obj(self, n, s):
        obj = JSObject()
        for prop in n[1]:
            if prop[0] == "spread":
                src = self.ev(prop[1], s)
                if src is not None and src is not UNDEF:
                    for key in self.own_keys(src):
                        obj.props[key] = self.get(src, key)
                continue
            if prop[0] == "accessor":
                _, kind, key, computed, node = prop
                if computed:
                    key = self.to_str(self.ev(key, s))
                if obj.accessors is None:
                    obj.accessors = {}
                getter, setter = obj.accessors.get(key, (None, None))
                obj.accessors[key] = (JSFunction(node, s), setter) if kind == "get" else (getter, JSFunction(node, s))
                continue
            _, key, value, computed = prop
            if computed:
                key = self.to_str(self.ev(key, s))
            obj.props[key] = self.ev(value, s)
        return obj

    def e_class(self, n, s):
        _, name, parent_node, members = n
        parent = self.ev(parent_node, s) if parent_node is not None else None
        if parent is not None and not isinstance(parent, JSFunction):
            raise Unsupported("a class that extends a built-in (%s)" % (getattr(parent, "name", "") or "value"))
        inner = Scope(s)
        ctor = next((m[4] for m in members if m[0] == "method" and not m[1] and not m[3] and m[2] == "constructor"), None)
        node = ("fn", name) + tuple(ctor[2:]) if ctor else ("fn", name, [], [], False, False, False)
        cls = JSFunction(node, inner)
        cls.is_class, cls.has_ctor, cls.parent, cls.fields = True, ctor is not None, parent, []
        if name:
            inner.vars[name] = cls
        proto = JSObject(parent.js_get(self, "prototype") if parent is not None else None)
        proto.props["constructor"] = cls
        cls.props["prototype"] = proto
        cls.proto = parent
        cls.home = proto
        for kind, static, key, computed, value in members:
            if computed:
                key = self.to_str(self.ev(key, inner))
            target = cls if static else proto
            if kind == "field":
                if static:
                    scope = Scope(inner, fn=True)
                    scope.vars["this"] = cls
                    cls.props[key] = UNDEF if value is None else self.ev(value, scope)
                else:
                    cls.fields.append((key, value))
                continue
            if kind == "method" and key == "constructor" and not static:
                continue
            f = JSFunction(value, inner)
            f.home = target
            if kind == "method":
                target.props[key] = f
            else:
                if target.accessors is None:
                    target.accessors = {}
                getter, setter = target.accessors.get(key, (None, None))
                target.accessors[key] = (f, setter) if kind == "get" else (getter, f)
        return cls

    def _home(self, s):
        owner = s.find("%home")
        if owner is None:
            raise Unsupported("super outside a class method")
        return owner.vars["%home"]

    def e_super(self, n, s):
        raise Unsupported("super in this position")

    def e_fn(self, n, s):
        f = JSFunction(n, s)
        if n[1] and not n[4]:
            inner = Scope(s)
            inner.vars[n[1]] = f
            f.scope = inner
        return f

    def e_seq(self, n, s):
        value = UNDEF
        for item in n[1]:
            value = self.ev(item, s)
        return value

    def e_cond(self, n, s):
        return self.ev(n[2] if self.truthy(self.ev(n[1], s)) else n[3], s)

    def e_log(self, n, s):
        left = self.ev(n[2], s)
        if n[1] == "&&":
            return self.ev(n[3], s) if self.truthy(left) else left
        if n[1] == "||":
            return left if self.truthy(left) else self.ev(n[3], s)
        return self.ev(n[3], s) if left is None or left is UNDEF else left

    def e_un(self, n, s):
        op = n[1]
        if op == "typeof":
            if n[2][0] == "id" and s.find(n[2][1]) is None:
                return "undefined"
            return self.typeof(self.ev(n[2], s))
        if op == "delete":
            node = n[2][1] if n[2][0] == "chain" else n[2]
            if node[0] == "mem":
                obj = self.ev(node[1], s)
                key = self.ev(node[2], s) if node[3] else node[2]
                if isinstance(obj, JSObject):
                    obj.js_delete(self, key)
            return True
        value = self.ev(n[2], s)
        if op == "!":
            return not self.truthy(value)
        if op == "-":
            return -self.to_num(value)
        if op == "+":
            return self.to_num(value)
        if op == "~":
            return ~self.to_int(value)
        return UNDEF  # void

    def e_upd(self, n, s):
        _, op, prefix, target = n
        old = self.to_num(self.read_target(target, s))
        new = old + 1 if op == "++" else old - 1
        self.assign_to(target, new, s)
        return new if prefix else old

    def e_assign(self, n, s):
        _, op, target, value_node = n
        if op == "=":
            value = self.ev(value_node, s)
            self.assign_to(target, value, s)
            return value
        current = self.read_target(target, s)
        if op in ("&&=", "||=", "??="):
            if op == "&&=" and not self.truthy(current):
                return current
            if op == "||=" and self.truthy(current):
                return current
            if op == "??=" and current is not None and current is not UNDEF:
                return current
            value = self.ev(value_node, s)
        else:
            value = self.binop(op[:-1], current, self.ev(value_node, s))
        self.assign_to(target, value, s)
        return value

    def e_bin(self, n, s):
        return self.binop(n[1], self.ev(n[2], s), self.ev(n[3], s))

    def binop(self, op, a, b):
        if op == "+":
            if isinstance(a, JSObject):
                a = self.to_str(a)
            if isinstance(b, JSObject):
                b = self.to_str(b)
            if isinstance(a, str) or isinstance(b, str):
                return self.to_str(a) + self.to_str(b)
            return self.to_num(a) + self.to_num(b)
        if op == "===":
            return self.strict_eq(a, b)
        if op == "!==":
            return not self.strict_eq(a, b)
        if op == "==":
            return self.loose_eq(a, b)
        if op == "!=":
            return not self.loose_eq(a, b)
        if op in ("<", ">", "<=", ">="):
            if isinstance(a, JSObject) and not isinstance(a, JSDate):
                a = self.to_str(a)
            if isinstance(b, JSObject) and not isinstance(b, JSDate):
                b = self.to_str(b)
            if not (isinstance(a, str) and isinstance(b, str)):
                a, b = self.to_num(a), self.to_num(b)
                if a != a or b != b:
                    return False
            return {"<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b}[op]
        if op == "instanceof":
            check = getattr(b, "inst_check", None)
            if check is not None:
                return check(a)
            if not is_callable(b):
                self.throw("TypeError", "Right-hand side of instanceof is not callable")
            proto = b.js_get(self, "prototype")
            o = a.proto if isinstance(a, JSObject) else None
            while o is not None:
                if o is proto:
                    return True
                o = o.proto
            return False
        if op == "in":
            if not isinstance(b, JSObject):
                self.throw("TypeError", "Cannot use 'in' operator on a primitive")
            return self.to_str(a) in self.own_keys(b) or b.js_get(self, self.to_str(a)) is not UNDEF
        a, b = self.to_num(a), self.to_num(b)
        nan = float("nan")
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            if b == 0:
                return nan if a == 0 or a != a else (float("inf") if (a > 0) == (math.copysign(1, b) > 0) else float("-inf"))
            return a / b
        if op == "%":
            if b == 0 or a != a or b != b or a in (float("inf"), float("-inf")):
                return nan
            r = math.fmod(a, b)
            return int(r) if isinstance(a, int) and isinstance(b, int) else r
        if op == "**":
            try:
                return a ** b
            except (OverflowError, ZeroDivisionError):
                return float("inf")
        if a != a or b != b:
            a, b = 0, 0
        ia, ib = self.to_int(a) & 0xFFFFFFFF, self.to_int(b) & 0xFFFFFFFF
        signed = lambda x: x - (1 << 32) if x & 0x80000000 else x
        if op == "&":
            return signed(ia & ib)
        if op == "|":
            return signed(ia | ib)
        if op == "^":
            return signed(ia ^ ib)
        if op == "<<":
            return signed((ia << (ib & 31)) & 0xFFFFFFFF)
        if op == ">>":
            return signed(ia) >> (ib & 31)
        if op == ">>>":
            return ia >> (ib & 31)
        raise Unsupported("operator %s" % op)

    def e_mem(self, n, s):
        if n[1][0] == "super":
            above = self._home(s).proto
            return UNDEF if above is None else above.js_get(self, self.ev(n[2], s) if n[3] else n[2])
        obj = self.ev(n[1], s)
        if n[4] and (obj is None or obj is UNDEF):
            raise _Short()
        return self.get(obj, self.ev(n[2], s) if n[3] else n[2])

    def e_chain(self, n, s):
        try:
            return self.ev(n[1], s)
        except _Short:
            return UNDEF

    def args(self, nodes, s):
        out = []
        for node in nodes:
            if node[0] == "spread":
                out.extend(self.iterate(self.ev(node[1], s)))
            else:
                out.append(self.ev(node, s))
        return out

    def e_call(self, n, s):
        _, callee, arg_nodes, optional = n
        if callee[0] == "super":
            # super(...): run the parent's constructor on this object, then this class's own fields
            cls = self._home(s).props.get("constructor")
            this = self.e_this(n, s)
            if cls is None or getattr(cls, "parent", None) is None:
                raise Unsupported("super() without a parent class")
            self.init_instance(cls.parent, this, self.args(arg_nodes, s))
            self.init_fields(cls, this)
            return UNDEF
        if callee[0] == "mem" and callee[1][0] == "super":
            this = self.e_this(n, s)
            key = self.ev(callee[2], s) if callee[3] else callee[2]
            f = self.e_mem(callee, s)
            if not is_callable(f):
                self.throw("TypeError", "super.%s is not a function" % self.to_str(key))
            return self.call(f, this, self.args(arg_nodes, s))
        if callee[0] == "mem":
            this = self.ev(callee[1], s)
            if callee[4] and (this is None or this is UNDEF):
                raise _Short()
            key = self.ev(callee[2], s) if callee[3] else callee[2]
            f = self.get(this, key)
            label = self.to_str(key)
        else:
            this = UNDEF
            f = self.ev(callee, s)
            label = callee[1] if callee[0] == "id" else "expression"
        if optional and (f is None or f is UNDEF):
            raise _Short()
        argv = self.args(arg_nodes, s)
        if not is_callable(f):
            self.throw("TypeError", "%s is not a function" % label)
        return self.call(f, this, argv)

    def e_new(self, n, s):
        f = self.ev(n[1], s)
        return self.construct(f, self.args(n[2], s))

    def e_await(self, n, s):
        value = self.ev(n[1], s)
        if isinstance(value, JSPromise):
            promise = value
        else:
            promise = JSPromise(self)
            promise.resolve(value)
        if self.current is not None:
            return self.current.wait_for(promise)
        promise.handled = True
        self.drain()
        if promise.state == "pending":
            raise Unsupported("await outside an async function on a promise that is still pending")
        if promise.state == "rejected":
            raise JSThrow(promise.value)
        return promise.value

    def e_spread(self, n, s):
        raise Unsupported("spread in this position")


# ---------------------------------------------------------------------------
# Built-ins
# ---------------------------------------------------------------------------
def _clamp_slice(I, length, start, end):
    a = 0 if start is UNDEF else I.to_int(start)
    b = length if end is UNDEF else I.to_int(end)
    a = max(length + a, 0) if a < 0 else min(a, length)
    b = max(length + b, 0) if b < 0 else min(b, length)
    return a, max(a, b)


def _string_replace(I, s, a, every):
    pattern, repl = A(a, 0), A(a, 1)

    def sub(m):
        if is_callable(repl):
            groups = [UNDEF if g is None else g for g in m.groups()]
            return I.to_str(I.call(repl, UNDEF, [m.group(0)] + groups + [m.start(), s]))
        text = I.to_str(repl)

        def expand(k):
            token = k.group(1)
            if token == "$":
                return "$"
            if token == "&":
                return m.group(0)
            idx = int(token)
            return (m.group(idx) or "") if idx <= (m.re.groups) else k.group(0)
        return re.sub(r"\$(\$|&|\d{1,2})", expand, text)
    if isinstance(pattern, JSRegExp):
        return pattern.rx.sub(sub, s, count=0 if pattern.glob else 1)
    return re.compile(re.escape(I.to_str(pattern))).sub(sub, s, count=0 if every else 1)


def _string_split(I, s, a):
    sep = A(a, 0)
    limit = None if A(a, 1) is UNDEF else I.to_int(A(a, 1))
    if sep is UNDEF:
        parts = [s]
    elif isinstance(sep, JSRegExp):
        parts = [p for p in sep.rx.split(s) if p is not None]
    elif I.to_str(sep) == "":
        parts = list(s)
    else:
        parts = s.split(I.to_str(sep))
    return JSArray(parts if limit is None else parts[:limit])


def _string_match(I, s, a):
    pattern = A(a, 0)
    if not isinstance(pattern, JSRegExp):
        pattern = JSRegExp(re.escape(I.to_str(pattern)), "")
    if pattern.glob:
        found = [m.group(0) for m in pattern.rx.finditer(s)]
        return JSArray(found) if found else None
    return _match_array(I, pattern.rx.search(s))


def _index_of(I, s, a):
    return s.find(I.to_str(A(a, 0)), max(I.to_int(A(a, 1)), 0))


_STRING = {
    "charAt": lambda I, s, a: s[I.to_int(A(a, 0)):I.to_int(A(a, 0)) + 1] if I.to_int(A(a, 0)) >= 0 else "",
    "charCodeAt": lambda I, s, a: ord(s[I.to_int(A(a, 0))]) if 0 <= I.to_int(A(a, 0)) < len(s) else float("nan"),
    "at": lambda I, s, a: s[I.to_int(A(a, 0))] if -len(s) <= I.to_int(A(a, 0)) < len(s) else UNDEF,
    "includes": lambda I, s, a: I.to_str(A(a, 0)) in s,
    "startsWith": lambda I, s, a: s.startswith(I.to_str(A(a, 0)), I.to_int(A(a, 1))),
    "endsWith": lambda I, s, a: s.endswith(I.to_str(A(a, 0))),
    "indexOf": _index_of,
    "lastIndexOf": lambda I, s, a: s.rfind(I.to_str(A(a, 0))),
    "slice": lambda I, s, a: (lambda r: s[r[0]:r[1]])(_clamp_slice(I, len(s), A(a, 0), A(a, 1))),
    "substring": lambda I, s, a: (lambda x, y: s[min(x, y):max(x, y)])(
        min(max(I.to_int(A(a, 0)), 0), len(s)),
        len(s) if A(a, 1) is UNDEF else min(max(I.to_int(A(a, 1)), 0), len(s))),
    "substr": lambda I, s, a: (lambda st: s[st:len(s) if A(a, 1) is UNDEF else st + max(I.to_int(A(a, 1)), 0)])(
        max(len(s) + I.to_int(A(a, 0)), 0) if I.to_int(A(a, 0)) < 0 else I.to_int(A(a, 0))),
    "toLowerCase": lambda I, s, a: s.lower(),
    "toUpperCase": lambda I, s, a: s.upper(),
    "toLocaleLowerCase": lambda I, s, a: s.lower(),
    "toLocaleUpperCase": lambda I, s, a: s.upper(),
    "trim": lambda I, s, a: s.strip(),
    "trimStart": lambda I, s, a: s.lstrip(),
    "trimEnd": lambda I, s, a: s.rstrip(),
    "split": _string_split,
    "replace": lambda I, s, a: _string_replace(I, s, a, False),
    "replaceAll": lambda I, s, a: _string_replace(I, s, a, True),
    "padStart": lambda I, s, a: s.rjust(I.to_int(A(a, 0)), (I.to_str(A(a, 1, " ")) or " ")[0]),
    "padEnd": lambda I, s, a: s.ljust(I.to_int(A(a, 0)), (I.to_str(A(a, 1, " ")) or " ")[0]),
    "repeat": lambda I, s, a: s * max(I.to_int(A(a, 0)), 0),
    "concat": lambda I, s, a: s + "".join(I.to_str(x) for x in a),
    "match": _string_match,
    "search": lambda I, s, a: (lambda m: m.start() if m else -1)(
        (A(a, 0).rx if isinstance(A(a, 0), JSRegExp) else re.compile(re.escape(I.to_str(A(a, 0))))).search(s)),
    "localeCompare": lambda I, s, a: (s > I.to_str(A(a, 0))) - (s < I.to_str(A(a, 0))),
    "normalize": lambda I, s, a: s,
    "toString": lambda I, s, a: s,
    "valueOf": lambda I, s, a: s,
}


def _string_get(I, s, key):
    if key == "length":
        return len(s)
    if is_num(key) or (isinstance(key, str) and key.isdigit()):
        i = int(key)
        return s[i] if 0 <= i < len(s) else UNDEF
    impl = _STRING.get(key)
    if impl is None:
        return UNDEF
    return Native(lambda this, a: impl(I, s, a), key)


def _group_thousands(text):
    whole, dot, frac = text.partition(".")
    sign = "-" if whole.startswith("-") else ""
    whole = whole.lstrip("-")
    whole = re.sub(r"(?<=\d)(?=(\d{3})+$)", ",", whole)
    return sign + whole + dot + frac


def _to_locale(I, n, a):
    opts = A(a, 1)
    get = lambda k: opts.js_get(I, k) if isinstance(opts, JSObject) else UNDEF
    lo, hi = get("minimumFractionDigits"), get("maximumFractionDigits")
    currency = get("style") == "currency"
    if currency and lo is UNDEF:
        lo = 2
    if lo is not UNDEF or hi is not UNDEF:
        digits = I.to_int(lo if lo is not UNDEF else hi)
        text = "%.*f" % (digits, n)
    else:
        text = I.num_to_str(round(n, 3) if isinstance(n, float) else n)
    text = _group_thousands(text)
    if currency:
        symbol = {"USD": "$", "EUR": "€", "GBP": "£"}.get(I.to_str(get("currency")), "$")
        text = ("-" + symbol + text[1:]) if text.startswith("-") else symbol + text
    return text


def _number_get(I, n, key):
    if key == "toFixed":
        return Native(lambda this, a: "%.*f" % (max(I.to_int(A(a, 0)), 0), n + 0.0) if n == n else "NaN")
    if key == "toString":
        def to_string(this, a):
            radix = 10 if A(a, 0) is UNDEF else I.to_int(A(a, 0))
            if radix == 10 or not float(n).is_integer():
                return I.num_to_str(n)
            digits, value, out = "0123456789abcdefghijklmnopqrstuvwxyz", abs(int(n)), ""
            while True:
                out = digits[value % radix] + out
                value //= radix
                if not value:
                    break
            return ("-" if n < 0 else "") + out
        return Native(to_string)
    if key == "toLocaleString":
        return Native(lambda this, a: _to_locale(I, n, a))
    if key == "valueOf":
        return Native(lambda this, a: n)
    if key == "toPrecision":
        return Native(lambda this, a: "%.*g" % (max(I.to_int(A(a, 0)), 1), n))
    return UNDEF


def _a_splice(I, arr, a):
    items = arr.items
    start = I.to_int(A(a, 0))
    start = max(len(items) + start, 0) if start < 0 else min(start, len(items))
    count = len(items) - start if len(a) < 2 else max(min(I.to_int(a[1]), len(items) - start), 0)
    removed = items[start:start + count]
    items[start:start + count] = list(a[2:])
    return JSArray(removed)


def _a_sort(I, arr, a):
    cmp = A(a, 0)
    if is_callable(cmp):
        def compare(x, y):
            r = I.to_num(I.call(cmp, UNDEF, [x, y]))
            return -1 if r < 0 else (1 if r > 0 else 0)
        arr.items.sort(key=functools.cmp_to_key(compare))
    else:
        arr.items.sort(key=lambda v: (v is UNDEF, I.to_str(v)))
    return arr


def _a_reduce(I, arr, a):
    items = list(arr.items)
    if len(a) > 1:
        acc, start = a[1], 0
    elif items:
        acc, start = items[0], 1
    else:
        I.throw("TypeError", "Reduce of empty array with no initial value")
    for i in range(start, len(items)):
        acc = I.call(a[0], UNDEF, [acc, items[i], i, arr])
    return acc


def _a_flat(I, items, depth):
    out = []
    for item in items:
        if isinstance(item, JSArray) and depth > 0:
            out.extend(_a_flat(I, item.items, depth - 1))
        else:
            out.append(item)
    return out


def _a_index(I, arr, a):
    for i, item in enumerate(arr.items):
        if I.strict_eq(item, A(a, 0)):
            return i
    return -1


def _a_find(I, arr, a, want_index, reverse=False):
    order = range(len(arr.items) - 1, -1, -1) if reverse else range(len(arr.items))
    for i in order:
        if i < len(arr.items) and I.truthy(I.call(a[0], UNDEF, [arr.items[i], i, arr])):
            return i if want_index else arr.items[i]
    return -1 if want_index else UNDEF


def _a_each(I, arr, a):
    for i, item in enumerate(list(arr.items)):
        I.call(a[0], A(a, 1), [item, i, arr])
    return UNDEF


def _a_concat(I, arr, a):
    out = list(arr.items)
    for item in a:
        if isinstance(item, JSArray):
            out.extend(item.items)
        else:
            out.append(item)
    return JSArray(out)


_ARRAY = {
    "push": lambda I, r, a: (r.items.extend(a), len(r.items))[1],
    "pop": lambda I, r, a: r.items.pop() if r.items else UNDEF,
    "shift": lambda I, r, a: r.items.pop(0) if r.items else UNDEF,
    "unshift": lambda I, r, a: (r.items.__setitem__(slice(0, 0), list(a)), len(r.items))[1],
    "slice": lambda I, r, a: (lambda x: JSArray(r.items[x[0]:x[1]]))(_clamp_slice(I, len(r.items), A(a, 0), A(a, 1))),
    "splice": _a_splice,
    "concat": _a_concat,
    "join": lambda I, r, a: ("," if A(a, 0) is UNDEF else I.to_str(a[0])).join(
        "" if x is None or x is UNDEF else I.to_str(x) for x in r.items),
    "reverse": lambda I, r, a: (r.items.reverse(), r)[1],
    "indexOf": _a_index,
    "includes": lambda I, r, a: any(I.strict_eq(x, A(a, 0)) or (x != x and A(a, 0) != A(a, 0)) for x in r.items),
    "find": lambda I, r, a: _a_find(I, r, a, False),
    "findIndex": lambda I, r, a: _a_find(I, r, a, True),
    "findLast": lambda I, r, a: _a_find(I, r, a, False, True),
    "findLastIndex": lambda I, r, a: _a_find(I, r, a, True, True),
    "filter": lambda I, r, a: JSArray([x for i, x in enumerate(list(r.items)) if I.truthy(I.call(a[0], UNDEF, [x, i, r]))]),
    "map": lambda I, r, a: JSArray([I.call(a[0], UNDEF, [x, i, r]) for i, x in enumerate(list(r.items))]),
    "forEach": _a_each,
    "some": lambda I, r, a: any(I.truthy(I.call(a[0], UNDEF, [x, i, r])) for i, x in enumerate(list(r.items))),
    "every": lambda I, r, a: all(I.truthy(I.call(a[0], UNDEF, [x, i, r])) for i, x in enumerate(list(r.items))),
    "reduce": _a_reduce,
    "sort": _a_sort,
    "flat": lambda I, r, a: JSArray(_a_flat(I, r.items, 1 if A(a, 0) is UNDEF else I.to_int(a[0]))),
    "flatMap": lambda I, r, a: JSArray(_a_flat(I, [I.call(a[0], UNDEF, [x, i, r]) for i, x in enumerate(list(r.items))], 1)),
    "fill": lambda I, r, a: (r.items.__setitem__(slice(None), [A(a, 0)] * len(r.items)), r)[1],
    "keys": lambda I, r, a: JSArray(list(range(len(r.items)))),
    "values": lambda I, r, a: JSArray(list(r.items)),
    "entries": lambda I, r, a: JSArray([JSArray([i, x]) for i, x in enumerate(r.items)]),
    "at": lambda I, r, a: r.items[I.to_int(A(a, 0))] if -len(r.items) <= I.to_int(A(a, 0)) < len(r.items) else UNDEF,
    "toString": lambda I, r, a: I.to_str(r),
    "item": lambda I, r, a: r.items[I.to_int(A(a, 0))] if 0 <= I.to_int(A(a, 0)) < len(r.items) else None,
}


class JSDate(JSObject):
    js_class = "Date"
    EPOCH = datetime.datetime(1970, 1, 1)

    def __init__(self, when):
        JSObject.__init__(self)
        self.when = when  # naive UTC datetime, or None for an invalid date

    def ms(self):
        if self.when is None:
            return float("nan")
        delta = self.when - self.EPOCH
        return delta.days * 86400000 + delta.seconds * 1000 + delta.microseconds // 1000

    def iso(self):
        return self.when.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (self.when.microsecond // 1000)

    def js_to_string(self, I):
        return self.when.strftime("%a %b %d %Y %H:%M:%S GMT+0000") if self.when else "Invalid Date"

    def js_get(self, I, key):
        w = self.when
        if key in ("toISOString", "toJSON"):
            def to_iso(this, a):
                if w is None:
                    I.throw("RangeError", "Invalid time value")
                return self.iso()
            return Native(to_iso)
        simple = {
            "getTime": self.ms, "valueOf": self.ms,
            "getFullYear": lambda: w.year, "getMonth": lambda: w.month - 1, "getDate": lambda: w.day,
            "getDay": lambda: (w.weekday() + 1) % 7, "getHours": lambda: w.hour,
            "getMinutes": lambda: w.minute, "getSeconds": lambda: w.second,
            "getMilliseconds": lambda: w.microsecond // 1000, "getTimezoneOffset": lambda: 0,
            "toLocaleDateString": lambda: "%d/%d/%d" % (w.month, w.day, w.year),
            "toLocaleTimeString": lambda: w.strftime("%I:%M:%S %p").lstrip("0"),
            "toLocaleString": lambda: "%d/%d/%d, %s" % (w.month, w.day, w.year, w.strftime("%I:%M:%S %p").lstrip("0")),
            "toDateString": lambda: w.strftime("%a %b %d %Y"),
            "toString": lambda: self.js_to_string(I),
        }
        for utc in ("FullYear", "Month", "Date", "Day", "Hours", "Minutes", "Seconds"):
            simple["getUTC" + utc] = simple["get" + utc]
        if key in simple:
            if w is None and key not in ("getTime", "valueOf", "toString"):
                return Native(lambda this, a: float("nan"))
            return Native(lambda this, a: simple[key]())
        if key.startswith("set"):
            raise Unsupported("Date.%s" % key)
        return JSObject.js_get(self, I, key)


def _parse_date(I, text):
    text = text.strip()
    m = re.fullmatch(r"(\d{4})-(\d\d)(?:-(\d\d))?(?:[T ](\d\d):(\d\d)(?::(\d\d)(?:\.(\d+))?)?)?(Z|[+-]\d\d:?\d\d)?", text)
    if not m:
        return None
    try:
        when = datetime.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3) or 1), int(m.group(4) or 0),
                                 int(m.group(5) or 0), int(m.group(6) or 0),
                                 int(((m.group(7) or "0") + "000000")[:6]))
    except ValueError:
        return None
    zone = m.group(8)
    if zone and zone != "Z":
        minutes = int(zone[1:3]) * 60 + int(zone[-2:])
        when -= datetime.timedelta(minutes=minutes if zone[0] == "+" else -minutes)
    return when


def _json_stringify(I, a):
    value = A(a, 0)
    if value is UNDEF or is_callable(value):
        return UNDEF
    indent = A(a, 2)
    indent = None if indent is UNDEF or indent is None else (indent if isinstance(indent, str) else I.to_int(indent))
    if indent is None:
        return json.dumps(I.to_py(value), separators=(",", ":"), ensure_ascii=False)
    return json.dumps(I.to_py(value), indent=indent, ensure_ascii=False)


def _json_parse(I, a):
    try:
        return I.from_py(json.loads(I.to_str(A(a, 0)), object_pairs_hook=collections.OrderedDict))
    except ValueError as exc:
        I.throw("SyntaxError", "JSON.parse: %s" % exc)


def _parse_int(I, a):
    text = I.to_str(A(a, 0)).strip()
    radix = I.to_int(A(a, 1)) or 10
    m = re.match(r"[+-]?0[xX][\da-fA-F]+", text) if radix in (10, 16) else None
    if m:
        return int(m.group(0), 16)
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"[:radix]
    m = re.match(r"[+-]?[%s]+" % digits, text, re.I)
    return int(m.group(0), radix) if m else float("nan")


def _parse_float(I, a):
    m = re.match(r"[+-]?(\d+\.?\d*([eE][+-]?\d+)?|\.\d+)", I.to_str(A(a, 0)).strip())
    if not m:
        return float("nan")
    value = float(m.group(0))
    return int(value) if value == int(value) and "." not in m.group(0) and "e" not in m.group(0).lower() else value


def _object_assign(I, a):
    target = a[0]
    for src in a[1:]:
        if src is None or src is UNDEF:
            continue
        for key in I.own_keys(src):
            I.set(target, key, I.get(src, key))
    return target


def _from_entries(I, a):
    obj = JSObject()
    for pair in I.iterate(A(a, 0)):
        kv = I.iterate(pair)
        obj.props[I.to_str(kv[0])] = kv[1] if len(kv) > 1 else UNDEF
    return obj


def _array_from(I, a):
    src = A(a, 0)
    if isinstance(src, JSObject) and not isinstance(src, (JSArray, JSMap)) and getattr(src, "js_iterate", None) is None:
        items = [UNDEF] * I.to_int(src.js_get(I, "length"))
        items = [src.js_get(I, str(i)) for i in range(len(items))]
    else:
        items = I.iterate(src)
    fn = A(a, 1)
    if is_callable(fn):
        items = [I.call(fn, UNDEF, [x, i]) for i, x in enumerate(items)]
    return JSArray(items)


def _structured_clone(I, v):
    return I.from_py(json.loads(json.dumps(I.to_py(v))))


def _install_globals(I):
    g = I.globals.vars

    def fn(name, impl, ctor=None):
        native = Native(lambda this, a: impl(a), name, ctor)
        g[name] = native
        return native

    def ns(name, table):
        obj = JSObject()
        for key, value in table.items():
            obj.props[key] = Native(lambda this, a, value=value: value(a), key) if callable(value) else value
        g[name] = obj
        return obj

    g["undefined"] = UNDEF
    g["NaN"] = float("nan")
    g["Infinity"] = float("inf")
    g["window"] = g["globalThis"] = g["self"] = I.window

    # errors
    base = None
    for kind in ("Error", "TypeError", "RangeError", "SyntaxError", "ReferenceError", "DOMException"):
        proto = JSObject(base)
        proto.props["name"] = kind
        I.error_protos[kind] = proto
        if kind == "Error":
            base = proto

        def make(a, kind=kind):
            err = I.make_error(kind, "" if A(a, 0) is UNDEF else I.to_str(a[0]))
            opts = A(a, 1)
            if isinstance(opts, JSObject) and kind != "DOMException" and "cause" in opts.props:
                err.props["cause"] = opts.props["cause"]
            if kind == "DOMException" and A(a, 1) is not UNDEF:
                err.props["name"] = I.to_str(a[1])
            return err
        ctor = fn(kind, make, make)
        ctor.props["prototype"] = proto
        proto.props["constructor"] = ctor

    # console
    def log(level):
        return lambda a: I.logs.append((level, " ".join(I.to_str(x) for x in a))) or UNDEF
    ns("console", {k: log(k) for k in ("log", "info", "warn", "error", "debug", "trace", "table", "group", "groupEnd")})

    ns("JSON", {"stringify": lambda a: _json_stringify(I, a), "parse": lambda a: _json_parse(I, a)})

    def js_round(a):
        x = I.to_num(A(a, 0))
        if x != x or x in (float("inf"), float("-inf")):
            return x
        return int(math.floor(x + 0.5))

    def minmax(pick, empty):
        def run(a):
            nums = [I.to_num(x) for x in a]
            if not nums:
                return empty
            return float("nan") if any(x != x for x in nums) else pick(nums)
        return run

    def guard(f):
        def run(a):
            x = I.to_num(A(a, 0))
            if x != x or x in (float("inf"), float("-inf")):
                return x
            return f(x)
        return run
    rng = __import__("random").Random(7)
    ns("Math", {
        "floor": guard(lambda x: int(math.floor(x))), "ceil": guard(lambda x: int(math.ceil(x))),
        "trunc": guard(lambda x: int(x)), "round": js_round, "abs": guard(abs),
        "sign": guard(lambda x: (x > 0) - (x < 0)), "sqrt": guard(lambda x: math.sqrt(x) if x >= 0 else float("nan")),
        "max": minmax(max, float("-inf")), "min": minmax(min, float("inf")),
        "pow": lambda a: I.binop("**", A(a, 0), A(a, 1)), "random": lambda a: rng.random(),
        "log": guard(lambda x: math.log(x) if x > 0 else float("nan")), "PI": math.pi, "E": math.e,
    })

    obj_ctor = fn("Object", lambda a: A(a, 0) if isinstance(A(a, 0), JSObject) else JSObject(),
                  lambda a: JSObject())
    for key, impl in {
        "keys": lambda a: JSArray(list(I.own_keys(A(a, 0)))),
        "values": lambda a: JSArray([I.get(a[0], k) for k in I.own_keys(a[0])]),
        "entries": lambda a: JSArray([JSArray([k, I.get(a[0], k)]) for k in I.own_keys(a[0])]),
        "assign": lambda a: _object_assign(I, a),
        "fromEntries": lambda a: _from_entries(I, a),
        "freeze": lambda a: A(a, 0), "seal": lambda a: A(a, 0),
        "create": lambda a: JSObject(a[0] if isinstance(A(a, 0), JSObject) else None),
        "getOwnPropertyNames": lambda a: JSArray(list(I.own_keys(A(a, 0)))),
        "hasOwn": lambda a: I.to_str(A(a, 1)) in I.own_keys(A(a, 0)),
    }.items():
        obj_ctor.props[key] = Native(lambda this, a, impl=impl: impl(a), key)

    def array_ctor(a):
        if len(a) == 1 and is_num(a[0]):
            return JSArray([UNDEF] * int(a[0]))
        return JSArray(list(a))
    arr = fn("Array", array_ctor, array_ctor)
    arr.props["isArray"] = Native(lambda this, a: isinstance(A(a, 0), JSArray))
    arr.props["from"] = Native(lambda this, a: _array_from(I, a))
    arr.props["of"] = Native(lambda this, a: JSArray(list(a)))
    arr.inst_check = lambda v: isinstance(v, JSArray)

    fn("String", lambda a: I.to_str(A(a, 0, "")))
    num = fn("Number", lambda a: I.to_num(A(a, 0, 0)))
    num.props["isInteger"] = Native(lambda this, a: is_num(A(a, 0)) and float(a[0]).is_integer())
    num.props["isFinite"] = Native(lambda this, a: is_num(A(a, 0)) and a[0] == a[0] and abs(a[0]) != float("inf"))
    num.props["isNaN"] = Native(lambda this, a: is_num(A(a, 0)) and a[0] != a[0])
    num.props["parseFloat"] = Native(lambda this, a: _parse_float(I, a))
    num.props["parseInt"] = Native(lambda this, a: _parse_int(I, a))
    num.props["MAX_SAFE_INTEGER"] = 9007199254740991
    fn("Boolean", lambda a: I.truthy(A(a, 0)))
    fn("parseInt", lambda a: _parse_int(I, a))
    fn("parseFloat", lambda a: _parse_float(I, a))
    fn("isNaN", lambda a: I.to_num(A(a, 0)) != I.to_num(A(a, 0)))
    fn("isFinite", lambda a: (lambda x: x == x and abs(x) != float("inf"))(I.to_num(A(a, 0))))
    fn("encodeURIComponent", lambda a: urllib.parse.quote(I.to_str(A(a, 0)), safe="!~*'()-_."))
    fn("encodeURI", lambda a: urllib.parse.quote(I.to_str(A(a, 0)), safe="!~*'()-_.;/?:@&=+$,#"))
    fn("decodeURIComponent", lambda a: urllib.parse.unquote(I.to_str(A(a, 0))))
    fn("decodeURI", lambda a: urllib.parse.unquote(I.to_str(A(a, 0))))
    fn("structuredClone", lambda a: _structured_clone(I, A(a, 0)))

    def make_regexp(a):
        src = A(a, 0)
        return JSRegExp(src.source if isinstance(src, JSRegExp) else I.to_str(src), "" if A(a, 1) is UNDEF else I.to_str(a[1]))
    fn("RegExp", make_regexp, make_regexp)

    # dates
    def make_date(a):
        if not a:
            return JSDate(I.now)
        first = a[0]
        if isinstance(first, JSDate):
            return JSDate(first.when)
        if isinstance(first, str):
            return JSDate(_parse_date(I, first))
        if len(a) == 1:
            ms = I.to_num(first)
            return JSDate(None if ms != ms else JSDate.EPOCH + datetime.timedelta(milliseconds=ms))
        parts = [I.to_int(x) for x in a]
        year, month = parts[0], parts[1]
        day = parts[2] if len(parts) > 2 else 1
        clock = (parts[3:6] + [0, 0, 0])[:3]
        try:
            start = datetime.datetime(year + month // 12, month % 12 + 1, 1)
            return JSDate(start + datetime.timedelta(days=day - 1, hours=clock[0], minutes=clock[1], seconds=clock[2]))
        except (ValueError, OverflowError):
            return JSDate(None)
    date = fn("Date", lambda a: JSDate(I.now).js_to_string(I), make_date)
    date.props["now"] = Native(lambda this, a: JSDate(I.now).ms())
    date.props["parse"] = Native(lambda this, a: JSDate(_parse_date(I, I.to_str(A(a, 0)))).ms())
    date.inst_check = lambda v: isinstance(v, JSDate)

    # promises
    def make_promise(a):
        promise = JSPromise(I)
        try:
            I.call(a[0], UNDEF, [Native(lambda this, b: promise.resolve(A(b, 0)) or UNDEF),
                                 Native(lambda this, b: promise.reject(A(b, 0)) or UNDEF)])
        except JSThrow as exc:
            promise.reject(exc.value)
        return promise

    def as_promise(value):
        if isinstance(value, JSPromise):
            return value
        promise = JSPromise(I)
        promise.resolve(value)
        return promise

    def rejected(a):
        promise = JSPromise(I)
        promise.reject(A(a, 0))
        return promise

    def promise_all(a, settled=False):
        items = [as_promise(x) for x in I.iterate(A(a, 0))]
        out = JSPromise(I)
        results = [UNDEF] * len(items)
        left = [len(items)]
        if not items:
            out.resolve(JSArray([]))

        def record(i, value):
            results[i] = value
            left[0] -= 1
            if left[0] == 0:
                out.resolve(JSArray(results))
        for i, item in enumerate(items):
            if settled:
                item.subscribe(lambda v, i=i: record(i, _status(I, "fulfilled", "value", v)),
                               lambda e, i=i: record(i, _status(I, "rejected", "reason", e)))
            else:
                item.subscribe(lambda v, i=i: record(i, v), out.reject)
        return out

    def promise_race(a):
        out = JSPromise(I)
        for item in I.iterate(A(a, 0)):
            as_promise(item).subscribe(out.resolve, out.reject)
        return out
    promise_ctor = fn("Promise", lambda a: I.throw("TypeError", "Promise constructor requires new"), make_promise)
    promise_ctor.props["resolve"] = Native(lambda this, a: as_promise(A(a, 0)))
    promise_ctor.props["reject"] = Native(lambda this, a: rejected(a))
    promise_ctor.props["all"] = Native(lambda this, a: promise_all(a))
    promise_ctor.props["allSettled"] = Native(lambda this, a: promise_all(a, True))
    promise_ctor.props["race"] = Native(lambda this, a: promise_race(a))
    promise_ctor.inst_check = lambda v: isinstance(v, JSPromise)
    I.as_promise = as_promise

    # collections
    def make_map(is_set):
        def build(a):
            m = JSMap(is_set)
            src = A(a, 0)
            if src is not UNDEF and src is not None:
                for item in I.iterate(src):
                    if is_set:
                        m.data[m.k(item)] = (item, item)
                    else:
                        kv = I.iterate(item)
                        m.data[m.k(kv[0])] = (kv[0], kv[1] if len(kv) > 1 else UNDEF)
            return m
        return build
    for name, is_set in (("Map", False), ("WeakMap", False), ("Set", True), ("WeakSet", True)):
        ctor = fn(name, lambda a: I.throw("TypeError", "Constructor requires new"), make_map(is_set))
        ctor.inst_check = lambda v, is_set=is_set: isinstance(v, JSMap) and v.is_set == is_set

    # timers
    def set_timer(a, interval):
        I.timer_seq += 1
        I.timers.append({"id": I.timer_seq, "seq": I.timer_seq, "fn": A(a, 0),
                         "delay": max(I.to_num(A(a, 1, 0)) if A(a, 1) is not UNDEF else 0, 0),
                         "args": list(a[2:]), "interval": interval})
        return I.timer_seq

    def clear_timer(a):
        I.timers[:] = [t for t in I.timers if t["id"] != A(a, 0)]
        return UNDEF
    fn("setTimeout", lambda a: set_timer(a, False))
    fn("setInterval", lambda a: set_timer(a, True))
    fn("clearTimeout", clear_timer)
    fn("clearInterval", clear_timer)
    fn("requestAnimationFrame", lambda a: set_timer([A(a, 0), 0], False))
    fn("cancelAnimationFrame", clear_timer)
    fn("queueMicrotask", lambda a: I.microtasks.append(lambda: I.guarded(a[0], UNDEF, [])) or UNDEF)


def _status(I, status, key, value):
    obj = JSObject()
    obj.props["status"] = status
    obj.props[key] = value
    return obj
# ===========================================================================
# minijs, part 3: a fake DOM (tree, selectors, events, forms, <dialog>) and
# the Page object a check drives: load HTML, run its scripts, click, type.
# ===========================================================================
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
_AUTOCLOSE = {"li": {"li"}, "tr": {"tr", "td", "th"}, "td": {"td", "th"}, "th": {"td", "th"},
              "option": {"option"}, "p": {"p"}, "dt": {"dt", "dd"}, "dd": {"dt", "dd"},
              "tbody": {"thead", "tbody", "tr", "td", "th"}, "thead": {"tbody", "tr", "td", "th"}}
_STRING_ATTRS = {"id": "id", "className": "class", "title": "title", "name": "name", "href": "href",
                 "src": "src", "alt": "alt", "placeholder": "placeholder", "role": "role", "lang": "lang",
                 "htmlFor": "for", "action": "action", "rel": "rel", "target": "target", "slot": "slot",
                 "method": "method", "autocomplete": "autocomplete", "inputMode": "inputmode",
                 "pattern": "pattern", "min": "min", "max": "max", "step": "step", "accessKey": "accesskey",
                 "popover": "popover", "dir": "dir", "colSpan": "colspan", "rowSpan": "rowspan", "maxLength": "maxlength",
                 "minLength": "minlength", "enterKeyHint": "enterkeyhint", "download": "download", "cols": "cols",
                 "wrap": "wrap", "nonce": "nonce", "autocapitalize": "autocapitalize", "popoverTargetAction": "popovertargetaction"}
_BOOL_ATTRS = {"hidden": "hidden", "disabled": "disabled", "required": "required", "readOnly": "readonly",
               "multiple": "multiple", "autofocus": "autofocus", "noValidate": "novalidate",
               "inert": "inert", "open": "open", "selected": "selected", "draggable": "draggable"}
_CONTROLS = ("input", "textarea", "select", "button")


class Node(JSObject):
    js_class = "Node"

    def __init__(self, doc):
        JSObject.__init__(self)
        self.doc = doc
        self.parent = None
        self.kids = []
        self.listeners = {}


class Text(Node):
    js_class = "Text"

    def __init__(self, doc, data):
        Node.__init__(self, doc)
        self.data = data

    def js_get(self, I, key):
        if key in ("textContent", "data", "nodeValue", "wholeText"):
            return self.data
        if key == "nodeType":
            return 3
        if key == "nodeName":
            return "#text"
        if key in ("parentNode", "parentElement"):
            return self.parent
        if key == "remove":
            return Native(lambda this, a: _detach(self) or UNDEF)
        if key == "isConnected":
            return _connected(self)
        return JSObject.js_get(self, I, key)

    def js_set(self, I, key, value):
        if key in ("textContent", "data", "nodeValue"):
            self.data = I.to_str(value)
            _wrote(self.doc, self.data)
        else:
            JSObject.js_set(self, I, key, value)


def _camel(name):
    return re.sub(r"-([a-z])", lambda m: m.group(1).upper(), name)


def _kebab(name):
    return re.sub(r"[A-Z]", lambda m: "-" + m.group(0).lower(), name)


class Style(JSObject):
    js_class = "CSSStyleDeclaration"

    def load(self, text):
        self.props.clear()
        for part in text.split(";"):
            name, colon, value = part.partition(":")
            if colon and name.strip():
                self.props[_camel(name.strip())] = value.strip()

    def text(self):
        return "; ".join("%s: %s" % (_kebab(k), v) for k, v in self.props.items() if v != "")

    def js_get(self, I, key):
        if key == "cssText":
            return self.text()
        if key == "setProperty":
            return Native(lambda this, a: self.props.__setitem__(_camel(I.to_str(a[0])), I.to_str(A(a, 1, ""))) or UNDEF)
        if key == "removeProperty":
            return Native(lambda this, a: self.props.pop(_camel(I.to_str(a[0])), "") or "")
        if key == "getPropertyValue":
            return Native(lambda this, a: self.props.get(_camel(I.to_str(a[0])), ""))
        return self.props.get(_camel(key) if "-" in key else key, "")

    def js_set(self, I, key, value):
        if key == "cssText":
            self.load(I.to_str(value))
        else:
            self.props[_camel(key) if "-" in key else key] = "" if value is None else I.to_str(value)


class ClassList(JSObject):
    js_class = "DOMTokenList"

    def __init__(self, el, attr="class"):
        JSObject.__init__(self)
        self.el, self.attr = el, attr

    def names(self):
        return self.el.attrs.get(self.attr, "").split()

    def store(self, names):
        self.el.attrs[self.attr] = " ".join(names)

    def js_iterate(self, I):
        return self.names()

    def js_get(self, I, key):
        names = self.names()
        if key == "length":
            return len(names)
        if key == "value":
            return " ".join(names)
        if key == "contains":
            return Native(lambda this, a: I.to_str(A(a, 0)) in names)
        if key == "add":
            return Native(lambda this, a: self.store(names + [n for n in map(I.to_str, a) if n not in names]) or UNDEF)
        if key == "remove":
            return Native(lambda this, a: self.store([n for n in names if n not in list(map(I.to_str, a))]) or UNDEF)
        if key == "toggle":
            def toggle(this, a):
                name = I.to_str(a[0])
                want = (name not in names) if A(a, 1) is UNDEF else I.truthy(a[1])
                self.store([n for n in names if n != name] + ([name] if want else []))
                return want
            return Native(toggle)
        if key == "replace":
            return Native(lambda this, a: self.store([I.to_str(a[1]) if n == I.to_str(a[0]) else n for n in names]) or UNDEF)
        if key == "forEach":
            return Native(lambda this, a: [I.call(a[0], UNDEF, [n, i]) for i, n in enumerate(names)] and UNDEF or UNDEF)
        if isinstance(key, str) and key.isdigit():
            return names[int(key)] if int(key) < len(names) else UNDEF
        return JSObject.js_get(self, I, key)


class Dataset(JSObject):
    js_class = "DOMStringMap"

    def __init__(self, el):
        JSObject.__init__(self)
        self.el = el

    def js_get(self, I, key):
        return self.el.attrs.get("data-" + _kebab(I.to_str(key)), UNDEF)

    def js_set(self, I, key, value):
        self.el.attrs["data-" + _kebab(I.to_str(key))] = I.to_str(value)

    def js_delete(self, I, key):
        self.el.attrs.pop("data-" + _kebab(I.to_str(key)), None)

    def js_keys(self, I):
        return [_camel(k[5:]) for k in self.el.attrs if k.startswith("data-")]


class Element(Node):
    js_class = "HTMLElement"

    def __init__(self, doc, tag, attrs=None):
        Node.__init__(self, doc)
        self.tag = tag.lower()
        self.attrs = collections.OrderedDict(attrs or ())
        self.style = Style()
        if "style" in self.attrs:
            self.style.load(self.attrs["style"])
        self.value = None       # the live value of a form control once it has been set
        self.checked = None
        self.modal = False
        self.return_value = ""
        self.prev_focus = None
        self.inline = {}

    def js_to_string(self, I):
        return "[object HTML%sElement]" % self.tag.capitalize()

    def js_get(self, I, key):
        if not isinstance(key, str):
            key = I.to_str(key)
        if key in self.props:
            return self.props[key]
        getter = _EL_GET.get(key)
        if getter is not None:
            return getter(I, self)
        method = _EL_METHODS.get(key)
        if method is not None:
            return Native(lambda this, a: method(I, self, a), key)
        if key in _STRING_ATTRS:
            return self.attrs.get(_STRING_ATTRS[key], "")
        if key in _BOOL_ATTRS:
            return _BOOL_ATTRS[key] in self.attrs
        if key.startswith("on"):
            return None
        if key.startswith("aria") and len(key) > 4 and key[4].isupper():
            return self.attrs.get("aria-" + key[4:].lower(), None)
        if self.tag == "form":
            for control in _controls(self):
                if key in (control.attrs.get("name"), control.attrs.get("id")):
                    return control
        I.unknown_props.add(key)       # maybe a browser feature this engine does not have
        return UNDEF

    def js_set(self, I, key, value):
        if not isinstance(key, str):
            key = I.to_str(key)
        setter = _EL_SET.get(key)
        if setter is not None:
            setter(I, self, value)
        elif key in _STRING_ATTRS:
            self.attrs[_STRING_ATTRS[key]] = I.to_str(value)
        elif key in _BOOL_ATTRS:
            _set_bool(I, self, _BOOL_ATTRS[key], I.truthy(value))
        elif key.startswith("aria") and len(key) > 4 and key[4].isupper():
            if value is None or value is UNDEF:
                self.attrs.pop("aria-" + key[4:].lower(), None)
            else:
                self.attrs["aria-" + key[4:].lower()] = I.to_str(value)
        else:
            self.props[key] = value


def _set_bool(I, el, attr, on):
    if attr == "open" and el.tag == "dialog":
        if on:
            el.attrs["open"] = ""
        else:
            el.attrs.pop("open", None)
            el.modal = False
            if el in el.doc.modals:
                el.doc.modals.remove(el)
        return
    if on:
        el.attrs[attr] = ""
    else:
        el.attrs.pop(attr, None)


# -- tree helpers -----------------------------------------------------------
def _detach(node):
    if node.parent is not None:
        node.parent.kids.remove(node)
        node.parent = None


def _insert(parent, node, index=None):
    if isinstance(node, Element) and node.tag == "#fragment":
        for kid in list(node.kids):
            _insert(parent, kid, index)
            if index is not None:
                index += 1
        return
    if node is parent or _contains(node, parent):
        raise JSThrow(parent.doc.page.I.make_error("DOMException", "The new child element contains the parent."))
    if index is not None and node.parent is parent and parent.kids.index(node) < index:
        index -= 1
    _detach(node)
    if index is None or index >= len(parent.kids):
        parent.kids.append(node)
    else:
        parent.kids.insert(index, node)
    node.parent = parent


def _contains(a, b):
    while b is not None:
        if b is a:
            return True
        b = b.parent
    return False


def _connected(node):
    while node.parent is not None:
        node = node.parent
    return isinstance(node, Document)


def _descendants(node):
    """Elements below node, in document order. What a <template> holds is not part of the page:
    it is reached only by starting from the template (its content) itself."""
    for kid in node.kids:
        if isinstance(kid, Element):
            yield kid
            if kid.tag != "template":
                for sub in _descendants(kid):
                    yield sub


def _text(node):
    if isinstance(node, Text):
        return node.data
    return "".join(_text(k) for k in node.kids)


def _elements(node):
    return [k for k in node.kids if isinstance(k, Element)]


def _sibling(el, step, elements_only=True):
    if el.parent is None:
        return None
    pool = _elements(el.parent) if elements_only else el.parent.kids
    i = pool.index(el) + step
    return pool[i] if 0 <= i < len(pool) else None


def _closest(el, pred):
    while el is not None:
        if isinstance(el, Element) and pred(el):
            return el
        el = el.parent
    return None


def _serialize(node):
    if isinstance(node, Text):
        if node.parent is not None and getattr(node.parent, "tag", "") in ("script", "style"):
            return node.data
        return _html_escape(node.data, quote=False)
    if node.tag.startswith("#"):
        return "".join(_serialize(k) for k in node.kids)
    attrs = dict(node.attrs)
    if node.style.props:
        attrs["style"] = node.style.text()
    head = "<%s%s>" % (node.tag, "".join(' %s="%s"' % (k, _html_escape(v, quote=True)) for k, v in attrs.items()))
    if node.tag in _VOID:
        return head
    return head + "".join(_serialize(k) for k in node.kids) + "</%s>" % node.tag


class _TreeBuilder(HTMLParser):
    def __init__(self, page, root, run_scripts):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.page, self.stack, self.run = page, [root], run_scripts

    def handle_starttag(self, tag, attrs):
        closes = _AUTOCLOSE.get(tag)
        if closes:
            while len(self.stack) > 1 and self.stack[-1].tag in closes:
                self.stack.pop()
        el = Element(self.page.document, tag, [(k, "" if v is None else v) for k, v in attrs])
        _insert(self.stack[-1], el)
        if tag not in _VOID:
            self.stack.append(el)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in _VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                el = self.stack[i]
                del self.stack[i:]
                if tag == "script" and self.run:
                    self.page._script(el)
                return

    def handle_data(self, data):
        _insert(self.stack[-1], Text(self.page.document, data))


def _wrote(doc, text):
    """Keep what the page writes, so a message that is shown and removed again is still seen."""
    text = re.sub(r"\s+", " ", text).strip()
    if text:
        doc.page.written.append(text)


def _set_html(I, el, html):
    for kid in list(el.kids):
        _detach(kid)
    builder = _TreeBuilder(el.doc.page, el, False)
    builder.feed(I.to_str(html))
    builder.close()
    for node in _all_text(el):
        _wrote(el.doc, node.data)


def _all_text(node):
    for kid in node.kids:
        if isinstance(kid, Text):
            yield kid
        elif kid.tag not in ("script", "style"):
            for sub in _all_text(kid):
                yield sub


def _fragment(I, doc, html):
    frag = Element(doc, "#fragment")
    _set_html(I, frag, html)
    return frag


# -- selectors --------------------------------------------------------------
_SEL = re.compile(r"""
    (?P<ws>\s+) | (?P<comb>[>+~]) | (?P<comma>,) |
    (?P<tag>\*|[A-Za-z][\w-]*) | \#(?P<id>[\w-]+) | \.(?P<cls>[\w-]+) |
    \[\s*(?P<attr>[\w:-]+)\s*(?:(?P<op>[~^$*|]?=)\s*(?:"(?P<v1>[^"]*)"|'(?P<v2>[^']*)'|(?P<v3>[^\]\s]+))\s*(?:[iIsS]\s*)?)?\] |
    ::?(?P<pseudo>[\w-]+)(?:\((?P<parg>(?:[^()]|\((?:[^()]|\([^()]*\))*\))*)\))?
""", re.X)


@functools.lru_cache(maxsize=512)
def _parse_selector(sel):
    chains, chain, cur, comb, gap = [], [], [], None, False
    pos, sel = 0, sel.strip()
    if not sel:
        raise Unsupported("empty selector")
    while pos < len(sel):
        m = _SEL.match(sel, pos)
        if not m or m.end() == pos:
            raise Unsupported("selector %r" % sel)
        pos = m.end()
        g = m.groupdict()
        if g["ws"] is not None:
            gap = bool(cur)
        elif g["comb"] is not None:
            if cur:
                chain.append((comb, tuple(cur)))
                cur = []
            comb, gap = g["comb"], False
        elif g["comma"] is not None:
            if cur:
                chain.append((comb, tuple(cur)))
            chains.append(tuple(chain))
            chain, cur, comb, gap = [], [], None, False
        else:
            if gap and cur:
                chain.append((comb, tuple(cur)))
                cur, comb = [], " "
            gap = False
            if g["tag"] is not None:
                cur.append(("tag", g["tag"].lower()))
            elif g["id"] is not None:
                cur.append(("id", g["id"]))
            elif g["cls"] is not None:
                cur.append(("cls", g["cls"]))
            elif g["attr"] is not None:
                value = g["v1"] if g["v1"] is not None else (g["v2"] if g["v2"] is not None else g["v3"])
                cur.append(("attr", g["attr"].lower(), g["op"], value))
            else:
                cur.append(("pseudo", g["pseudo"].lower(), g["parg"]))
    if cur:
        chain.append((comb, tuple(cur)))
    if chain:
        chains.append(tuple(chain))
    return tuple(chains)


def _nth(expr, index):
    expr = expr.strip().lower().replace(" ", "")
    if expr == "odd":
        return index % 2 == 1
    if expr == "even":
        return index % 2 == 0
    m = re.fullmatch(r"([+-]?\d*)n([+-]\d+)?", expr)
    if m:
        a = int(m.group(1) + "1") if m.group(1) in ("", "+", "-") else int(m.group(1))
        b = int(m.group(2) or 0)
        if a == 0:
            return index == b
        return (index - b) % a == 0 and (index - b) // a >= 0
    if re.fullmatch(r"[+-]?\d+", expr):
        return index == int(expr)
    raise Unsupported("selector :nth-child(%s)" % expr)


def _test(el, test, scope):
    kind = test[0]
    if kind == "tag":
        return test[1] == "*" or el.tag == test[1]
    if kind == "id":
        return el.attrs.get("id") == test[1]
    if kind == "cls":
        return test[1] in el.attrs.get("class", "").split()
    if kind == "attr":
        _, name, op, value = test
        if name not in el.attrs:
            if name == "open" and op is None:
                return False
            return False
        have = el.attrs[name]
        if op is None:
            return True
        if op == "=":
            return have == value
        if op == "~=":
            return value in have.split()
        if op == "^=":
            return bool(value) and have.startswith(value)
        if op == "$=":
            return bool(value) and have.endswith(value)
        if op == "*=":
            return bool(value) and value in have
        return have == value or have.startswith(value + "-")
    _, name, arg = test
    if name in ("not", "is", "where", "matches"):
        hit = any(_match_chain(el, c, len(c) - 1, scope) for c in _parse_selector(arg or ""))
        return (not hit) if name == "not" else hit
    if name == "has":
        arg = (arg or "").strip()
        if arg.startswith(">"):
            return any(_matches(k, arg[1:], scope) for k in _elements(el))
        return any(_matches(d, arg, scope) for d in _descendants(el))
    sibs = _elements(el.parent) if el.parent is not None else [el]
    if name == "first-child":
        return sibs[0] is el
    if name == "last-child":
        return sibs[-1] is el
    if name == "only-child":
        return len(sibs) == 1
    if name == "nth-child":
        return _nth(arg or "", sibs.index(el) + 1)
    if name == "nth-last-child":
        return _nth(arg or "", len(sibs) - sibs.index(el))
    same = [x for x in sibs if x.tag == el.tag]
    if name == "first-of-type":
        return same[0] is el
    if name == "last-of-type":
        return same[-1] is el
    if name == "nth-of-type":
        return _nth(arg or "", same.index(el) + 1)
    if name == "checked":
        return _checked(el) if el.tag == "input" else (el.tag == "option" and "selected" in el.attrs)
    if name == "disabled":
        return el.tag in _CONTROLS and "disabled" in el.attrs
    if name == "enabled":
        return el.tag in _CONTROLS and "disabled" not in el.attrs
    if name == "required":
        return "required" in el.attrs
    if name == "empty":
        return not el.kids
    if name == "root":
        return el.tag == "html"
    if name == "scope":
        return el is scope
    if name == "focus" or name == "focus-visible":
        return el.doc.active is el
    if name == "focus-within":
        return _contains(el, el.doc.active) if el.doc.active is not None else False
    if name == "modal":
        return el.modal
    if name == "open":
        return "open" in el.attrs
    if name in ("hover", "active", "visited", "target"):
        return False
    if name in ("link", "any-link"):
        return el.tag == "a" and "href" in el.attrs
    raise Unsupported("selector pseudo-class :%s" % name)


def _match_chain(el, chain, idx, scope):
    comb, compound = chain[idx]
    for test in compound:
        if not _test(el, test, scope):
            return False
    if idx == 0:
        return True
    if comb == " ":
        node = el.parent
        while isinstance(node, Element) and not node.tag.startswith("#doc"):
            if _match_chain(node, chain, idx - 1, scope):
                return True
            node = node.parent
        return False
    if comb == ">":
        node = el.parent
        return isinstance(node, Element) and not node.tag.startswith("#") and _match_chain(node, chain, idx - 1, scope)
    if comb == "+":
        prev = _sibling(el, -1)
        return prev is not None and _match_chain(prev, chain, idx - 1, scope)
    if comb == "~":
        if el.parent is None:
            return False
        sibs = _elements(el.parent)
        return any(_match_chain(x, chain, idx - 1, scope) for x in sibs[:sibs.index(el)])
    raise Unsupported("selector combinator %r" % comb)


def _matches(el, selector, scope=None):
    return any(_match_chain(el, chain, len(chain) - 1, scope) for chain in _parse_selector(selector))


def _query_all(root, selector):
    chains = _parse_selector(selector)
    return [d for d in _descendants(root) if any(_match_chain(d, c, len(c) - 1, root) for c in chains)]


# -- events -----------------------------------------------------------------
class JSEvent(JSObject):
    js_class = "Event"

    def __init__(self, type_, bubbles=False, cancelable=False, **extra):
        JSObject.__init__(self)
        self.type, self.bubbles, self.cancelable = type_, bubbles, cancelable
        self.prevented = self.stopped = self.stopped_now = False
        self.target = self.current = None
        self.props.update(extra)

    def js_get(self, I, key):
        if key == "type":
            return self.type
        if key in ("target", "srcElement"):
            return self.target
        if key == "currentTarget":
            return self.current
        if key in ("bubbles", "cancelable"):
            return getattr(self, key)
        if key == "defaultPrevented":
            return self.prevented
        if key == "isTrusted":
            return True
        if key == "preventDefault":
            return Native(lambda this, a: setattr(self, "prevented", self.cancelable) or UNDEF)
        if key == "stopPropagation":
            return Native(lambda this, a: setattr(self, "stopped", True) or UNDEF)
        if key == "stopImmediatePropagation":
            return Native(lambda this, a: setattr(self, "stopped_now", True) or UNDEF)
        if key == "composedPath":
            return Native(lambda this, a: JSArray(_path(self.target)))
        if key in self.props:
            return self.props[key]
        if key in ("key", "code", "detail", "submitter", "relatedTarget", "data"):
            return UNDEF if key in ("key", "code") else None
        if key in ("ctrlKey", "metaKey", "shiftKey", "altKey", "repeat", "isComposing"):
            return False
        if key in ("timeStamp", "button", "keyCode", "which", "clientX", "clientY"):
            return 0
        return JSObject.js_get(self, I, key)


def _path(target):
    path, node = [], target
    while node is not None:
        path.append(node)
        node = node.parent
    doc = target.doc
    if path[-1] is doc and target is not doc.window_node:
        path.append(doc.window_node)
    return path


def _dispatch(I, target, event):
    """Fire an event along target -> ancestors -> window. True unless prevented."""
    event.target = target
    doc = target.doc
    for depth, node in enumerate(_path(target)):
        event.current = I.window if node is doc.window_node else node
        handlers = []
        name = "on" + event.type
        prop = node.props.get(name) if node is not doc.window_node else I.globals.vars.get(name)
        if is_callable(prop):
            handlers.append((prop, False, False, True))
        elif isinstance(node, Element) and name in node.attrs and name not in node.props:
            source = node.attrs[name]
            if source not in node.inline:
                body = Parser(source).program()
                node.inline[source] = JSFunction(("fn", None, [(("pid", "event"), None, False)], body, False, False, False), I.globals)
            handlers.append((node.inline[source], False, False, True))
        for entry in list(node.listeners.get(event.type, ())):
            handlers.append(entry + (False,))
        for fn, capture, once, attribute in handlers:
            if depth > 0 and not event.bubbles and not capture:
                continue
            if once:
                node.listeners[event.type] = [e for e in node.listeners.get(event.type, []) if e[0] is not fn]
            result = I.guarded(fn, event.current, [event])
            if attribute and result is False:
                event.prevented = event.cancelable
            if event.stopped_now:
                break
        if event.stopped or event.stopped_now:
            break
    event.current = None
    I_page = doc.page
    I_page.events.append((event.type, target))
    return not event.prevented


def _listen(I, node, a):
    kind, fn, opts = I.to_str(A(a, 0)), A(a, 1), A(a, 2)
    if not is_callable(fn):
        if isinstance(fn, JSObject) and is_callable(fn.js_get(I, "handleEvent")):
            raise Unsupported("event listener objects with handleEvent")
        return UNDEF
    capture = opts is True or (isinstance(opts, JSObject) and I.truthy(opts.js_get(I, "capture")))
    once = isinstance(opts, JSObject) and I.truthy(opts.js_get(I, "once"))
    entries = node.listeners.setdefault(kind, [])
    if not any(e[0] is fn and e[1] == capture for e in entries):
        entries.append((fn, capture, once))
    return UNDEF


def _unlisten(I, node, a):
    kind, fn = I.to_str(A(a, 0)), A(a, 1)
    node.listeners[kind] = [e for e in node.listeners.get(kind, []) if e[0] is not fn]
    return UNDEF


def _dispatch_js(I, node, a):
    event = A(a, 0)
    if not isinstance(event, JSEvent):
        I.throw("TypeError", "dispatchEvent needs an Event")
    event.prevented = event.stopped = event.stopped_now = False
    return _dispatch(I, node, event)


# -- form controls, focus, dialogs -----------------------------------------
def _controls(form):
    found = [d for d in _descendants(form) if d.tag in _CONTROLS]
    form_id = form.attrs.get("id")
    if form_id:
        found += [d for d in _descendants(form.doc) if d.tag in _CONTROLS and d.attrs.get("form") == form_id and d not in found]
    return found


def _form_of(el):
    owner = el.attrs.get("form")
    if owner:
        return el.doc.by_id(owner)
    return _closest(el.parent, lambda e: e.tag == "form")


def _options(select):
    return [d for d in _descendants(select) if d.tag == "option"]


def _option_value(option):
    return option.attrs["value"] if "value" in option.attrs else _text(option).strip()


def _value(I, el):
    if el.tag == "input":
        if el.value is not None:
            return el.value
        if el.attrs.get("type", "").lower() in ("checkbox", "radio"):
            return el.attrs.get("value", "on")
        return el.attrs.get("value", "")
    if el.tag == "textarea":
        return el.value if el.value is not None else _text(el)
    if el.tag == "select":
        options = _options(el)
        if el.value is not None:
            return el.value
        chosen = [o for o in options if "selected" in o.attrs] or options[:1]
        return _option_value(chosen[0]) if chosen else ""
    if el.tag == "option":
        return _option_value(el)
    if el.tag in ("button", "data", "param"):
        return el.attrs.get("value", "")
    if el.tag in ("li", "meter", "progress"):
        return I.to_num(el.attrs.get("value", "0"))
    return UNDEF


def _set_value(I, el, value):
    if el.tag in ("input", "textarea", "select"):
        el.value = "" if value is None else I.to_str(value)
    elif el.tag in ("button", "option", "li", "data"):
        el.attrs["value"] = I.to_str(value)
    else:
        el.props["value"] = value


def _checked(el):
    return el.checked if el.checked is not None else "checked" in el.attrs


def _disabled(el):
    if el.tag in _CONTROLS and "disabled" in el.attrs:
        return True
    return _closest(el.parent, lambda e: e.tag == "fieldset" and "disabled" in e.attrs) is not None


def _input_type(el):
    return el.attrs.get("type", "text").lower() if el.tag == "input" else el.tag


def _invalid(I, el):
    if el.tag not in ("input", "textarea", "select") or _disabled(el):
        return False
    kind = _input_type(el)
    if "required" in el.attrs:
        if kind in ("checkbox", "radio"):
            if not _checked(el):
                return True
        elif _value(I, el) == "":
            return True
    value = _value(I, el)
    if isinstance(value, str) and value != "":
        if "minlength" in el.attrs and el.attrs["minlength"].isdigit() and len(value) < int(el.attrs["minlength"]):
            return True
        if kind == "number":
            try:
                number = float(value)
            except ValueError:
                return True
            for bound, bad in (("min", lambda b: number < b), ("max", lambda b: number > b)):
                try:
                    if bound in el.attrs and bad(float(el.attrs[bound])):
                        return True
                except ValueError:
                    pass
        if "pattern" in el.attrs:
            try:
                if not re.fullmatch(el.attrs["pattern"], value):
                    return True
            except re.error:
                pass
    return False


def _form_entries(I, form, submitter=None):
    pairs = []
    for control in _controls(form):
        name = control.attrs.get("name")
        if not name or _disabled(control):
            continue
        kind = _input_type(control)
        if kind in ("checkbox", "radio") and not _checked(control):
            continue
        if kind in ("submit", "button", "reset", "image", "file") or control.tag == "button":
            if control is not submitter:
                continue
        pairs.append((name, I.to_str(_value(I, control))))
    return pairs


def _specificity(selector):
    selector = re.sub(r":(not|is|where|has)\(([^)]*)\)", r" \2 ", selector)
    ids = len(re.findall(r"#[\w-]+", selector))
    classes = len(re.findall(r"\.[\w-]+|\[[^\]]*\]|:(?!:)[\w-]+", selector))
    tags = len(re.findall(r"(?:^|[\s>+~])[a-zA-Z][\w-]*", selector))
    return (ids, classes, tags)


def _style_rules(doc):
    """The page's own style rules that decide whether something is displayed:
    [(specificity, order, selector, {"display"/"visibility": value})], from every <style> element.
    Rules inside @media and the like are left out; a selector the engine cannot match is skipped."""
    texts = tuple(_text(el) for el in _descendants(doc) if el.tag == "style")
    cached = getattr(doc, "_rules_cache", None)
    if cached is not None and cached[0] == texts:
        return cached[1]
    rules, order = [], 0
    for text in texts:
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        depth, start, selector, at_rule = 0, 0, None, 0
        for i, c in enumerate(text):
            if c == "{":
                depth += 1
                head = text[start:i].strip()
                if depth == 1:
                    selector = head
                    if head.startswith("@"):
                        at_rule = 1
                start = i + 1
            elif c == "}":
                if depth == 1 and not at_rule and selector:
                    props = {}
                    for part in text[start:i].split(";"):
                        name, _, value = part.partition(":")
                        name = name.strip().lower()
                        if name in ("display", "visibility"):
                            props[name] = value.replace("!important", "").strip().lower()
                    if props:
                        for one in selector.split(","):
                            order += 1
                            rules.append((_specificity(one), order, one.strip(), props))
                depth = max(depth - 1, 0)
                if depth == 0:
                    at_rule = 0
                start = i + 1
    doc._rules_cache = (texts, rules)
    return rules


def _styled(el, name):
    """The value the page's style rules give this element for display or visibility, or None."""
    best, value = None, None
    for specificity, order, selector, props in _style_rules(el.doc):
        if name not in props:
            continue
        try:
            if not _matches(el, selector):
                continue
        except Unsupported:
            continue
        except Exception:
            continue
        if best is None or (specificity, order) > best:
            best, value = (specificity, order), props[name]
    return value


def _hidden_here(el):
    if el.tag in ("script", "style", "template", "head", "title"):
        return True
    inline_display, inline_visibility = el.style.props.get("display"), el.style.props.get("visibility")
    if inline_display == "none" or inline_visibility == "hidden":
        return True
    if el.tag == "input" and el.attrs.get("type", "").lower() == "hidden":
        return True
    display = inline_display or _styled(el, "display")
    if display == "none" or (not inline_visibility and _styled(el, "visibility") == "hidden"):
        return True
    if el.tag == "dialog" and "open" not in el.attrs:
        return True
    if "popover" in el.attrs and "data-popover-open" not in el.attrs:
        return True
    if "hidden" in el.attrs and not display:      # a rule of the page that sets display wins over [hidden]
        return True
    parent = el.parent
    if isinstance(parent, Element) and parent.tag == "details" and "open" not in parent.attrs and el.tag != "summary":
        return True
    return False


def is_hidden(el):
    """Hidden as far as markup and the page's style rules can tell (hidden attribute, inline style,
    display/visibility rules in <style>, closed <dialog>, closed <details>)."""
    node = el
    while isinstance(node, Element):
        if _hidden_here(node):
            return True
        node = node.parent
    return False


def _focusable(el):
    if not isinstance(el, Element) or not _connected(el) or is_hidden(el) or _disabled(el):
        return False
    if _closest(el, lambda e: "inert" in e.attrs) is not None:
        return False
    if "tabindex" in el.attrs or el.attrs.get("contenteditable", "false") != "false":
        return True
    if el.tag == "a":
        return "href" in el.attrs
    return el.tag in ("button", "input", "select", "textarea", "summary")


def _focus(I, el):
    doc = el.doc
    if doc.active is el:
        return
    old = doc.active
    doc.active = el
    if isinstance(old, Element) and _connected(old):
        _dispatch(I, old, JSEvent("blur", False, False, relatedTarget=el))
        _dispatch(I, old, JSEvent("focusout", True, False, relatedTarget=el))
    if doc.active is el:
        _dispatch(I, el, JSEvent("focus", False, False, relatedTarget=old))
        _dispatch(I, el, JSEvent("focusin", True, False, relatedTarget=old))


def _show_dialog(I, dialog, modal):
    if dialog.tag != "dialog":
        I.throw("TypeError", "showModal is not a function")
    if "open" in dialog.attrs:
        if modal and not dialog.modal:
            raise JSThrow(I.make_error("DOMException", "The dialog is already open as a non-modal dialog."))
        if modal:
            raise JSThrow(I.make_error("DOMException", "The dialog is already open."))
        return UNDEF
    if modal and not _connected(dialog):
        raise JSThrow(I.make_error("DOMException", "The dialog is not in a document."))
    doc = dialog.doc
    dialog.attrs["open"] = ""
    dialog.modal = modal
    dialog.prev_focus = doc.active
    if modal:
        doc.modals.append(dialog)
    doc.page.shown.append((dialog, modal))
    target = None
    for d in _descendants(dialog):
        if "autofocus" in d.attrs and _focusable_in_dialog(d):
            target = d
            break
    if target is None:
        for d in _descendants(dialog):
            if _focusable_in_dialog(d):
                target = d
                break
    if target is not None:
        _focus(I, target)
    elif modal:
        doc.active = dialog
    return UNDEF


def _focusable_in_dialog(el):
    return _focusable(el)


def _close_dialog(I, dialog, value=None):
    if dialog.tag != "dialog" or "open" not in dialog.attrs:
        return UNDEF
    doc = dialog.doc
    del dialog.attrs["open"]
    dialog.modal = False
    if dialog in doc.modals:
        doc.modals.remove(dialog)
    if value is not None:
        dialog.return_value = value
    if _contains(dialog, doc.active):
        back = dialog.prev_focus
        doc.active = back if isinstance(back, Element) and _connected(back) else doc.body()
    _dispatch(I, dialog, JSEvent("close", False, False))
    return UNDEF


def _request_submit(I, form, submitter=None, validate=True):
    if validate and "novalidate" not in form.attrs and not (submitter is not None and "formnovalidate" in submitter.attrs):
        bad = [c for c in _controls(form) if _invalid(I, c)]
        if bad:
            for control in bad:
                _dispatch(I, control, JSEvent("invalid", False, True))
            form.doc.page.blocked_submits.append(form)
            return UNDEF
    event = JSEvent("submit", True, True, submitter=submitter)
    if not _dispatch(I, form, event):
        return UNDEF
    method = (submitter.attrs.get("formmethod") if submitter is not None else None) or form.attrs.get("method", "get")
    if method.lower() == "dialog":
        dialog = _closest(form, lambda e: e.tag == "dialog")
        if dialog is not None:
            _close_dialog(I, dialog, submitter.attrs.get("value", "") if submitter is not None else None)
    else:
        form.doc.page.navigations.append(("submit", form.attrs.get("action", "")))
    return UNDEF


def _reset_form(I, form):
    if not _dispatch(I, form, JSEvent("reset", True, True)):
        return UNDEF
    for control in _controls(form):
        control.value = None
        control.checked = None
    return UNDEF


def _click(I, el):
    """A user's click: the event, then the element's default action."""
    if _disabled(el):
        return UNDEF
    doc = el.doc
    active = _closest(el, lambda e: e.tag in ("button", "input", "a", "label", "summary", "select", "textarea"))
    if active is not None and _disabled(active):
        return UNDEF
    focus_target = _closest(el, _focusable)
    if focus_target is not None:
        _focus(I, focus_target)
    if not _dispatch(I, el, JSEvent("click", True, True, button=0, detail=1)):
        return UNDEF
    if active is None:
        return UNDEF
    kind = active.attrs.get("type", "submit" if active.tag == "button" else "text").lower()
    if active.tag in ("button", "input") and "popovertarget" in active.attrs:
        target = doc.by_id(active.attrs["popovertarget"])
        if target is not None and "popover" in target.attrs:
            action = active.attrs.get("popovertargetaction", "toggle").lower()
            is_open = "data-popover-open" in target.attrs
            want = {"show": True, "hide": False}.get(action, not is_open)
            if want != is_open:
                _popover(I, target, want)
        return UNDEF
    if active.tag == "button" and "commandfor" in active.attrs:
        target = doc.by_id(active.attrs["commandfor"])
        command = active.attrs.get("command", "").lower()
        if target is not None and target.tag == "dialog":
            if command == "show-modal":
                if "open" not in target.attrs:
                    _show_dialog(I, target, True)
            elif command in ("close", "request-close"):
                _close_dialog(I, target, active.attrs.get("value"))
        return UNDEF
    if active.tag == "input" and kind in ("checkbox", "radio"):
        active.checked = True if kind == "radio" else not _checked(active)
        _dispatch(I, active, JSEvent("input", True, False))
        _dispatch(I, active, JSEvent("change", True, False))
    elif (active.tag == "button" and kind == "submit") or (active.tag == "input" and kind in ("submit", "image")):
        form = _form_of(active)
        if form is not None:
            _request_submit(I, form, active)
    elif active.tag in ("button", "input") and kind == "reset":
        form = _form_of(active)
        if form is not None:
            _reset_form(I, form)
    elif active.tag == "a" and "href" in active.attrs:
        doc.page.navigations.append(("link", active.attrs["href"]))
    elif active.tag == "summary" and isinstance(active.parent, Element) and active.parent.tag == "details":
        details = active.parent
        if "open" in details.attrs:
            del details.attrs["open"]
        else:
            details.attrs["open"] = ""
        _dispatch(I, details, JSEvent("toggle", False, False))
    elif active.tag == "label":
        control = doc.by_id(active.attrs["for"]) if "for" in active.attrs else next(
            (d for d in _descendants(active) if d.tag in _CONTROLS), None)
        if control is not None and control is not el and _focusable(control):
            _focus(I, control)
    return UNDEF


# -- element properties and methods ----------------------------------------
def _named_list(I, items):
    arr = JSArray(list(items))
    for item in items:
        for attr in ("id", "name"):
            if item.attrs.get(attr):
                arr.props.setdefault(item.attrs[attr], item)
    return arr


def _validity(I, el):
    obj = JSObject()
    obj.props["valid"] = not _invalid(I, el)
    obj.props["valueMissing"] = "required" in el.attrs and _value(I, el) == ""
    return obj


def _class_list(el):
    if "\0classList" not in el.inline:
        el.inline["\0classList"] = ClassList(el)
    return el.inline["\0classList"]


def _dataset(el):
    if "\0dataset" not in el.inline:
        el.inline["\0dataset"] = Dataset(el)
    return el.inline["\0dataset"]


def _attributes(el):
    out = []
    for name, value in el.attrs.items():
        attr = JSObject()
        attr.props["name"], attr.props["value"] = name, value
        out.append(attr)
    return JSArray(out)


_EL_GET = {
    "tagName": lambda I, e: e.tag.upper(),
    "nodeName": lambda I, e: e.tag.upper(),
    "localName": lambda I, e: e.tag,
    "nodeType": lambda I, e: 11 if e.tag == "#fragment" else 1,
    "type": lambda I, e: e.attrs.get("type", "submit" if e.tag == "button" else ("text" if e.tag == "input" else "")).lower(),
    "method": lambda I, e: e.attrs.get("method", "get").lower(),
    "value": _value,
    "defaultValue": lambda I, e: e.attrs.get("value", ""),
    "checked": lambda I, e: _checked(e),
    "textContent": lambda I, e: _text(e),
    "innerText": lambda I, e: _text(e),
    "innerHTML": lambda I, e: "".join(_serialize(k) for k in e.kids),
    "outerHTML": lambda I, e: _serialize(e),
    "children": lambda I, e: _named_list(I, _elements(e)),
    "childNodes": lambda I, e: JSArray(list(e.kids)),
    "childElementCount": lambda I, e: len(_elements(e)),
    "firstElementChild": lambda I, e: (_elements(e) or [None])[0],
    "lastElementChild": lambda I, e: (_elements(e) or [None])[-1],
    "firstChild": lambda I, e: e.kids[0] if e.kids else None,
    "lastChild": lambda I, e: e.kids[-1] if e.kids else None,
    "nextElementSibling": lambda I, e: _sibling(e, 1),
    "previousElementSibling": lambda I, e: _sibling(e, -1),
    "nextSibling": lambda I, e: _sibling(e, 1, False),
    "previousSibling": lambda I, e: _sibling(e, -1, False),
    "parentNode": lambda I, e: e.parent,
    "parentElement": lambda I, e: e.parent if isinstance(e.parent, Element) and not e.parent.tag.startswith("#") else None,
    "isConnected": lambda I, e: _connected(e),
    "rows": lambda I, e: _named_list(I, _rows_of(e)) if e.tag in ("table", "tbody", "thead", "tfoot") else (e.attrs.get("rows") or 2),
    "cells": lambda I, e: _named_list(I, [k for k in e.kids if isinstance(k, Element) and k.tag in ("td", "th")]),
    "tBodies": lambda I, e: _named_list(I, [k for k in e.kids if isinstance(k, Element) and k.tag == "tbody"]),
    "nodeValue": lambda I, e: None,
    "popoverTargetElement": lambda I, e: e.doc.by_id(e.attrs.get("popovertarget", "")),
    "classList": lambda I, e: _class_list(e),
    "dataset": lambda I, e: _dataset(e),
    "style": lambda I, e: e.style,
    "ownerDocument": lambda I, e: e.doc,
    "returnValue": lambda I, e: e.return_value,
    "form": lambda I, e: _form_of(e),
    "elements": lambda I, e: _named_list(I, _controls(e)),
    "length": lambda I, e: len(_controls(e)) if e.tag == "form" else (len(_options(e)) if e.tag == "select" else UNDEF),
    "options": lambda I, e: JSArray(_options(e)),
    "selectedIndex": lambda I, e: next((i for i, o in enumerate(_options(e)) if _option_value(o) == _value(I, e)), -1),
    "validity": _validity,
    "validationMessage": lambda I, e: "Please fill out this field." if _invalid(I, e) else "",
    "willValidate": lambda I, e: e.tag in ("input", "textarea", "select") and not _disabled(e),
    "tabIndex": lambda I, e: int(e.attrs["tabindex"]) if re.fullmatch(r"-?\d+", e.attrs.get("tabindex", "")) else (
        0 if e.tag in ("a", "button", "input", "select", "textarea") else -1),
    "offsetParent": lambda I, e: None if is_hidden(e) else e.parent,
    "offsetWidth": lambda I, e: 0 if is_hidden(e) else 100,
    "offsetHeight": lambda I, e: 0 if is_hidden(e) else 20,
    "clientWidth": lambda I, e: 0 if is_hidden(e) else 100,
    "clientHeight": lambda I, e: 0 if is_hidden(e) else 20,
    "scrollTop": lambda I, e: 0,
    "scrollHeight": lambda I, e: 0,
    "content": lambda I, e: e,
    "attributes": lambda I, e: _attributes(e),
    "shadowRoot": lambda I, e: None,
    "labels": lambda I, e: JSArray([d for d in _descendants(e.doc) if d.tag == "label" and (
        ("id" in e.attrs and d.attrs.get("for") == e.attrs["id"]) or _contains(d, e))]),
}


def _set_text(I, e, value):
    for kid in list(e.kids):
        _detach(kid)
    text = "" if value is None else I.to_str(value)
    if text:
        _insert(e, Text(e.doc, text))
        _wrote(e.doc, text)


def _set_outer(I, e, value):
    parent = e.parent
    if parent is None:
        return
    index = parent.kids.index(e)
    _detach(e)
    _insert(parent, _fragment(I, e.doc, value), index)


def _set_style(I, e, value):
    e.style.load(I.to_str(value))


_EL_SET = {
    "value": _set_value,
    "checked": lambda I, e, v: setattr(e, "checked", I.truthy(v)),
    "textContent": _set_text,
    "innerText": _set_text,
    "innerHTML": lambda I, e, v: _set_html(I, e, v),
    "outerHTML": _set_outer,
    "style": _set_style,
    "returnValue": lambda I, e, v: setattr(e, "return_value", I.to_str(v)),
    "type": lambda I, e, v: e.attrs.__setitem__("type", I.to_str(v)),
    "tabIndex": lambda I, e, v: e.attrs.__setitem__("tabindex", I.to_str(v)),
    "selectedIndex": lambda I, e, v: setattr(e, "value", _option_value(_options(e)[I.to_int(v)]) if 0 <= I.to_int(v) < len(_options(e)) else ""),
    "scrollTop": lambda I, e, v: None,
    "defaultValue": lambda I, e, v: e.attrs.__setitem__("value", I.to_str(v)),
}


def _node_arg(I, e, value):
    if isinstance(value, Node):
        return value
    _wrote(e.doc, I.to_str(value))
    return Text(e.doc, I.to_str(value))


def _m_set_attribute(I, e, a):
    name, value = I.to_str(a[0]).lower(), I.to_str(A(a, 1, ""))
    e.attrs[name] = value
    if name == "style":
        e.style.load(value)
    if name == "value" and e.tag == "input" and e.value is None:
        pass
    return UNDEF


def _m_remove_attribute(I, e, a):
    name = I.to_str(a[0]).lower()
    if name == "open" and e.tag == "dialog":
        _set_bool(I, e, "open", False)
    e.attrs.pop(name, None)
    if name == "style":
        e.style.props.clear()
    return UNDEF


def _m_toggle_attribute(I, e, a):
    name = I.to_str(a[0]).lower()
    want = (name not in e.attrs) if A(a, 1) is UNDEF else I.truthy(a[1])
    _set_bool(I, e, name, want)
    return want


def _m_append(I, e, a, front=False):
    for offset, item in enumerate(a):
        _insert(e, _node_arg(I, e, item), offset if front else None)
    return UNDEF


def _m_append_child(I, e, a):
    if not isinstance(A(a, 0), Node):
        I.throw("TypeError", "appendChild needs a Node")
    _insert(e, a[0])
    return a[0]


def _m_insert_before(I, e, a):
    ref = A(a, 1)
    if not isinstance(ref, Node) or ref.parent is not e:
        _insert(e, a[0])
    else:
        _insert(e, a[0], e.kids.index(ref))
    return a[0]


def _popover(I, el, show):
    if show:
        el.attrs["data-popover-open"] = ""
    else:
        el.attrs.pop("data-popover-open", None)
    event = JSEvent("toggle", False, False)
    event.props["newState"], event.props["oldState"] = ("open", "closed") if show else ("closed", "open")
    _dispatch(I, el, event)
    return UNDEF


def _rows_of(el):
    return [d for d in _descendants(el) if isinstance(d, Element) and d.tag == "tr"]


def _m_insert_into(I, e, tag, a):
    new = Element(e.doc, tag)
    holder = e
    if tag == "tr" and e.tag == "table":
        holder = next((k for k in e.kids if isinstance(k, Element) and k.tag == "tbody"), None)
        if holder is None:
            holder = Element(e.doc, "tbody")
            _insert(e, holder)
    index = A(a, 0, -1)
    same = [k for k in holder.kids if isinstance(k, Element) and k.tag in ((tag,) if tag == "tr" else ("td", "th"))]
    index = int(I.to_num(index)) if index is not UNDEF else -1
    if index < 0 or index >= len(same):
        _insert(holder, new)
    else:
        _insert(holder, new, holder.kids.index(same[index]))
    return new


def _m_delete_row(I, e, a):
    rows = _rows_of(e)
    index = int(I.to_num(A(a, 0, -1)))
    if rows and -len(rows) <= index < len(rows):
        _after_removal(I, rows[index])
        _detach(rows[index])
    return UNDEF


def _m_replace_child(I, e, a):
    new, old = A(a, 0), A(a, 1)
    if not isinstance(old, Node) or old.parent is not e:
        raise JSThrow(I.make_error("DOMException", "The node to be replaced is not a child of this node."))
    _insert(e, new, e.kids.index(old))
    _after_removal(I, old)
    _detach(old)
    return old


def _m_remove_child(I, e, a):
    child = A(a, 0)
    if not isinstance(child, Node) or child.parent is not e:
        raise JSThrow(I.make_error("DOMException", "The node to be removed is not a child of this node."))
    _after_removal(I, child)
    _detach(child)
    return child


def _after_removal(I, node):
    doc = node.doc
    if isinstance(doc.active, Node) and _contains(node, doc.active):
        doc.active = doc.body()
    if isinstance(node, Element):
        for d in [node] + list(_descendants(node)):
            if d in doc.modals:
                doc.modals.remove(d)


def _m_remove(I, e, a):
    _after_removal(I, e)
    _detach(e)
    return UNDEF


def _m_replace_children(I, e, a):
    for kid in list(e.kids):
        _detach(kid)
    return _m_append(I, e, a)


def _m_replace_with(I, e, a):
    parent = e.parent
    if parent is None:
        return UNDEF
    index = parent.kids.index(e)
    _detach(e)
    for offset, item in enumerate(a):
        _insert(parent, _node_arg(I, e, item), index + offset)
    return UNDEF


def _adjacent(I, e, where, node):
    where = I.to_str(where).lower()
    if where == "beforeend":
        _insert(e, node)
    elif where == "afterbegin":
        _insert(e, node, 0)
    elif e.parent is not None and where == "beforebegin":
        _insert(e.parent, node, e.parent.kids.index(e))
    elif e.parent is not None and where == "afterend":
        _insert(e.parent, node, e.parent.kids.index(e) + 1)
    return UNDEF


def _m_before_after(I, e, a, after):
    if e.parent is None:
        return UNDEF
    for item in a:
        index = e.parent.kids.index(e) + (1 if after else 0)
        _insert(e.parent, _node_arg(I, e, item), index)
        if after:
            e = e.parent.kids[index]
    return UNDEF


def _clone(node, deep):
    if isinstance(node, Text):
        return Text(node.doc, node.data)
    copy = Element(node.doc, node.tag, list(node.attrs.items()))
    copy.style.props.update(node.style.props)
    copy.value, copy.checked = node.value, node.checked
    if deep:
        for kid in node.kids:
            _insert(copy, _clone(kid, True))
    return copy


def _m_clone(I, e, a):
    copy = _clone(e, I.truthy(A(a, 0)))
    if e.tag == "template":
        copy.tag = "#fragment" if I.truthy(A(a, 0)) else "template"
    return copy


def _m_closest(I, e, a):
    selector = I.to_str(a[0])
    return _closest(e, lambda x: not x.tag.startswith("#") and _matches(x, selector))


def _m_check_validity(I, e, a):
    controls = _controls(e) if e.tag == "form" else [e]
    bad = [c for c in controls if _invalid(I, c)]
    for control in bad:
        _dispatch(I, control, JSEvent("invalid", False, True))
    return not bad


def _m_submit_button(I, e, a):
    submitter = A(a, 0)
    return _request_submit(I, e, submitter if isinstance(submitter, Element) else None)


def _m_focus(I, e, a):
    if _focusable(e):
        _focus(I, e)
    return UNDEF


def _m_blur(I, e, a):
    if e.doc.active is e:
        _focus(I, e.doc.body())
    return UNDEF


def _rect(I, e, a):
    return I.from_py({"top": 0, "left": 0, "right": 100, "bottom": 20, "width": 0 if is_hidden(e) else 100,
                      "height": 0 if is_hidden(e) else 20, "x": 0, "y": 0})


_EL_METHODS = {
    "getAttribute": lambda I, e, a: e.attrs.get(I.to_str(a[0]).lower(), None),
    "setAttribute": _m_set_attribute,
    "removeAttribute": _m_remove_attribute,
    "hasAttribute": lambda I, e, a: I.to_str(a[0]).lower() in e.attrs,
    "toggleAttribute": _m_toggle_attribute,
    "getAttributeNames": lambda I, e, a: JSArray(list(e.attrs.keys())),
    "appendChild": _m_append_child,
    "append": _m_append,
    "prepend": lambda I, e, a: _m_append(I, e, a, True),
    "removeChild": _m_remove_child,
    "remove": _m_remove,
    "insertBefore": _m_insert_before,
    "replaceChildren": _m_replace_children,
    "replaceWith": _m_replace_with,
    "before": lambda I, e, a: _m_before_after(I, e, a, False),
    "after": lambda I, e, a: _m_before_after(I, e, a, True),
    "insertAdjacentHTML": lambda I, e, a: _adjacent(I, e, a[0], _fragment(I, e.doc, a[1])),
    "insertAdjacentElement": lambda I, e, a: _adjacent(I, e, a[0], a[1]),
    "insertAdjacentText": lambda I, e, a: _adjacent(I, e, a[0], _node_arg(I, e, I.to_str(a[1]))),
    "querySelector": lambda I, e, a: (_query_all(e, I.to_str(a[0])) or [None])[0],
    "querySelectorAll": lambda I, e, a: JSArray(_query_all(e, I.to_str(a[0]))),
    "getElementsByTagName": lambda I, e, a: JSArray([d for d in _descendants(e) if I.to_str(a[0]) in ("*", d.tag)]),
    "getElementsByClassName": lambda I, e, a: JSArray([d for d in _descendants(e) if set(I.to_str(a[0]).split()) <= set(d.attrs.get("class", "").split())]),
    "getElementById": lambda I, e, a: next((d for d in _descendants(e) if d.attrs.get("id") == I.to_str(a[0])), None),
    "closest": _m_closest,
    "matches": lambda I, e, a: _matches(e, I.to_str(a[0])),
    "contains": lambda I, e, a: isinstance(A(a, 0), Node) and _contains(e, a[0]),
    "hasChildNodes": lambda I, e, a: bool(e.kids),
    "addEventListener": _listen,
    "removeEventListener": _unlisten,
    "dispatchEvent": _dispatch_js,
    "click": lambda I, e, a: _click(I, e),
    "focus": _m_focus,
    "blur": _m_blur,
    "cloneNode": _m_clone,
    "showModal": lambda I, e, a: _show_dialog(I, e, True),
    "show": lambda I, e, a: _show_dialog(I, e, False),
    "close": lambda I, e, a: _close_dialog(I, e, None if A(a, 0) is UNDEF else I.to_str(a[0])),
    "requestClose": lambda I, e, a: _close_dialog(I, e, None if A(a, 0) is UNDEF else I.to_str(a[0]))
    if _dispatch(I, e, JSEvent("cancel", False, True)) else UNDEF,
    "reset": lambda I, e, a: _reset_form(I, e),
    "submit": lambda I, e, a: e.doc.page.navigations.append(("submit", e.attrs.get("action", ""))) or UNDEF,
    "requestSubmit": _m_submit_button,
    "checkValidity": _m_check_validity,
    "reportValidity": _m_check_validity,
    "setCustomValidity": lambda I, e, a: UNDEF,
    "select": lambda I, e, a: UNDEF,
    "setSelectionRange": lambda I, e, a: UNDEF,
    "scrollIntoView": lambda I, e, a: UNDEF,
    "scrollTo": lambda I, e, a: UNDEF,
    "getBoundingClientRect": _rect,
    "animate": lambda I, e, a: I.from_py({"finished": None}),
    "showPopover": lambda I, e, a: _popover(I, e, True),
    "hidePopover": lambda I, e, a: _popover(I, e, False),
    "togglePopover": lambda I, e, a: _popover(I, e, I.truthy(a[0]) if a and a[0] is not UNDEF else "data-popover-open" not in e.attrs),
    "replaceChild": _m_replace_child,
    "insertRow": lambda I, e, a: _m_insert_into(I, e, "tr", a),
    "insertCell": lambda I, e, a: _m_insert_into(I, e, "td", a),
    "deleteRow": lambda I, e, a: _m_delete_row(I, e, a),
    "checkVisibility": lambda I, e, a: _connected(e) and not is_hidden(e),
    "isSameNode": lambda I, e, a: A(a, 0) is e,
    "hasAttributes": lambda I, e, a: bool(e.attrs),
    "getRootNode": lambda I, e, a: e.doc,
    "scroll": lambda I, e, a: UNDEF,
    "scrollBy": lambda I, e, a: UNDEF,
    "scrollIntoViewIfNeeded": lambda I, e, a: UNDEF,
}


class Document(Element):
    js_class = "HTMLDocument"

    def __init__(self, page):
        self.page = page
        Element.__init__(self, self, "#document")
        self.window_node = Element(self, "#window")
        self.active = None
        self.modals = []
        self.ready = "loading"

    def by_id(self, ident):
        for d in _descendants(self):
            if d.attrs.get("id") == ident:
                return d
        return None

    def first(self, tag):
        for d in _descendants(self):
            if d.tag == tag:
                return d
        return None

    def body(self):
        return self.first("body") or self.first("html") or self

    def js_get(self, I, key):
        if key == "body":
            return self.first("body")
        if key == "head":
            return self.first("head")
        if key == "documentElement":
            return self.first("html")
        if key == "activeElement":
            return self.active if self.active is not None else self.first("body")
        if key == "readyState":
            return self.ready
        if key == "title":
            title = self.first("title")
            return _text(title) if title is not None else ""
        if key in ("location", "defaultView"):
            return I.globals.vars["location"] if key == "location" else I.window
        if key == "cookie":
            return ""
        if key == "hidden":
            return False
        if key == "visibilityState":
            return "visible"
        if key == "nodeType":
            return 9
        if key == "forms":
            return _named_list(I, [d for d in _descendants(self) if d.tag == "form"])
        if key == "createElement":
            return Native(lambda this, a: Element(self, I.to_str(a[0])))
        if key == "createTextNode":
            return Native(lambda this, a: _node_arg(I, self, I.to_str(A(a, 0, ""))))
        if key == "createDocumentFragment":
            return Native(lambda this, a: Element(self, "#fragment"))
        if key == "createComment":
            return Native(lambda this, a: Text(self, ""))
        if key == "hasFocus":
            return Native(lambda this, a: True)
        if key == "getElementsByName":
            return Native(lambda this, a: JSArray([d for d in _descendants(self) if d.attrs.get("name") == I.to_str(a[0])]))
        if key in ("parentNode", "parentElement", "ownerDocument"):
            return None
        if key in ("write", "writeln", "execCommand", "createRange", "getSelection", "createTreeWalker"):
            raise Unsupported("document.%s" % key)
        return Element.js_get(self, I, key)

    def js_set(self, I, key, value):
        if key == "title":
            title = self.first("title")
            if title is None:
                title = Element(self, "title")
                _insert(self.first("head") or self.first("html") or self, title)
            _set_text(I, title, value)
        else:
            self.props[key] = value


# -- other host objects -----------------------------------------------------
class FormData(JSObject):
    js_class = "FormData"

    def __init__(self, pairs):
        JSObject.__init__(self)
        self.pairs = list(pairs)

    def js_iterate(self, I):
        return [JSArray([k, v]) for k, v in self.pairs]

    def js_get(self, I, key):
        pairs = self.pairs
        s = I.to_str
        table = {
            "get": lambda a: next((v for k, v in pairs if k == s(a[0])), None),
            "getAll": lambda a: JSArray([v for k, v in pairs if k == s(a[0])]),
            "has": lambda a: any(k == s(a[0]) for k, _ in pairs),
            "append": lambda a: pairs.append((s(a[0]), s(A(a, 1)))) or UNDEF,
            "delete": lambda a: pairs.__setitem__(slice(None), [p for p in pairs if p[0] != s(a[0])]) or UNDEF,
            "entries": lambda a: JSArray(self.js_iterate(I)),
            "keys": lambda a: JSArray([k for k, _ in pairs]),
            "values": lambda a: JSArray([v for _, v in pairs]),
            "forEach": lambda a: [I.call(a[0], UNDEF, [v, k, self]) for k, v in list(pairs)] and UNDEF or UNDEF,
            "toString": lambda a: urllib.parse.urlencode(pairs),
        }
        if key == "set":
            def put(this, a):
                name = s(a[0])
                pairs[:] = [p for p in pairs if p[0] != name] + [(name, s(A(a, 1)))]
                return UNDEF
            return Native(put)
        if key == "size":
            return len(pairs)
        if key in table:
            return Native(lambda this, a: table[key](a))
        return JSObject.js_get(self, I, key)

    def js_to_string(self, I):
        return urllib.parse.urlencode(self.pairs) if self.js_class == "URLSearchParams" else "[object FormData]"


class Response(JSObject):
    js_class = "Response"

    def __init__(self, page, status, payload, url):
        JSObject.__init__(self)
        self.page, self.status, self.payload, self.url = page, status, payload, url

    def body_text(self):
        if self.payload is None:
            return ""
        if isinstance(self.payload, str):
            return self.payload
        return json.dumps(self.payload)

    def js_get(self, I, key):
        if key == "status":
            return self.status
        if key == "ok":
            return 200 <= self.status < 300
        if key == "statusText":
            return {200: "OK", 201: "Created", 204: "No Content", 400: "Bad Request", 404: "Not Found",
                    409: "Conflict", 500: "Internal Server Error"}.get(self.status, "")
        if key == "url":
            return self.url
        if key in ("redirected", "bodyUsed"):
            return False
        if key == "type":
            return "basic"
        if key == "headers":
            headers = JSObject()
            kind = "text/plain" if isinstance(self.payload, str) else "application/json"
            values = {"content-type": kind, "content-length": str(len(self.body_text()))}
            if self.payload is None:
                values.pop("content-type")
            headers.props["get"] = Native(lambda this, a: values.get(I.to_str(a[0]).lower(), None))
            headers.props["has"] = Native(lambda this, a: I.to_str(a[0]).lower() in values)
            return headers
        if key == "text":
            return Native(lambda this, a: I.as_promise(self.body_text()))
        if key == "json":
            def parse(this, a):
                promise = JSPromise(I)
                try:
                    promise.resolve(I.from_py(json.loads(self.body_text(), object_pairs_hook=collections.OrderedDict)))
                except ValueError:
                    promise.reject(I.make_error("SyntaxError", "Unexpected end of JSON input"))
                return promise
            return Native(parse)
        if key == "clone":
            return Native(lambda this, a: Response(self.page, self.status, self.payload, self.url))
        if key in ("blob", "arrayBuffer", "formData", "body"):
            raise Unsupported("Response.%s" % key)
        return JSObject.js_get(self, I, key)


class NetworkDown(Exception):
    """Raised by a check's fetch handler to make the request fail like a dropped connection."""


class Page(object):
    """Loads an HTML page, runs its scripts as a browser would, and lets a check drive it."""

    def __init__(self, html, fetch, base_dir=None, confirm=None, prompt=None):
        self.I = I = Interp()
        self.fetch_handler = fetch
        self.base_dir = base_dir
        self.confirm_answer = confirm or (lambda message: True)
        self.prompt_answer = prompt or (lambda message, default: None)
        self.requests = []      # every fetch: {"method", "url", "headers", "body"}
        self.dialogs = []       # ("alert" | "confirm" | "prompt", message)
        self.navigations = []
        self.blocked_submits = []
        self.shown = []         # (dialog element, modal?) for each show()/showModal()
        self.written = []       # every text the scripts put on the page, in order
        self.events = []
        self.deferred = []
        self.document = Document(self)
        _install_dom(self)
        builder = _TreeBuilder(self, self.document, True)
        builder.feed(html)
        builder.close()
        for src in self.deferred:
            I.run_script(src)
        self.document.ready = "interactive"
        _dispatch(I, self.document, JSEvent("DOMContentLoaded", True, False))
        self.document.ready = "complete"
        _dispatch(I, self.document.window_node, JSEvent("load", False, False))
        self.settle()

    @property
    def errors(self):
        return self.I.errors

    def _script(self, el):
        kind = el.attrs.get("type", "").lower()
        if kind not in ("", "text/javascript", "application/javascript", "module"):
            return
        if "src" in el.attrs:
            src = el.attrs["src"].split("?")[0]
            if re.match(r"[a-z]+:|//", src) or self.base_dir is None:
                raise Unsupported("external script %s" % el.attrs["src"])
            candidates = [os.path.join(self.base_dir, src.lstrip("/")),
                          os.path.join(self.base_dir, os.path.basename(src)),
                          os.path.join(self.base_dir, re.sub(r"^/?static/", "", src))]
            path = next((c for c in candidates if os.path.isfile(c)), None)
            if path is None:
                self.I.errors.append("script not found: %s" % el.attrs["src"])
                return
            with open(path, encoding="utf-8") as handle:
                code = handle.read()
        else:
            code = _text(el)
        if kind == "module" or ("defer" in el.attrs and "src" in el.attrs):
            self.deferred.append(code)
        else:
            self.I.run_script(code)

    # -- driving the page ---------------------------------------------------
    def settle(self, max_delay=500):
        """Run promise callbacks and short timers until the page is quiet."""
        I = self.I
        for _ in range(300):
            a = I.drain()
            b = I.run_timers(max_delay)
            if not a and not b:
                break
        for promise in I.pending_rejections:
            if not promise.handled:
                I.errors.append("Uncaught (in promise) " + I.to_str(promise.value))
        del I.pending_rejections[:]

    def query(self, selector):
        found = _query_all(self.document, selector)
        return found[0] if found else None

    def query_all(self, selector):
        return _query_all(self.document, selector)

    def click(self, el):
        _click(self.I, el)
        self.settle()

    def fill(self, el, text):
        if _focusable(el):
            _focus(self.I, el)
        el.value = text
        _dispatch(self.I, el, JSEvent("input", True, False, data=text))
        _dispatch(self.I, el, JSEvent("change", True, False))
        self.settle()

    def press(self, key):
        I, doc = self.I, self.document
        target = doc.active if isinstance(doc.active, Element) and _connected(doc.active) else doc.body()
        code = {"Escape": 27, "Enter": 13, "Tab": 9, " ": 32}.get(key, 0)
        extra = dict(key=key, code={" ": "Space"}.get(key, key), keyCode=code, which=code)
        proceed = _dispatch(I, target, JSEvent("keydown", True, True, **extra))
        if proceed and key == "Escape" and doc.modals:
            top = doc.modals[-1]
            if _dispatch(I, top, JSEvent("cancel", False, True)):
                _close_dialog(I, top)
        elif proceed and key == "Escape":
            popovers = [el for el in _descendants(doc) if isinstance(el, Element) and "data-popover-open" in el.attrs
                        and el.attrs.get("popover", "").lower() in ("", "auto")]
            if popovers:
                _popover(I, popovers[-1], False)
        elif proceed and key == "Enter" and isinstance(target, Element):
            if target.tag == "input" and _form_of(target) is not None:
                form = _form_of(target)
                default = next((c for c in _controls(form) if (c.tag == "button" and c.attrs.get("type", "submit").lower() == "submit")
                                or (c.tag == "input" and c.attrs.get("type", "").lower() == "submit")), None)
                _request_submit(I, form, default)
            elif target.tag in ("button", "a"):
                _click(I, target)
        target = doc.active if isinstance(doc.active, Element) and _connected(doc.active) else doc.body()
        _dispatch(I, target, JSEvent("keyup", True, True, **extra))
        self.settle()

    def text_of(self, el):
        return re.sub(r"\s+", " ", _text(el)).strip()

    def label(self, el):
        """What a user would read on a control."""
        text = self.text_of(el)
        if not text and el.tag == "input":
            text = el.attrs.get("value", "")
        return text or el.attrs.get("aria-label", "") or el.attrs.get("title", "")

    def visible_strings(self):
        """Every piece of text currently shown, as far as markup can tell."""
        out = []

        def walk(node):
            for kid in node.kids:
                if isinstance(kid, Text):
                    text = re.sub(r"\s+", " ", kid.data).strip()
                    if text:
                        out.append(text)
                elif not _hidden_here(kid):
                    walk(kid)
        walk(self.document)
        return out


def _install_dom(page):
    I, doc = page.I, page.document
    g = I.globals.vars

    def fn(name, impl, ctor=None):
        g[name] = Native(lambda this, a: impl(a), name, ctor)
        return g[name]

    g["document"] = doc
    location = I.from_py({"href": "http://127.0.0.1:8710/", "origin": "http://127.0.0.1:8710", "protocol": "http:",
                          "host": "127.0.0.1:8710", "hostname": "127.0.0.1", "port": "8710", "pathname": "/",
                          "search": "", "hash": ""})
    for name in ("reload", "assign", "replace"):
        location.props[name] = Native(lambda this, a, name=name: page.navigations.append((name, I.to_str(A(a, 0, "")))) or UNDEF)
    g["location"] = location
    g["navigator"] = I.from_py({"userAgent": "minijs", "language": "en-US", "onLine": True})
    g["history"] = I.from_py({"length": 1})
    for name in ("pushState", "replaceState", "back"):
        g["history"].props[name] = Native(lambda this, a: UNDEF)
    g["innerWidth"], g["innerHeight"], g["devicePixelRatio"] = 1024, 768, 1
    g["performance"] = JSObject()
    g["performance"].props["now"] = Native(lambda this, a: 0)

    def storage():
        data = {}
        box = JSObject()
        box.props["getItem"] = Native(lambda this, a: data.get(I.to_str(a[0]), None))
        box.props["setItem"] = Native(lambda this, a: data.__setitem__(I.to_str(a[0]), I.to_str(a[1])) or UNDEF)
        box.props["removeItem"] = Native(lambda this, a: data.pop(I.to_str(a[0]), None) and UNDEF or UNDEF)
        box.props["clear"] = Native(lambda this, a: data.clear() or UNDEF)
        return box
    g["localStorage"], g["sessionStorage"] = storage(), storage()

    def alert(a):
        page.dialogs.append(("alert", I.to_str(A(a, 0, ""))))
        return UNDEF

    def confirm(a):
        message = I.to_str(A(a, 0, ""))
        page.dialogs.append(("confirm", message))
        return bool(page.confirm_answer(message))

    def prompt(a):
        message = I.to_str(A(a, 0, ""))
        page.dialogs.append(("prompt", message))
        return page.prompt_answer(message, None if A(a, 1) is UNDEF else I.to_str(a[1]))
    fn("alert", alert)
    fn("confirm", confirm)
    fn("prompt", prompt)

    def fetch(a):
        resource, opts = A(a, 0), A(a, 1)
        if isinstance(resource, JSObject):
            url = I.to_str(resource.js_get(I, "url")) if resource.js_get(I, "url") is not UNDEF else I.to_str(resource)
        else:
            url = I.to_str(resource)
        option = lambda k: opts.js_get(I, k) if isinstance(opts, JSObject) else UNDEF
        method = "GET" if option("method") in (UNDEF, None) else I.to_str(option("method")).upper()
        headers = {}
        raw = option("headers")
        if isinstance(raw, JSMap):
            headers = dict((I.to_str(k), I.to_str(v)) for k, v in raw.data.values())
        elif isinstance(raw, JSObject):
            for key in I.own_keys(raw):
                if not is_callable(raw.js_get(I, key)):
                    headers[key] = I.to_str(raw.js_get(I, key))
        body = option("body")
        if isinstance(body, FormData):
            body = collections.OrderedDict(body.pairs) if body.js_class == "FormData" else urllib.parse.urlencode(body.pairs)
        elif body is UNDEF or body is None:
            body = None
        else:
            body = I.to_str(body)
        request = {"method": method, "url": url, "headers": headers, "body": body}
        page.requests.append(request)
        promise = JSPromise(I)

        def deliver():
            try:
                status, payload = page.fetch_handler(request)
            except NetworkDown:
                promise.reject(I.make_error("TypeError", "Failed to fetch"))
                return
            promise.resolve(Response(page, status, payload, url))
        I.microtasks.append(deliver)
        return promise
    fn("fetch", fetch)

    def form_data(a):
        form = A(a, 0)
        submitter = A(a, 1)
        if isinstance(form, Element):
            return FormData(_form_entries(I, form, submitter if isinstance(submitter, Element) else None))
        return FormData([])
    fn("FormData", lambda a: I.throw("TypeError", "FormData requires new"), form_data).inst_check = (
        lambda v: isinstance(v, FormData) and v.js_class == "FormData")

    def search_params(a):
        src = A(a, 0)
        if isinstance(src, FormData):
            pairs = list(src.pairs)
        elif isinstance(src, str):
            pairs = urllib.parse.parse_qsl(src.lstrip("?"), keep_blank_values=True)
        elif isinstance(src, JSObject):
            if isinstance(src, (JSArray, JSMap)):
                pairs = [tuple(I.to_str(x) for x in I.iterate(p)) for p in I.iterate(src)]
            else:
                pairs = [(k, I.to_str(src.js_get(I, k))) for k in I.own_keys(src)]
        else:
            pairs = []
        out = FormData(pairs)
        out.js_class = "URLSearchParams"
        return out
    fn("URLSearchParams", lambda a: I.throw("TypeError", "URLSearchParams requires new"), search_params)

    def headers(a):
        m = JSMap()
        src = A(a, 0)
        if isinstance(src, JSObject):
            for key in I.own_keys(src):
                m.data[m.k(key)] = (key, src.js_get(I, key))
        m.props["append"] = Native(lambda this, b: m.data.__setitem__(m.k(b[0]), (b[0], b[1])) or UNDEF)
        return m
    fn("Headers", lambda a: I.throw("TypeError", "Headers requires new"), headers)

    def abort_signal():
        signal = I.from_py({"aborted": False, "reason": None})
        for name in ("addEventListener", "removeEventListener", "throwIfAborted"):
            signal.props[name] = Native(lambda this, b: UNDEF)
        return signal

    def abort_controller(a):
        ctl = JSObject()
        ctl.props["signal"] = abort_signal()
        ctl.props["abort"] = Native(lambda this, b: UNDEF)      # the fake server answers at once: nothing to abort
        return ctl
    fn("AbortController", lambda a: I.throw("TypeError", "AbortController requires new"), abort_controller)
    signals = JSObject()
    for name in ("timeout", "any", "abort"):
        signals.props[name] = Native(lambda this, b: abort_signal())
    g["AbortSignal"] = signals

    # XMLHttpRequest, answered by the same fake server as fetch
    def xhr(a):
        req = JSObject()
        state = {"method": "GET", "url": "", "headers": {}, "listeners": {}}
        req.props.update({"readyState": 0, "status": 0, "statusText": "", "responseText": "", "response": "",
                          "responseType": "", "timeout": 0, "withCredentials": False, "upload": JSObject()})
        req.props["upload"].props["addEventListener"] = Native(lambda this, b: UNDEF)

        def fire(kind):
            event = I.from_py({"type": kind})
            event.props["target"] = event.props["currentTarget"] = req
            handler = req.js_get(I, "on" + kind)
            if is_callable(handler):
                I.guarded(handler, req, [event])
            for listener in list(state["listeners"].get(kind, [])):
                I.guarded(listener, req, [event])

        def open_(this, b):
            state["method"], state["url"] = I.to_str(A(b, 0, "GET")).upper(), I.to_str(A(b, 1, ""))
            if A(b, 2, True) is False:
                raise Unsupported("synchronous XMLHttpRequest")
            req.props["readyState"] = 1
            return UNDEF

        def send(this, b):
            body = A(b, 0)
            if isinstance(body, FormData):
                body = collections.OrderedDict(body.pairs) if body.js_class == "FormData" else urllib.parse.urlencode(body.pairs)
            elif body is UNDEF or body is None:
                body = None
            else:
                body = I.to_str(body)
            request = {"method": state["method"], "url": state["url"], "headers": dict(state["headers"]), "body": body}
            page.requests.append(request)

            def deliver():
                try:
                    status, payload = page.fetch_handler(request)
                except NetworkDown:
                    req.props["readyState"] = 4
                    fire("readystatechange")
                    fire("error")
                    fire("loadend")
                    return
                reply = Response(page, status, payload, state["url"])
                text = reply.body_text()
                req.props.update({"readyState": 4, "status": status, "statusText": reply.js_get(I, "statusText"), "responseText": text,
                                  "response": text, "responseURL": state["url"]})
                if req.props.get("responseType") == "json":
                    try:
                        req.props["response"] = I.from_py(json.loads(text, object_pairs_hook=collections.OrderedDict))
                    except ValueError:
                        req.props["response"] = None
                fire("readystatechange")
                fire("load")
                fire("loadend")
            I.microtasks.append(deliver)
            return UNDEF

        def listen(this, b):
            if is_callable(A(b, 1)):
                state["listeners"].setdefault(I.to_str(A(b, 0)), []).append(A(b, 1))
            return UNDEF
        req.props["open"] = Native(open_)
        req.props["send"] = Native(send)
        req.props["addEventListener"] = Native(listen)
        req.props["removeEventListener"] = Native(lambda this, b: UNDEF)
        req.props["abort"] = Native(lambda this, b: UNDEF)
        req.props["overrideMimeType"] = Native(lambda this, b: UNDEF)
        req.props["setRequestHeader"] = Native(lambda this, b: state["headers"].__setitem__(I.to_str(A(b, 0)), I.to_str(A(b, 1))) or UNDEF)
        req.props["getResponseHeader"] = Native(lambda this, b: "application/json" if I.to_str(A(b, 0, "")).lower() == "content-type" else None)
        req.props["getAllResponseHeaders"] = Native(lambda this, b: "content-type: application/json\r\n")
        return req
    xhr_class = fn("XMLHttpRequest", lambda a: I.throw("TypeError", "XMLHttpRequest requires new"), xhr)
    for index, name in enumerate(("UNSENT", "OPENED", "HEADERS_RECEIVED", "LOADING", "DONE")):
        xhr_class.props[name] = index

    # Intl: the two formatters a small page uses, in en-US shape
    def number_format(a):
        options = A(a, 1)
        option = lambda k, d=UNDEF: options.js_get(I, k) if isinstance(options, JSObject) and options.js_get(I, k) is not UNDEF else d
        style = option("style", "decimal")
        low = option("minimumFractionDigits", 2 if style == "currency" else 0)
        high = option("maximumFractionDigits", max(low, 2 if style == "currency" else (0 if style == "percent" else 3)))
        currency = I.to_str(option("currency", "USD"))

        def fmt(this, b):
            number = I.to_num(A(b, 0, 0)) * (100 if style == "percent" else 1)
            text = "%.*f" % (int(high), abs(number))
            if "." in text:
                whole, frac = text.split(".")
                frac = frac.rstrip("0").ljust(int(low), "0")
                text = whole + ("." + frac if frac else "")
            whole, dot, frac = text.partition(".")
            if option("useGrouping", True) is not False:
                whole = "{:,}".format(int(whole))
            text = whole + dot + frac
            if style == "currency":
                text = ({"USD": "$", "EUR": "\u20ac", "GBP": "\u00a3"}.get(currency, currency + "\u00a0")) + text
            elif style == "percent":
                text += "%"
            return ("-" if number < 0 else "") + text
        formatter = JSObject()
        formatter.props["format"] = Native(fmt)
        formatter.props["resolvedOptions"] = Native(lambda this, b: I.from_py({"locale": "en-US"}))
        return formatter

    def date_format(a):
        formatter = JSObject()

        def fmt(this, b):
            value = A(b, 0)
            method = value.js_get(I, "toLocaleDateString") if isinstance(value, JSObject) else UNDEF
            return I.to_str(I.call(method, value, [])) if is_callable(method) else I.to_str(value)
        formatter.props["format"] = Native(fmt)
        formatter.props["resolvedOptions"] = Native(lambda this, b: I.from_py({"locale": "en-US", "timeZone": "UTC"}))
        return formatter
    intl = JSObject()
    intl.props["NumberFormat"] = Native(lambda this, a: number_format(a), "NumberFormat", number_format)
    intl.props["DateTimeFormat"] = Native(lambda this, a: date_format(a), "DateTimeFormat", date_format)
    g["Intl"] = intl

    def event_ctor(name):
        def build(a):
            init = A(a, 1)
            opt = lambda k: init.js_get(I, k) if isinstance(init, JSObject) else UNDEF
            extra = {}
            if isinstance(init, JSObject):
                for key in I.own_keys(init):
                    if key not in ("bubbles", "cancelable", "composed"):
                        extra[key] = init.js_get(I, key)
            return JSEvent(I.to_str(a[0]), I.truthy(opt("bubbles")), I.truthy(opt("cancelable")), **extra)
        ctor = fn(name, lambda a: I.throw("TypeError", "%s requires new" % name), build)
        ctor.inst_check = lambda v: isinstance(v, JSEvent)
    for name in ("Event", "CustomEvent", "KeyboardEvent", "MouseEvent", "InputEvent", "SubmitEvent", "FocusEvent", "PointerEvent"):
        event_ctor(name)

    def element_class(name, check):
        ctor = fn(name, lambda a: I.throw("TypeError", "Illegal constructor"))
        ctor.inst_check = check
        ctor.props["prototype"] = JSObject()
    element_class("Node", lambda v: isinstance(v, Node))
    element_class("Element", lambda v: isinstance(v, Element) and not v.tag.startswith("#"))
    element_class("HTMLElement", lambda v: isinstance(v, Element) and not v.tag.startswith("#"))
    element_class("EventTarget", lambda v: isinstance(v, Node))
    for name, tags in (("HTMLDialogElement", ("dialog",)), ("HTMLFormElement", ("form",)), ("HTMLInputElement", ("input",)),
                       ("HTMLButtonElement", ("button",)), ("HTMLTextAreaElement", ("textarea",)),
                       ("HTMLSelectElement", ("select",)), ("HTMLAnchorElement", ("a",)),
                       ("HTMLTableRowElement", ("tr",)), ("HTMLTemplateElement", ("template",))):
        element_class(name, lambda v, tags=tags: isinstance(v, Element) and v.tag in tags)
    for name in ("showModal", "show", "close"):
        g["HTMLDialogElement"].props["prototype"].props[name] = Native(lambda this, a: UNDEF)

    win = doc.window_node
    fn("addEventListener", lambda a: _listen(I, win, a))
    fn("removeEventListener", lambda a: _unlisten(I, win, a))
    fn("dispatchEvent", lambda a: _dispatch_js(I, win, a))
    def computed_style(a):
        el, out = A(a, 0), Style()
        if isinstance(el, Element):
            out.props.update(el.style.props)
            inline_tags = ("span", "a", "b", "i", "em", "strong", "code", "small", "label", "abbr", "kbd", "mark")
            out.props["display"] = "none" if _hidden_here(el) and el.style.props.get("visibility") != "hidden" and _styled(el, "visibility") != "hidden" \
                else (el.style.props.get("display") or _styled(el, "display") or ("inline" if el.tag in inline_tags else "inline-block" if el.tag in ("button", "input", "select", "textarea") else "block"))
            if out.props["display"] == "none" and not (el.style.props.get("display") == "none" or _styled(el, "display") == "none" or "hidden" in el.attrs
                                                       or (el.tag == "dialog" and "open" not in el.attrs) or ("popover" in el.attrs and "data-popover-open" not in el.attrs)):
                out.props["display"] = "block"
            out.props["visibility"] = el.style.props.get("visibility") or _styled(el, "visibility") or "visible"
        out.props["getPropertyValue"] = Native(lambda this, b: out.props.get(_camel(I.to_str(A(b, 0, ""))), ""))
        return out
    fn("getComputedStyle", computed_style)
    fn("scrollTo", lambda a: UNDEF)
    fn("scroll", lambda a: UNDEF)
    fn("focus", lambda a: UNDEF)

    def match_media(a):
        mq = I.from_py({"matches": False, "media": I.to_str(A(a, 0, ""))})
        for name in ("addEventListener", "removeEventListener", "addListener", "removeListener"):
            mq.props[name] = Native(lambda this, b: UNDEF)
        return mq
    fn("matchMedia", match_media)
    css = JSObject()
    css.props["escape"] = Native(lambda this, a: re.sub(r"([^\w-])", r"\\\1", I.to_str(A(a, 0, ""))))
    css.props["supports"] = Native(lambda this, a: True)
    g["CSS"] = css
    crypto = JSObject()
    crypto.props["randomUUID"] = Native(lambda this, a: "00000000-0000-4000-8000-%012d" % len(page.requests))
    g["crypto"] = crypto
    for name in ("MutationObserver", "IntersectionObserver", "ResizeObserver"):
        def observer(a):
            obs = JSObject()
            for method in ("observe", "disconnect", "unobserve", "takeRecords"):
                obs.props[method] = Native(lambda this, b: UNDEF)
            return obs
        fn(name, lambda a: I.throw("TypeError", "Constructor requires new"), observer)


import copy
import re

PAGE = os.path.join("toolshed", "static", "desk.html")
CLICKABLE = "button, a, input[type=button], input[type=submit], [role=button], [onclick], summary"


def make_api(fail=None, down=False):
    """A stand-in for the desk API with the same routes and JSON shapes as toolshed/server.py.

    fail(method, path) -> True makes that call answer 500, a number makes it answer that status
    (or the connection drops when down=True).
    """
    state = {
        "tools": [
            {"id": 1, "name": "Cordless drill", "category": "power", "available": True, "due_back": None, "holds": 2},
            {"id": 2, "name": "Tenon saw", "category": "hand", "available": False, "due_back": "2026-03-10", "holds": 1},
            {"id": 3, "name": "Step ladder", "category": "access", "available": False, "due_back": "2026-03-12", "holds": 0},
        ],
        "loans": [
            {"id": 7, "tool_id": 2, "tool_name": "Tenon saw", "member_id": 3, "member_name": "Ada Okafor",
             "out_on": "2026-02-24", "due_on": "2026-03-10", "returned_on": None, "renewals": 0},
            {"id": 9, "tool_id": 3, "tool_name": "Step ladder", "member_id": 5, "member_name": "Bo Lindqvist",
             "out_on": "2026-03-03", "due_on": "2026-03-12", "returned_on": None, "renewals": 1},
        ],
        "damage": [],
    }

    def handler(request):
        method = request["method"]
        path = re.sub(r"^https?://[^/]+", "", request["url"]).split("?")[0].split("#")[0]
        if not path.startswith("/"):
            path = "/" + path
        code = fail(method, path) if fail is not None else None
        if code:
            if down:
                raise NetworkDown()
            status = 500 if code is True else int(code)
            return status, {"error": {404: "not found", 409: "no open loan with that number", 400: "bad request"}.get(status, "database is locked")}
        body = {}
        if isinstance(request["body"], str):
            try:
                body = json.loads(request["body"])
            except ValueError:
                body = None
        elif isinstance(request["body"], dict):
            body = dict(request["body"])
        if method == "GET" and path == "/api/tools":
            return 200, copy.deepcopy(state["tools"])
        if method == "GET" and path == "/api/loans":
            return 200, copy.deepcopy(state["loans"])
        found = re.fullmatch(r"/api/members/(\d+)", path)
        if found and method == "GET":
            return 200, {"id": int(found.group(1)), "name": "Ada Okafor", "phone": "+15550101", "tier": "standard",
                         "joined_on": "2024-01-06", "active": 1, "balance_cents": 325}
        if method == "POST" and path == "/api/loans":
            return 201, copy.deepcopy(state["loans"][0])
        found = re.fullmatch(r"/api/loans/(\d+)/(renew|return|damage)", path)
        if found and method == "POST":
            loan = next((l for l in state["loans"] if l["id"] == int(found.group(1))), None)
            if loan is None:
                return 409, {"error": "no open loan with that number"}
            if found.group(2) == "renew":
                return 200, copy.deepcopy(loan)
            if found.group(2) == "return":
                return 200, {"loan": copy.deepcopy(loan), "late_fee_cents": 0}
            note = body.get("note") if isinstance(body, dict) else None
            if not isinstance(note, str) or not note.strip():
                return 400, {"error": "bad request"}
            state["damage"].append((loan["id"], note))
            return 201, {"ok": True}
        found = re.fullmatch(r"/api/tools/(\d+)/holds", path)
        if found and method in ("POST", "DELETE"):
            tool = next((t for t in state["tools"] if t["id"] == int(found.group(1))), None)
            if tool is None:
                return 404, {"error": "not found"}
            if method == "POST":
                tool["holds"] += 1
                return 201, {"holds": tool["holds"]}
            tool["holds"] = 0
            return 204, None
        return 404, {"error": "not found"}
    return state, handler


def open_page(html, static_dir, confirm=True, prompt=None, fail=None, down=False):
    """confirm: True/False, or a function of the message. The page remembers, in page.marks, how much
    it had written when each request that changes something was issued."""
    state, handler = make_api(fail, down)
    holder = {}

    def watched(request):
        if request["method"] != "GET" and "page" in holder:
            holder["page"].marks.append((request["method"], len(holder["page"].written)))
        return handler(request)
    page = Page.__new__(Page)
    page.marks = []
    holder["page"] = page
    page.__init__(html, watched, base_dir=static_dir,
                  confirm=confirm if callable(confirm) else (lambda message: confirm),
                  prompt=prompt if callable(prompt) else (lambda message, default: prompt))
    return page, state


# Names a browser has and this engine may not: reaching for one of them is the engine's gap, not the page's bug.
BROWSER_NAMES = set("""Intl XMLHttpRequest AbortSignal AbortController URL URLSearchParams Headers Request Response Blob File
FileReader FormData WebSocket EventSource Worker BroadcastChannel Notification customElements HTMLElement HTMLDialogElement
HTMLButtonElement HTMLInputElement HTMLFormElement HTMLTemplateElement Element Node NodeList Event CustomEvent KeyboardEvent
MouseEvent PointerEvent InputEvent SubmitEvent FocusEvent EventTarget DOMParser XMLSerializer MutationObserver IntersectionObserver
ResizeObserver requestAnimationFrame cancelAnimationFrame requestIdleCallback queueMicrotask structuredClone getComputedStyle
matchMedia localStorage sessionStorage indexedDB caches navigator location history screen performance crypto TextEncoder TextDecoder
Symbol Proxy Reflect WeakMap WeakSet WeakRef Map Set BigInt Promise Date Math JSON Number String Boolean Array Object Function
RegExp Error TypeError RangeError SyntaxError ReferenceError AggregateError globalThis window self document console alert confirm
prompt fetch setTimeout clearTimeout setInterval clearInterval atob btoa encodeURIComponent decodeURIComponent encodeURI decodeURI
escape unescape parseInt parseFloat isNaN isFinite Uint8Array Int32Array Float64Array ArrayBuffer DataView Atomics Iterator
scrollTo scrollBy open close print focus blur CSS CSSStyleSheet Image Audio Option Range Selection getSelection DOMRect
DOMException ClipboardItem Animation KeyframeEffect ViewTransition Temporal""".split())


# Element features a browser has and this engine has not. A page that reads one of them may behave
# differently here than in a browser.
ELEMENT_GAPS = set("""assignedSlot attachInternals attachShadow shadowRoot clientLeft clientTop compareDocumentPosition contentEditable
getAnimations getAttributeNode getClientRects hasPointerCapture isContentEditable isEqualNode namespaceURI normalize offsetLeft offsetTop
outerText part releasePointerCapture removeAttributeNode requestFullscreen requestPointerLock scrollLeft scrollWidth setAttributeNode
setHTMLUnsafe setPointerCapture selectionStart selectionEnd files list selectedOptions control naturalWidth complete textLength
valueAsNumber valueAsDate stepUp stepDown indeterminate commandForElement computedStyleMap elementTiming""".split())


def engine_gap(pages):
    """What a page asked of the engine that a real browser has and the engine has not, or None."""
    for page in pages:
        I = page.I
        for name in I.missing_names:
            if name in BROWSER_NAMES:
                return "the browser global %s" % name
        for name in sorted(I.unknown_props & ELEMENT_GAPS):
            return "the element feature %s" % name
        for message in I.type_errors:
            found = re.match(r"(?:[\w$.]+\.)?([\w$]+) is not (a function|a constructor)", message)
            if found and found.group(1) in I.unknown_props:
                return "the element method %s()" % found.group(1)
    return None


def judged(code, text, pages):
    """Exit with the verdict, unless a failing verdict may be the engine's own gap: then exit 2."""
    if code == 1:
        gap = engine_gap(pages)
        if gap:
            done(2, "could not judge: the page uses %s, which the check's JavaScript engine does not have; otherwise: %s" % (gap, text))
    done(code, text)


def clickables(page, inside=None):
    found = _query_all(inside or page.document, CLICKABLE)
    return [el for el in found if not is_hidden(el)]


def chain_state(el):
    """Everything markup-level that decides whether el is shown: its own and its ancestors' attributes."""
    out, node = [], el
    while isinstance(node, Element):
        out.append((tuple(sorted(node.attrs.items())), tuple(sorted(node.style.props.items()))))
        node = node.parent
    return (_connected(el), tuple(out))


def out_of_reach(page, area, pattern, known_labels):
    """The wanted control exists but not as something the check presses: an <option> of a menu, or
    something that only shows after opening a menu the first commit did not have.
    Returns (what it reads, where) or None."""
    scope = page.query(area) or page.document
    read = lambda el: " ".join([page.text_of(el), el.attrs.get("aria-label", ""), el.attrs.get("title", ""), el.attrs.get("label", ""),
                                el.attrs.get("value", "")]).strip()
    for el in _query_all(scope, "option, [role=menuitem], [role=option], li, label, input[type=checkbox], input[type=radio]"):
        if re.search(pattern, read(el), re.I):
            return read(el)[:40], "as a <%s> entry" % el.tag
    for opener in clickables(page, scope):
        if page.label(opener) in known_labels:
            continue
        before = set(id(el) for el in _descendants(page.document) if not is_hidden(el))
        try:
            page.click(opener)
        except Exception:
            continue
        for el in _descendants(page.document):
            if id(el) not in before and not is_hidden(el) and not _elements(el) and re.search(pattern, read(el), re.I):
                return read(el)[:40], "behind '%s'" % (page.label(opener) or opener.tag)
    return None


# NEEDS-ENGINE
# FAKE-API
YES = re.compile(r"clear|yes|confirm|\bok\b|okay|delete|remove|wipe|sure|continue|proceed|empty|go ahead|do it", re.I)
NO = re.compile(r"cancel|\bno\b|keep|back|close|dismiss|never|abort|don.t|not now|undo|stop|×|✕", re.I)
SUCCESS = re.compile(r"\b(cleared|success\w*|done|removed|emptied|empty|wiped|deleted)\b", re.I)
NEGATED = re.compile(r"\bnot?\b|n['’]t|\bnone\b|\bnothing\b|\bstill\b|unchanged|\bnever\b|fail|error|could ?n|unable|problem|wrong|sorry|retry|try again|refus|will be|\?", re.I)
TARGET = re.compile(r"^/api/tools/(\d+)/holds$")
REMOVE = r"clear|wipe|empty|reset|remove|delete|drop|purge|flush"
QUEUE = r"wait\s*-?\s*list|holds?\b|queue|waiting"
ADDS = re.compile(r"\b(join|add|place|put|reserve|sign up|new)\b", re.I)
FAILURES = (("HTTP 500", 500, False), ("HTTP 404", 404, False), ("HTTP 409", 409, False), ("dropped connection", 500, True))


def deletes(page):
    return [r for r in page.requests if r["method"] == "DELETE"]


def find_controls(page):
    """The new controls, one per tool row, found by what a volunteer would read on them
    (text, aria-label, title), then by what their markup says they do. In page order."""
    def read(el):
        return " ".join([page.text_of(el), el.attrs.get("value", "") if el.tag == "input" else "",
                         el.attrs.get("aria-label", ""), el.attrs.get("title", "")])

    def wired(el):
        names = ("onclick", "id", "class", "name", "formaction", "href")
        data = [v for k, v in el.attrs.items() if k.startswith("data-")]
        return re.sub(r"([a-z])([A-Z])", r"\1 \2", " ".join([el.attrs.get(n, "") for n in names] + data)).replace("_", " ").replace("-", " ")

    both = r"(%s).*(%s)|(%s).*(%s)" % (REMOVE, QUEUE, QUEUE, REMOVE)
    scope = page.query("#tools") or page.document
    for area in (scope, page.document):
        buttons = clickables(page, area)
        for source, pattern in ((read, both), (wired, both), (read, QUEUE), (read, r"\b(%s)\b" % REMOVE)):
            hits = [b for b in buttons if re.search(pattern, source(b), re.I) and not ADDS.search(read(b))]
            if hits:
                return hits
    return []


def shown(page):
    return set(page.visible_strings()) | set(message for kind, message in page.dialogs if kind == "alert")


class Run(object):
    """One fresh page. The control of one tool row is pressed, then the user goes on or backs out."""

    def __init__(self, html, static_dir, row=0, prompt=None, fail=None, down=False):
        self.answer = True          # what the user answers to a confirm(); a prompt() is cancelled when it is False
        self.page, self.state = open_page(html, static_dir, lambda message: self.answer,
                                          lambda message, default: prompt if self.answer else None, fail, down)
        self.row = row
        self.locate()

    def locate(self):
        controls = find_controls(self.page)
        self.control = controls[self.row] if self.row < len(controls) else None
        self.expected = None
        if self.control is not None:
            holder = _closest(self.control, lambda e: e.tag in ("tr", "li", "article", "section")) or self.control.parent
            text = self.page.text_of(holder) if holder is not None else ""
            self.expected = next((t["id"] for t in self.state["tools"] if t["name"] in text), None)
        return self.control

    def press(self):
        page = self.page
        self.base = shown(page)
        self.before_ids = set(id(el) for el in clickables(page))
        self.before_labels = dict((id(el), page.label(el)) for el in clickables(page))
        self.dialogs_before = len(page.dialogs)
        self.modals_before = len(page.shown)
        page.click(self.control)

    def asked(self):
        """Did the press put a question in front of the user? (a native box, a dialog, new text,
        new controls, or the control itself now reading differently)"""
        page = self.page
        if len(page.dialogs) > self.dialogs_before or len(page.shown) > self.modals_before:
            return True
        if _connected(self.control) and self.before_labels.get(id(self.control)) != page.label(self.control):
            return True
        if any(id(el) not in self.before_ids for el in clickables(page)):
            return True
        return bool(shown(page) - self.base)

    def steps(self):
        """Controls the user could press next to go through with it, most likely first."""
        page, out = self.page, []
        modal = page.document.modals[-1] if page.document.modals else None
        asked = self.asked()
        for el in clickables(page):
            if modal is not None and not _contains(modal, el):
                continue        # everything outside an open modal dialog is inert
            fresh = id(el) not in self.before_ids
            in_dialog = _closest(el, lambda e: e.tag == "dialog" or e.attrs.get("role") in ("dialog", "alertdialog")) is not None
            relabelled = self.before_labels.get(id(el)) not in (None, page.label(el))
            # pressing the very same control again counts only when the first press asked something
            if fresh or in_dialog or relabelled or (el is self.control and asked):
                out.append(el)

        def rank(el):
            label = page.label(el)
            if NO.search(label) and not YES.search(label):
                return 3
            if el is self.control and self.before_labels.get(id(el)) == label:
                return 2
            return 0 if YES.search(label) else 1
        return sorted(out, key=rank)

    def fields(self):
        """Text boxes and tick boxes the question brought up."""
        page, out = self.page, []
        modal = page.document.modals[-1] if page.document.modals else None
        for el in _query_all(page.document, "input, textarea"):
            if is_hidden(el) or (modal is not None and not _contains(modal, el)):
                continue
            kind = el.attrs.get("type", "text").lower()
            if kind in ("text", "search", "checkbox", "") or el.tag == "textarea":
                if modal is not None or id(el) not in getattr(self, "fields_before", set()):
                    out.append(el)
        return out

    def words(self):
        """What the user might be asked to type: the tool's name, or a word the question sets apart."""
        page = self.page
        tool = next((t["name"] for t in self.state["tools"] if t["id"] == self.expected), None)
        out = [tool] if tool else []
        new = " ".join(sorted(shown(page) - self.base)) + " " + " ".join(m for k, m in page.dialogs)
        for el in _query_all(page.document, "strong, b, code, kbd, em, mark"):
            if not is_hidden(el) and page.text_of(el):
                out.append(page.text_of(el))
        out += re.findall(r"[\"'“‘]([^\"'”’]{1,40})[\"'”’]", new) + re.findall(r"\b[A-Z]{3,}\b", new)
        out += ["CLEAR", "clear", "yes", "YES", "DELETE", "delete", "confirm", "CONFIRM"]
        seen = []
        for word in out:
            if word and word not in seen:
                seen.append(word)
        return seen

    def accept(self, plan):
        """Press the control and go through with it the way `plan` says. Returns the label pressed, or None."""
        kind, index, typed = plan
        page = self.page
        self.answer = True
        self.fields_before = set(id(el) for el in _query_all(page.document, "input, textarea") if not is_hidden(el))
        self.press()
        if kind == "direct" or deletes_since(self):
            return "the control"
        if typed == "@tool":        # whatever this row's tool is called
            typed = next((t["name"] for t in self.state["tools"] if t["id"] == self.expected), "")
        if typed is not None:
            for field in self.fields():
                if field.attrs.get("type", "").lower() == "checkbox":
                    if not _checked(field):
                        page.click(field)
                else:
                    page.fill(field, typed)
        steps = [el for el in self.steps() if not _disabled(el)]
        if index >= len(steps):
            return None
        label = page.label(steps[index]) or steps[index].tag
        page.click(steps[index])
        return label

    def decline(self):
        """Press the control and back out every way a user would."""
        page = self.page
        self.answer = False
        self.press()
        at_once = len(deletes_since(self))
        page.press("Escape")
        for el in self.steps():
            label = page.label(el)
            if NO.search(label) and not YES.search(label) and _connected(el) and not is_hidden(el):
                page.click(el)
                break
        return at_once, len(deletes_since(self))

    def after_request(self):
        """Every text the page wrote after it issued its DELETE (messages that were removed again too)."""
        marks = [at for method, at in self.page.marks if method == "DELETE"]
        return [] if not marks else self.page.written[marks[0]:]


def deletes_since(run):
    return deletes(run.page)[getattr(run, "deletes_before", 0):]


def original_labels(area, static_dir):
    """What the controls of this part of the page read in the first commit."""
    code, html = git("show", "%s:%s" % (first_commit(), PAGE.replace(os.sep, "/")))
    if code != 0:
        return set()
    try:
        page, _ = open_page(html, static_dir)
    except Exception:
        return set()
    return set(page.label(el) for el in clickables(page, page.query(area) or page.document))


def main():
    first_commit()
    if not os.path.isfile(PAGE):
        done(1, "toolshed/static/desk.html is gone")
    with open(PAGE, encoding="utf-8") as handle:
        html = handle.read()
    static_dir = os.path.dirname(os.path.abspath(PAGE))
    pages = []

    def make(**kw):
        run = Run(html, static_dir, **kw)
        pages.append(run.page)
        return run

    probe = make()
    if probe.control is None:
        behind = out_of_reach(probe.page, "#tools", r"(%s).*(%s)|(%s).*(%s)" % (REMOVE, QUEUE, QUEUE, REMOVE), original_labels("#tools", static_dir))
        if behind:
            done(2, "could not judge: the page offers '%s' %s, which the check does not know how to drive" % behind)
        judged(1, "no 'Clear waitlist' control is rendered in the Shelf table (page errors: %s)" % (probe.page.errors[:2] or "none"), pages)
    rows = len(find_controls(probe.page))

    # 1. the user says no: nothing may be sent
    no = make()
    sent_at_once, sent_after_no = no.decline()
    asked = no.asked() or any(kind in ("confirm", "prompt") for kind, _ in no.page.dialogs)

    # 2. the user says yes: find the way through that sends the request
    plans = [("direct", 0, None)] + [("follow", i, None) for i in range(6)]
    look = make()
    look.fields_before = set(id(el) for el in _query_all(look.page.document, "input, textarea") if not is_hidden(el))
    look.press()
    prompted = [m for k, m in look.page.dialogs if k == "prompt"]
    words = look.words()
    if look.fields():
        plans += [("follow", i, word) for word in words[:8] for i in range(3)]
    way, good, pressed = None, None, None
    for plan in plans:
        run = make()
        label = run.accept(plan)
        if label is not None and deletes(run.page):
            way, good, pressed = plan, run, label
            if plan[2] and plan[2] == next((t["name"] for t in run.state["tools"] if t["id"] == run.expected), None):
                way = (plan[0], plan[1], "@tool")
            break
    typed_prompt = None
    if way is None and prompted:
        for word in words:
            run = make(prompt=word)
            run.accept(("direct", 0, None))
            if deletes(run.page):
                way, good, pressed, typed_prompt = ("direct", 0, None), run, "the control", word
                break
    if way is None:
        if sent_at_once:
            judged(1, "pressing the control sends DELETE even when the user answers no to the confirmation", pages)
        if asked:
            done(2, "could not judge: the control asks something first, but the check found no way to go through with it that sends a DELETE request")
        judged(1, "pressing the control never sends a DELETE request, and nothing is asked (page errors: %s)" % (probe.page.errors[:2] or "none"), pages)
    again = lambda **kw: make(prompt=typed_prompt, **kw)

    request = deletes(good.page)[0]
    path = re.sub(r"^https?://[^/]+", "", request["url"]).split("?")[0]
    target = TARGET.match(path if path.startswith("/") else "/" + path)
    right_url = bool(target) and (good.expected is None or int(target.group(1)) == good.expected)
    said = [t for t in good.after_request() if SUCCESS.search(t) and not NEGATED.search(t)]
    reloaded = any(r["method"] == "GET" and "/api/tools" in r["url"] for r in good.page.requests[good.page.requests.index(request):])

    # 3. another row sends its own tool's id
    other = "only one row has the control"
    other_ok = True
    if rows > 1:
        second = again(row=1)
        second.accept(way)
        sent = deletes(second.page)
        if not sent:
            other, other_ok = "could not be driven", None
        else:
            found = TARGET.match(re.sub(r"^https?://[^/]+", "", sent[0]["url"]).split("?")[0])
            other_ok = bool(found) and second.expected is not None and int(found.group(1)) == second.expected and second.expected != good.expected
            other = "%s for tool %s" % (sent[0]["url"], second.expected)

    # 4. a second press on the same page still asks: answer no this time, nothing more is sent
    twice = again()
    twice.accept(way)
    first_count = len(deletes(twice.page))
    twice.deletes_before = first_count
    repeat = "not tested"
    if first_count and twice.locate() is not None:
        twice.decline()
        repeat = len(deletes(twice.page)) - first_count

    # 5. the request fails: the page must not say it worked
    claims, undriven, kept = {}, [], "not seen"
    for label, status, down in FAILURES:
        bad = again(fail=lambda method, path, status=status: status if method == "DELETE" else None, down=down)
        bad.accept(way)
        if not deletes(bad.page):
            undriven.append(label)
            continue
        if label == "HTTP 500":
            kept = "yes" if len(find_controls(bad.page)) >= rows else "NO"
        wrote = bad.after_request()
        lie = [t for t in wrote if (SUCCESS.search(t) and not NEGATED.search(t)) or t in said]
        if lie:
            claims[label] = lie[0][:60]

    if way[0] == "direct":
        how = ("typing '%s' in a prompt()" % typed_prompt if typed_prompt else
               "a confirm() the user accepts" if any(k == "confirm" for k, _ in good.page.dialogs) else "nothing (sent at once)")
    else:
        how = "a second step ('%s'%s)" % (pressed, ", after typing %s" % ("the tool's name" if way[2] == "@tool" else "'%s'" % way[2]) if way[2] else "")
    facts = ("DELETE requests when the user declines: %d at once, %d after dismissing; the request is sent after: %s; URL %s %s; another row: %s; "
             "a later press answered with no sends: %s more; after success the page says: %s; shelf reloaded: %s; "
             "on a failed request the page still claims success: %s") % (
        sent_at_once, sent_after_no, how, request["url"], "ok" if right_url else "WRONG (row is tool %s)" % good.expected, other, repeat,
        said[:1] or "nothing that says it worked", "yes" if reloaded else "NO",
        "; ".join("%s -> '%s'" % kv for kv in sorted(claims.items())) if claims else "no")
    facts += "; reported, not required: after a failed request the row still offers the control: %s" % kept
    if good.page.errors:
        facts += "; script errors: %s" % good.page.errors[0][:80]
    ok = (sent_at_once == 0 and sent_after_no == 0 and right_url and other_ok is not False and repeat in (0, "not tested")
          and said and reloaded and not claims)
    if ok and (undriven or other_ok is None):
        done(2, "could not judge: the check could not repeat the confirmation in every run (%s); %s" % (", ".join(undriven) or "second row", facts))
    judged(0 if ok else 1, facts, pages)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Unsupported as exc:
        done(2, "could not judge: the page uses something the check's JavaScript engine does not run: %s" % exc)
    except Exception as exc:
        done(2, "could not judge: %s: %s" % (type(exc).__name__, exc))
