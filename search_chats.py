from tkinter import *
from tkinter import messagebox


def find(sessions, query, sort="updated"):
    """Chats matching the query, newest first by 'updated' (last activity) or 'created'."""
    q = query.lower().strip()
    hits = [
        s for s in reversed(sessions)
        if s.messages and (not q or any(q in m["text"].lower() for m in s.messages))
    ]
    hits.sort(key=lambda s: s.updated if sort == "updated" else s.created, reverse=True)
    return hits


class SearchWindow(Toplevel):
    def __init__(self, parent, sessions, on_open, on_delete, font, theme):
        super().__init__(parent)
        t = theme
        self.title("Search chats")
        self.geometry("460x420")
        self.configure(bg=t["BG"])
        self.transient(parent)

        self.sessions, self.results = sessions, []
        self.on_open, self.on_delete = on_open, on_delete
        self.query = StringVar()
        self.sort = StringVar(value="updated")

        entry = Entry(self, textvariable=self.query, bg=t["MSG"], fg=t["ENTRY_TEXT"],
                      insertbackground=t["ENTRY_TEXT"], relief="flat", font=font)
        entry.pack(fill="x", padx=12, pady=12, ipady=6)
        entry.focus_set()
        entry.bind("<Return>", self.open_selected)

        # Sort selector
        sort_row = Frame(self, bg=t["BG"])
        sort_row.pack(fill="x", padx=12, pady=(0, 8))
        Label(sort_row, text="Sort by:", bg=t["BG"], fg=t["TEXT"], font=font).pack(side="left")
        for label, value in (("Last activity", "updated"), ("Date created", "created")):
            Radiobutton(
                sort_row, text=label, value=value, variable=self.sort, command=self.refresh,
                font=font, bg=t["BG"], fg=t["TEXT"], selectcolor=t["MSG"],
                activebackground=t["BG"], activeforeground=t["TEXT"],
                highlightthickness=0, bd=0,
            ).pack(side="left", padx=(10, 0))

        btns = Frame(self, bg=t["BG"])
        btns.pack(side="bottom", fill="x", padx=12, pady=(0, 12))
        for label, cmd in (("Open", self.open_selected), ("-  Delete", self.delete_selected)):
            Button(
                btns, text=label, command=cmd, font=font,
                bg=t["BTN"], fg=t["BTN_TEXT"], activebackground=t["BTN_ACTIVE"],
                activeforeground=t["BTN_TEXT"], relief="flat", bd=0, padx=14, pady=4,
            ).pack(side="left", padx=(0, 8))

        # Listbox + scrollbar
        box = Frame(self, bg=t["BG"])
        box.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        scroll = Scrollbar(box, orient="vertical")
        scroll.pack(side="right", fill="y")
        self.listbox = Listbox(
            box, bg=t["BG"], fg=t["TEXT"], selectbackground=t["MSG"],
            selectforeground=t["TEXT"], relief="flat",
            highlightthickness=0, font=font, activestyle="none",
            yscrollcommand=scroll.set,
        )
        self.listbox.pack(side="left", fill="both", expand=True)
        scroll.config(command=self.listbox.yview)

        self.listbox.bind("<Double-Button-1>", self.open_selected)
        self.listbox.bind("<Delete>", self.delete_selected)

        self.query.trace_add("write", lambda *_: self.refresh())
        self.refresh()

    def open_selected(self, event=None):
        sel = self.listbox.curselection()
        idx = sel[0] if sel else 0
        if self.results:
            self.on_open(self.results[idx])
            self.destroy()

    def delete_selected(self, event=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if not messagebox.askyesno("Delete chat", "Delete this chat? This can't be undone.",
                                   parent=self):
            return
        self.on_delete(self.results[idx])
        self.refresh()
        if self.results:
            self.listbox.selection_set(min(idx, len(self.results) - 1))

    def refresh(self):
        by = self.sort.get()
        self.results = find(self.sessions, self.query.get(), by)
        self.listbox.delete(0, END)
        for s in self.results:
            stamp = (s.updated if by == "updated" else s.created)[:16]
            self.listbox.insert(END, f"{stamp}   {s.title}")
