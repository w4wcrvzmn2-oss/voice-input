import ctypes
import os
import time
import threading
import traceback
from copy import deepcopy

import keyboard
import pyperclip
import customtkinter as ctk

import sounds
from config import cfg, save as save_cfg, active_profile
from recorder import Recorder
from transcriber import Transcriber
from streaming import StreamingPreview
from tray import TrayApp
from ui.overlay import Overlay
from ui.onboarding import OnboardingDialog

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

_user32 = ctypes.windll.user32
_kernel32 = ctypes.windll.kernel32


def _focus_window(hwnd: int):
    fg = _user32.GetForegroundWindow()
    fg_tid = _user32.GetWindowThreadProcessId(fg, None)
    tgt_tid = _user32.GetWindowThreadProcessId(hwnd, None)
    my_tid = _kernel32.GetCurrentThreadId()
    _user32.AttachThreadInput(my_tid, fg_tid, True)
    _user32.AttachThreadInput(my_tid, tgt_tid, True)
    _user32.BringWindowToTop(hwnd)
    _user32.SetForegroundWindow(hwnd)
    _user32.AttachThreadInput(my_tid, fg_tid, False)
    _user32.AttachThreadInput(my_tid, tgt_tid, False)


def _paste_to(text: str, hwnd: int):
    try:
        pyperclip.copy(text)
        if hwnd:
            _user32.SetForegroundWindow(hwnd)
            time.sleep(0.4)
        keyboard.send("ctrl+v")
    except Exception:
        traceback.print_exc()


