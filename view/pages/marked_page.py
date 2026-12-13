"""«Красные»: ячейки с оценками, которые в Excel закрашены красным, — студент и занятие."""
import tkinter as tk
from tkinter import ttk, messagebox

from database import repository
from utils.dates import iso_to_display
from view.insights import fmt_number
from view.widgets import DataTable, Debouncer, SearchBox, Segmented, page_header

# ключ -> (подпись, тип работы в базе; None — любой)
FILTERS = {
    "all": ("Все", None),
    "lessons": ("Уроки", "Урок"),
    "pr": ("ПР", "ПР"),
    "lr": ("ЛР", "ЛР"),
    "hw": ("ДЗ", "ДЗ"),
}


def work_title(name):
    return f"Урок {name}" if str(name).isdigit() else str(name)


class MarkedPage:
    COLUMNS = [("fio", "ФИО", 200, "w", True), ("lesson", "Занятие", 130, "w", False),
               ("date", "Дата", 100, "center", False), ("topic", "Тема", 340, "w", True),
               ("value", "Балл", 70, "center", False)]
    SORTABLE = ("fio", "date")

    def __init__(self, content, app):
        self.app = app
        self.state = app.state.setdefault(
            "marked", {"search": "", "filter": "all", "sort": None, "desc": False})
        self.shown = []

        try:
            records = repository.get_marked_cells()
        except Exception as e:
            messagebox.showerror("Ошибка базы данных", f"Не удалось получить данные:\n{e}")
            records = []
        self.rows = []
        for r in records:
            if r["poluchenny_ball"] is not None:
                value = fmt_number(r["poluchenny_ball"])
            else:
                value = r["raw_value"] or "—"
            self.rows.append({"student_id": r["student_id"], "fio": r["fio"], "tip": r["tip"],
                              "lesson": work_title(r["nazvanie"]), "date": r["data"] or "",
                              "topic": r["tema"] or "", "value": value})

        _, self.subtitle = page_header(content, "Красные ячейки")

        toolbar = ttk.Frame(content)
        toolbar.pack(fill="x", pady=(0, 8))
        self.search_var = tk.StringVar(value=self.state["search"])
        self.search = SearchBox(toolbar, self.search_var)
        self.search.pack(side="left")

        chips = Segmented(content, [(k, v[0]) for k, v in FILTERS.items()],
                          self.state["filter"], self.set_filter)
        chips.pack(anchor="w", pady=(0, 12))
        for key, (title, tip) in FILTERS.items():
            count = sum(1 for r in self.rows if tip is None or r["tip"] == tip)
            chips.set_text(key, f"{title}  {count}")

        ttk.Label(content, style="Muted.TLabel", wraplength=800, justify="left",
                  text="Показаны оценки и работы (уроки, ПР, ЛР, ДЗ), ячейки которых закрашены "
                       "красным в Excel. Цвет читается при открытии файла."
                  ).pack(side="bottom", anchor="w", pady=(8, 0))

        self.table = DataTable(
            content, app.palette, self.COLUMNS, sortable=self.SORTABLE, on_sort=self.sort_by,
            on_open=self.open_student,
            empty_text="Красных ячеек нет" if self.rows
            else "Красных ячеек не найдено (если они есть — откройте файл заново: Ctrl+O)")
        self.table.pack(fill="both", expand=True)
        self.search_var.trace_add("write", Debouncer(self.table, 250, self.refresh))
        self.refresh()

    def focus_search(self):
        self.search.focus()

    def go_back(self):
        self.search_var.set("")

    def set_filter(self, key):
        self.state["filter"] = key
        self.refresh()

    def sort_by(self, column):
        if self.state["sort"] == column:
            self.state["desc"] = not self.state["desc"]
        else:
            self.state["sort"], self.state["desc"] = column, False
        self.refresh()

    def visible_rows(self):
        needle = self.state["search"].strip().casefold()
        tip = FILTERS[self.state["filter"]][1]
        rows = [r for r in self.rows
                if (tip is None or r["tip"] == tip)
                and (not needle or needle in r["fio"].casefold())]
        key = self.state["sort"]
        if key:
            # пустые значения (например, нет даты) всегда в конце
            filled = sorted((r for r in rows if r[key]), key=lambda r: r[key].casefold(),
                            reverse=self.state["desc"])
            rows = filled + [r for r in rows if not r[key]]
        return rows

    def refresh(self):
        self.state["search"] = self.search_var.get()
        rows = self.shown = self.visible_rows()
        self.table.set_rows([
            (index, (r["fio"], r["lesson"], iso_to_display(r["date"]) or "—", r["topic"],
                     r["value"]), "even" if index % 2 else "odd")
            for index, r in enumerate(rows)])
        self.table.tree.selection_set(())
        self.table.set_arrow(self.state["sort"], self.state["desc"])
        self.subtitle.config(
            text=f"Показано ячеек: {len(rows)} · студентов: "
                 f"{len({r['student_id'] for r in rows})} · двойной щелчок открывает карточку")

    def open_student(self, iid):
        ids = list(dict.fromkeys(r["student_id"] for r in self.shown))
        self.app.show_window("student_page", student_id=self.shown[int(iid)]["student_id"],
                             ids=ids, back="marked_page")
