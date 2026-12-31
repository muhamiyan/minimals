"""FormulaEvaluator — template formula engine (AST whitelist).

Formula language (SpEL subset, read-only):
- pass-through: ``amount``
- arithmetic: ``+ - * / %`` (Decimal arithmetic)
- comparison: ``> < >= <= == !=``
- conditional: ``cond ? then : else`` (right-associative)
- constants: ``1000000``, ``0.11``
- variables: named identifiers from the formula context

The parser constructs Python ``ast`` nodes directly from tokens —
the raw formula string is never parsed by ``ast.parse``, so the node
whitelist is enforced by construction (no calls, attributes,
subscripts, lambdas, comprehensions, assignments).

Evaluation contract: result is rounded to a whole currency unit
(scale 0; caller-supplied rounding mode, default HALF_UP —
PER-11/PJ/2025 Pasal 129).
"""
from __future__ import annotations

import ast
import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from framework.exceptions import ValidationFailed

_MONEY_QUANTUM = Decimal("1")

_TOKEN_PATTERN = re.compile(
    r"(?P<number>\d+(?:\.\d+)?)"
    r"|(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
    r"|(?P<op>>=|<=|==|!=|[+\-*/%()?:<>])"
)

_COMPARISON_OPS = {
    ">": ast.Gt,
    "<": ast.Lt,
    ">=": ast.GtE,
    "<=": ast.LtE,
    "==": ast.Eq,
    "!=": ast.NotEq,
}


class _FormulaSyntaxError(Exception):
    """Internal: formula could not be tokenized or parsed."""


