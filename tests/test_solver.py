from simplex.solver import MNum, SimplexSolver


def solve(num_vars, obj_coeffs, opt_type, constraints):
    return SimplexSolver(
        num_vars=num_vars,
        obj_coeffs=obj_coeffs,
        opt_type=opt_type,
        constraints=constraints,
    ).solve()


def test_simplex_max_two_vars():
    result = solve(
        2,
        ["3", "2"],
        "max",
        [
            {"coeffs": ["1", "1"], "op": "<=", "rhs": "4"},
            {"coeffs": ["2", "1"], "op": "<=", "rhs": "6"},
        ],
    )
    assert result["status"] == "optimal"
    assert result["z_value"] == "10"
    assert result["variables"] == {"x1": "2", "x2": "2"}


def test_m_method_with_ge_constraint():
    result = solve(
        2,
        ["3", "2"],
        "max",
        [
            {"coeffs": ["1", "1"], "op": "<=", "rhs": "4"},
            {"coeffs": ["2", "1"], "op": "<=", "rhs": "6"},
            {"coeffs": ["1", "0"], "op": ">=", "rhs": "1"},
        ],
    )
    assert result["status"] == "optimal"
    assert result["z_value"] == "10"


def test_min_objective():
    result = solve(
        2,
        ["2", "3"],
        "min",
        [
            {"coeffs": ["1", "1"], "op": ">=", "rhs": "4"},
            {"coeffs": ["1", "0"], "op": ">=", "rhs": "1"},
        ],
    )
    assert result["status"] == "optimal"
    assert result["z_value"] == "8"


def test_unbounded_problem():
    result = solve(
        2,
        ["1", "1"],
        "max",
        [{"coeffs": ["1", "-1"], "op": "<=", "rhs": "2"}],
    )
    assert result["status"] == "unbounded"


def test_negative_rhs_is_normalized():
    result = solve(
        2,
        ["1", "1"],
        "max",
        [
            {"coeffs": ["-1", "-1"], "op": ">=", "rhs": "-4"},
        ],
    )
    assert result["status"] == "optimal"


def test_mnum_arithmetic_and_ordering():
    assert str(MNum(3, -1)) == "3-M"
    assert str(MNum(0, 1)) == "M"
    assert MNum(0, 1) > MNum(1000)
    assert (MNum(2) + MNum(3)).r == 5
