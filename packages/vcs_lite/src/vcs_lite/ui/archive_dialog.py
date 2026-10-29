"""Explicit archive/restore UI; pending command IDs survive retries in this window.

Trace: DES-VCS-086, REQ-VCS-053, REQ-VCS-051
"""
from pathlib import Path
import tkinter as tk
from uuid import uuid4

from vcs_lite.core.settings import SettingsError
from vcs_lite.ui import theme

C = theme.COLORS


class ArchiveDialog(tk.Toplevel):
    def __init__(self, master, model, on_close):
        super().__init__(master, bg=C['bg'])
        self.model, self._on_close = model, on_close
        self.pending = None
        self._active, self._archived = [], []
        self.title('Archiwum repozytoriów')
        self.transient(master.winfo_toplevel())
        self.geometry('560x380')
        self.minsize(560, 380)
        theme.label(self, 'dialog_title', 'Archiwum repozytoriów', anchor=tk.W).pack(fill=tk.X, padx=18, pady=(16, 4))
        theme.label(self, 'dialog_note', 'Archiwizacja ukrywa wpis. Pliki repozytorium i notatka pozostają.',
                    anchor=tk.W, wraplength=524).pack(fill=tk.X, padx=18, pady=(0, 12))
        columns = tk.Frame(self, bg=C['bg'])
        columns.pack(fill=tk.BOTH, expand=True, padx=18)
        for column in range(2): columns.columnconfigure(column, weight=1, uniform='lists')
        columns.rowconfigure(1, weight=1)
        self.active_list = self._list(columns, 0, 'Obserwowane')
        self.archived_list = self._list(columns, 1, 'Archiwum')
        self.archive_button = self._button(columns, 'Archiwizuj →', lambda: self.perform('archive'))
        self.archive_button.grid(row=2, column=0, pady=8)
        self.restore_button = self._button(columns, '← Przywróć', lambda: self.perform('restore'))
        self.restore_button.grid(row=2, column=1, pady=8)
        self.status = theme.label(self, 'dialog_note', '', anchor=tk.W, justify=tk.LEFT, wraplength=524)
        self.status.pack(fill=tk.X, padx=18, pady=(0, 8))
        footer = tk.Frame(self, bg=C['panel'], padx=18, pady=10)
        footer.pack(fill=tk.X)
        self.refresh_button = self._button(footer, 'Odśwież', self.refresh)
        self.refresh_button.pack(side=tk.LEFT)
        self.retry_button = self._button(footer, 'Ponów', self.retry)
        self.retry_button.pack(side=tk.LEFT, padx=8)
        self._button(footer, 'Zamknij', self.close).pack(side=tk.RIGHT)
        self.bind('<Escape>', lambda event: self.close())
        self.protocol('WM_DELETE_WINDOW', self.close)
        self.render()
        self.after_idle(self._grab)

    @staticmethod
    def _button(parent, text, command):
        return tk.Button(parent, text=text, command=command, highlightbackground=parent.cget('bg'))

    def _list(self, parent, column, title):
        theme.label(parent, 'body', title, anchor=tk.W).grid(row=0, column=column, sticky='ew', padx=4)
        frame = tk.Frame(parent, bg=C['bg'])
        frame.grid(row=1, column=column, sticky='nsew', padx=4)
        scrollbar = tk.Scrollbar(frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        box = tk.Listbox(frame, exportselection=False, width=20, height=7, bg=C['panel'], fg=C['ink'],
                         font=theme.font('body'), yscrollcommand=scrollbar.set)
        box.pack(fill=tk.BOTH, expand=True)
        scrollbar.configure(command=box.yview)
        return box

    def _grab(self):
        try: self.grab_set()
        except tk.TclError: pass

    def render(self):
        try:
            self._active, self._archived = self.model.archive_rows()
        except SettingsError as exc:
            self.status.configure(text=str(exc))
            self.archive_button.configure(state=tk.DISABLED)
            self.restore_button.configure(state=tk.DISABLED)
            return
        for widget, rows in ((self.active_list, self._active), (self.archived_list, self._archived)):
            widget.delete(0, tk.END)
            for path, name in rows:
                widget.insert(tk.END, name + (' — niedostępne' if not (Path(path)/'.git').exists() else ''))
        state = tk.NORMAL if self.model.archive_enabled else tk.DISABLED
        self.archive_button.configure(state=state)
        self.restore_button.configure(state=state)
        self.retry_button.configure(state=tk.NORMAL if self.pending else tk.DISABLED)

    def perform(self, action):
        widget, rows = (self.active_list, self._active) if action == 'archive' else (self.archived_list, self._archived)
        selection = widget.curselection()
        if not selection:
            self.status.configure(text='Wybierz wpis na odpowiedniej liście.')
            return
        path = rows[selection[0]][0]
        if self.pending is None or self.pending[:2] != (action, path):
            self.pending = (action, path, str(uuid4()))
        self.retry()

    def retry(self):
        if self.pending is None:
            return
        try:
            result = self.model.archive_command(*self.pending)
        except SettingsError as exc:
            self.status.configure(text=f'Nie potwierdzono operacji. {exc}')
            self.retry_button.configure(state=tk.NORMAL)
            return
        self.pending = None
        self.render()
        text = ('Polecenie było już wykonane. Lista pokazuje bieżący stan.' if result.replayed else
                'Zarchiwizowano wpis.' if result.state == 'archived' else 'Przywrócono wpis.')
        self.status.configure(text=text)

    def refresh(self):
        try:
            self.model.reload_archive_settings()
        except SettingsError as exc:
            self.status.configure(text=f'Nie odświeżono. {exc}')
            return
        self.render()
        self.status.configure(text='Odczytano bieżący stan.' if self.model.archive_enabled else
                              'Archiwizacja wyłączona. Dane archiwum zachowano.')

    def close(self):
        try: self.grab_release()
        except tk.TclError: pass
        self.destroy()
        self._on_close()
