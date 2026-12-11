# -*- coding: utf-8 -*-
"""Ядро русификатора Grok Build.

Никаких сторонних библиотек: только стандартная библиотека Python.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RUNTIME = Path(__file__).resolve().parent / "runtime"
BACKUPS = Path(__file__).resolve().parent / "backups"

RUNTIME_FILES = ("ru_nls_data.js", "ru_nls.js", "ru_dom_data.js", "ru_dom.js")
CHECKSUM_KEY = "vs/code/electron-sandbox/workbench/workbench.html"
START_MARK = "<!-- Grok Build Russian UI"
STARTUP_MARK = "<!-- Startup (do not modify order of script tags!) -->"

INJECTION = (
    "\t<!-- Grok Build Russian UI (installed by Grok Build Russian) -->\n"
    '\t<script src="./ru_nls_data.js" data-cursor-ru="nls-data"></script>\n'
    '\t<script src="./ru_nls.js" data-cursor-ru="nls"></script>\n'
    '\t<script src="./ru_dom_data.js" data-cursor-ru="dom-data"></script>\n'
    '\t<script src="./ru_dom.js" data-cursor-ru="dom"></script>\n'
)


def _read_json(path: Path):
    raw = path.read_bytes()
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    return json.loads(raw.decode(enc))


def _write_json(path: Path, value) -> None:
    tmp = path.with_suffix(path.suffix + ".gbru.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, ensure_ascii=False, indent="\t")
        f.write("\n")
    os.replace(tmp, path)


def checksum_bytes(data: bytes) -> str:
    return base64.b64encode(hashlib.sha256(data).digest()).decode("ascii").rstrip("=")


def checksum_file(path: Path) -> str:
    return checksum_bytes(path.read_bytes())


def _valid_app(path: Path) -> bool:
    return (path / "Cursor.exe").is_file() and (
        path / "resources" / "app" / "product.json"
    ).is_file()


def find_app() -> Path | None:
    """Ищет установленный Grok Build / Cursor."""
    local = os.environ.get("LOCALAPPDATA", "")
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    user = os.environ.get("USERPROFILE", "")

    direct = [
        Path(local) / "Programs" / "cursor",
        Path(local) / "Programs" / "Grok Build",
        Path(local) / "Programs" / "Cursor",
        Path(pf) / "Grok Build",
        Path(pf) / "Cursor",
        Path(pf86) / "Grok Build",
        Path(pf86) / "Cursor",
    ]
    for path in direct:
        if _valid_app(path):
            return path

    # На случай нестандартной папки установки.
    for base in (Path(local) / "Programs", Path(pf), Path(pf86)):
        try:
            if not base.is_dir():
                continue
            for child in base.iterdir():
                if child.is_dir() and _valid_app(child):
                    return child
        except OSError:
            continue

    # Последний шанс: ярлык на рабочем столе.
    desktop = Path(user) / "Desktop"
    try:
        if desktop.is_dir():
            for link in desktop.glob("*.lnk"):
                if "grok" in link.name.lower() or "cursor" in link.name.lower():
                    target = _shortcut_target(link)
                    if target:
                        parent = Path(target).parent
                        if _valid_app(parent):
                            return parent
    except OSError:
        pass
    return None


def _shortcut_target(link: Path) -> str | None:
    """Читает TargetPath у .lnk через PowerShell (без внешних пакетов)."""
    try:
        script = (
            "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
            "if($s.TargetPath){[Console]::Out.Write($s.TargetPath)}"
        ) % str(link).replace("'", "''")
        out = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            timeout=8,
            creationflags=0x08000000,
        )
        return out.stdout.strip() or None
    except Exception:
        return None


def app_version(app: Path) -> str:
    try:
        product = _read_json(app / "resources" / "app" / "product.json")
        return str(product.get("version") or "")
    except Exception:
        return ""


def paths(app: Path) -> dict[str, Path]:
    wb = app / "resources" / "app" / "out" / "vs" / "code" / "electron-sandbox" / "workbench"
    return {
        "workbench": wb,
        "html": wb / "workbench.html",
        "product": app / "resources" / "app" / "product.json",
        "exe": app / "Cursor.exe",
    }


def _cursor_processes() -> list[tuple[int, str]]:
    """Возвращает (PID, путь к exe) только для процессов Cursor.exe.

    Путь нужен, чтобы не закрыть другой установленный Cursor: у Grok Build
    и Cursor одинаковое имя процесса.
    """
    script = (
        "$OutputEncoding=[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
        "Get-CimInstance Win32_Process -Filter \"Name='Cursor.exe'\" | "
        "ForEach-Object { \"$($_.ProcessId)|$($_.ExecutablePath)\" }"
    )
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=12,
            creationflags=0x08000000,
        )
    except Exception:
        return []
    result: list[tuple[int, str]] = []
    for line in (out.stdout or "").splitlines():
        pid_text, sep, exe = line.strip().partition("|")
        if sep and pid_text.isdigit() and exe:
            result.append((int(pid_text), exe))
    return result


def _target_pids(app: Path) -> list[int]:
    root = os.path.normcase(os.path.abspath(str(app))) + os.sep
    pids: list[int] = []
    for pid, exe in _cursor_processes():
        if os.path.normcase(os.path.abspath(exe)).startswith(root):
            pids.append(pid)
    return pids


def is_running(app: Path | None = None) -> bool:
    app = app or find_app()
    return bool(app and _target_pids(app))


def close_app(app: Path | None = None, timeout: float = 10.0) -> bool:
    """Закрывает только Grok Build из найденной папки, не трогая другие Cursor."""
    app = app or find_app()
    if not app:
        return True
    pids = _target_pids(app)
    if not pids:
        return True
    for pid in pids:
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                capture_output=True,
                text=True,
                errors="ignore",
                timeout=15,
                creationflags=0x08000000,
            )
        except Exception:
            pass
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not _target_pids(app):
            return True
        time.sleep(0.4)
    return not _target_pids(app)


def launch_app(app: Path | None = None) -> bool:
    app = app or find_app()
    if not app:
        return False
    if is_running(app):
        return True
    env = dict(os.environ)
    # Эти переменные наследуются от некоторых IDE/терминалов и ломают запуск
    # Electron-приложения (Grok Build стартует как Node.js и сразу выходит).
    for name in ("ELECTRON_RUN_AS_NODE", "ELECTRON_NO_ASAR", "ELECTRON_ENABLE_LOGGING"):
        env.pop(name, None)
    try:
        subprocess.Popen(
            [str(app / "Cursor.exe")],
            cwd=str(app),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            creationflags=0x00000008 | 0x00000200,  # DETACHED_PROCESS | NEW_PROCESS_GROUP
        )
        return True
    except Exception:
        return False


def _clean_html(html: str) -> str:
    start = html.find(START_MARK)
    if start == -1:
        return html
    end = html.find(STARTUP_MARK, start)
    if end == -1:
        return html
    line_start = html.rfind("\n", 0, start) + 1
    return html[:line_start] + html[end:]


def _patch_html(html: str) -> str:
    html = _clean_html(html)
    idx = html.find(STARTUP_MARK)
    if idx == -1:
        raise RuntimeError(
            "Не удалось найти точку подключения в workbench.html. "
            "Возможно, версия Grok Build сильно изменилась."
        )
    return html[:idx] + INJECTION + "\t" + html[idx:]


def _prepare_backup(app: Path, html: Path) -> None:
    """Сохраняет оригинальный workbench.html (без нашей вставки)."""
    BACKUPS.mkdir(parents=True, exist_ok=True)
    original = BACKUPS / "workbench.original.html"
    manifest_path = BACKUPS / "manifest.json"
    version = app_version(app)
    try:
        manifest = _read_json(manifest_path)
    except Exception:
        manifest = {}

    if not original.is_file() or manifest.get("version") != version:
        clean = _clean_html(html.read_text(encoding="utf-8"))
        original.write_text(clean, encoding="utf-8", newline="")
        _write_json(
            manifest_path,
            {"version": version, "app": str(app), "saved": time.strftime("%Y-%m-%d %H:%M:%S")},
        )


def _update_checksum(app: Path, html: Path) -> None:
    p = paths(app)
    product = _read_json(p["product"])
    checksums = product.setdefault("checksums", {})
    checksums[CHECKSUM_KEY] = checksum_file(html)
    _write_json(p["product"], product)


def status(app: Path | None = None) -> dict:
    app = app or find_app()
    result = {
        "found": bool(app),
        "app": str(app) if app else "",
        "version": "",
        "installed": False,
        "patched": False,
        "files_ok": False,
        "checksum_ok": False,
        "running": is_running(app) if app else False,
        "error": "",
    }
    if not app:
        return result
    try:
        p = paths(app)
        result["version"] = app_version(app)
        html = p["html"].read_text(encoding="utf-8")
        result["patched"] = START_MARK in html and 'data-cursor-ru="dom"' in html
        result["files_ok"] = all((p["workbench"] / f).is_file() for f in RUNTIME_FILES)
        product = _read_json(p["product"])
        expected = (product.get("checksums") or {}).get(CHECKSUM_KEY)
        result["checksum_ok"] = expected == checksum_file(p["html"])
        result["installed"] = bool(
            result["patched"] and result["files_ok"] and result["checksum_ok"]
        )
    except Exception as exc:
        result["error"] = str(exc)
    return result


def install(app: Path | None = None) -> dict:
    app = app or find_app()
    if not app:
        raise RuntimeError("Grok Build (Cursor) не найден на этом компьютере.")
    p = paths(app)
    if not p["html"].is_file():
        raise RuntimeError("Не найден workbench.html — установка повреждена или это другая версия.")
    if is_running(app):
        raise RuntimeError("Grok Build запущен. Закройте его и повторите установку.")

    _prepare_backup(app, p["html"])

    missing = [f for f in RUNTIME_FILES if not (RUNTIME / f).is_file()]
    if missing:
        raise RuntimeError("В папке приложения нет файлов русификатора: " + ", ".join(missing))

    p["workbench"].mkdir(parents=True, exist_ok=True)
    for name in RUNTIME_FILES:
        shutil.copy2(RUNTIME / name, p["workbench"] / name)

    html = p["html"].read_text(encoding="utf-8")
    patched = _patch_html(html)
    if patched != html:
        p["html"].write_text(patched, encoding="utf-8", newline="")
    _update_checksum(app, p["html"])
    return status(app)


def restore(app: Path | None = None) -> dict:
    app = app or find_app()
    if not app:
        raise RuntimeError("Grok Build (Cursor) не найден на этом компьютере.")
    p = paths(app)
    if is_running(app):
        raise RuntimeError("Grok Build запущен. Закройте его и повторите восстановление.")
    original = BACKUPS / "workbench.original.html"
    use_backup = False
    if original.is_file():
        try:
            manifest = _read_json(BACKUPS / "manifest.json")
            # После обновления Grok Build старый backup может не подходить.
            use_backup = manifest.get("version") == app_version(app)
        except Exception:
            use_backup = False
    if use_backup:
        p["html"].write_text(original.read_text(encoding="utf-8"), encoding="utf-8", newline="")
    else:
        p["html"].write_text(
            _clean_html(p["html"].read_text(encoding="utf-8")), encoding="utf-8", newline=""
        )
    for name in RUNTIME_FILES:
        try:
            (p["workbench"] / name).unlink()
        except OSError:
            pass
    _update_checksum(app, p["html"])
    return status(app)
