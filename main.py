"""Start the frontend and its SQLite backend in one process."""

import sqlite3
import tkinter as tk
from tkinter import messagebox

from backend.database import MusicLibrary
from frontend.app import LibraryApp


def main():
    root = tk.Tk()
    try:
        library = MusicLibrary()
        LibraryApp(root, library)
    except (sqlite3.Error, OSError) as error:
        root.withdraw()
        messagebox.showerror("Unable to start music library", str(error), parent=root)
        root.destroy()
        return 1
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
