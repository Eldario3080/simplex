from fractions import Fraction

from simplex.models import normalize_constraints, parse_coeff


class MNum:
    def __init__(self, r, m=0):
        self.r = Fraction(r)
        self.m = Fraction(m)

    def __add__(self, other):
        if isinstance(other, (int, float, Fraction)):
            other = MNum(other)
        return MNum(self.r + other.r, self.m + other.m)

    def __sub__(self, other):
        if isinstance(other, (int, float, Fraction)):
            other = MNum(other)
        return MNum(self.r - other.r, self.m - other.m)

    def __mul__(self, other):
        if isinstance(other, (int, float, Fraction)):
            return MNum(self.r * Fraction(other), self.m * Fraction(other))
        if self.m != 0 and other.m != 0:
            raise ValueError("Умножение M на M не поддерживается!")
        return MNum(self.r * other.r, self.r * other.m + self.m * other.r)

    def __truediv__(self, other):
        if isinstance(other, (int, float, Fraction)):
            return MNum(self.r / Fraction(other), self.m / Fraction(other))
        if other.m != 0:
            raise ValueError("Деление на число с M не поддерживается в симплекс-методе!")
        return MNum(self.r / other.r, self.m / other.r)

    def __neg__(self):
        return MNum(-self.r, -self.m)

    def __lt__(self, other):
        if isinstance(other, (int, float, Fraction)):
            other = MNum(other)
        if self.m != other.m:
            return self.m < other.m
        return self.r < other.r

    def __le__(self, other):
        if isinstance(other, (int, float, Fraction)):
            other = MNum(other)
        if self.m != other.m:
            return self.m < other.m
        return self.r <= other.r

    def __gt__(self, other):
        if isinstance(other, (int, float, Fraction)):
            other = MNum(other)
        if self.m != other.m:
            return self.m > other.m
        return self.r > other.r

    def __ge__(self, other):
        if isinstance(other, (int, float, Fraction)):
            other = MNum(other)
        if self.m != other.m:
            return self.m > other.m
        return self.r >= other.r

    def __eq__(self, other):
        if isinstance(other, (int, float, Fraction)):
            other = MNum(other)
        return self.r == other.r and self.m == other.m

    def __str__(self):
        r_str = str(self.r)
        m_str = str(abs(self.m)) if abs(self.m) != 1 else ""

        if self.m == 0:
            return r_str
        if self.r == 0:
            if self.m > 0:
                return f"{m_str}M"
            return f"-{m_str}M"

        sign = "+" if self.m > 0 else "-"
        return f"{r_str}{sign}{m_str}M"


