"""用分数复算常见物理算式，核对目标单位的量纲。仅依赖 Python 3.9+ 标准库。"""
import argparse
import ast
import re
from decimal import Decimal, localcontext
from fractions import Fraction as F

# kg, m, s, A, K
ZERO = (0, 0, 0, 0, 0)
UNITS = {}


def unit(names, dimensions, factor=1):
    for name in names.split():
        UNITS[name] = F(factor), dimensions


unit("kg", (1, 0, 0, 0, 0))
unit("m", (0, 1, 0, 0, 0))
unit("s", (0, 0, 1, 0, 0))
unit("A", (0, 0, 0, 1, 0))
unit("K", (0, 0, 0, 0, 1))
unit("Hz", (0, 0, -1, 0, 0))
unit("N", (1, 1, -2, 0, 0))
unit("Pa", (1, -1, -2, 0, 0))
unit("J", (1, 2, -2, 0, 0))
unit("W", (1, 2, -3, 0, 0))
unit("C", (0, 0, 1, 1, 0))
unit("V", (1, 2, -3, -1, 0))
unit("ohm Ω", (1, 2, -3, -2, 0))
unit("F", (-1, -2, 4, 2, 0))
unit("T", (1, 0, -2, -1, 0))
unit("Wb", (1, 2, -2, -1, 0))
unit("L", (0, 3, 0, 0, 0), "1e-3")

for base, factors in {
    "kg": {"g": "1e-3", "mg": "1e-6", "t": 1000},
    "m": {"km": 1000, "cm": "1e-2", "mm": "1e-3", "um": "1e-6", "nm": "1e-9"},
    "s": {"min": 60, "h": 3600, "ms": "1e-3", "us": "1e-6"},
    "L": {"mL": "1e-3"}, "A": {"mA": "1e-3", "uA": "1e-6"},
    "V": {"kV": 1000, "mV": "1e-3"}, "C": {"uC": "1e-6"},
    "ohm": {"kohm kΩ": 1000, "Mohm MΩ": "1e6"},
    "W": {"kW": 1000, "mW": "1e-3"}, "Pa": {"kPa": 1000, "MPa": "1e6"},
    "J": {"kJ": 1000, "MJ": "1e6", "kWh": 3600000, "eV": "1.602176634e-19"},
    "F": {"uF": "1e-6", "nF": "1e-9"}, "T": {"mT": "1e-3"},
}.items():
    for names, factor in factors.items():
        scale, dims = UNITS[base]
        unit(names, dims, scale * F(factor))


def parse(text, target=False):
    text = text.strip()
    if not 0 < len(text) <= 320 or not re.fullmatch(r"[\da-zA-ZΩ.()+*/ \-]+", text):
        raise ValueError("请用显式乘号 * 和整数次幂 **，限 320 字符")
    tree = ast.parse(text, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 160:
        raise ValueError("算式过长，请分段计算")

    def visit(node, power=False):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            literal = ast.get_source_segment(text, node)
            if not re.fullmatch(r"(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[Ee][+-]?[0-9]{1,3})?", literal):
                raise ValueError("仅支持十进制和科学计数法，指数最多三位")
            value = F(literal)
            if target and not power and value != 1:
                raise ValueError("目标单位不可含数值系数")
            return value, ZERO
        if isinstance(node, ast.Name) and node.id in UNITS and not power:
            return UNITS[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            if target and not power:
                raise ValueError("目标单位不可带符号")
            v, d = visit(node.operand, power)
            return (-v if isinstance(node.op, ast.USub) else v), d
        if not isinstance(node, ast.BinOp) or power:
            raise ValueError("未知单位或不支持的运算，请查看 --help")
        a, x = visit(node.left)
        op = node.op
        b, y = visit(node.right, isinstance(op, ast.Pow))
        if isinstance(op, ast.Pow):
            if b.denominator != 1 or abs(b) > 12 or (a == b == 0):
                raise ValueError("幂次须为 -12 到 12 的整数，且不接受 0**0")
            value, dim = a ** int(b), tuple(i * int(b) for i in x)
        elif isinstance(op, (ast.Mult, ast.Div)):
            mul = isinstance(op, ast.Mult)
            value = a * b if mul else a / b
            dim = tuple(i + j if mul else i - j for i, j in zip(x, y))
        elif not target and isinstance(op, (ast.Add, ast.Sub)):
            if x != y:
                raise ValueError("量纲不同，不能相加减")
            value, dim = (a + b if isinstance(op, ast.Add) else a - b), x
        else:
            raise ValueError("运算符不适用")
        if max(value.numerator.bit_length(), value.denominator.bit_length()) > 8192 or max(map(abs, dim)) > 100:
            raise ValueError("中间结果过大，请分段计算")
        return value, dim

    return visit(tree.body)


def convert(expression, target):
    value, actual = parse(expression)
    scale, expected = parse(target, target=True)
    if actual != expected:
        raise ValueError(f"量纲不符，按 kg m s A K 排列，算式为 {actual}，目标为 {expected}")
    return value / scale


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="示例 check_units.py '72*km/h' 'm/s'。负数开头时在算式前加 -- 或用括号。"
                    "支持 + - * / ** 和括号，幂为整数。g 表示克，重力加速度另填数值和单位。"
                    "温度仅用 K，温差 1 ℃ 对应 1 K。只检验数值与量纲，不能判断模型是否正确。",
        epilog="支持的单位（区分大小写） " + " ".join(sorted(UNITS)))
    parser.add_argument("expression", help="含单位的算式，乘号不可省略")
    parser.add_argument("target", help="目标单位，无量纲填 1")
    args = parser.parse_args()
    try:
        result = convert(args.expression, args.target)
        with localcontext() as context:
            context.prec = 15
            rounded = Decimal(result.numerator) / Decimal(result.denominator)
        print(f"{rounded} {args.target}" + (f"  (精确值 {result})" if result.denominator != 1 else ""))
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError, RecursionError) as error:
        parser.error(str(error))
