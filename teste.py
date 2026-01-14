import customtkinter as ctk

# Initialize CustomTkinter
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class TestApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Floating Info Box Toggle")
        self.geometry("300x150")

        # No floating window at start
        self.float_win = None

        # Create the toggle button
        self.tip_btn = ctk.CTkButton(
            master=self,
            text="+",
            width=50, height=30,
            fg_color="transparent",
            hover_color=("#CCCCCC", "#333333"),
            command=self.on_button_click
        )
        self.tip_btn.pack(pady=40)

    def on_button_click(self):
        # If it’s going from “+” → “–”, show the box;
        # if it’s going from “–” → “+”, hide (and reset) everything.
        if self.tip_btn.cget("text") == "+":
            self.tip_btn.configure(text="-")
            self.show_floating_info()
        else:
            self.hide_floating_info()

    def show_floating_info(self):
        # Destroy old if it somehow exists
        if self.float_win:
            self.float_win.destroy()

        # Update positions
        self.update_idletasks()
        bx = self.tip_btn.winfo_rootx()
        by = self.tip_btn.winfo_rooty()
        bw = self.tip_btn.winfo_width()

        # Create borderless top‑level
        self.float_win = ctk.CTkToplevel(self)
        self.float_win.overrideredirect(True)
        self.float_win.attributes("-topmost", True)

        # Place it just right of the button
        win_w, win_h = 180, 30
        x = bx + bw + 5
        y = by
        self.float_win.geometry(f"{win_w}x{win_h}+{x}+{y}")

        # Red entry
        entry = ctk.CTkEntry(
            master=self.float_win,
            width=win_w - 10,
            fg_color="red",
            text_color="white",
            placeholder_text="Type here…"
        )
        entry.pack(padx=5, pady=5)
        entry.focus_set()

        # When focus leaves the entry, teardown everything
        entry.bind("<FocusOut>", lambda e: self.hide_floating_info())

    def hide_floating_info(self):
        # Destroy the floating window
        if self.float_win:
            self.float_win.destroy()
            self.float_win = None
        # Reset the button to "+"
        self.tip_btn.configure(text="+")

if __name__ == "__main__":
    app = TestApp()
    app.mainloop()
