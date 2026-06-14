from fractions import Fraction


def parse_coeff(value):
    if isinstance(value, Fraction):
        return value
    text = str(value).strip().replace(",", ".")
    if not text:
        return Fraction(0)
    return Fraction(text)


def normalize_constraints(num_vars, constraints):
    """Привести ограничения: положительная правая часть, согласованные знаки."""
    normalized = []
    for c in constraints:
        coeffs = [parse_coeff(c["coeffs"][i]) for i in range(num_vars)]
        op = c["op"]
        rhs = parse_coeff(c["rhs"])

        if rhs < 0:
            rhs = -rhs
            coeffs = [-v for v in coeffs]
            if op == "<=":
                op = ">="
            elif op == ">=":
                op = "<="

        normalized.append({"coeffs": coeffs, "op": op, "rhs": rhs})
    return normalized
