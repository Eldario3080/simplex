import customtkinter as ctk

from ui.theme import (
    ACCENT,
    ACCENT_HOVER,
    MONO_FONT,
    SURFACE,
    SURFACE_LIGHT,
    TEXT_MUTED,
)


class AutoHideScrollableFrame(ctk.CTkScrollableFrame):
    """Scrollbars appear only when content overflows the viewport."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._scrollbars_ready = False
        self.bind("<Map>", self._on_map, add="+")
        self.bind("<Configure>", self._schedule_scrollbar_update, add="+")
        self._parent_canvas.bind("<Configure>", self._schedule_scrollbar_update, add="+")

    def _on_map(self, _event=None):
        if not self._scrollbars_ready:
            self._scrollbars_ready = True
            self.after_idle(self.refresh_scrollbars)

    def _schedule_scrollbar_update(self, _event=None):
        if self._scrollbars_ready:
            self.after_idle(self.refresh_scrollbars)

    def refresh_scrollbars(self):
        if not self.winfo_ismapped():
            return
        self.update_idletasks()
        bbox = self._parent_canvas.bbox("all")
        if not bbox:
            self._scrollbar.grid_remove()
            return

        if self._orientation == "vertical":
            content_size = bbox[3] - bbox[1]
            viewport_size = self._parent_canvas.winfo_height()
        else:
            content_size = bbox[2] - bbox[0]
            viewport_size = self._parent_canvas.winfo_width()

        if content_size <= viewport_size + 2:
            self._scrollbar.grid_remove()
        else:
            self._scrollbar.grid()


class CoeffEntry(ctk.CTkEntry):
    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            width=72,
            height=32,
            justify="center",
            font=ctk.CTkFont(size=14),
            fg_color=SURFACE,
            border_color=SURFACE_LIGHT,
            **kwargs,
        )

    def get_fraction(self):
        text = self.get().strip().replace(",", ".")
        return text if text else "0"


class ConstraintRow(ctk.CTkFrame):
    def __init__(self, master, num_vars, on_remove, row_index):
        super().__init__(master, fg_color="transparent")
        self.on_remove = on_remove
        self.row_index = row_index

        self.coeff_entries = []
        for i in range(num_vars):
            entry = CoeffEntry(self)
            entry.grid(row=0, column=i, padx=4, pady=4)
            self.coeff_entries.append(entry)

        self.op_menu = ctk.CTkOptionMenu(
            self,
            values=["≤", "≥", "="],
            width=64,
            height=32,
            font=ctk.CTkFont(size=16),
            fg_color=SURFACE,
            button_color=SURFACE_LIGHT,
            button_hover_color=ACCENT_HOVER,
        )
        self.op_menu.set("≤")
        self.op_menu.grid(row=0, column=num_vars, padx=(8, 4), pady=4)

        self.rhs_entry = CoeffEntry(self)
        self.rhs_entry.grid(row=0, column=num_vars + 1, padx=4, pady=4)

        self.remove_btn = ctk.CTkButton(
            self,
            text="✕",
            width=32,
            height=32,
            fg_color="transparent",
            hover_color="#7F1D1D",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
            command=lambda: on_remove(self),
        )
        self.remove_btn.grid(row=0, column=num_vars + 2, padx=(4, 0), pady=4)

    def get_op(self):
        mapping = {"≤": "<=", "≥": ">=", "=": "="}
        return mapping[self.op_menu.get()]

    def get_data(self):
        return {
            "coeffs": [e.get_fraction() for e in self.coeff_entries],
            "op": self.get_op(),
            "rhs": self.rhs_entry.get_fraction(),
        }

    def set_data(self, data):
        for entry, val in zip(self.coeff_entries, data["coeffs"]):
            entry.delete(0, "end")
            entry.insert(0, val)
        op_display = {"<=": "≤", ">=": "≥", "=": "="}[data["op"]]
        self.op_menu.set(op_display)
        self.rhs_entry.delete(0, "end")
        self.rhs_entry.insert(0, data["rhs"])


class TableauView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color=SURFACE, corner_radius=12)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.title_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=15, weight="bold"),
            anchor="w",
        )
        self.title_label.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 4))

        self.pivot_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=13),
            text_color=ACCENT,
            anchor="w",
        )
        self.pivot_label.grid(row=0, column=0, sticky="e", padx=16, pady=(12, 4))

        self.table_frame = AutoHideScrollableFrame(
            self,
            fg_color="transparent",
            orientation="horizontal",
        )
        self.table_frame.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 12))

    def show_placeholder(self, text):
        for w in self.table_frame.winfo_children():
            w.destroy()
        ctk.CTkLabel(
            self.table_frame,
            text=text,
            font=ctk.CTkFont(size=14),
            text_color=TEXT_MUTED,
        ).pack(expand=True, pady=80)
        self.title_label.configure(text="")
        self.pivot_label.configure(text="")
        self.table_frame.refresh_scrollbars()

    def show(self, snapshot):
        for w in self.table_frame.winfo_children():
            w.destroy()

        iteration = snapshot["iteration"]
        self.title_label.configure(text=f"Итерация {iteration}")

        pivot = snapshot.get("pivot_info")
        if pivot:
            self.pivot_label.configure(
                text=f"→ {pivot['entering']} в базис, {pivot['leaving']} выходит"
            )
        else:
            self.pivot_label.configure(text="Начальная таблица")

        cols = snapshot["columns"]
        rows = snapshot["rows"]

        col_widths = []
        all_rows = [cols] + rows
        for j in range(len(cols)):
            col_widths.append(max(len(row[j]) for row in all_rows) * 9 + 16)

        header_font = ctk.CTkFont(size=13, weight="bold")
        cell_font = ctk.CTkFont(family=MONO_FONT, size=12)
        z_font = ctk.CTkFont(family=MONO_FONT, size=12, weight="bold")

        pivot_row_idx = pivot_col_idx = None
        if pivot:
            pivot_row_idx = pivot["pivot_row"] + 1
            pivot_col_idx = pivot["pivot_col"] + 2

        for j, col_name in enumerate(cols):
            lbl = ctk.CTkLabel(
                self.table_frame,
                text=col_name,
                font=header_font,
                text_color=TEXT_MUTED,
                width=col_widths[j],
            )
            lbl.grid(row=0, column=j, padx=2, pady=4, sticky="ew")

        for i, row in enumerate(rows):
            is_z = row[0] == "z"
            bg = "#0F172A" if is_z else "transparent"
            font = z_font if is_z else cell_font

            for j, val in enumerate(row):
                is_pivot = (
                    pivot_row_idx is not None
                    and i + 1 == pivot_row_idx
                    and j == pivot_col_idx
                )
                cell = ctk.CTkLabel(
                    self.table_frame,
                    text=val,
                    font=font,
                    width=col_widths[j],
                    fg_color=ACCENT if is_pivot else bg,
                    corner_radius=4,
                    text_color="#0F172A" if is_pivot else (ACCENT if is_z else "white"),
                )
                cell.grid(row=i + 1, column=j, padx=2, pady=1, sticky="ew")

        self.table_frame.refresh_scrollbars()