class SimplexSolver:
    MAX_ITERATIONS = 50

    def __init__(self, *, num_vars, obj_coeffs, opt_type, constraints):
        self.opt_type = opt_type.strip().lower()
        self.obj_coeffs = {}
        self.constraints = []
        self.vars = []
        self.iterations = []
        self.result = None

        self.load_from_data(num_vars, obj_coeffs, opt_type, constraints)
        self.build_tableau()

    def load_from_data(self, num_vars, obj_coeffs, opt_type, constraints):
        self.vars = [f"x{i}" for i in range(1, num_vars + 1)]
        self.obj_coeffs = {
            f"x{i + 1}": parse_coeff(obj_coeffs[i]) for i in range(num_vars)
        }

        self.constraints = []
        for c in normalize_constraints(num_vars, constraints):
            coeffs = {f"x{i + 1}": c["coeffs"][i] for i in range(num_vars)}
            self.constraints.append(
                {"coeffs": coeffs, "op": c["op"], "rhs": c["rhs"]}
            )

    def build_tableau(self):
        self.headers = list(self.vars)
        self.basis = []

        s_count = 1
        p_count = 1

        for c in self.constraints:
            if c["op"] == "<=":
                s_var = f"S{s_count}"
                s_count += 1
                self.headers.append(s_var)
                self.basis.append(s_var)
                c["added"] = {s_var: Fraction(1)}
            elif c["op"] == ">=":
                s_var = f"S{s_count}"
                p_var = f"p{p_count}"
                s_count += 1
                p_count += 1
                self.headers.extend([s_var, p_var])
                self.basis.append(p_var)
                c["added"] = {s_var: Fraction(-1), p_var: Fraction(1)}
            elif c["op"] == "=":
                p_var = f"p{p_count}"
                p_count += 1
                self.headers.append(p_var)
                self.basis.append(p_var)
                c["added"] = {p_var: Fraction(1)}

        self.matrix = []
        for c in self.constraints:
            row = []
            for h in self.headers:
                val = c["coeffs"].get(h, Fraction(0))
                if h in c.get("added", {}):
                    val = c["added"][h]
                row.append(MNum(val))
            row.append(MNum(c["rhs"]))
            self.matrix.append(row)

        self.z_row = [MNum(0) for _ in range(len(self.headers) + 1)]

        for i, h in enumerate(self.headers):
            if h in self.vars:
                self.z_row[i] = MNum(-self.obj_coeffs.get(h, Fraction(0)))
            elif h.startswith("p"):
                if self.opt_type == "min":
                    self.z_row[i] = MNum(0, -1)
                else:
                    self.z_row[i] = MNum(0, 1)

        for i, basis_var in enumerate(self.basis):
            col_idx = self.headers.index(basis_var)
            z_val = self.z_row[col_idx]
            if z_val != MNum(0):
                for j in range(len(self.z_row)):
                    self.z_row[j] = self.z_row[j] - z_val * self.matrix[i][j]

    def _snapshot(self, iteration, pivot_info=None):
        cols = ["Базис", "Решение"] + self.headers
        rows = []

        for i in range(len(self.basis)):
            row = [self.basis[i], str(self.matrix[i][-1])]
            row.extend(str(x) for x in self.matrix[i][:-1])
            rows.append(row)

        z_row = ["z", str(self.z_row[-1])]
        z_row.extend(str(x) for x in self.z_row[:-1])
        rows.append(z_row)

        return {
            "iteration": iteration,
            "columns": cols,
            "rows": rows,
            "pivot_info": pivot_info,
        }

    def solve(self):
        self.iterations = []
        iteration = 0
        self.iterations.append(self._snapshot(iteration))

        while True:
            if self.opt_type == "max":
                optimal = all(val >= MNum(0) for val in self.z_row[:-1])
            else:
                optimal = all(val <= MNum(0) for val in self.z_row[:-1])

            if optimal:
                self.result = self._build_result("optimal")
                return self.result

            if self.opt_type == "max":
                pivot_col = min(range(len(self.z_row) - 1), key=lambda i: self.z_row[i])
            else:
                pivot_col = max(range(len(self.z_row) - 1), key=lambda i: self.z_row[i])

            min_ratio = None
            pivot_row = -1

            for i in range(len(self.matrix)):
                val = self.matrix[i][pivot_col]
                if val > MNum(0):
                    ratio = self.matrix[i][-1] / val
                    if min_ratio is None or ratio < min_ratio:
                        min_ratio = ratio
                        pivot_row = i

            if pivot_row == -1:
                self.result = self._build_result("unbounded")
                return self.result

            entering = self.headers[pivot_col]
            leaving = self.basis[pivot_row]
            pivot_info = {
                "entering": entering,
                "leaving": leaving,
                "pivot_row": pivot_row,
                "pivot_col": pivot_col,
            }

            pivot_element = self.matrix[pivot_row][pivot_col]

            for j in range(len(self.matrix[pivot_row])):
                self.matrix[pivot_row][j] = self.matrix[pivot_row][j] / pivot_element

            for i in range(len(self.matrix)):
                if i != pivot_row:
                    multiplier = self.matrix[i][pivot_col]
                    for j in range(len(self.matrix[i])):
                        self.matrix[i][j] = self.matrix[i][j] - multiplier * self.matrix[pivot_row][j]

            multiplier = self.z_row[pivot_col]
            for j in range(len(self.z_row)):
                self.z_row[j] = self.z_row[j] - multiplier * self.matrix[pivot_row][j]

            self.basis[pivot_row] = entering
            iteration += 1
            self.iterations.append(self._snapshot(iteration, pivot_info))

            if iteration > self.MAX_ITERATIONS:
                self.result = self._build_result("too_many_iterations")
                return self.result

    def _build_result(self, status):
        variables = {}
        for v in self.vars:
            if v in self.basis:
                variables[v] = str(self.matrix[self.basis.index(v)][-1])
            else:
                variables[v] = "0"

        return {
            "status": status,
            "variables": variables,
            "z_value": str(self.z_row[-1]),
            "iterations": self.iterations,
        }
