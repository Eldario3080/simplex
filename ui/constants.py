EXAMPLE = {
    "num_vars": 2,
    "opt_type": "max",
    "obj_coeffs": ["3", "2"],
    "constraints": [
        {"coeffs": ["1", "1"], "op": "<=", "rhs": "4"},
        {"coeffs": ["2", "1"], "op": "<=", "rhs": "6"},
        {"coeffs": ["1", "0"], "op": ">=", "rhs": "1"},
    ],
}

PROBLEM_FORMS_PLACEHOLDER = (
    "Здесь появятся прямая задача и задача в стандартной форме после нажатия «Решить»."
)
TABLEAU_PLACEHOLDER = "Здесь появятся симплекс-таблицы\nпосле решения задачи"
