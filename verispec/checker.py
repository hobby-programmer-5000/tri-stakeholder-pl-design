"""Static semantic, type, effect, contract, parallel-safety, and working-memory checker for VeriSpec."""

from __future__ import annotations

from dataclasses import dataclass, field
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
    FieldExpr,
    FloatLit,
    FnDecl,
    ForStmt,
    IfStmt,
    IndexExpr,
    IntLit,
    LetStmt,
    ParallelForStmt,
    PRIMITIVE_TYPES,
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
    VALID_DOMAINS,
    VALID_EFFECTS,
    VarExpr,
    WhileStmt,
)


T_I32 = TypeRef("i32")
T_I64 = TypeRef("i64")
T_U64 = TypeRef("u64")
T_F64 = TypeRef("f64")
T_BOOL = TypeRef("bool")
T_VOID = TypeRef("void")
T_STR = TypeRef("str")
T_FIXED64 = TypeRef("fixed64")
T_MAPU64 = TypeRef("MapU64")
T_FILEREADER = TypeRef("FileReader")

NUMERIC_TYPES = {"i32", "i64", "u64", "f64", "fixed64"}
INT_TYPES = {"i32", "i64", "u64"}
BUILTIN_TYPES = set(PRIMITIVE_TYPES) | {"Array", "Result", "MapU64", "FileReader"}


@dataclass
class Diagnostic:
    code: str
    severity: str  # "error" | "warning"
    line: int
    col: int
    function: str
    message: str
    hint: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "severity": self.severity,
            "line": self.line,
            "col": self.col,
            "function": self.function,
            "message": self.message,
            "hint": self.hint,
        }


@dataclass
class FnMetrics:
    name: str
    domain: str
    declared_effects: list[str]
    used_effects: set[str] = field(default_factory=set)
    requires_count: int = 0
    ensures_count: int = 0
    mutable_vars: int = 0
    immutable_vars: int = 0
    cyclomatic_complexity: int = 1
    unchecked_blocks: int = 0
    parallel_loops: int = 0
    loc: int = 0


@dataclass
class VarInfo:
    type_ref: TypeRef
    mutable: bool
    scope_depth: int


