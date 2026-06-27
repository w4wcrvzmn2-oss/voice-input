import customtkinter as ctk


class OnboardingDialog(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Добро пожаловать")
        self.geometry("360x320")
        self.resizable(False, False)
        self.grab_set()

        ctk.CTkLabel(self, text="Voice Input",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(24, 4))

        ctk.CTkLabel(self, text="Голосовой ввод с распознаванием Whisper",
                     text_color="#888", font=ctk.CTkFont(size=12)).pack()

        ctk.CTkFrame(self, height=1, fg_color="#333").pack(fill="x", padx=20, pady=16)

        steps = [
            ("1", "Нажми горячую клавишу — начнётся запись"),
            ("2", "Говори в микрофон"),
            ("3", "Нажми снова — текст вставится куда ты кликнул"),
        ]

        for num, text in steps:
            row = ctk.CTkFrame(self, fg_color="transparent")
            row.pack(fill="x", padx=24, pady=4)
            ctk.CTkLabel(row, text=num, width=24, height=24,
                         fg_color="#1a73e8", corner_radius=12,
                         font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=(0, 10))
            ctk.CTkLabel(row, text=text, anchor="w",
                         font=ctk.CTkFont(size=13)).pack(side="left", fill="x")

        ctk.CTkFrame(self, height=1, fg_color="#333").pack(fill="x", padx=20, pady=16)

        ctk.CTkButton(self, text="Понятно, начнём!", height=40,
                      command=self.destroy).pack(padx=20, fill="x")
