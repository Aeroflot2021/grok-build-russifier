# -*- coding: utf-8 -*-
"""Графический интерфейс русификатора Grok Build."""
from __future__ import annotations

import ctypes
import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox
from pathlib import Path

try:
    from . import core
except ImportError:  # запуск gui.py напрямую
    import core

BG = "#141519"
PANEL = "#1d1f25"
PANEL_2 = "#262932"
BORDER = "#30333d"
TEXT = "#f2efe9"
MUTED = "#9b9da8"
ACCENT = "#e07a5f"
ACCENT_HOVER = "#ef8b71"
ACCENT_PRESS = "#c9674f"
GREEN = "#69c78d"
YELLOW = "#e2b45f"
RED = "#e06c75"
LOG_BG = "#101115"

FONT = "Segoe UI"


def _dpi_aware() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class RussifierApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.status: dict = {}
        self.busy = False
        self._buttons: list[tk.Button] = []
        self._log_queue: queue.Queue = queue.Queue()
        self._done_queue: queue.Queue = queue.Queue()

        root.title("Grok Build на русском")
        root.configure(bg=BG)
        root.geometry("790x650")
        root.minsize(720, 600)
        self._center(790, 650)
        self._icon()
        self._build()

    def _center(self, w: int, h: int) -> None:
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - 24)}")

    def _icon(self) -> None:
        try:
            img = tk.PhotoImage(width=32, height=32)
            img.put(ACCENT, to=(0, 0, 32, 32))
            self.root.iconphoto(True, img)
            self._icon_ref = img
        except Exception:
            pass

    # ---------- построение интерфейса ----------
    def _build(self) -> None:
        page = tk.Frame(self.root, bg=BG, padx=34, pady=26)
        page.pack(fill="both", expand=True)
        page.columnconfigure(0, weight=1)
        page.rowconfigure(5, weight=1)

        # Шапка
        header = tk.Frame(page, bg=BG)
        header.grid(row=0, column=0, sticky="ew")
        logo = tk.Canvas(header, width=48, height=48, bg=BG, highlightthickness=0)
        logo.pack(side="left")
        logo.create_oval(3, 3, 45, 45, fill=ACCENT, outline="")
        logo.create_text(24, 25, text="RU", fill="#17130f", font=(FONT, 12, "bold"))
        titles = tk.Frame(header, bg=BG)
        titles.pack(side="left", padx=(14, 0))
        tk.Label(titles, text="Grok Build", bg=BG, fg=TEXT, font=(FONT, 23, "bold")).pack(anchor="w")
        tk.Label(
            titles,
            text="на русском · полная русификация интерфейса",
            bg=BG,
            fg=MUTED,
            font=(FONT, 10),
        ).pack(anchor="w", pady=(2, 0))
        tk.Label(
            header,
            text="RU",
            bg=PANEL_2,
            fg=MUTED,
            font=(FONT, 9, "bold"),
            padx=10,
            pady=5,
        ).pack(side="right", pady=6)

        # Карточка состояния
        card = tk.Frame(page, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        card.grid(row=1, column=0, sticky="ew", pady=(24, 0))
        inner = tk.Frame(card, bg=PANEL, padx=20, pady=17)
        inner.pack(fill="x")

        top = tk.Frame(inner, bg=PANEL)
        top.pack(fill="x")
        tk.Label(top, text="Приложение", bg=PANEL, fg=MUTED, font=(FONT, 9)).pack(side="left")
        self.version_label = tk.Label(
            top, text="", bg=PANEL_2, fg=MUTED, font=(FONT, 9), padx=8, pady=3
        )
        self.version_label.pack(side="right")

        self.path_label = tk.Label(
            inner,
            text="Поиск Grok Build…",
            bg=PANEL,
            fg=TEXT,
            font=(FONT, 11),
            anchor="w",
            justify="left",
        )
        self.path_label.pack(fill="x", pady=(7, 0))

        tk.Frame(inner, bg=BORDER, height=1).pack(fill="x", pady=(13, 12))

        state = tk.Frame(inner, bg=PANEL)
        state.pack(fill="x")
        self.dot = tk.Canvas(state, width=12, height=12, bg=PANEL, highlightthickness=0)
        self.dot.pack(side="left", padx=(0, 9))
        self._dot_item = self.dot.create_oval(1, 1, 11, 11, fill=YELLOW, outline="")
        self.state_label = tk.Label(
            state, text="Проверяю…", bg=PANEL, fg=TEXT, font=(FONT, 11, "bold")
        )
        self.state_label.pack(side="left")
        self.running_label = tk.Label(
            state, text="", bg=PANEL, fg=MUTED, font=(FONT, 9)
        )
        self.running_label.pack(side="right")

        # Главная кнопка
        self.primary = self._button(
            page,
            "Русифицировать интерфейс",
            self.apply,
            primary=True,
        )
        self.primary.grid(row=2, column=0, sticky="ew", pady=(18, 6), ipady=10)

        tk.Label(
            page,
            text="Повторная установка безопасна: оригинал сохраняется и может быть восстановлен.",
            bg=BG,
            fg=MUTED,
            font=(FONT, 9),
        ).grid(row=3, column=0, sticky="w", pady=(0, 16))

        # Вторичные действия
        actions = tk.Frame(page, bg=BG)
        actions.grid(row=4, column=0, sticky="ew", pady=(0, 18))
        for i in range(3):
            actions.columnconfigure(i, weight=1)
        self.launch_btn = self._button(actions, "Запустить Grok Build", self.launch, small=True)
        self.launch_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.restore_btn = self._button(actions, "Восстановить оригинал", self.restore, small=True)
        self.restore_btn.grid(row=0, column=1, sticky="ew", padx=6)
        self.refresh_btn = self._button(actions, "Проверить статус", self.refresh, small=True)
        self.refresh_btn.grid(row=0, column=2, sticky="ew", padx=(6, 0))

        # Журнал
        log_card = tk.Frame(page, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        log_card.grid(row=5, column=0, sticky="nsew")
        log_head = tk.Frame(log_card, bg=PANEL, padx=16, pady=10)
        log_head.pack(fill="x")
        tk.Label(log_head, text="Журнал", bg=PANEL, fg=TEXT, font=(FONT, 10, "bold")).pack(side="left")
        self.activity = tk.Label(log_head, text="", bg=PANEL, fg=MUTED, font=(FONT, 9))
        self.activity.pack(side="right")
        self.log_text = tk.Text(
            log_card,
            bg=LOG_BG,
            fg="#c9c7c2",
            insertbackground=TEXT,
            relief="flat",
            bd=0,
            padx=14,
            pady=10,
            height=7,
            wrap="word",
            font=("Consolas", 9),
            state="disabled",
            cursor="arrow",
            highlightthickness=0,
        )
        self.log_text.pack(fill="both", expand=True)
        self.log_text.tag_configure("accent", foreground=ACCENT)
        self.log_text.tag_configure("good", foreground=GREEN)
        self.log_text.tag_configure("warn", foreground=YELLOW)
        self.log_text.tag_configure("bad", foreground=RED)

        footer = tk.Frame(page, bg=BG)
        footer.grid(row=6, column=0, sticky="ew", pady=(14, 0))
        tk.Label(
            footer,
            text="Работает локально · ничего не отправляется в интернет",
            bg=BG,
            fg="#6f727c",
            font=(FONT, 8),
        ).pack(side="left")
        tk.Label(
            footer, text="версия 1.0", bg=BG, fg="#6f727c", font=(FONT, 8)
        ).pack(side="right")

        self.log("Готово. Проверяю установленный Grok Build…")
        self._drain_logs()
        self.root.after(120, self.refresh)

    def _button(self, parent, text, command, primary=False, small=False):
        bg = ACCENT if primary else PANEL_2
        fg = "#17130f" if primary else TEXT
        active_bg = ACCENT_HOVER if primary else "#30333d"
        font = (FONT, 12, "bold") if primary else (FONT, 10)
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=active_bg,
            activeforeground=fg,
            disabledforeground="#777983" if not primary else "#5a4a43",
            relief="flat",
            bd=0,
            highlightthickness=0,
            font=font,
            cursor="hand2",
            padx=10,
            pady=6 if small else 4,
        )
        btn._base_bg = bg
        btn._hover_bg = active_bg
        btn.bind("<Enter>", lambda e, b=btn: b.configure(bg=b._hover_bg) if str(b["state"]) != "disabled" else None)
        btn.bind("<Leave>", lambda e, b=btn: b.configure(bg=b._base_bg) if str(b["state"]) != "disabled" else None)
        self._buttons.append(btn)
        return btn

    # ---------- журнал и занятость ----------
    def log(self, message: str, kind: str = "") -> None:
        # Tkinter нельзя трогать из фонового потока — передаём сообщения через очередь.
        if threading.current_thread() is not threading.main_thread():
            self._log_queue.put((message, kind))
            return
        self._write_log(message, kind)

    def _write_log(self, message: str, kind: str = "") -> None:
        self.log_text.configure(state="normal")
        ts = time.strftime("%H:%M")
        self.log_text.insert("end", f"{ts}   {message}\n", kind)
        self.log_text.configure(state="disabled")
        self.log_text.see("end")

    def _drain_logs(self) -> None:
        try:
            while True:
                message, kind = self._log_queue.get_nowait()
                self._write_log(message, kind)
        except queue.Empty:
            pass
        try:
            while True:
                result, error, done = self._done_queue.get_nowait()
                self._finish_bg(result, error, done)
        except queue.Empty:
            pass
        self.root.after(120, self._drain_logs)

    def set_busy(self, busy: bool, text: str = "Работаю…") -> None:
        self.busy = busy
        self.activity.configure(text=text if busy else "")
        for btn in self._buttons:
            btn.configure(state="disabled" if busy else "normal")
        self.primary.configure(
            text="Подождите…" if busy else self._primary_text()
        )

    def _primary_text(self) -> str:
        if self.status.get("installed"):
            return "Обновить русификацию"
        return "Русифицировать интерфейс"

    def _run_bg(self, work, done, busy_text="Работаю…") -> None:
        if self.busy:
            return
        self.set_busy(True, busy_text)

        def worker():
            error = None
            result = None
            try:
                result = work()
            except Exception as exc:  # noqa: BLE001
                error = str(exc)
            self._done_queue.put((result, error, done))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_bg(self, result, error, done) -> None:
        self.set_busy(False)
        if error:
            self.log("Ошибка: " + error, "bad")
            messagebox.showerror("Не получилось", error, parent=self.root)
        elif done:
            done(result)
        self.refresh(silent=True)

    # ---------- статус ----------
    def refresh(self, silent: bool = False) -> None:
        if self.busy:
            return
        try:
            self.status = core.status()
        except Exception as exc:  # noqa: BLE001
            self.state_label.configure(text="Ошибка проверки", fg=RED)
            self.dot.itemconfigure(self._dot_item, fill=RED)
            self.log("Не удалось проверить состояние: " + str(exc), "bad")
            return

        s = self.status
        if not s["found"]:
            self.path_label.configure(text="Grok Build не найден на этом компьютере")
            self.version_label.configure(text="")
            self.state_label.configure(text="Приложение не найдено", fg=RED)
            self.dot.itemconfigure(self._dot_item, fill=RED)
            self.running_label.configure(text="")
            self.primary.configure(state="disabled", bg="#3a2a25")
            self.launch_btn.configure(state="disabled")
            self.restore_btn.configure(state="disabled")
            if not silent:
                self.log("Grok Build не найден. Установите приложение и повторите.", "bad")
            return

        self.primary.configure(bg=ACCENT)
        self.launch_btn.configure(state="normal")
        self.restore_btn.configure(state="normal")
        self.path_label.configure(text=s["app"])
        self.version_label.configure(text=f"v{s['version']}" if s["version"] else "версия ?")

        if s["installed"]:
            self.state_label.configure(text="Русификация установлена", fg=GREEN)
            self.dot.itemconfigure(self._dot_item, fill=GREEN)
            if not silent:
                self.log("Grok Build найден, русификация уже установлена.", "good")
        elif s["patched"]:
            self.state_label.configure(text="Требуется обновление", fg=YELLOW)
            self.dot.itemconfigure(self._dot_item, fill=YELLOW)
            if not silent:
                self.log("Файлы изменены, но контрольная сумма не совпадает. Нажмите «Обновить».", "warn")
        else:
            self.state_label.configure(text="Русификация не установлена", fg=YELLOW)
            self.dot.itemconfigure(self._dot_item, fill=YELLOW)
            if not silent:
                self.log("Grok Build найден. Можно устанавливать русификацию.", "good")

        if s["running"]:
            self.running_label.configure(text="Grok Build запущен")
        else:
            self.running_label.configure(text="Grok Build закрыт")
        self.primary.configure(text=self._primary_text(), state="normal")

    # ---------- действия ----------
    def apply(self) -> None:
        if self.busy:
            return
        s = core.status()
        if not s["found"]:
            messagebox.showerror(
                "Grok Build не найден",
                "Не удалось найти установленный Grok Build.\n\n"
                "Убедитесь, что приложение установлено, и нажмите «Проверить статус».",
                parent=self.root,
            )
            return
        if s["running"]:
            ok = messagebox.askyesno(
                "Grok Build запущен",
                "Чтобы применить русификацию, Grok Build нужно закрыть.\n\n"
                "Сохраните несохранённые данные: они могут потеряться.\n"
                "Другие установки Cursor не затрагиваются — закроется только Grok Build.\n\n"
                "Закрыть Grok Build и продолжить?",
                parent=self.root,
            )
            if not ok:
                return

        self.log("Начинаю установку русификации…", "accent")

        def work():
            if core.is_running():
                self.log("Закрываю Grok Build…")
                if not core.close_app():
                    raise RuntimeError("Не удалось закрыть Grok Build. Закройте его вручную и повторите.")
            self.log("Копирую словари и подключаю их к интерфейсу…")
            result = core.install()
            self.log("Пересчитываю контрольную сумму…")
            if core.launch_app():
                self.log("Готово. Запускаю Grok Build…", "good")
            else:
                self.log("Русификация установлена, но запустить автоматически не удалось.", "warn")
            return result

        def done(result):
            if result.get("installed"):
                self.log("Русификация успешно установлена.", "good")
                messagebox.showinfo(
                    "Готово",
                    "Интерфейс Grok Build русифицирован.\n\n"
                    "Приложение запускается. Если оно уже было открыто, закройте и откройте его снова.",
                    parent=self.root,
                )
            else:
                self.log("Установка завершилась, но проверка не прошла.", "warn")

        self._run_bg(work, done, "Устанавливаю русификацию…")

    def launch(self) -> None:
        if core.is_running():
            messagebox.showinfo("Уже запущено", "Grok Build уже запущен.", parent=self.root)
            return
        if core.launch_app():
            self.log("Запускаю Grok Build…", "good")
            self.root.after(1600, lambda: self.refresh(silent=True))
        else:
            messagebox.showerror("Ошибка запуска", "Не удалось запустить Grok Build.", parent=self.root)

    def restore(self) -> None:
        if self.busy:
            return
        s = core.status()
        if not s["found"]:
            return
        if not s["patched"] and not s["files_ok"]:
            messagebox.showinfo("Нечего восстанавливать", "Русификация не установлена.", parent=self.root)
            return
        ok = messagebox.askyesno(
            "Восстановить оригинал?",
            "Русификация будет удалена, интерфейс снова станет английским.\n\n"
            "Оригинальный workbench.html сохранится, приложение будет перезапущено.",
            parent=self.root,
        )
        if not ok:
            return
        if s["running"]:
            if not messagebox.askyesno(
                "Закрыть Grok Build?",
                "Для восстановления приложение нужно закрыть.\n"
                "Сохраните несохранённые данные. Другие установки Cursor не затрагиваются.\n\n"
                "Продолжить?",
                parent=self.root,
            ):
                return

        def work():
            if core.is_running():
                self.log("Закрываю Grok Build…")
                if not core.close_app():
                    raise RuntimeError("Не удалось закрыть Grok Build.")
            self.log("Возвращаю оригинальный интерфейс…")
            result = core.restore()
            core.launch_app()
            self.log("Оригинал восстановлен, приложение запущено.", "good")
            return result

        self._run_bg(work, lambda r: None, "Восстанавливаю оригинал…")


def main() -> None:
    _dpi_aware()
    root = tk.Tk()
    RussifierApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