class Checker:
    def __init__(self, program: Program):
        self.program = program
        self.diagnostics: list[Diagnostic] = []
        self.structs: dict[str, StructDecl] = {}
        self.consts: dict[str, ConstDecl] = {}
        self.functions: dict[str, FnDecl] = {}
        self.metrics: dict[str, FnMetrics] = {}

        # Current function state
        self.cur_fn: Optional[FnDecl] = None
        self.cur_metrics: Optional[FnMetrics] = None
        self.cur_effects: set[str] = set()
        self.in_unchecked: bool = False
        self.in_contract: bool = False
        self.parallel_ctx: Optional[tuple[str, str, int]] = None  # (loop_var, out_array_name, outer_scope_depth)
        self.scopes: list[dict[str, VarInfo]] = []

    def err(self, code: str, span: Span, msg: str, hint: str = "") -> None:
        fn_name = self.cur_fn.name if self.cur_fn else "<module>"
        self.diagnostics.append(Diagnostic(code, "error", span.line, span.col, fn_name, msg, hint))

    def warn(self, code: str, span: Span, msg: str, hint: str = "") -> None:
        fn_name = self.cur_fn.name if self.cur_fn else "<module>"
        self.diagnostics.append(Diagnostic(code, "warning", span.line, span.col, fn_name, msg, hint))

    def has_errors(self) -> bool:
        return any(d.severity == "error" for d in self.diagnostics)

    def _valid_type(self, t: TypeRef) -> bool:
        if t.name in PRIMITIVE_TYPES or t.name in ("MapU64", "FileReader"):
            return len(t.args) == 0
        if t.name == "Array":
            return len(t.args) == 1 and self._valid_type(t.args[0])
        if t.name == "Result":
            return len(t.args) == 2 and self._valid_type(t.args[0]) and t.args[1] == T_I32
        if t.name in self.structs:
            return len(t.args) == 0
        return False

    def check(self) -> tuple[list[Diagnostic], dict[str, FnMetrics]]:
        # 1. Register structs
        for s in self.program.structs:
            if s.name in self.structs or s.name in BUILTIN_TYPES:
                self.err("E_DUP_STRUCT", s.span, f"Duplicate or reserved struct name '{s.name}'.")
            self.structs[s.name] = s

        for s in self.program.structs:
            seen_f: set[str] = set()
            for f in s.fields:
                if f.name in seen_f:
                    self.err("E_DUP_FIELD", f.span, f"Duplicate field '{f.name}' in struct '{s.name}'.")
                seen_f.add(f.name)
                if not self._valid_type(f.type_ref):
                    self.err("E_UNKNOWN_TYPE", f.type_ref.span, f"Unknown type '{f.type_ref.pretty()}'.")

        # 2. Register consts
        self.scopes = [{}]
        for c in self.program.consts:
            if c.name in self.consts:
                self.err("E_DUP_CONST", c.span, f"Duplicate constant '{c.name}'.")
            if not self._valid_type(c.type_ref):
                self.err("E_UNKNOWN_TYPE", c.type_ref.span, f"Unknown type '{c.type_ref.pretty()}'.")
            val_t = self.check_expr(c.value, expected=c.type_ref)
            if val_t and val_t != c.type_ref:
                self.err(
                    "E_TYPE_MISMATCH",
                    c.span,
                    f"Constant '{c.name}' declared as '{c.type_ref.pretty()}', got '{val_t.pretty()}'.",
                    f"Wrap value in explicit cast '{c.type_ref.pretty()}(...)' or fix the literal.",
                )
            self.consts[c.name] = c
            self.scopes[0][c.name] = VarInfo(c.type_ref, mutable=False, scope_depth=0)

        # 3. Register function headers & validate domain/effects/types
        for fn in self.program.functions:
            if fn.name in self.functions:
                self.err("E_DUP_FN", fn.span, f"Duplicate function '{fn.name}'.")
            self.functions[fn.name] = fn
            self.cur_fn = fn
            if fn.domain not in VALID_DOMAINS:
                self.err(
                    "E_INVALID_DOMAIN",
                    fn.span,
                    f"Unknown domain profile '{fn.domain}'.",
                    f"Use one of: {', '.join(VALID_DOMAINS)}.",
                )
            eff_set: set[str] = set()
            for e in fn.effects:
                if e not in VALID_EFFECTS:
                    self.err("E_UNKNOWN_EFFECT", fn.span, f"Unknown effect '{e}'.", f"Valid effects: {', '.join(VALID_EFFECTS)}.")
                eff_set.add(e)
            if not eff_set:
                self.err("E_EMPTY_EFFECTS", fn.span, f"Function '{fn.name}' must declare at least 'pure' or concrete effects.")
            if "pure" in eff_set and len(eff_set) > 1:
                self.err(
                    "E_INVALID_EFFECT_SET",
                    fn.span,
                    f"Function '{fn.name}' cannot combine 'pure' with side effects {sorted(eff_set - {'pure'})}.",
                    "Remove 'pure' from the effects list.",
                )
            if not self._valid_type(fn.ret_type):
                self.err("E_UNKNOWN_TYPE", fn.ret_type.span, f"Unknown return type '{fn.ret_type.pretty()}'.")
            for p in fn.params:
                if not self._valid_type(p.type_ref):
                    self.err("E_UNKNOWN_TYPE", p.type_ref.span, f"Unknown parameter type '{p.type_ref.pretty()}'.")
            self.cur_fn = None

        # 4. Check each function body, contracts, effects, and metrics
        for fn in self.program.functions:
            self.check_fn(fn)

        return self.diagnostics, self.metrics

    def _effective_effects(self, declared: list[str]) -> set[str]:
        return set(e for e in declared if e != "pure")

    def _require_effect(self, eff: str, span: Span, reason: str) -> None:
        if self.in_contract:
            self.err(
                "E_CONTRACT_IMPURE",
                span,
                f"Contract expression cannot perform effect '{eff}' ({reason}).",
                "Contracts must be pure boolean expressions.",
            )
            return
        if self.cur_metrics is not None:
            self.cur_metrics.used_effects.add(eff)
        if eff not in self.cur_effects:
            fn_name = self.cur_fn.name if self.cur_fn else "<module>"
            decl = self.cur_fn.effects if self.cur_fn else []
            self.err(
                "E_EFFECT_VIOLATION",
                span,
                f"Function '{fn_name}' declares effects {decl}, which forbids '{eff}' required by {reason}.",
                f"Add '{eff}' to 'effects [...]' of '{fn_name}' or refactor to keep it pure.",
            )

    def _lookup(self, name: str) -> Optional[VarInfo]:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def check_fn(self, fn: FnDecl) -> None:
        self.cur_fn = fn
        self.cur_effects = self._effective_effects(fn.effects)
        m = FnMetrics(
            name=fn.name,
            domain=fn.domain,
            declared_effects=list(fn.effects),
            requires_count=len(fn.requires),
            ensures_count=len(fn.ensures),
        )
        self.cur_metrics = m
        self.metrics[fn.name] = m

        self.scopes.append({})
        depth = len(self.scopes) - 1
        for p in fn.params:
            if p.name in self.scopes[-1]:
                self.err("E_DUP_PARAM", p.span, f"Duplicate parameter '{p.name}'.")
            self.scopes[-1][p.name] = VarInfo(p.type_ref, mutable=False, scope_depth=depth)

        # Check requires contracts (pure bool)
        self.in_contract = True
        for req in fn.requires:
            rt = self.check_expr(req, expected=T_BOOL)
            if rt and rt != T_BOOL:
                self.err("E_CONTRACT_NOT_BOOL", req.span, f"'requires' contract must be bool, got '{rt.pretty()}'.")

        # Check ensures contracts (pure bool, with 'result' bound)
        if fn.ensures:
            self.scopes.append({"result": VarInfo(fn.ret_type, mutable=False, scope_depth=len(self.scopes))})
            for ens in fn.ensures:
                et = self.check_expr(ens, expected=T_BOOL)
                if et and et != T_BOOL:
                    self.err("E_CONTRACT_NOT_BOOL", ens.span, f"'ensures' contract must be bool, got '{et.pretty()}'.")
            self.scopes.pop()
        self.in_contract = False

        # Audit-domain contract completeness advisory
        if fn.domain == "audit" and fn.name != "main" and (len(fn.requires) + len(fn.ensures) == 0):
            self.warn(
                "W_AUDIT_NO_CONTRACT",
                fn.span,
                f"Function '{fn.name}' in @domain(audit) has no requires/ensures contracts.",
                "Add explicit requires/ensures invariants to aid human auditing.",
            )

        # Check body
        for st in fn.body:
            self.check_stmt(st)

        # Working-memory cognitive load check (Crichton et al., 2021: ~7 variable-value pairs)
        if m.mutable_vars > 7:
            self.warn(
                "W_WORKING_MEMORY_LOAD",
                fn.span,
                f"Function '{fn.name}' declares {m.mutable_vars} mutable local variables (exceeds ~7 working-memory bound).",
                "Decompose into smaller pure helper functions to reduce human review cognitive load.",
            )

        self.scopes.pop()
        self.cur_fn = None
        self.cur_metrics = None

    def check_stmt(self, st: Stmt) -> None:
        if isinstance(st, LetStmt):
            if not self._valid_type(st.type_ref):
                self.err("E_UNKNOWN_TYPE", st.type_ref.span, f"Unknown type '{st.type_ref.pretty()}'.")
            vt = self.check_expr(st.value, expected=st.type_ref)
            if vt and vt != st.type_ref:
                self.err(
                    "E_TYPE_MISMATCH",
                    st.span,
                    f"Cannot bind value of type '{vt.pretty()}' to '{st.name}: {st.type_ref.pretty()}'.",
                    f"Use explicit cast or fix expression type to '{st.type_ref.pretty()}'.",
                )
            if st.name in self.scopes[-1]:
                self.err("E_DUP_VAR", st.span, f"Variable '{st.name}' already declared in this scope.")
            self.scopes[-1][st.name] = VarInfo(st.type_ref, mutable=st.mutable, scope_depth=len(self.scopes) - 1)
            if self.cur_metrics:
                if st.mutable:
                    self.cur_metrics.mutable_vars += 1
                else:
                    self.cur_metrics.immutable_vars += 1
            return

        if isinstance(st, AssignStmt):
            lhs_t = self.check_expr(st.target)
            rhs_t = self.check_expr(st.value, expected=lhs_t)
            # Immutability & parallel race safety check
            if isinstance(st.target, VarExpr):
                info = self._lookup(st.target.name)
                if info is not None:
                    if not info.mutable:
                        self.err(
                            "E_IMMUTABLE_ASSIGN",
                            st.span,
                            f"Cannot assign to immutable binding '{st.target.name}'.",
                            f"Declare '{st.target.name}' with 'var' if mutation is intended.",
                        )
                    if self.parallel_ctx is not None:
                        _, _, outer_depth = self.parallel_ctx
                        if info.scope_depth <= outer_depth:
                            self.err(
                                "E_PARALLEL_RACE",
                                st.span,
                                f"Cannot mutate outer variable '{st.target.name}' inside parallel_for.",
                                "Write per-worker results exclusively to '<out_array>[<tid>]'.",
                            )
            elif isinstance(st.target, IndexExpr):
                if self.parallel_ctx is not None:
                    loop_var, out_arr, outer_depth = self.parallel_ctx
                    if isinstance(st.target.target, VarExpr):
                        arr_name = st.target.target.name
                        arr_info = self._lookup(arr_name)
                        if arr_info is not None and arr_info.scope_depth <= outer_depth:
                            if arr_name != out_arr or not (
                                isinstance(st.target.index, VarExpr) and st.target.index.name == loop_var
                            ):
                                self.err(
                                    "E_PARALLEL_RACE",
                                    st.span,
                                    f"Outer array write '{arr_name}[...]' inside parallel_for may cause a data race.",
                                    f"Only '{out_arr}[{loop_var}]' may be written to outer state inside parallel_for.",
                                )
            elif isinstance(st.target, FieldExpr):
                # Find root var
                root = st.target.target
                while isinstance(root, FieldExpr):
                    root = root.target
                if isinstance(root, VarExpr):
                    info = self._lookup(root.name)
                    if info is not None and not info.mutable:
                        self.err("E_IMMUTABLE_ASSIGN", st.span, f"Cannot mutate field of immutable binding '{root.name}'.")
                    if self.parallel_ctx is not None and info is not None and info.scope_depth <= self.parallel_ctx[2]:
                        self.err("E_PARALLEL_RACE", st.span, f"Cannot mutate outer struct '{root.name}' inside parallel_for.")
            else:
                self.err("E_BAD_ASSIGN_TARGET", st.span, "Invalid assignment target.")

            if lhs_t and rhs_t and lhs_t != rhs_t:
                self.err(
                    "E_TYPE_MISMATCH",
                    st.span,
                    f"Assignment type mismatch: left is '{lhs_t.pretty()}', right is '{rhs_t.pretty()}'.",
                )
            if st.op in ("+=", "-=", "*=") and lhs_t and lhs_t.name not in NUMERIC_TYPES:
                self.err("E_BAD_OP", st.span, f"Compound assignment '{st.op}' requires numeric type, got '{lhs_t.pretty()}'.")
            return

        if isinstance(st, ReturnStmt):
            assert self.cur_fn is not None
            if st.value is None:
                if self.cur_fn.ret_type != T_VOID:
                    self.err("E_MISSING_RETURN_VAL", st.span, f"Function '{self.cur_fn.name}' must return '{self.cur_fn.ret_type.pretty()}'.")
            else:
                vt = self.check_expr(st.value, expected=self.cur_fn.ret_type)
                if vt and vt != self.cur_fn.ret_type:
                    self.err(
                        "E_RETURN_TYPE_MISMATCH",
                        st.span,
                        f"Return type mismatch in '{self.cur_fn.name}': expected '{self.cur_fn.ret_type.pretty()}', got '{vt.pretty()}'.",
                    )
            return

        if isinstance(st, IfStmt):
            if self.cur_metrics:
                self.cur_metrics.cyclomatic_complexity += 1
            ct = self.check_expr(st.cond, expected=T_BOOL)
            if ct and ct != T_BOOL:
                self.err("E_COND_NOT_BOOL", st.cond.span, f"'if' condition must be bool, got '{ct.pretty()}'.")
            self.scopes.append({})
            for s in st.then_body:
                self.check_stmt(s)
            self.scopes.pop()
            if st.else_body:
                self.scopes.append({})
                for s in st.else_body:
                    self.check_stmt(s)
                self.scopes.pop()
            return

        if isinstance(st, WhileStmt):
            if self.cur_metrics:
                self.cur_metrics.cyclomatic_complexity += 1
            ct = self.check_expr(st.cond, expected=T_BOOL)
            if ct and ct != T_BOOL:
                self.err("E_COND_NOT_BOOL", st.cond.span, f"'while' condition must be bool, got '{ct.pretty()}'.")
            self.scopes.append({})
            for s in st.body:
                self.check_stmt(s)
            self.scopes.pop()
            return

        if isinstance(st, ForStmt):
            if self.cur_metrics:
                self.cur_metrics.cyclomatic_complexity += 1
            st_t = self.check_expr(st.start, expected=T_I64)
            en_t = self.check_expr(st.end, expected=T_I64)
            if st_t and st_t != T_I64:
                self.err("E_TYPE_MISMATCH", st.start.span, f"'for' start bound must be i64, got '{st_t.pretty()}'.")
            if en_t and en_t != T_I64:
                self.err("E_TYPE_MISMATCH", st.end.span, f"'for' end bound must be i64, got '{en_t.pretty()}'.")
            self.scopes.append({st.var_name: VarInfo(T_I64, mutable=False, scope_depth=len(self.scopes))})
            for s in st.body:
                self.check_stmt(s)
            self.scopes.pop()
            return

        if isinstance(st, ParallelForStmt):
            self._require_effect("parallel", st.span, "parallel_for statement")
            if self.cur_metrics:
                self.cur_metrics.cyclomatic_complexity += 1
                self.cur_metrics.parallel_loops += 1
            st_t = self.check_expr(st.start, expected=T_I64)
            en_t = self.check_expr(st.end, expected=T_I64)
            if st_t and st_t != T_I64:
                self.err("E_TYPE_MISMATCH", st.start.span, f"parallel_for start must be i64, got '{st_t.pretty()}'.")
            if en_t and en_t != T_I64:
                self.err("E_TYPE_MISMATCH", st.end.span, f"parallel_for end must be i64, got '{en_t.pretty()}'.")
            out_info = self._lookup(st.out_array)
            if out_info is None or out_info.type_ref.name != "Array":
                self.err(
                    "E_PARALLEL_OUT_ARRAY",
                    st.span,
                    f"parallel_for 'into {st.out_array}' must refer to a declared Array<T>.",
                )
            outer_depth = len(self.scopes) - 1
            prev_pctx = self.parallel_ctx
            self.parallel_ctx = (st.var_name, st.out_array, outer_depth)
            self.scopes.append({st.var_name: VarInfo(T_I64, mutable=False, scope_depth=len(self.scopes))})
            for s in st.body:
                self.check_stmt(s)
            self.scopes.pop()
            self.parallel_ctx = prev_pctx
            return

        if isinstance(st, UncheckedBlock):
            self._require_effect("unchecked", st.span, "unchecked block")
            if self.cur_metrics:
                self.cur_metrics.unchecked_blocks += 1
            prev = self.in_unchecked
            self.in_unchecked = True
            self.scopes.append({})
            for s in st.body:
                self.check_stmt(s)
            self.scopes.pop()
            self.in_unchecked = prev
            return

        if isinstance(st, ExprStmt):
            et = self.check_expr(st.expr)
            if et and et.name == "Result":
                self.err(
                    "E_UNUSED_RESULT",
                    st.span,
                    f"Result value of type '{et.pretty()}' must not be ignored.",
                    "Bind the Result to a variable, inspect with 'is_ok(...)', or propagate with 'try'.",
                )
            return

        if isinstance(st, (BreakStmt, ContinueStmt)):
            return

    def check_expr(self, expr: Expr, expected: Optional[TypeRef] = None) -> Optional[TypeRef]:
        t = self._check_expr_inner(expr, expected)
        expr.inferred_type = t
        return t

    def _check_expr_inner(self, expr: Expr, expected: Optional[TypeRef]) -> Optional[TypeRef]:
        if isinstance(expr, IntLit):
            if expected and expected.name in INT_TYPES:
                return expected
            return T_I64

        if isinstance(expr, FloatLit):
            return T_F64

        if isinstance(expr, BoolLit):
            return T_BOOL

        if isinstance(expr, StrLit):
            return T_STR

        if isinstance(expr, VarExpr):
            info = self._lookup(expr.name)
            if info is None:
                self.err("E_UNDEFINED_VAR", expr.span, f"Undefined identifier '{expr.name}'.")
                return None
            return info.type_ref

        if isinstance(expr, UnaryExpr):
            ot = self.check_expr(expr.operand, expected=expected)
            if expr.op == "!":
                if ot and ot != T_BOOL:
                    self.err("E_TYPE_MISMATCH", expr.span, f"Unary '!' requires bool, got '{ot.pretty()}'.")
                return T_BOOL
            if expr.op == "-":
                if ot and ot.name not in ("i32", "i64", "f64", "fixed64"):
                    self.err("E_TYPE_MISMATCH", expr.span, f"Unary '-' requires signed numeric type, got '{ot.pretty()}'.")
                return ot
            return ot

        if isinstance(expr, TryExpr):
            assert self.cur_fn is not None
            it = self.check_expr(expr.expr)
            if it is None:
                return None
            if it.name != "Result":
                self.err("E_TRY_NON_RESULT", expr.span, f"'try' requires Result<T, i32>, got '{it.pretty()}'.")
                return None
            if self.cur_fn.ret_type.name != "Result":
                self.err(
                    "E_TRY_IN_NON_RESULT_FN",
                    expr.span,
                    f"'try' used inside function '{self.cur_fn.name}' which returns '{self.cur_fn.ret_type.pretty()}', not Result.",
                )
            return it.args[0]

        if isinstance(expr, BinaryExpr):
            lt = self.check_expr(expr.left, expected=expected if expr.op in ("+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>") else None)
            rt = self.check_expr(expr.right, expected=lt)
            if lt is None or rt is None:
                return None
            if expr.op in ("&&", "||"):
                if lt != T_BOOL or rt != T_BOOL:
                    self.err("E_TYPE_MISMATCH", expr.span, f"Logical '{expr.op}' requires bool operands, got '{lt.pretty()}' and '{rt.pretty()}'.")
                return T_BOOL
            if expr.op in ("==", "!=", "<", "<=", ">", ">="):
                if lt != rt:
                    self.err(
                        "E_TYPE_MISMATCH",
                        expr.span,
                        f"Comparison '{expr.op}' forbids implicit coercion between '{lt.pretty()}' and '{rt.pretty()}'.",
                        "Cast one operand explicitly.",
                    )
                return T_BOOL
            if expr.op in ("&", "|", "^", "<<", ">>"):
                if lt != rt or lt.name not in INT_TYPES:
                    self.err("E_TYPE_MISMATCH", expr.span, f"Bitwise '{expr.op}' requires matching integer types, got '{lt.pretty()}' and '{rt.pretty()}'.")
                return lt
            # Arithmetic
            if lt != rt:
                self.err(
                    "E_TYPE_MISMATCH",
                    expr.span,
                    f"Operator '{expr.op}' forbids implicit coercion between '{lt.pretty()}' and '{rt.pretty()}'.",
                    "Use an explicit cast such as i64(...), f64(...), or fixed64(...).",
                )
                return lt
            if lt.name not in NUMERIC_TYPES:
                self.err("E_TYPE_MISMATCH", expr.span, f"Operator '{expr.op}' requires numeric type, got '{lt.pretty()}'.")
            if lt == T_FIXED64 and expr.op in ("*", "/"):
                self.err(
                    "E_FIXED64_OP",
                    expr.span,
                    "Direct '*' or '/' on fixed64 is forbidden to prevent silent scale drift.",
                    "Use 'fixed64_mul_bps(amount, bps)' for exact half-up scaled multiplication.",
                )
            return lt

        if isinstance(expr, IndexExpr):
            tt = self.check_expr(expr.target)
            it = self.check_expr(expr.index, expected=T_I64)
            if it and it != T_I64:
                self.err("E_TYPE_MISMATCH", expr.index.span, f"Array index must be i64, got '{it.pretty()}'.")
            if tt is None:
                return None
            if tt.name != "Array" or len(tt.args) != 1:
                self.err("E_NOT_INDEXABLE", expr.span, f"Type '{tt.pretty()}' is not indexable.")
                return None
            return tt.args[0]

        if isinstance(expr, FieldExpr):
            tt = self.check_expr(expr.target)
            if tt is None:
                return None
            if tt.name not in self.structs:
                self.err("E_NO_FIELD", expr.span, f"Type '{tt.pretty()}' has no fields.")
                return None
            sdecl = self.structs[tt.name]
            for f in sdecl.fields:
                if f.name == expr.field_name:
                    return f.type_ref
            self.err("E_NO_FIELD", expr.span, f"Struct '{tt.name}' has no field '{expr.field_name}'.")
            return None

        if isinstance(expr, StructLit):
            if expr.struct_name not in self.structs:
                self.err("E_UNKNOWN_STRUCT", expr.span, f"Unknown struct '{expr.struct_name}'.")
                return None
            sdecl = self.structs[expr.struct_name]
            expected_fields = {f.name: f.type_ref for f in sdecl.fields}
            provided: set[str] = set()
            for fname, fval in expr.fields:
                if fname not in expected_fields:
                    self.err("E_UNKNOWN_FIELD", fval.span, f"Struct '{sdecl.name}' has no field '{fname}'.")
                    continue
                ft = self.check_expr(fval, expected=expected_fields[fname])
                if ft and ft != expected_fields[fname]:
                    self.err("E_TYPE_MISMATCH", fval.span, f"Field '{fname}' expects '{expected_fields[fname].pretty()}', got '{ft.pretty()}'.")
                provided.add(fname)
            missing = set(expected_fields.keys()) - provided
            if missing:
                self.err("E_MISSING_FIELDS", expr.span, f"Struct '{sdecl.name}' literal missing fields: {sorted(missing)}.")
            return TypeRef(sdecl.name, [], expr.span)

        if isinstance(expr, CallExpr):
            return self.check_call(expr, expected)

        return None

    def check_call(self, expr: CallExpr, expected: Optional[TypeRef]) -> Optional[TypeRef]:
        name = expr.callee
        # 1. Explicit cast primitives
        if name in ("i32", "i64", "u64", "f64"):
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, f"Cast '{name}(x)' expects 1 argument.")
                return TypeRef(name)
            at = self.check_expr(expr.args[0])
            if at and at.name not in ("i32", "i64", "u64", "f64", "bool"):
                self.err("E_BAD_CAST", expr.span, f"Cannot cast '{at.pretty()}' to '{name}'.")
            return TypeRef(name)

        if name == "fixed64":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "fixed64(cents) expects 1 integer argument.")
                return T_FIXED64
            at = self.check_expr(expr.args[0], expected=T_I64)
            if at and at.name not in ("i32", "i64"):
                self.err(
                    "E_FIXED64_FLOAT_CAST",
                    expr.span,
                    f"Cannot construct fixed64 directly from '{at.pretty()}' (prevents binary floating-point rounding drift).",
                    "Pass exact integer minor units (i64 cents) to fixed64(...).",
                )
            return T_FIXED64

        if name == "fixed64_raw":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "fixed64_raw(x) expects 1 argument.")
                return T_I64
            at = self.check_expr(expr.args[0], expected=T_FIXED64)
            if at and at != T_FIXED64:
                self.err("E_TYPE_MISMATCH", expr.span, f"fixed64_raw expects fixed64, got '{at.pretty()}'.")
            return T_I64

        if name == "fixed64_mul_bps":
            if len(expr.args) != 2:
                self.err("E_ARITY", expr.span, "fixed64_mul_bps(amount, bps) expects 2 arguments.")
                return T_FIXED64
            t0 = self.check_expr(expr.args[0], expected=T_FIXED64)
            t1 = self.check_expr(expr.args[1], expected=T_I64)
            if t0 and t0 != T_FIXED64:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected fixed64, got '{t0.pretty()}'.")
            if t1 and t1 != T_I64:
                self.err("E_TYPE_MISMATCH", expr.args[1].span, f"Expected i64 bps, got '{t1.pretty()}'.")
            return T_FIXED64

        # 2. Pure math helpers
        if name in ("abs_f64", "sqrt_f64"):
            t0 = self.check_expr(expr.args[0], expected=T_F64) if len(expr.args) == 1 else None
            if len(expr.args) != 1 or (t0 and t0 != T_F64):
                self.err("E_TYPE_MISMATCH", expr.span, f"'{name}' expects (f64).")
            return T_F64

        if name == "abs_i64":
            t0 = self.check_expr(expr.args[0], expected=T_I64) if len(expr.args) == 1 else None
            if len(expr.args) != 1 or (t0 and t0 != T_I64):
                self.err("E_TYPE_MISMATCH", expr.span, "abs_i64 expects (i64).")
            return T_I64

        if name in ("min_i64", "max_i64"):
            if len(expr.args) != 2:
                self.err("E_ARITY", expr.span, f"'{name}' expects 2 i64 arguments.")
                return T_I64
            for a in expr.args:
                at = self.check_expr(a, expected=T_I64)
                if at and at != T_I64:
                    self.err("E_TYPE_MISMATCH", a.span, f"'{name}' expects i64, got '{at.pretty()}'.")
            return T_I64

        # 3. Result constructors & accessors
        if name == "ok":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "ok(val) expects 1 argument.")
                return None
            exp_inner = expected.args[0] if (expected and expected.name == "Result" and expected.args) else None
            vt = self.check_expr(expr.args[0], expected=exp_inner)
            return TypeRef("Result", [vt or T_I64, T_I32], expr.span)

        if name == "err":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "err(code) expects 1 i32 argument.")
                return None
            ct = self.check_expr(expr.args[0], expected=T_I32)
            if ct and ct != T_I32:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"err code must be i32, got '{ct.pretty()}'.")
            if expr.type_args:
                return TypeRef("Result", [expr.type_args[0], T_I32], expr.span)
            if expected and expected.name == "Result" and expected.args:
                return expected
            self.err("E_AMBIGUOUS_ERR", expr.span, "Cannot infer Result<T, i32> type for err(...); specify err<T>(code).")
            return None

        if name == "is_ok":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "is_ok(res) expects 1 argument.")
                return T_BOOL
            rt = self.check_expr(expr.args[0])
            if rt and rt.name != "Result":
                self.err("E_TYPE_MISMATCH", expr.span, f"is_ok expects Result<T, i32>, got '{rt.pretty()}'.")
            return T_BOOL

        if name == "unwrap":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "unwrap(res) expects 1 argument.")
                return None
            rt = self.check_expr(expr.args[0])
            if rt and rt.name != "Result":
                self.err("E_TYPE_MISMATCH", expr.span, f"unwrap expects Result<T, i32>, got '{rt.pretty()}'.")
                return None
            return rt.args[0] if rt else None

        if name == "err_code":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "err_code(res) expects 1 argument.")
                return T_I32
            rt = self.check_expr(expr.args[0])
            if rt and rt.name != "Result":
                self.err("E_TYPE_MISMATCH", expr.span, f"err_code expects Result<T, i32>, got '{rt.pretty()}'.")
            return T_I32

        # 4. Arrays
        if name in ("array_new", "array_with_cap"):
            self._require_effect("alloc", expr.span, f"built-in '{name}'")
            if len(expr.type_args) != 1 or not self._valid_type(expr.type_args[0]):
                self.err("E_BAD_TYPE_ARG", expr.span, f"'{name}<T>(n)' requires 1 valid type argument.")
                return None
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, f"'{name}<T>(n)' requires 1 i64 length/capacity argument.")
            else:
                lt = self.check_expr(expr.args[0], expected=T_I64)
                if lt and lt != T_I64:
                    self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected i64, got '{lt.pretty()}'.")
            return TypeRef("Array", [expr.type_args[0]], expr.span)

        if name == "array_len":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "array_len(a) expects 1 argument.")
                return T_I64
            at = self.check_expr(expr.args[0])
            if at and at.name != "Array":
                self.err("E_TYPE_MISMATCH", expr.span, f"array_len expects Array<T>, got '{at.pretty()}'.")
            return T_I64

        if name == "array_push":
            self._require_effect("alloc", expr.span, "built-in 'array_push'")
            if len(expr.args) != 2:
                self.err("E_ARITY", expr.span, "array_push(a, val) expects 2 arguments.")
                return T_VOID
            at = self.check_expr(expr.args[0])
            elem_t = at.args[0] if (at and at.name == "Array") else None
            vt = self.check_expr(expr.args[1], expected=elem_t)
            if at and at.name != "Array":
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected Array<T>, got '{at.pretty()}'.")
            elif elem_t and vt and elem_t != vt:
                self.err("E_TYPE_MISMATCH", expr.args[1].span, f"array_push element expects '{elem_t.pretty()}', got '{vt.pretty()}'.")
            return T_VOID

        if name == "array_pop":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "array_pop(a) expects 1 argument.")
                return None
            at = self.check_expr(expr.args[0])
            if at and at.name != "Array":
                self.err("E_TYPE_MISMATCH", expr.span, f"array_pop expects Array<T>, got '{at.pretty()}'.")
                return None
            return at.args[0] if at else None

        if name == "array_clear":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "array_clear(a) expects 1 argument.")
                return T_VOID
            at = self.check_expr(expr.args[0])
            if at and at.name != "Array":
                self.err("E_TYPE_MISMATCH", expr.span, f"array_clear expects Array<T>, got '{at.pretty()}'.")
            return T_VOID

        if name == "array_free":
            self._require_effect("alloc", expr.span, "built-in 'array_free'")
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "array_free(a) expects 1 argument.")
                return T_VOID
            at = self.check_expr(expr.args[0])
            if at and at.name != "Array":
                self.err("E_TYPE_MISMATCH", expr.span, f"array_free expects Array<T>, got '{at.pretty()}'.")
            return T_VOID

        # 5. HashMap (MapU64: u64 -> i64)
        if name == "map_new":
            self._require_effect("alloc", expr.span, "built-in 'map_new'")
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "map_new(cap) expects 1 i64 argument.")
                return T_MAPU64
            lt = self.check_expr(expr.args[0], expected=T_I64)
            if lt and lt != T_I64:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected i64, got '{lt.pretty()}'.")
            return T_MAPU64

        if name == "map_put":
            self._require_effect("alloc", expr.span, "built-in 'map_put'")
            if len(expr.args) != 3:
                self.err("E_ARITY", expr.span, "map_put(m, key, val) expects 3 arguments.")
                return T_VOID
            m_t = self.check_expr(expr.args[0], expected=T_MAPU64)
            k_t = self.check_expr(expr.args[1], expected=T_U64)
            v_t = self.check_expr(expr.args[2], expected=T_I64)
            if m_t and m_t != T_MAPU64:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected MapU64, got '{m_t.pretty()}'.")
            if k_t and k_t != T_U64:
                self.err("E_TYPE_MISMATCH", expr.args[1].span, f"Expected u64 key, got '{k_t.pretty()}'.")
            if v_t and v_t != T_I64:
                self.err("E_TYPE_MISMATCH", expr.args[2].span, f"Expected i64 value, got '{v_t.pretty()}'.")
            return T_VOID

        if name == "map_get_or":
            if len(expr.args) != 3:
                self.err("E_ARITY", expr.span, "map_get_or(m, key, default) expects 3 arguments.")
                return T_I64
            m_t = self.check_expr(expr.args[0], expected=T_MAPU64)
            k_t = self.check_expr(expr.args[1], expected=T_U64)
            d_t = self.check_expr(expr.args[2], expected=T_I64)
            if m_t and m_t != T_MAPU64:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected MapU64, got '{m_t.pretty()}'.")
            if k_t and k_t != T_U64:
                self.err("E_TYPE_MISMATCH", expr.args[1].span, f"Expected u64, got '{k_t.pretty()}'.")
            if d_t and d_t != T_I64:
                self.err("E_TYPE_MISMATCH", expr.args[2].span, f"Expected i64, got '{d_t.pretty()}'.")
            return T_I64

        if name == "map_len":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "map_len(m) expects 1 argument.")
                return T_I64
            m_t = self.check_expr(expr.args[0], expected=T_MAPU64)
            if m_t and m_t != T_MAPU64:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected MapU64, got '{m_t.pretty()}'.")
            return T_I64

        if name == "map_free":
            self._require_effect("alloc", expr.span, "built-in 'map_free'")
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "map_free(m) expects 1 argument.")
                return T_VOID
            m_t = self.check_expr(expr.args[0], expected=T_MAPU64)
            if m_t and m_t != T_MAPU64:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected MapU64, got '{m_t.pretty()}'.")
            return T_VOID

        # 6. File Streaming & String Slice Parsing
        if name == "file_open":
            self._require_effect("fs_read", expr.span, "built-in 'file_open'")
            self._require_effect("alloc", expr.span, "built-in 'file_open'")
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "file_open(path) expects 1 str argument.")
                return TypeRef("Result", [T_FILEREADER, T_I32])
            pt = self.check_expr(expr.args[0], expected=T_STR)
            if pt and pt != T_STR:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"file_open expects str, got '{pt.pretty()}'.")
            return TypeRef("Result", [T_FILEREADER, T_I32])

        if name == "file_next_line":
            self._require_effect("fs_read", expr.span, "built-in 'file_next_line'")
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "file_next_line(f) expects 1 FileReader argument.")
                return T_BOOL
            ft = self.check_expr(expr.args[0], expected=T_FILEREADER)
            if ft and ft != T_FILEREADER:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected FileReader, got '{ft.pretty()}'.")
            return T_BOOL

        if name == "file_line":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "file_line(f) expects 1 FileReader argument.")
                return T_STR
            ft = self.check_expr(expr.args[0], expected=T_FILEREADER)
            if ft and ft != T_FILEREADER:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected FileReader, got '{ft.pretty()}'.")
            return T_STR

        if name == "file_close":
            self._require_effect("fs_read", expr.span, "built-in 'file_close'")
            self._require_effect("alloc", expr.span, "built-in 'file_close'")
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "file_close(f) expects 1 FileReader argument.")
                return T_VOID
            ft = self.check_expr(expr.args[0], expected=T_FILEREADER)
            if ft and ft != T_FILEREADER:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected FileReader, got '{ft.pretty()}'.")
            return T_VOID

        if name == "str_field":
            if len(expr.args) != 3:
                self.err("E_ARITY", expr.span, "str_field(s, col_idx, delim_byte) expects 3 arguments.")
                return T_STR
            t0 = self.check_expr(expr.args[0], expected=T_STR)
            t1 = self.check_expr(expr.args[1], expected=T_I32)
            t2 = self.check_expr(expr.args[2], expected=T_I32)
            if t0 and t0 != T_STR:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected str, got '{t0.pretty()}'.")
            if t1 and t1 != T_I32:
                self.err("E_TYPE_MISMATCH", expr.args[1].span, f"Expected i32, got '{t1.pretty()}'.")
            if t2 and t2 != T_I32:
                self.err("E_TYPE_MISMATCH", expr.args[2].span, f"Expected i32, got '{t2.pretty()}'.")
            return T_STR

        if name == "str_to_i64":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "str_to_i64(s) expects 1 str argument.")
                return T_I64
            t0 = self.check_expr(expr.args[0], expected=T_STR)
            if t0 and t0 != T_STR:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected str, got '{t0.pretty()}'.")
            return T_I64

        if name == "str_hash":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "str_hash(s) expects 1 str argument.")
                return T_U64
            t0 = self.check_expr(expr.args[0], expected=T_STR)
            if t0 and t0 != T_STR:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected str, got '{t0.pretty()}'.")
            return T_U64

        if name == "str_eq":
            if len(expr.args) != 2:
                self.err("E_ARITY", expr.span, "str_eq(a, b) expects 2 str arguments.")
                return T_BOOL
            t0 = self.check_expr(expr.args[0], expected=T_STR)
            t1 = self.check_expr(expr.args[1], expected=T_STR)
            if t0 and t0 != T_STR:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected str, got '{t0.pretty()}'.")
            if t1 and t1 != T_STR:
                self.err("E_TYPE_MISMATCH", expr.args[1].span, f"Expected str, got '{t1.pretty()}'.")
            return T_BOOL

        # 7. CLI args, Clock & I/O
        if name == "arg_count":
            if len(expr.args) != 0:
                self.err("E_ARITY", expr.span, "arg_count() expects 0 arguments.")
            return T_I32

        if name == "arg_get":
            if len(expr.args) != 1:
                self.err("E_ARITY", expr.span, "arg_get(idx) expects 1 i32 argument.")
                return T_STR
            t0 = self.check_expr(expr.args[0], expected=T_I32)
            if t0 and t0 != T_I32:
                self.err("E_TYPE_MISMATCH", expr.args[0].span, f"Expected i32, got '{t0.pretty()}'.")
            return T_STR

        if name == "now_ns":
            self._require_effect("io", expr.span, "built-in 'now_ns'")
            return T_I64

        if name in ("print_str", "print_i64", "print_u64", "print_f64", "print_nl"):
            self._require_effect("io", expr.span, f"built-in '{name}'")
            exp_map = {
                "print_str": [T_STR],
                "print_i64": [T_I64],
                "print_u64": [T_U64],
                "print_f64": [T_F64],
                "print_nl": [],
            }
            exp_args = exp_map[name]
            if len(expr.args) != len(exp_args):
                self.err("E_ARITY", expr.span, f"'{name}' expects {len(exp_args)} argument(s).")
                return T_VOID
            for a, et in zip(expr.args, exp_args):
                at = self.check_expr(a, expected=et)
                if at and at != et:
                    self.err("E_TYPE_MISMATCH", a.span, f"'{name}' expects '{et.pretty()}', got '{at.pretty()}'.")
            return T_VOID

        # 8. User-defined function calls (with transitive effect check!)
        if name not in self.functions:
            self.err("E_UNDEFINED_FN", expr.span, f"Undefined function '{name}'.")
            return None

        target_fn = self.functions[name]
        for eff in self._effective_effects(target_fn.effects):
            self._require_effect(eff, expr.span, f"call to '{name}'")

        if len(expr.args) != len(target_fn.params):
            self.err(
                "E_ARITY",
                expr.span,
                f"Function '{name}' expects {len(target_fn.params)} argument(s), got {len(expr.args)}.",
            )
            return target_fn.ret_type

        for a, p in zip(expr.args, target_fn.params):
            at = self.check_expr(a, expected=p.type_ref)
            if at and at != p.type_ref:
                self.err(
                    "E_TYPE_MISMATCH",
                    a.span,
                    f"Argument '{p.name}' of '{name}' expects '{p.type_ref.pretty()}', got '{at.pretty()}'.",
                )

        return target_fn.ret_type
