import customtkinter as ctk
from tkinter import messagebox

from simplex.canonical import format_lp_from_data
from simplex.solver import SimplexSolver
from ui.constants import EXAMPLE, PROBLEM_FORMS_PLACEHOLDER, TABLEAU_PLACEHOLDER
from ui.theme import ACCENT, ACCENT_HOVER, BG, MONO_FONT, SURFACE, SURFACE_LIGHT, TEXT_MUTED
from ui.widgets import AutoHideScrollableFrame, CoeffEntry, ConstraintRow, TableauView

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class SimplexApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Simplex Solver")
        self.geometry("1280x780")
        self.minsize(960, 600)

        self.num_vars = 2
        self.obj_entries = []
        self.constraint_rows = []
        self.current_iteration_idx = 0
        self.last_result = None

        self._build_layout()
        self._rebuild_inputs()
        self._load_example(silent=True)

        self.bind("<Return>", lambda _e: self._solve())

    def _build_layout(self):
        self.grid_columnconfigure(0, weight=2, minsize=420)
        self.grid_columnconfigure(1, weight=3)
        self.grid_rowconfigure(0, weight=1)

        self.input_panel = AutoHideScrollableFrame(
            self,
            fg_color=BG,
            corner_radius=0,
            label_text="  Ввод задачи",
            label_font=ctk.CTkFont(size=16, weight="bold"),
            label_fg_color="transparent",
        )
        self.input_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 1))
        self.input_panel.grid_columnconfigure(0, weight=1)

        self.output_panel = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self.output_panel.grid(row=0, column=1, sticky="nsew")
        self.output_panel.grid_columnconfigure(0, weight=1)
        self.output_panel.grid_rowconfigure(0, weight=1)

        self._build_input_sections()
        self._build_output_sections()

    def _build_input_sections(self):
        settings = ctk.CTkFrame(self.input_panel, fg_color=SURFACE, corner_radius=12)
        settings.grid(row=0, column=0, sticky="ew", padx=16, pady=(8, 12))
        settings.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(
            settings,
            text="Пример",
            width=100,
            height=32,
            fg_color=SURFACE_LIGHT,
            hover_color=ACCENT_HOVER,
            command=self._load_example,
        ).grid(row=0, column=2, rowspan=2, padx=16, pady=16, sticky="ne")

        ctk.CTkLabel(settings, text="Переменных:", font=ctk.CTkFont(size=14)).grid(
            row=0, column=0, padx=16, pady=16, sticky="w"
        )

        var_frame = ctk.CTkFrame(settings, fg_color="transparent")
        var_frame.grid(row=0, column=1, padx=8, pady=16, sticky="w")

        self.var_count_label = ctk.CTkLabel(
            var_frame, text="2", font=ctk.CTkFont(size=18, weight="bold"), width=32
        )
        self.var_count_label.pack(side="left", padx=8)

        ctk.CTkButton(
            var_frame,
            text="−",
            width=36,
            height=36,
            fg_color=SURFACE_LIGHT,
            hover_color=ACCENT_HOVER,
            command=lambda: self._change_vars(-1),
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            var_frame,
            text="+",
            width=36,
            height=36,
            fg_color=SURFACE_LIGHT,
            hover_color=ACCENT_HOVER,
            command=lambda: self._change_vars(1),
        ).pack(side="left", padx=2)

        ctk.CTkLabel(settings, text="Цель:", font=ctk.CTkFont(size=14)).grid(
            row=1, column=0, padx=16, pady=(0, 16), sticky="w"
        )

        self.opt_var = ctk.StringVar(value="max")
        opt_frame = ctk.CTkFrame(settings, fg_color="transparent")
        opt_frame.grid(row=1, column=1, padx=8, pady=(0, 16), sticky="w")

        ctk.CTkRadioButton(
            opt_frame,
            text="Max Z",
            variable=self.opt_var,
            value="max",
            font=ctk.CTkFont(size=14),
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
        ).pack(side="left", padx=(8, 16))

        ctk.CTkRadioButton(
            opt_frame,
            text="Min Z",
            variable=self.opt_var,
            value="min",
            font=ctk.CTkFont(size=14),
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
        ).pack(side="left")

        self.obj_frame = ctk.CTkFrame(self.input_panel, fg_color=SURFACE, corner_radius=12)
        self.obj_frame.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))
        self.obj_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self.obj_frame,
            text="Целевая функция",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))

        self.obj_coeffs_frame = ctk.CTkFrame(self.obj_frame, fg_color="transparent")
        self.obj_coeffs_frame.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 12))

        self.constraints_frame = ctk.CTkFrame(self.input_panel, fg_color=SURFACE, corner_radius=12)
        self.constraints_frame.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 12))
        self.constraints_frame.grid_columnconfigure(0, weight=1)

        header_row = ctk.CTkFrame(self.constraints_frame, fg_color="transparent")
        header_row.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 4))
        header_row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header_row,
            text="Ограничения",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            header_row,
            text="+ Добавить",
            width=110,
            height=32,
            fg_color=SURFACE_LIGHT,
            hover_color=ACCENT_HOVER,
            font=ctk.CTkFont(size=13),
            command=self._add_constraint_row,
        ).grid(row=0, column=1, sticky="e")

        self.constraint_headers = ctk.CTkFrame(self.constraints_frame, fg_color="transparent")
        self.constraint_headers.grid(row=1, column=0, sticky="ew", padx=12, pady=(4, 0))

        self.constraints_list = ctk.CTkFrame(self.constraints_frame, fg_color="transparent")
        self.constraints_list.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 12))

        btn_frame = ctk.CTkFrame(self.input_panel, fg_color="transparent")
        btn_frame.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 24))

        ctk.CTkButton(
            btn_frame,
            text="▶  Решить",
            height=48,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            text_color=BG,
            command=self._solve,
        ).pack(fill="x")

        ctk.CTkButton(
            btn_frame,
            text="Очистить",
            height=36,
            fg_color="transparent",
            border_width=1,
            border_color=SURFACE_LIGHT,
            hover_color=SURFACE,
            command=self._clear,
        ).pack(fill="x", pady=(8, 0))

    def _build_output_sections(self):
        self.tabs = ctk.CTkTabview(
            self.output_panel,
            fg_color=SURFACE,
            segmented_button_fg_color=SURFACE_LIGHT,
            segmented_button_selected_color=ACCENT,
            segmented_button_selected_hover_color=ACCENT_HOVER,
            segmented_button_unselected_color=SURFACE_LIGHT,
            text_color=BG,
        )
        self.tabs.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        self.tabs.add("Решение")
        self.tabs.add("Задача")
        self.tabs.add("Таблицы")

        solution_tab = self.tabs.tab("Решение")
        solution_tab.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(
            solution_tab,
            text="Введите задачу и нажмите «Решить»",
            font=ctk.CTkFont(size=15),
            text_color=TEXT_MUTED,
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))

        self.solution_label = ctk.CTkLabel(
            solution_tab,
            text="",
            font=ctk.CTkFont(family=MONO_FONT, size=14),
            anchor="nw",
            justify="left",
        )
        self.solution_label.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))
        solution_tab.grid_rowconfigure(1, weight=1)

        task_tab = self.tabs.tab("Задача")
        task_tab.grid_columnconfigure(0, weight=1)
        task_tab.grid_rowconfigure(0, weight=1)

        self.problem_forms = ctk.CTkTextbox(
            task_tab,
            font=ctk.CTkFont(family=MONO_FONT, size=13),
            fg_color=BG,
            text_color=TEXT_MUTED,
            wrap="word",
        )
        self.problem_forms.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self._set_problem_forms(PROBLEM_FORMS_PLACEHOLDER)

        tables_tab = self.tabs.tab("Таблицы")
        tables_tab.grid_columnconfigure(0, weight=1)
        tables_tab.grid_rowconfigure(1, weight=1)

        nav_frame = ctk.CTkFrame(tables_tab, fg_color="transparent")
        nav_frame.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        nav_frame.grid_columnconfigure(1, weight=1)

        self.prev_btn = ctk.CTkButton(
            nav_frame,
            text="◀",
            width=44,
            height=36,
            fg_color=SURFACE_LIGHT,
            hover_color=ACCENT_HOVER,
            state="disabled",
            command=self._prev_iteration,
        )
        self.prev_btn.grid(row=0, column=0, padx=(0, 8))

        self.iter_label = ctk.CTkLabel(
            nav_frame,
            text="Симплекс-таблица",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.iter_label.grid(row=0, column=1)

        self.next_btn = ctk.CTkButton(
            nav_frame,
            text="▶",
            width=44,
            height=36,
            fg_color=SURFACE_LIGHT,
            hover_color=ACCENT_HOVER,
            state="disabled",
            command=self._next_iteration,
        )
        self.next_btn.grid(row=0, column=2, padx=(8, 0))

        self.tableau_view = TableauView(tables_tab)
        self.tableau_view.grid(row=1, column=0, sticky="nsew", padx=8, pady=(4, 8))
        self.tableau_view.show_placeholder(TABLEAU_PLACEHOLDER)

    def _change_vars(self, delta):
        new_count = self.num_vars + delta
        if new_count < 1 or new_count > 8:
            return
        self.num_vars = new_count
        self.var_count_label.configure(text=str(self.num_vars))
        self._rebuild_inputs(preserve_data=True)

    def _rebuild_inputs(self, preserve_data=False):
        old_obj = [e.get_fraction() for e in self.obj_entries] if preserve_data else []
        old_constraints = [r.get_data() for r in self.constraint_rows] if preserve_data else []

        for w in self.obj_coeffs_frame.winfo_children():
            w.destroy()
        for w in self.constraint_headers.winfo_children():
            w.destroy()
        for row in self.constraint_rows:
            row.destroy()

        self.obj_entries = []
        self.constraint_rows = []

        ctk.CTkLabel(
            self.obj_coeffs_frame,
            text="Z =",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).grid(row=0, column=0, padx=(4, 8))

        for i in range(self.num_vars):
            col = i + 1
            entry = CoeffEntry(self.obj_coeffs_frame)
            entry.grid(row=0, column=col * 2 - 1, padx=4)
            if i < len(old_obj):
                entry.insert(0, old_obj[i])
            self.obj_entries.append(entry)

            sign = "+" if i > 0 else ""
            ctk.CTkLabel(
                self.obj_coeffs_frame,
                text=f"{sign}x{i + 1}",
                font=ctk.CTkFont(size=14),
                text_color=TEXT_MUTED,
            ).grid(row=0, column=col * 2)

        for i in range(self.num_vars):
            ctk.CTkLabel(
                self.constraint_headers,
                text=f"x{i + 1}",
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=TEXT_MUTED,
                width=72,
            ).grid(row=0, column=i, padx=4)

        ctk.CTkLabel(self.constraint_headers, text="", width=64).grid(
            row=0, column=self.num_vars, padx=8
        )

        ctk.CTkLabel(
            self.constraint_headers,
            text="b",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=TEXT_MUTED,
            width=72,
        ).grid(row=0, column=self.num_vars + 1, padx=4)

        if old_constraints:
            for data in old_constraints:
                self._add_constraint_row(data)
        elif not self.constraint_rows:
            self._add_constraint_row()
            self._add_constraint_row()

        self.input_panel.refresh_scrollbars()

    def _add_constraint_row(self, data=None):
        idx = len(self.constraint_rows)
        row = ConstraintRow(
            self.constraints_list,
            self.num_vars,
            self._remove_constraint_row,
            idx,
        )
        row.grid(row=idx, column=0, sticky="ew", pady=2)
        self.constraint_rows.append(row)
        if data:
            row.set_data(data)
        self.input_panel.refresh_scrollbars()

    def _remove_constraint_row(self, row):
        if len(self.constraint_rows) <= 1:
            messagebox.showinfo("Ограничение", "Должно быть хотя бы одно ограничение.")
            return
        self.constraint_rows.remove(row)
        row.destroy()
        for i, r in enumerate(self.constraint_rows):
            r.grid(row=i, column=0, sticky="ew", pady=2)
        self.input_panel.refresh_scrollbars()

    def _collect_data(self):
        return {
            "num_vars": self.num_vars,
            "opt_type": self.opt_var.get(),
            "obj_coeffs": [e.get_fraction() for e in self.obj_entries],
            "constraints": [r.get_data() for r in self.constraint_rows],
        }

    def _solve(self):
        try:
            data = self._collect_data()
            solver = SimplexSolver(
                num_vars=data["num_vars"],
                obj_coeffs=data["obj_coeffs"],
                opt_type=data["opt_type"],
                constraints=data["constraints"],
            )
            result = solver.solve()
            self.last_result = result
            self.current_iteration_idx = 0
            self._show_result(result, data)
            self.tabs.set("Решение")
        except (ValueError, ZeroDivisionError) as e:
            messagebox.showerror("Ошибка", f"Не удалось решить задачу:\n{e}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Неожиданная ошибка:\n{e}")

    def _set_problem_forms(self, text):
        self.problem_forms.configure(state="normal")
        self.problem_forms.delete("1.0", "end")
        self.problem_forms.insert("1.0", text)
        self.problem_forms.configure(state="disabled")

    def _show_result(self, result, data):
        status_messages = {
            "optimal": "✓  Найдено оптимальное решение",
            "unbounded": "✗  Целевая функция не ограничена",
            "too_many_iterations": "⚠  Слишком много итераций",
        }
        self.status_label.configure(
            text=status_messages.get(result["status"], ""),
            text_color=ACCENT if result["status"] == "optimal" else "#F87171",
        )

        if result["status"] == "optimal":
            vars_text = "   ".join(f"{k} = {v}" for k, v in result["variables"].items())
            self.solution_label.configure(text=f"{vars_text}\nZ = {result['z_value']}")
        else:
            self.solution_label.configure(text="")

        forms = format_lp_from_data(
            data["num_vars"],
            data["obj_coeffs"],
            data["opt_type"],
            data["constraints"],
        )
        self._set_problem_forms(forms["full"])

        iterations = result["iterations"]
        self.current_iteration_idx = len(iterations) - 1 if iterations else 0
        self._update_iteration_view()

    def _update_iteration_view(self):
        if not self.last_result or not self.last_result["iterations"]:
            self.prev_btn.configure(state="disabled")
            self.next_btn.configure(state="disabled")
            return

        iterations = self.last_result["iterations"]
        idx = self.current_iteration_idx
        total = len(iterations)

        self.iter_label.configure(text=f"Итерация {idx} / {total - 1}")
        self.tableau_view.show(iterations[idx])

        self.prev_btn.configure(state="normal" if idx > 0 else "disabled")
        self.next_btn.configure(state="normal" if idx < total - 1 else "disabled")

    def _prev_iteration(self):
        if self.current_iteration_idx > 0:
            self.current_iteration_idx -= 1
            self._update_iteration_view()

    def _next_iteration(self):
        if self.last_result and self.current_iteration_idx < len(self.last_result["iterations"]) - 1:
            self.current_iteration_idx += 1
            self._update_iteration_view()

    def _load_example(self, silent=False):
        self.num_vars = EXAMPLE["num_vars"]
        self.var_count_label.configure(text=str(self.num_vars))
        self.opt_var.set(EXAMPLE["opt_type"])
        self._rebuild_inputs(preserve_data=False)

        for entry, val in zip(self.obj_entries, EXAMPLE["obj_coeffs"]):
            entry.insert(0, val)

        for row in self.constraint_rows:
            row.destroy()
        self.constraint_rows = []

        for c in EXAMPLE["constraints"]:
            self._add_constraint_row(c)

        if not silent:
            self.last_result = None
            self.status_label.configure(text="Загружен пример задачи", text_color=TEXT_MUTED)
            self.solution_label.configure(text="")
            self._set_problem_forms(PROBLEM_FORMS_PLACEHOLDER)
            self.tableau_view.show_placeholder(TABLEAU_PLACEHOLDER)
            self.iter_label.configure(text="Симплекс-таблица")
            self.prev_btn.configure(state="disabled")
            self.next_btn.configure(state="disabled")

    def _clear(self):
        self.num_vars = 2
        self.var_count_label.configure(text="2")
        self.opt_var.set("max")
        self._rebuild_inputs(preserve_data=False)
        self.last_result = None
        self.status_label.configure(
            text="Введите задачу и нажмите «Решить»",
            text_color=TEXT_MUTED,
        )
        self.solution_label.configure(text="")
        self._set_problem_forms(PROBLEM_FORMS_PLACEHOLDER)
        self.tableau_view.show_placeholder(TABLEAU_PLACEHOLDER)
        self.iter_label.configure(text="Симплекс-таблица")
        self.prev_btn.configure(state="disabled")
        self.next_btn.configure(state="disabled")


def run():
    import sys
    import traceback
    import tkinter as tk

    def _report_tk_exception(exc, val, tb):
        traceback.print_exception(exc, val, tb, file=sys.stderr)

    tk.Tk.report_callback_exception = staticmethod(_report_tk_exception)

    app = SimplexApp()
    app.mainloop()