def _tokenize(formula: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    pos = 0
    length = len(formula)
    while pos < length:
        while pos < length and formula[pos].isspace():
            pos += 1
        if pos >= length:
            break
        match = _TOKEN_PATTERN.match(formula, pos)
        if match is None:
            raise _FormulaSyntaxError(
                f"unexpected character at position {pos}"
            )
        pos = match.end()
        for kind in ("number", "name", "op"):
            value = match.group(kind)
            if value:
                tokens.append((kind, value))
                break
    if not tokens:
        raise _FormulaSyntaxError("empty formula")
    return tokens


class _Parser:
    """Recursive descent parser → Python AST nodes."""

    def __init__(self, tokens: list[tuple[str, str]]) -> None:
        self._tokens = tokens
        self._pos = 0

    def parse(self) -> ast.expr:
        node = self._ternary()
        if self._peek() is not None:
            raise _FormulaSyntaxError("unexpected trailing tokens")
        return node

    def _peek(self) -> tuple[str, str] | None:
        if self._pos < len(self._tokens):
            return self._tokens[self._pos]
        return None

    def _next(self) -> tuple[str, str]:
        token = self._peek()
        if token is None:
            raise _FormulaSyntaxError("unexpected end of formula")
        self._pos += 1
        return token

    def _expect_op(self, op: str) -> None:
        token = self._next()
        if token[0] != "op" or token[1] != op:
            raise _FormulaSyntaxError(f"expected '{op}'")

    def _ternary(self) -> ast.expr:
        test = self._comparison()
        if self._peek() == ("op", "?"):
            self._next()
            body = self._ternary()
            self._expect_op(":")
            orelse = self._ternary()
            return ast.IfExp(test=test, body=body, orelse=orelse)
        return test

    def _comparison(self) -> ast.expr:
        left = self._additive()
        token = self._peek()
        if (
            token is not None
            and token[0] == "op"
            and token[1] in _COMPARISON_OPS
        ):
            self._next()
            right = self._additive()
            return ast.Compare(
                left=left,
                ops=[_COMPARISON_OPS[token[1]]()],
                comparators=[right],
            )
        return left

    def _additive(self) -> ast.expr:
        node = self._multiplicative()
        while True:
            token = self._peek()
            if token is None or token[0] != "op" or token[1] not in ("+", "-"):
                return node
            self._next()
            node = ast.BinOp(
                left=node,
                op=ast.Add() if token[1] == "+" else ast.Sub(),
                right=self._multiplicative(),
            )

    def _multiplicative(self) -> ast.expr:
        node = self._unary()
        while True:
            token = self._peek()
            if (
                token is None
                or token[0] != "op"
                or token[1] not in ("*", "/", "%")
            ):
                return node
            self._next()
            op_type = {"*": ast.Mult, "/": ast.Div, "%": ast.Mod}[token[1]]
            node = ast.BinOp(left=node, op=op_type(), right=self._unary())

    def _unary(self) -> ast.expr:
        token = self._peek()
        if token is not None and token == ("op", "-"):
            self._next()
            return ast.UnaryOp(op=ast.USub(), operand=self._unary())
        return self._primary()

    def _primary(self) -> ast.expr:
        token = self._next()
        if token[0] == "number":
            return ast.Constant(value=Decimal(token[1]))
        if token[0] == "name":
            return ast.Name(id=token[1], ctx=ast.Load())
        if token == ("op", "("):
            node = self._ternary()
            self._expect_op(")")
            return node
        raise _FormulaSyntaxError(f"unexpected token '{token[1]}'")


def _parse(formula: str) -> ast.expr:
    try:
        tokens = _tokenize(formula)
        return _Parser(tokens).parse()
    except _FormulaSyntaxError as exc:
        raise ValidationFailed("invalid_formula_syntax") from exc


class _FormulaTypeError(Exception):
    """Internal: operand or result is not numeric."""


def _as_decimal(value: Any) -> Decimal:
    if isinstance(value, bool):
        raise _FormulaTypeError("boolean is not numeric")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(str(value))
    raise _FormulaTypeError(f"{type(value).__name__} is not numeric")


def _interpret(node: ast.AST, context: dict[str, Any]) -> Any:
    """Walk the parsed AST directly — no ``eval``."""
    if isinstance(node, ast.Constant):
        value = node.value
        if not isinstance(value, Decimal):
            raise _FormulaTypeError("non-literal constant")
        return value
    if isinstance(node, ast.Name):
        try:
            return context[node.id]
        except KeyError as exc:
            raise _FormulaTypeError(
                f"unknown variable '{node.id}'"
            ) from exc
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_as_decimal(_interpret(node.operand, context))
    if isinstance(node, ast.BinOp):
        left = _as_decimal(_interpret(node.left, context))
        right = _as_decimal(_interpret(node.right, context))
        try:
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Mod):
                return left % right
        except (ArithmeticError, ValueError) as exc:
            raise _FormulaTypeError(str(exc)) from exc
        raise _FormulaTypeError("unsupported operator")
    if isinstance(node, ast.Compare):
        left = _as_decimal(_interpret(node.left, context))
        for op, comparator in zip(node.ops, node.comparators):
            right = _as_decimal(_interpret(comparator, context))
            result = {
                ast.Gt: left > right,
                ast.Lt: left < right,
                ast.GtE: left >= right,
                ast.LtE: left <= right,
                ast.Eq: left == right,
                ast.NotEq: left != right,
            }.get(type(op))
            if result is None or not result:
                return False
        return True
    if isinstance(node, ast.IfExp):
        if _interpret(node.test, context) is True:
            return _interpret(node.body, context)
        return _interpret(node.orelse, context)
    raise _FormulaTypeError("unsupported expression")


class FormulaEvaluator:
    """Evaluate / validate journal template formulas."""

    @staticmethod
    def validate(formula: str) -> bool:
        """Parse-check a formula (template save validation)."""
        _parse(formula)
        return True

    @staticmethod
    def evaluate(
        formula: str,
        context: dict[str, Any],
        rounding: str = ROUND_HALF_UP,
    ) -> Decimal:
        """Evaluate a formula against a variable context.

        Returns the result rounded to a whole currency unit (scale 0)
        with ``rounding`` (default HALF_UP). Raises
        ``ValidationFailed`` on syntax, runtime, or non-numeric errors.
        """
        node = _parse(formula)
        try:
            result = _interpret(node, dict(context))
        except _FormulaTypeError as exc:
            raise ValidationFailed("formula_evaluation_error") from exc
        if isinstance(result, bool) or not isinstance(
            result, int | float | Decimal
        ):
            raise ValidationFailed("formula_non_numeric_result")
        value = (
            Decimal(result)
            if isinstance(result, int)
            else Decimal(str(result))
            if isinstance(result, float)
            else result
        )
        if not value.is_finite():
            raise ValidationFailed("formula_evaluation_error")
        return value.quantize(_MONEY_QUANTUM, rounding=rounding)


__all__ = ["FormulaEvaluator"]
