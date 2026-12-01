"""Recursive-descent parser for VeriSpec (.vs) source files."""

from __future__ import annotations

from typing import Optional

from .ast_nodes import (
    AssignStmt,
    BinaryExpr,
    BoolLit,
    BreakStmt,
    CallExpr,
    ConstDecl,
    ContinueStmt,
    Expr,
    ExprStmt,
    FieldDecl,
    FieldExpr,
    FloatLit,
    FnDecl,
    ForStmt,
    IfStmt,
    IndexExpr,
    IntLit,
    LetStmt,
    ParallelForStmt,
    Param,
    Program,
    ReturnStmt,
    Span,
    Stmt,
    StrLit,
    StructDecl,
    StructLit,
    TryExpr,
    TypeRef,
    UnaryExpr,
    UncheckedBlock,
    VarExpr,
    WhileStmt,
)
from .lexer import Token


class ParseError(Exception):
    def __init__(self, code: str, message: str, span: Span, hint: str = ""):
        super().__init__(message)
        self.code = code
        self.message = message
        self.span = span
        self.hint = hint


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def cur(self) -> Token:
        return self.tokens[self.pos]

    def peek(self, offset: int = 1) -> Token:
        idx = min(self.pos + offset, len(self.tokens) - 1)
        return self.tokens[idx]

    def match(self, kind: str) -> Optional[Token]:
        if self.cur().kind == kind:
            tok = self.cur()
            self.pos += 1
            return tok
        return None

    def expect(self, kind: str, hint: str = "") -> Token:
        tok = self.cur()
        if tok.kind != kind:
            raise ParseError(
                "E_SYNTAX",
                f"Expected token {kind}, found {tok.kind} ({tok.value!r}).",
                tok.span,
                hint or f"Insert or fix {kind} at line {tok.span.line}.",
            )
        self.pos += 1
        return tok

    def parse_program(self) -> Program:
        self.expect("MODULE", "Every VeriSpec file must begin with 'module <name>'.")
        mod_tok = self.expect("IDENT", "Expected module identifier after 'module'.")
        self.match("SEMI")

        consts: list[ConstDecl] = []
        structs: list[StructDecl] = []
        functions: list[FnDecl] = []

        while self.cur().kind != "EOF":
            k = self.cur().kind
            if k == "CONST":
                consts.append(self.parse_const())
            elif k == "STRUCT":
                structs.append(self.parse_struct())
            elif k == "AT":
                functions.append(self.parse_fn())
            elif k == "FN":
                raise ParseError(
                    "E_MISSING_DOMAIN",
                    "Every function must declare a '@domain(<profile>)' attribute.",
                    self.cur().span,
                    "Add '@domain(compute|data|io|concurrent|audit)' immediately before 'fn'.",
                )
            else:
                raise ParseError(
                    "E_TOP_LEVEL",
                    f"Unexpected top-level token {self.cur().value!r}.",
                    self.cur().span,
                    "Only 'const', 'struct', and '@domain(...) fn' declarations are allowed at top level.",
                )

        return Program(mod_tok.value, consts, structs, functions)

    def parse_const(self) -> ConstDecl:
        sp = self.expect("CONST").span
        name = self.expect("IDENT").value
        self.expect("COLON", "Constants require an explicit type annotation.")
        tref = self.parse_type()
        self.expect("EQ")
        val = self.parse_expr()
        self.expect("SEMI")
        return ConstDecl(name, tref, val, sp)

    def parse_struct(self) -> StructDecl:
        sp = self.expect("STRUCT").span
        name = self.expect("IDENT").value
        self.expect("LBRACE")
        fields: list[FieldDecl] = []
        while self.cur().kind != "RBRACE":
            f_tok = self.expect("IDENT")
            self.expect("COLON")
            tref = self.parse_type()
            fields.append(FieldDecl(f_tok.value, tref, f_tok.span))
            if not self.match("COMMA"):
                self.match("SEMI")
                if self.cur().kind != "RBRACE":
                    continue
        self.expect("RBRACE")
        return StructDecl(name, fields, sp)

    def parse_type(self) -> TypeRef:
        tok = self.expect("IDENT", "Expected type name.")
        args: list[TypeRef] = []
        if self.match("LT"):
            args.append(self.parse_type())
            while self.match("COMMA"):
                args.append(self.parse_type())
            self.expect("GT", "Expected closing '>' in generic type.")
        return TypeRef(tok.value, args, tok.span)

    def parse_fn(self) -> FnDecl:
        sp = self.expect("AT").span
        attr_name = self.expect("IDENT").value
        if attr_name != "domain":
            raise ParseError("E_UNKNOWN_ATTR", f"Unknown attribute '@{attr_name}'.", sp, "Use '@domain(compute|data|io|concurrent|audit)'.")
        self.expect("LPAREN")
        domain_tok = self.expect("IDENT")
        self.expect("RPAREN")

        self.expect("FN")
        fn_name = self.expect("IDENT").value
        self.expect("LPAREN")
        params: list[Param] = []
        if self.cur().kind != "RPAREN":
            while True:
                p_tok = self.expect("IDENT")
                self.expect("COLON")
                p_type = self.parse_type()
                params.append(Param(p_tok.value, p_type, p_tok.span))
                if not self.match("COMMA"):
                    break
        self.expect("RPAREN")

        self.expect("ARROW", "Every function must specify an explicit return type '-> Type'.")
        ret_type = self.parse_type()

        if not self.match("EFFECTS"):
            raise ParseError(
                "E_MISSING_EFFECTS",
                f"Function '{fn_name}' is missing mandatory 'effects [...]' declaration.",
                self.cur().span,
                "Add 'effects [pure]' or list required effects such as 'effects [alloc, io]'.",
            )
        self.expect("LBRACKET")
        effects: list[str] = []
        if self.cur().kind != "RBRACKET":
            while True:
                eff_tok = self.cur()
                if eff_tok.kind in ("IDENT", "UNCHECKED"):
                    self.pos += 1
                    effects.append(eff_tok.value)
                else:
                    raise ParseError("E_BAD_EFFECT", f"Expected effect identifier, found {eff_tok.value!r}.", eff_tok.span)
                if not self.match("COMMA"):
                    break
        self.expect("RBRACKET")

        requires: list[Expr] = []
        ensures: list[Expr] = []
        while self.cur().kind in ("REQUIRES", "ENSURES"):
            if self.match("REQUIRES"):
                requires.append(self.parse_expr())
            elif self.match("ENSURES"):
                ensures.append(self.parse_expr())

        body = self.parse_block()
        return FnDecl(fn_name, domain_tok.value, params, ret_type, effects, requires, ensures, body, sp)

    def parse_block(self) -> list[Stmt]:
        self.expect("LBRACE")
        stmts: list[Stmt] = []
        while self.cur().kind != "RBRACE":
            if self.cur().kind == "EOF":
                raise ParseError("E_UNCLOSED_BLOCK", "Unexpected EOF before closing '}'.", self.cur().span)
            stmts.append(self.parse_stmt())
        self.expect("RBRACE")
        return stmts

    def parse_stmt(self) -> Stmt:
        k = self.cur().kind
        if k in ("LET", "VAR"):
            sp = self.cur().span
            mutable = k == "VAR"
            self.pos += 1
            name = self.expect("IDENT").value
            self.expect("COLON", "VeriSpec requires explicit type annotations on all local bindings.")
            tref = self.parse_type()
            self.expect("EQ")
            val = self.parse_expr()
            self.expect("SEMI")
            return LetStmt(name, mutable, tref, val, sp)

        if k == "RETURN":
            sp = self.cur().span
            self.pos += 1
            if self.match("SEMI"):
                return ReturnStmt(None, sp)
            val = self.parse_expr()
            self.expect("SEMI")
            return ReturnStmt(val, sp)

        if k == "IF":
            return self.parse_if()

        if k == "WHILE":
            sp = self.cur().span
            self.pos += 1
            cond = self.parse_expr()
            body = self.parse_block()
            return WhileStmt(cond, body, sp)

        if k == "FOR":
            sp = self.cur().span
            self.pos += 1
            vname = self.expect("IDENT").value
            self.expect("IN")
            start = self.parse_expr()
            self.expect("DOTDOT", "Use 'for i in start..end { ... }'.")
            end = self.parse_expr()
            body = self.parse_block()
            return ForStmt(vname, start, end, body, sp)

        if k == "PARALLEL_FOR":
            sp = self.cur().span
            self.pos += 1
            vname = self.expect("IDENT").value
            self.expect("IN")
            start = self.parse_expr()
            self.expect("DOTDOT")
            end = self.parse_expr()
            self.expect("INTO", "parallel_for requires 'into <out_array>' to statically isolate per-thread outputs.")
            out_arr = self.expect("IDENT").value
            body = self.parse_block()
            return ParallelForStmt(vname, start, end, out_arr, body, sp)

        if k == "UNCHECKED":
            sp = self.cur().span
            self.pos += 1
            body = self.parse_block()
            return UncheckedBlock(body, sp)

        if k == "BREAK":
            sp = self.cur().span
            self.pos += 1
            self.expect("SEMI")
            return BreakStmt(sp)

        if k == "CONTINUE":
            sp = self.cur().span
            self.pos += 1
            self.expect("SEMI")
            return ContinueStmt(sp)

        # Expression or assignment statement
        expr = self.parse_expr()
        if self.cur().kind in ("EQ", "PLUSEQ", "MINUSEQ", "STAREQ"):
            op_tok = self.cur()
            self.pos += 1
            rhs = self.parse_expr()
            self.expect("SEMI")
            return AssignStmt(expr, op_tok.value, rhs, op_tok.span)
        self.expect("SEMI")
        return ExprStmt(expr, expr.span)

    def parse_if(self) -> IfStmt:
        sp = self.expect("IF").span
        cond = self.parse_expr()
        then_body = self.parse_block()
        else_body: list[Stmt] = []
        if self.match("ELSE"):
            if self.cur().kind == "IF":
                else_body = [self.parse_if()]
            else:
                else_body = self.parse_block()
        return IfStmt(cond, then_body, else_body, sp)

    # ---- Expressions (standard precedence) ----

    def parse_expr(self) -> Expr:
        return self.parse_or()

    def parse_or(self) -> Expr:
        left = self.parse_and()
        while self.cur().kind == "OR":
            tok = self.cur()
            self.pos += 1
            right = self.parse_and()
            left = BinaryExpr("||", left, right, tok.span)
        return left

    def parse_and(self) -> Expr:
        left = self.parse_bitor()
        while self.cur().kind == "AND":
            tok = self.cur()
            self.pos += 1
            right = self.parse_bitor()
            left = BinaryExpr("&&", left, right, tok.span)
        return left

    def parse_bitor(self) -> Expr:
        left = self.parse_bitxor()
        while self.cur().kind == "PIPE":
            tok = self.cur()
            self.pos += 1
            right = self.parse_bitxor()
            left = BinaryExpr("|", left, right, tok.span)
        return left

    def parse_bitxor(self) -> Expr:
        left = self.parse_bitand()
        while self.cur().kind == "CARET":
            tok = self.cur()
            self.pos += 1
            right = self.parse_bitand()
            left = BinaryExpr("^", left, right, tok.span)
        return left

    def parse_bitand(self) -> Expr:
        left = self.parse_equality()
        while self.cur().kind == "AMP":
            tok = self.cur()
            self.pos += 1
            right = self.parse_equality()
            left = BinaryExpr("&", left, right, tok.span)
        return left

    def parse_equality(self) -> Expr:
        left = self.parse_comparison()
        while self.cur().kind in ("EQEQ", "NEQ"):
            tok = self.cur()
            self.pos += 1
            right = self.parse_comparison()
            left = BinaryExpr(tok.value, left, right, tok.span)
        return left

    def parse_comparison(self) -> Expr:
        left = self.parse_shift()
        while self.cur().kind in ("LT", "LTE", "GT", "GTE"):
            tok = self.cur()
            self.pos += 1
            right = self.parse_shift()
            left = BinaryExpr(tok.value, left, right, tok.span)
        return left

    def parse_shift(self) -> Expr:
        left = self.parse_term()
        while self.cur().kind in ("SHL", "SHR"):
            tok = self.cur()
            self.pos += 1
            right = self.parse_term()
            left = BinaryExpr(tok.value, left, right, tok.span)
        return left

    def parse_term(self) -> Expr:
        left = self.parse_factor()
        while self.cur().kind in ("PLUS", "MINUS"):
            tok = self.cur()
            self.pos += 1
            right = self.parse_factor()
            left = BinaryExpr(tok.value, left, right, tok.span)
        return left

    def parse_factor(self) -> Expr:
        left = self.parse_unary()
        while self.cur().kind in ("STAR", "SLASH", "PERCENT"):
            tok = self.cur()
            self.pos += 1
            right = self.parse_unary()
            left = BinaryExpr(tok.value, left, right, tok.span)
        return left

    def parse_unary(self) -> Expr:
        if self.cur().kind in ("MINUS", "BANG"):
            tok = self.cur()
            self.pos += 1
            return UnaryExpr(tok.value, self.parse_unary(), tok.span)
        if self.cur().kind == "TRY":
            tok = self.cur()
            self.pos += 1
            return TryExpr(self.parse_unary(), tok.span)
        return self.parse_postfix()

    def parse_postfix(self) -> Expr:
        expr = self.parse_primary()
        while True:
            if self.match("LBRACKET"):
                idx = self.parse_expr()
                self.expect("RBRACKET")
                expr = IndexExpr(expr, idx, expr.span)
            elif self.match("DOT"):
                f_tok = self.expect("IDENT")
                expr = FieldExpr(expr, f_tok.value, f_tok.span)
            else:
                break
        return expr

    def _looks_like_generic_call(self) -> bool:
        """Lookahead to distinguish `foo<T>(...)` from `x < y`."""
        if self.cur().kind != "LT":
            return False
        depth = 0
        j = self.pos
        while j < len(self.tokens):
            k = self.tokens[j].kind
            if k == "LT":
                depth += 1
            elif k == "GT":
                depth -= 1
                if depth == 0:
                    return j + 1 < len(self.tokens) and self.tokens[j + 1].kind == "LPAREN"
            elif k not in ("IDENT", "COMMA"):
                return False
            j += 1
        return False

    def parse_primary(self) -> Expr:
        tok = self.cur()
        if tok.kind == "INT":
            self.pos += 1
            val = int(tok.value, 16) if tok.value.lower().startswith("0x") else int(tok.value)
            return IntLit(val, tok.span)
        if tok.kind == "FLOAT":
            self.pos += 1
            return FloatLit(float(tok.value), tok.value, tok.span)
        if tok.kind == "TRUE":
            self.pos += 1
            return BoolLit(True, tok.span)
        if tok.kind == "FALSE":
            self.pos += 1
            return BoolLit(False, tok.span)
        if tok.kind == "STR":
            self.pos += 1
            return StrLit(tok.value, tok.span)
        if tok.kind == "LPAREN":
            self.pos += 1
            inner = self.parse_expr()
            self.expect("RPAREN")
            return inner
        if tok.kind == "IDENT":
            self.pos += 1
            name = tok.value
            # Generic function call: array_new<f64>(n)
            if self._looks_like_generic_call():
                self.expect("LT")
                targs = [self.parse_type()]
                while self.match("COMMA"):
                    targs.append(self.parse_type())
                self.expect("GT")
                self.expect("LPAREN")
                args: list[Expr] = []
                if self.cur().kind != "RPAREN":
                    while True:
                        args.append(self.parse_expr())
                        if not self.match("COMMA"):
                            break
                self.expect("RPAREN")
                return CallExpr(name, targs, args, tok.span)
            # Normal function call: foo(a, b)
            if self.match("LPAREN"):
                args = []
                if self.cur().kind != "RPAREN":
                    while True:
                        args.append(self.parse_expr())
                        if not self.match("COMMA"):
                            break
                self.expect("RPAREN")
                return CallExpr(name, [], args, tok.span)
            # Struct literal: Account { balance: ... } (only when uppercase type name + '{' + ident ':')
            if name[0].isupper() and self.cur().kind == "LBRACE" and self.peek(1).kind == "IDENT" and self.peek(2).kind == "COLON":
                self.expect("LBRACE")
                fields: list[tuple[str, Expr]] = []
                while self.cur().kind != "RBRACE":
                    fn = self.expect("IDENT").value
                    self.expect("COLON")
                    fv = self.parse_expr()
                    fields.append((fn, fv))
                    if not self.match("COMMA"):
                        break
                self.expect("RBRACE")
                return StructLit(name, fields, tok.span)
            return VarExpr(name, tok.span)

        raise ParseError("E_EXPECTED_EXPR", f"Expected expression, found {tok.kind} ({tok.value!r}).", tok.span)
