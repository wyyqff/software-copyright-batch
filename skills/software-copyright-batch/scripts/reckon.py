"""Evaluate small audit worksheets using exact fractions, never project code."""

import ast
from fractions import Fraction
import math
import operator
import re

from batch import need

NUMBER = r"(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,9})?"
OPERATIONS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def cent(n):
    """Decimal currency, ties away from zero."""
    scaled = math.floor(abs(n) * 100 + Fraction(1, 2))
    return Fraction(-scaled if n < 0 else scaled, 100)


ROUND = {"cent": cent, "floor": math.floor, "ceil": math.ceil}


def compute(expression, values):
    need(
        isinstance(expression, str)
        and len(expression) <= 160
        and re.fullmatch(r"[0-9rceintflor. +*/()\-]+", expression),
        "算式仅限普通十进制、前行引用、四则、括号与取整",
    )
    formula = expression.strip()
    refs = set()
    try:
        tree = ast.parse(formula, mode="eval").body
    except (SyntaxError, ValueError) as exc:
        raise ValueError("复算表达式有误") from exc
    need(
        isinstance(tree, (ast.BinOp, ast.Call)) and len(list(ast.walk(tree))) <= 80,
        "请用输入推算结果，避免只重复页面数值或写入复杂算式",
    )

    def read(node):
        if isinstance(node, ast.Constant):
            raw = ast.get_source_segment(formula, node)
            need(raw and re.fullmatch(NUMBER, raw), "数值需使用普通十进制")
            return Fraction(raw)
        if isinstance(node, ast.Name):
            need(node.id in values, "算式只能引用已核对的前行")
            refs.add(node.id)
            return values[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -read(node.operand)
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATIONS:
            a, b = read(node.left), read(node.right)
            need(not isinstance(node.op, ast.Div) or b != 0, "复算过程除数为零")
            v = OPERATIONS[type(node.op)](a, b)
            need(
                v.numerator.bit_length() <= 256 and v.denominator.bit_length() <= 256,
                "请拆分过大的数值",
            )
            return v
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in ROUND
            and len(node.args) == 1
            and not node.keywords
        ):
            return Fraction(ROUND[node.func.id](read(node.args[0])))
        raise ValueError("不支持的运算")

    return read(tree), refs


def verify(steps, observation, *, target=None):
    need(
        isinstance(steps, list) and 1 <= len(steps) <= 20, "请提供一至二十行可复算明细"
    )
    values = {}
    labels = set()
    used = set()
    for i, step in enumerate(steps, 1):
        need(
            isinstance(step, dict) and set(step) == {"label", "expr", "result"},
            "缺少复算项目、算式或分项结果",
        )
        label = step["label"]
        need(
            isinstance(label, str)
            and 0 < len(label.strip()) <= 30
            and label.strip() not in labels
            and label.isprintable(),
            "分项名称为空、过长或重复",
        )
        labels.add(label.strip())
        raw = step["result"]
        need(
            isinstance(raw, str) and re.fullmatch("-?" + NUMBER, raw),
            f"请核对{label}的十进制结果",
        )
        value, refs = compute(step["expr"], values)
        need(
            value == Fraction(raw),
            f"第 {i} 项 {label} 复算不符，请查原始输入、单位和舍入方法",
        )
        values[f"r{i}"] = value
        used.update(refs)
    need(set(values) - used == {f"r{len(steps)}"}, "存在未参与最终结果的分项")
    numbers = re.findall(
        r"(?<![\d.,])[-+]?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?(?![\d.,])",
        observation.replace("−", "-"),
    )
    if target is None:
        need(
            len(numbers) <= 1, "场景中有多个数字，须用 target 指向实际复算项（从 1 起）"
        )
        target = 1
    need(
        type(target) is int and 1 <= target <= len(numbers),
        "复算项未对应场景中有效的数字位置",
    )
    num = numbers[target - 1]
    need(
        len(num) < 48 and Fraction(num.replace(",", "")) == value,
        "复算结果未出现在指定位置的完整数字中",
    )
    return len(steps)