_S = {
    "loading":   ("● Загрузка...", "#888888"),
    "idle":      ("● Готов",       "#4ade80"),
    "recording": ("● Запись",      "#f87171"),
    "thinking":  ("● Думаю...",    "#fbbf24"),
}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Voice Input")
        self.geometry("380x620")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self._hide)

        self._recorder = Recorder()
        self._transcriber = Transcriber()
        self._streaming: StreamingPreview | None = None
        self._tray: TrayApp | None = None
        self._overlay: Overlay | None = None

        self._busy = False
        self._loading = False
        self._target_hwnd = 0
        self._history: list[str] = []
        self._hotkey_handles: list = []
        self._ptt_active = False

        self._build()
        threading.Thread(target=self._setup, daemon=True).start()

    # ── build UI ──────────────────────────────────────────────────────────────

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="#161622", corner_radius=0, height=56)
        header.pack(fill="x")
        header.pack_propagate(False)
        ctk.CTkLabel(header, text="Voice Input",
                     font=ctk.CTkFont("Segoe UI", 18, "bold")).pack(side="left", padx=18)
        self._status_lbl = ctk.CTkLabel(header, text=_S["loading"][0],
                                         text_color=_S["loading"][1],
                                         font=ctk.CTkFont(size=12))
        self._status_lbl.pack(side="right", padx=18)

        tabs = ctk.CTkTabview(self, height=540)
        tabs.pack(fill="both", expand=True, padx=0, pady=0)
        tabs.add("Запись")
        tabs.add("Настройки")

        self._build_tab_record(tabs.tab("Запись"))
        self._build_tab_settings(tabs.tab("Настройки"))

    def _build_tab_record(self, parent):
        # progress bar (hidden until loading)
        self._prog_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._prog_frame.pack(fill="x", padx=20, pady=(12, 0))
        self._prog_bar = ctk.CTkProgressBar(self._prog_frame, height=5)
        self._prog_bar.set(0)
        self._prog_bar.pack(fill="x")
        self._prog_lbl = ctk.CTkLabel(self._prog_frame, text="Загружаю модель...",
                                       text_color="#666", font=ctk.CTkFont(size=11))
        self._prog_lbl.pack(anchor="w", pady=(3, 0))

        self._btn = ctk.CTkButton(
            parent, text="Начать запись", height=52, corner_radius=10,
            font=ctk.CTkFont(size=15, weight="bold"),
            state="disabled", command=self.toggle
        )
        self._btn.pack(padx=20, pady=(14, 2), fill="x")

        self._hint_lbl = ctk.CTkLabel(parent, text="",
                                       text_color="#444", font=ctk.CTkFont(size=11))
        self._hint_lbl.pack()

        ctk.CTkLabel(parent, text="Предпросмотр",
                     font=ctk.CTkFont(size=11), text_color="#555").pack(
            anchor="w", padx=20, pady=(14, 2))
        self._preview_box = ctk.CTkTextbox(parent, height=56, font=ctk.CTkFont(size=12),
                                            state="disabled", fg_color="#1a1a2e")
        self._preview_box.pack(padx=20, fill="x")

        ctk.CTkLabel(parent, text="История",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w", padx=20, pady=(14, 4))
        self._history_box = ctk.CTkTextbox(parent, height=200, font=ctk.CTkFont(size=12),
                                            state="disabled")
        self._history_box.pack(padx=20, pady=(0, 12), fill="x")

    def _build_tab_settings(self, parent):
        # profile selector
        pf = ctk.CTkFrame(parent)
        pf.pack(padx=20, pady=(14, 0), fill="x")
        ctk.CTkLabel(pf, text="Профиль",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w", padx=14, pady=(12, 6))

        sel_row = ctk.CTkFrame(pf, fg_color="transparent")
        sel_row.pack(fill="x", padx=14, pady=(0, 10))

        self._profile_var = ctk.StringVar(value=cfg["active_profile"])
        self._profile_combo = ctk.CTkComboBox(
            sel_row,
            values=[p["name"] for p in cfg["profiles"]],
            variable=self._profile_var,
            width=200,
            command=self._on_profile_selected,
        )
        self._profile_combo.pack(side="left")
        ctk.CTkButton(sel_row, text="+", width=32, height=32,
                      command=self._add_profile).pack(side="left", padx=(6, 0))
        self._del_btn = ctk.CTkButton(sel_row, text="×", width=32, height=32,
                                       fg_color="#c0392b", hover_color="#922b21",
                                       command=self._del_profile)
        self._del_btn.pack(side="left", padx=(4, 0))

        # settings for active profile
        sf = ctk.CTkFrame(parent)
        sf.pack(padx=20, pady=(10, 0), fill="x")
        ctk.CTkLabel(sf, text="Параметры профиля",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w", padx=14, pady=(12, 6))

        def _row(label_text, widget_factory):
            row = ctk.CTkFrame(sf, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=3)
            ctk.CTkLabel(row, text=label_text, width=130, anchor="w").pack(side="left")
            w = widget_factory(row)
            w.pack(side="right")
            return w

        self._model_var = ctk.StringVar()
        _row("Модель Whisper", lambda p: ctk.CTkComboBox(
            p, values=["base", "small", "medium", "large-v3"],
            variable=self._model_var, width=155))

        self._lang_var = ctk.StringVar()
        _row("Язык", lambda p: ctk.CTkComboBox(
            p, values=["ru", "en", "uk", "auto"],
            variable=self._lang_var, width=155))

        self._mode_var = ctk.StringVar()
        _row("Режим", lambda p: ctk.CTkComboBox(
            p, values=["toggle", "ptt"],
            variable=self._mode_var, width=155,
            command=self._on_mode_changed))

        hrow = ctk.CTkFrame(sf, fg_color="transparent")
        hrow.pack(fill="x", padx=14, pady=3)
        self._hotkey_label = ctk.CTkLabel(hrow, text="Горячая клавиша", width=130, anchor="w")
        self._hotkey_label.pack(side="left")
        self._hotkey_entry = ctk.CTkEntry(hrow, width=155)
        self._hotkey_entry.pack(side="right")

        # global settings
        gf = ctk.CTkFrame(parent)
        gf.pack(padx=20, pady=(10, 0), fill="x")

        sound_row = ctk.CTkFrame(gf, fg_color="transparent")
        sound_row.pack(fill="x", padx=14, pady=(10, 10))
        ctk.CTkLabel(sound_row, text="Звуковые сигналы", anchor="w").pack(side="left")
        self._sound_var = ctk.BooleanVar(value=cfg.get("sound_enabled", True))
        ctk.CTkSwitch(sound_row, text="", variable=self._sound_var, width=46).pack(side="right")

        ctk.CTkButton(parent, text="Сохранить", height=40,
                      command=self._save).pack(padx=20, pady=(12, 0), fill="x")

        self._load_profile_into_form(active_profile())

    # ── startup ───────────────────────────────────────────────────────────────

    def _setup(self):
        try:
            self._tray = TrayApp(
                on_toggle=lambda: self.after(0, self.toggle),
                on_show=lambda: self.after(0, self._show),
                on_quit=lambda: self.after(0, self._quit),
            )
            self._tray.run_in_thread()
        except Exception:
            traceback.print_exc()

        self.after(0, self._start_progress)
        p = active_profile()
        self._transcriber.load(p["model_size"])
        self._recorder.open()
        self._register_hotkeys(p)
        self.after(0, self._on_ready)

    def _on_ready(self):
        self._stop_progress()
        self._set_status("idle")
        self._btn.configure(state="normal")
        self._overlay = Overlay()
        if self._tray:
            self._tray.set_idle()
        self._update_hint()
        if cfg.get("first_run", True):
            cfg["first_run"] = False
            save_cfg(cfg)
            OnboardingDialog(self)

    # ── progress bar ──────────────────────────────────────────────────────────

    def _start_progress(self):
        self._loading = True
        self._prog_frame.pack(fill="x", padx=20, pady=(12, 0))
        self._animate_progress(0)

    def _stop_progress(self):
        self._loading = False
        self._prog_frame.pack_forget()

    def _animate_progress(self, val: float):
        if not self._loading:
            return
        self._prog_bar.set(val)
        self.after(40, self._animate_progress, (val + 0.015) % 1.0)

    # ── state machine ─────────────────────────────────────────────────────────

    def _set_status(self, key: str):
        text, color = _S[key]
        self._status_lbl.configure(text=text, text_color=color)

    def toggle(self, hwnd: int = 0):
        if self._busy or self._loading:
            return
        if self._recorder.is_recording:
            self._stop_recording(hwnd)
        else:
            self._start_recording()

    def _ptt_press(self, hwnd: int = 0):
        if self._busy or self._loading or self._recorder.is_recording:
            return
        self._ptt_active = True
        self._start_recording()

    def _ptt_release(self, hwnd: int = 0):
        if not self._ptt_active:
            return
        self._ptt_active = False
        if self._recorder.is_recording:
            self._stop_recording(hwnd)

    def _start_recording(self):
        self._recorder.start()
        self._set_status("recording")
        self._btn.configure(text="Остановить")
        if self._tray:
            self._tray.set_recording()
        if self._overlay:
            self._overlay.show()
        if cfg.get("sound_enabled", True):
            sounds.start()

        p = active_profile()
        self._streaming = StreamingPreview(
            self._recorder, self._transcriber,
            on_update=lambda t: self.after(0, self._on_preview, t)
        )
        self._streaming.start(p["language"])

    def _stop_recording(self, hwnd: int = 0):
        self._target_hwnd = hwnd or _user32.GetForegroundWindow()
        self._busy = True
        if self._streaming:
            self._streaming.stop()
        audio = self._recorder.stop()
        self._set_status("thinking")
        self._btn.configure(text="Думаю...", state="disabled")
        if self._tray:
            self._tray.set_busy()
        if self._overlay:
            self._overlay.hide()
        if cfg.get("sound_enabled", True):
            sounds.stop()
        threading.Thread(target=self._transcribe, args=(audio,), daemon=True).start()

    def _transcribe(self, audio):
        try:
            p = active_profile()
            text = self._transcriber.transcribe(audio, p["language"]) if audio is not None else ""
        except Exception:
            traceback.print_exc()
            text = ""

        if text:
            _paste_to(text, self._target_hwnd)

        self.after(0, self._on_result, text)

    def _on_preview(self, text: str):
        self._set_preview_text(text)
        if self._overlay:
            self._overlay.set_preview(text)

    def _on_result(self, text: str):
        self._busy = False
        self._set_status("idle")
        self._btn.configure(text="Начать запись", state="normal")
        self._set_preview_text("")
        if self._tray:
            self._tray.set_idle()

        if text:
            self._add_history(text)

    # ── helpers ───────────────────────────────────────────────────────────────

    def _set_preview_text(self, text: str):
        self._preview_box.configure(state="normal")
        self._preview_box.delete("1.0", "end")
        if text:
            self._preview_box.insert("end", text)
        self._preview_box.configure(state="disabled")

    def _add_history(self, text: str):
        self._history.insert(0, text)
        self._history_box.configure(state="normal")
        self._history_box.delete("1.0", "end")
        for t in self._history[:15]:
            self._history_box.insert("end", f"• {t}\n\n")
        self._history_box.configure(state="disabled")

    def _update_hint(self):
        p = active_profile()
        key = p.get("ptt_key", "f9") if p["mode"] == "ptt" else p.get("hotkey", "ctrl+alt+r")
        mode_label = "(удержание)" if p["mode"] == "ptt" else ""
        self._hint_lbl.configure(text=f"или {key} {mode_label}".strip())

    # ── hotkey registration ───────────────────────────────────────────────────

    def _unregister_hotkeys(self):
        for h in self._hotkey_handles:
            try:
                keyboard.unhook(h)
            except Exception:
                pass
        self._hotkey_handles.clear()

    def _register_hotkeys(self, profile: dict):
        self._unregister_hotkeys()
        if profile["mode"] == "ptt":
            key = profile.get("ptt_key", "f9")
            h1 = keyboard.on_press_key(
                key,
                lambda _: self.after(0, self._ptt_press, _user32.GetForegroundWindow()),
                suppress=True,
            )
            h2 = keyboard.on_release_key(
                key,
                lambda _: self.after(0, self._ptt_release, _user32.GetForegroundWindow()),
                suppress=True,
            )
            self._hotkey_handles.extend([h1, h2])
        else:
            hotkey = profile.get("hotkey", "ctrl+alt+r")

            def _on_hotkey():
                hwnd = _user32.GetForegroundWindow()
                self.after(0, self.toggle, hwnd)

            h = keyboard.add_hotkey(hotkey, _on_hotkey)
            self._hotkey_handles.append(h)

    # ── profile management ────────────────────────────────────────────────────

    def _load_profile_into_form(self, p: dict):
        self._model_var.set(p.get("model_size", "medium"))
        self._lang_var.set(p.get("language", "ru"))
        self._mode_var.set(p.get("mode", "toggle"))
        self._hotkey_entry.delete(0, "end")
        key = p.get("ptt_key", "f9") if p["mode"] == "ptt" else p.get("hotkey", "ctrl+alt+r")
        self._hotkey_entry.insert(0, key)
        self._hotkey_label.configure(text="Клавиша PTT" if p["mode"] == "ptt" else "Горячая клавиша")
        is_builtin = p.get("builtin", False)
        self._del_btn.configure(state="disabled" if is_builtin else "normal")

    def _on_profile_selected(self, name: str):
        for p in cfg["profiles"]:
            if p["name"] == name:
                self._load_profile_into_form(p)
                break

    def _on_mode_changed(self, mode: str):
        if mode == "ptt":
            self._hotkey_label.configure(text="Клавиша PTT")
        else:
            self._hotkey_label.configure(text="Горячая клавиша")

    def _add_profile(self):
        dialog = ctk.CTkInputDialog(text="Название нового профиля:", title="Добавить профиль")
        name = dialog.get_input()
        if not name or not name.strip():
            return
        name = name.strip()
        if any(p["name"] == name for p in cfg["profiles"]):
            return
        src = active_profile()
        new_p = {**deepcopy(src), "name": name, "builtin": False}
        cfg["profiles"].append(new_p)
        cfg["active_profile"] = name
        save_cfg(cfg)
        self._profile_combo.configure(values=[p["name"] for p in cfg["profiles"]])
        self._profile_var.set(name)
        self._load_profile_into_form(new_p)

    def _del_profile(self):
        name = self._profile_var.get()
        cfg["profiles"] = [p for p in cfg["profiles"] if p["name"] != name]
        if cfg["active_profile"] == name:
            cfg["active_profile"] = cfg["profiles"][0]["name"]
        save_cfg(cfg)
        self._profile_combo.configure(values=[p["name"] for p in cfg["profiles"]])
        self._profile_var.set(cfg["active_profile"])
        self._load_profile_into_form(active_profile())

    def _save(self):
        name = self._profile_var.get()
        mode = self._mode_var.get()
        hotkey_val = self._hotkey_entry.get().strip()

        for p in cfg["profiles"]:
            if p["name"] == name:
                old_model = p["model_size"]
                p["model_size"] = self._model_var.get()
                p["language"] = self._lang_var.get()
                p["mode"] = mode
                if mode == "ptt":
                    p["ptt_key"] = hotkey_val or "f9"
                else:
                    p["hotkey"] = hotkey_val or "ctrl+alt+r"
                break

        cfg["active_profile"] = name
        cfg["sound_enabled"] = self._sound_var.get()
        save_cfg(cfg)

        p = active_profile()
        self._register_hotkeys(p)
        self._update_hint()

        if p["model_size"] != old_model:
            self._btn.configure(state="disabled")
            self._start_progress()
            threading.Thread(target=self._reload_model, args=(p["model_size"],), daemon=True).start()

    def _reload_model(self, model_size: str):
        try:
            self._transcriber.load(model_size)
        except Exception:
            traceback.print_exc()
        self.after(0, self._on_model_reloaded)

    def _on_model_reloaded(self):
        self._stop_progress()
        self._btn.configure(state="normal")
        self._set_status("idle")

    # ── window management ─────────────────────────────────────────────────────

    def _show(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def _hide(self):
        self.withdraw()

    def _quit(self):
        self._unregister_hotkeys()
        self._recorder.close()
        if self._tray:
            self._tray.stop()
        self.destroy()
