import customtkinter as ctk

_W, _H = 300, 56


class Overlay(ctk.CTkToplevel):
    def __init__(self):
        super().__init__()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.93)
        self.configure(fg_color="#1a1a2e")
        self.geometry(f"{_W}x{_H}")

        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=12, pady=8)

        top_row = ctk.CTkFrame(inner, fg_color="transparent")
        top_row.pack(fill="x")

        self._dot = ctk.CTkLabel(top_row, text="●", text_color="#f87171",
                                  font=ctk.CTkFont(size=14))
        self._dot.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(top_row, text="Запись...", text_color="white",
                     font=ctk.CTkFont(size=13)).pack(side="left")

        self._preview_lbl = ctk.CTkLabel(inner, text="", text_color="#9ca3af",
                                          font=ctk.CTkFont(size=11),
                                          anchor="w", justify="left", wraplength=270)
        self._preview_lbl.pack(fill="x", pady=(2, 0))

        self._pulsing = False
        self.withdraw()
        # позиционируем после того как окно готово
        self.after(200, self._reposition)

    def show(self):
        self._pulsing = True
        self._preview_lbl.configure(text="")
        self._reposition()
        self.deiconify()
        self._pulse()

    def hide(self):
        self._pulsing = False
        self.withdraw()

    def set_preview(self, text: str):
        short = text[:80] + ("…" if len(text) > 80 else "")
        self._preview_lbl.configure(text=short)

    def _pulse(self):
        if not self._pulsing:
            return
        cur = self._dot.cget("text_color")
        self._dot.configure(text_color="#888888" if cur == "#f87171" else "#f87171")
        self.after(550, self._pulse)

    def _reposition(self):
        try:
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            x = (sw - _W) // 2
            y = sh - _H - 72
            self.geometry(f"{_W}x{_H}+{x}+{y}")
        except Exception:
            pass
