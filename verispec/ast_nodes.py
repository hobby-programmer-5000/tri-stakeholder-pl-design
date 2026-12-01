"""AST node definitions for the VeriSpec research prototype compiler."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


VALID_DOMAINS = ("compute", "data", "io", "concurrent", "audit")
VALID_EFFECTS = ("pure", "alloc", "io", "fs_read", "parallel", "unchecked")
PRIMITIVE_TYPES = ("i32", "i64", "u64", "f64", "bool", "void", "str", "fixed64")


@dataclass
class Span:
    line: int
    col: int


@dataclass
class TypeRef:
    name: str
    args: list[TypeRef] = field(default_factory=list)
    span: Span = field(default_factory=lambda: Span(1, 1))

    def pretty(self) -> str:
        if not self.args:
            return self.name
        inner = ", ".join(a.pretty() for a in self.args)
        return f"{self.name}<{inner}>"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, TypeRef):
            return False
        return self.name == other.name and self.args == other.args


@dataclass
class Param:
    name: str
    type_ref: TypeRef
    span: Span


@dataclass
class FieldDecl:
    name: str
    type_ref: TypeRef
    span: Span


@dataclass
class StructDecl:
    name: str
    fields: list[FieldDecl]
    span: Span


@dataclass
class ConstDecl:
    name: str
    type_ref: TypeRef
    value: Expr
    span: Span


@dataclass
class FnDecl:
    name: str
    domain: str
    params: list[Param]
    ret_type: TypeRef
    effects: list[str]
    requires: list[Expr]
    ensures: list[Expr]
    body: list[Stmt]
    span: Span


@dataclass
class Program:
    module_name: str
    consts: list[ConstDecl]
    structs: list[StructDecl]
    functions: list[FnDecl]


# ---- Statements ----

class Stmt:
    span: Span


@dataclass
class LetStmt(Stmt):
    name: str
    mutable: bool
    type_ref: TypeRef
    value: Expr
    span: Span


@dataclass
class AssignStmt(Stmt):
    target: Expr  # VarExpr, IndexExpr, or FieldExpr
    op: str       # "=", "+=", "-=", "*="
    value: Expr
    span: Span


@dataclass
class ReturnStmt(Stmt):
    value: Optional[Expr]
    span: Span


@dataclass
class IfStmt(Stmt):
    cond: Expr
    then_body: list[Stmt]
    else_body: list[Stmt]
    span: Span


@dataclass
class WhileStmt(Stmt):
    cond: Expr
    body: list[Stmt]
    span: Span


@dataclass
class ForStmt(Stmt):
    var_name: str
    start: Expr
    end: Expr
    body: list[Stmt]
    span: Span


@dataclass
class ParallelForStmt(Stmt):
    var_name: str
    start: Expr
    end: Expr
    out_array: str
    body: list[Stmt]
    span: Span


@dataclass
class UncheckedBlock(Stmt):
    body: list[Stmt]
    span: Span


@dataclass
class ExprStmt(Stmt):
    expr: Expr
    span: Span


@dataclass
class BreakStmt(Stmt):
    span: Span


@dataclass
class ContinueStmt(Stmt):
    span: Span


# ---- Expressions ----

class Expr:
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class IntLit(Expr):
    value: int
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class FloatLit(Expr):
    value: float
    raw: str
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class BoolLit(Expr):
    value: bool
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class StrLit(Expr):
    value: str
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class VarExpr(Expr):
    name: str
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class UnaryExpr(Expr):
    op: str
    operand: Expr
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class BinaryExpr(Expr):
    op: str
    left: Expr
    right: Expr
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class CallExpr(Expr):
    callee: str
    type_args: list[TypeRef]
    args: list[Expr]
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class IndexExpr(Expr):
    target: Expr
    index: Expr
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class FieldExpr(Expr):
    target: Expr
    field_name: str
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class StructLit(Expr):
    struct_name: str
    fields: list[tuple[str, Expr]]
    span: Span
    inferred_type: Optional[TypeRef] = None


@dataclass
class TryExpr(Expr):
    expr: Expr
    span: Span
    inferred_type: Optional[TypeRef] = None
