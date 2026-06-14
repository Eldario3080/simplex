from fractions import Fraction

from simplex.models import normalize_constraints, parse_coeff


def _format_coeff(coeff, first=False):
    if coeff == 1:
        return "" if first else "+ "
    if coeff == -1:
        return "-" if first else "- "
    if coeff > 0:
        return f"{coeff}" if first else f"+ {coeff}"
    return f"- {abs(coeff)}" if not first else f"-{abs(coeff)}"


def _format_linear_expr(terms, var_order):
    parts = []
    for var in var_order:
        coeff = parse_coeff(terms.get(var, 0))
        if coeff == 0:
            continue
        prefix = _format_coeff(coeff, first=not parts)
        parts.append(f"{prefix}{var}".replace("+-", "-").replace("+ -", "- "))
    return " ".join(parts) if parts else "0"


def format_lp_from_data(num_vars, obj_coeffs, opt_type, constraints):
    """Прямая задача и стандартная форма для отображения в UI."""
    opt_type = opt_type.strip().lower()
    var_names = [f"x{i + 1}" for i in range(num_vars)]
    obj_terms = {var_names[i]: parse_coeff(obj_coeffs[i]) for i in range(num_vars)}

    op_display = {"<=": "<=", ">=": ">=", "=": "="}

    primal_lines = [
        "Прямая задача:",
        f"z = {_format_linear_expr(obj_terms, var_names)} -> {opt_type}",
    ]
    for c in constraints:
        terms = {var_names[i]: parse_coeff(c["coeffs"][i]) for i in range(num_vars)}
        lhs = _format_linear_expr(terms, var_names)
        primal_lines.append(f"{lhs} {op_display[c['op']]} {parse_coeff(c['rhs'])}")
    primal_lines.append(f"{', '.join(var_names)} >= 0")

    normalized = normalize_constraints(num_vars, constraints)
    s_count = 1
    p_count = 1
    added_s = []
    added_p = []
    std_constraints = []

    for c in normalized:
        terms = {var_names[i]: c["coeffs"][i] for i in range(num_vars)}

        if c["op"] == "<=":
            s_var = f"s{s_count}"
            s_count += 1
            added_s.append(s_var)
            terms[s_var] = Fraction(1)
            std_constraints.append(
                f"{_format_linear_expr(terms, var_names + added_s + added_p)} = {c['rhs']}"
            )
        elif c["op"] == ">=":
            s_var = f"s{s_count}"
            p_var = f"p{p_count}"
            s_count += 1
            p_count += 1
            added_s.append(s_var)
            added_p.append(p_var)
            terms[s_var] = Fraction(-1)
            terms[p_var] = Fraction(1)
            std_constraints.append(
                f"{_format_linear_expr(terms, var_names + added_s + added_p)} = {c['rhs']}"
            )
        elif c["op"] == "=":
            p_var = f"p{p_count}"
            p_count += 1
            added_p.append(p_var)
            terms[p_var] = Fraction(1)
            std_constraints.append(
                f"{_format_linear_expr(terms, var_names + added_s + added_p)} = {c['rhs']}"
            )

    if added_p:
        sign = "+" if opt_type == "min" else "-"
        m_terms = f" {sign} ".join(f"M{p}" for p in added_p)
        obj_expr = _format_linear_expr(obj_terms, var_names)
        std_obj_line = f"z = {obj_expr} {sign} {m_terms} -> {opt_type}"
    else:
        std_obj_line = f"z = {_format_linear_expr(obj_terms, var_names)} -> {opt_type}"

    all_vars = var_names + added_s + added_p
    standard_lines = [
        "Прямая задача в стандартной форме:",
        std_obj_line,
        *std_constraints,
        f"{', '.join(all_vars)} >= 0",
    ]

    return {
        "primal": "\n".join(primal_lines),
        "standard": "\n".join(standard_lines),
        "full": "\n\n".join(["\n".join(primal_lines), "\n".join(standard_lines)]),
    }
