# -*- coding: utf-8 -*-
"""Запуск русификатора Grok Build.

Просто откройте этот файл двойным щелчком.
"""
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

try:
    from russifier.gui import main

    main()
except Exception:
    error = traceback.format_exc()
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Grok Build на русском",
            "Не удалось запустить приложение.\n\n" + error[-1800:],
        )
        root.destroy()
    except Exception:
        print(error)
    sys.exit(1)
