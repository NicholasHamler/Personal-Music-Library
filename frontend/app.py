"""Tkinter interface for the personal music library."""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from backend.catalog import POPULAR_SONGS


class LibraryApp:
    def __init__(self, root, library):
        self.root = root
        self.library = library
        self.root.title("Personal Music Library")
        self.root.geometry("1050x720")
        self.root.minsize(800, 600)

        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=10, pady=10)
        self.library_tab = ttk.Frame(tabs, padding=10)
        self.catalog_tab = ttk.Frame(tabs, padding=10)
        self.playlists_tab = ttk.Frame(tabs, padding=10)
        self.recommendations_tab = ttk.Frame(tabs, padding=10)
        tabs.add(self.library_tab, text="Music library")
        tabs.add(self.catalog_tab, text="Browse songs")
        tabs.add(self.playlists_tab, text="Playlists")
        tabs.add(self.recommendations_tab, text="Recommendations")
        self.build_library()
        self.build_catalog()
        self.build_playlists()
        self.build_recommendations()
        self.refresh_all()

    @staticmethod
    def song_table(parent):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, pady=5)
        columns = ("title", "artist", "album", "genre", "rating")
        table = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse", height=7)
        for column in columns:
            table.heading(column, text=column.title())
            table.column(column, width=120 if column != "rating" else 60, minwidth=50)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scrollbar.set)
        table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        return table

    @staticmethod
    def fill_songs(table, songs):
        table.delete(*table.get_children())
        for song in songs:
            table.insert("", "end", iid=str(song["id"]), values=(
                song["title"], song["artist"], song["album"], song["genre"],
                "*" * song["rating"],
            ))

    def build_library(self):
        form = ttk.LabelFrame(self.library_tab, text="Song details", padding=8)
        form.pack(fill="x")
        self.song_fields = {}
        for index, name in enumerate(("Title", "Artist", "Album", "Genre", "Rating")):
            ttk.Label(form, text=name + (" *" if name in ("Title", "Artist", "Rating") else "")).grid(
                row=0, column=index, sticky="w", padx=4
            )
            variable = tk.StringVar(value="3" if name == "Rating" else "")
            self.song_fields[name] = variable
            if name == "Rating":
                widget = ttk.Combobox(form, textvariable=variable, values=("1", "2", "3", "4", "5"),
                                      state="readonly", width=8)
            else:
                widget = ttk.Entry(form, textvariable=variable)
            widget.grid(row=1, column=index, sticky="ew", padx=4)
            form.columnconfigure(index, weight=1)

        buttons = ttk.Frame(form)
        buttons.grid(row=2, column=0, columnspan=5, sticky="w", pady=(8, 0))
        for label, action in (("Add song", self.add_song), ("Save selected", self.save_song),
                              ("Delete selected", self.delete_song), ("Clear form", self.clear_song)):
            ttk.Button(buttons, text=label, command=lambda a=action: self.perform(a)).pack(side="left", padx=3)

        filters = ttk.LabelFrame(self.library_tab, text="Search and filter", padding=8)
        filters.pack(fill="x", pady=(10, 0))
        self.search = tk.StringVar()
        self.genre_filter = tk.StringVar()
        self.rating_filter = tk.StringVar(value="All")
        self.sort = tk.StringVar(value="Title")
        for index, (label, variable, values) in enumerate((
            ("Title or artist", self.search, None), ("Exact genre", self.genre_filter, None),
            ("Rating", self.rating_filter, ("All", "1", "2", "3", "4", "5")),
            ("Sort", self.sort, ("Title", "Rating: high to low", "Rating: low to high")),
        )):
            ttk.Label(filters, text=label).grid(row=0, column=index, sticky="w", padx=4)
            widget = (ttk.Entry(filters, textvariable=variable) if values is None else
                      ttk.Combobox(filters, textvariable=variable, values=values, state="readonly"))
            widget.grid(row=1, column=index, sticky="ew", padx=4)
            filters.columnconfigure(index, weight=1)
        ttk.Button(filters, text="Apply", command=lambda: self.perform(self.refresh_library)).grid(
            row=1, column=4, padx=4
        )
        ttk.Button(filters, text="Reset", command=lambda: self.perform(self.reset_filters)).grid(
            row=1, column=5, padx=4
        )
        ttk.Label(self.library_tab, text="Select a song to edit or delete it. * Required").pack(anchor="w", pady=(8, 0))
        self.library_table = self.song_table(self.library_tab)
        self.library_table.bind("<<TreeviewSelect>>", self.select_song)

    def build_catalog(self):
        ttk.Label(self.catalog_tab, text="Choose a song, select a rating, and add it to your library.").pack(anchor="w")
        controls = ttk.Frame(self.catalog_tab)
        controls.pack(fill="x", pady=8)
        ttk.Label(controls, text="Search title or artist:").pack(side="left")
        self.catalog_search = tk.StringVar()
        search_entry = ttk.Entry(controls, textvariable=self.catalog_search)
        search_entry.pack(side="left", padx=5)
        search_entry.bind("<Return>", lambda event: self.refresh_catalog())
        ttk.Button(controls, text="Search", command=self.refresh_catalog).pack(side="left")
        ttk.Label(controls, text="Rating:").pack(side="left", padx=(20, 5))
        self.catalog_rating = tk.StringVar(value="3")
        ttk.Combobox(controls, textvariable=self.catalog_rating, values=("1", "2", "3", "4", "5"),
                     state="readonly", width=4).pack(side="left")
        ttk.Button(controls, text="Add selected song",
                   command=lambda: self.perform(self.add_catalog_song)).pack(side="left", padx=10)

        frame = ttk.Frame(self.catalog_tab)
        frame.pack(fill="both", expand=True)
        self.catalog_table = ttk.Treeview(frame, columns=("title", "artist", "album", "genre"),
                                          show="headings", selectmode="browse")
        for column in ("title", "artist", "album", "genre"):
            self.catalog_table.heading(column, text=column.title())
            self.catalog_table.column(column, width=150, minwidth=50)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.catalog_table.yview)
        self.catalog_table.configure(yscrollcommand=scrollbar.set)
        self.catalog_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.refresh_catalog()

    def refresh_catalog(self):
        search = self.catalog_search.get().strip().casefold()
        self.catalog_table.delete(*self.catalog_table.get_children())
        for index, song in enumerate(POPULAR_SONGS):
            if search in song[0].casefold() or search in song[1].casefold():
                self.catalog_table.insert("", "end", iid=str(index), values=song)

    def add_catalog_song(self):
        index = self.selected_id(self.catalog_table, "a song from the list")
        self.library.add_song(*POPULAR_SONGS[index], self.catalog_rating.get())
        self.refresh_all()
        messagebox.showinfo("Music library", "Song added or existing rating updated.", parent=self.root)

    def build_playlists(self):
        create = ttk.Frame(self.playlists_tab)
        create.pack(fill="x")
        ttk.Label(create, text="New playlist:").pack(side="left")
        self.playlist_name = tk.StringVar()
        ttk.Entry(create, textvariable=self.playlist_name).pack(side="left", padx=5)
        ttk.Button(create, text="Create", command=lambda: self.perform(self.create_playlist)).pack(side="left")
        ttk.Label(create, text="Selected playlist:").pack(side="left", padx=(20, 5))
        self.playlist_choice = ttk.Combobox(create, state="readonly", width=25)
        self.playlist_choice.pack(side="left")
        self.playlist_choice.bind("<<ComboboxSelected>>", lambda event: self.perform(self.refresh_playlist_songs))
        self.playlist_ids = []

        ttk.Label(self.playlists_tab, text="Select a library song to add:").pack(anchor="w", pady=(10, 0))
        self.available_table = self.song_table(self.playlists_tab)
        ttk.Button(self.playlists_tab, text="Add selected song to playlist",
                   command=lambda: self.perform(self.add_to_playlist)).pack(anchor="w")
        ttk.Label(self.playlists_tab, text="Songs in the selected playlist:").pack(anchor="w", pady=(10, 0))
        self.playlist_table = self.song_table(self.playlists_tab)
        ttk.Button(self.playlists_tab, text="Remove selected song from playlist",
                   command=lambda: self.perform(self.remove_from_playlist)).pack(anchor="w")

    def build_recommendations(self):
        ttk.Label(
            self.recommendations_tab,
            text="Lower-rated library songs outside all playlists that share an artist or genre with your highest-rated songs.",
            wraplength=850,
        ).pack(anchor="w")
        ttk.Button(self.recommendations_tab, text="Refresh recommendations",
                   command=lambda: self.perform(self.refresh_recommendations)).pack(anchor="w", pady=5)
        self.recommendation_table = self.song_table(self.recommendations_tab)

    def perform(self, action):
        try:
            action()
        except (ValueError, sqlite3.Error, OSError) as error:
            messagebox.showerror("Music library", str(error), parent=self.root)

    @staticmethod
    def selected_id(table, description):
        selection = table.selection()
        if not selection:
            raise ValueError(f"Select {description} first.")
        return int(selection[0])

    def song_values(self):
        return tuple(self.song_fields[name].get() for name in ("Title", "Artist", "Album", "Genre", "Rating"))

    def select_song(self, event):
        selection = self.library_table.selection()
        if not selection:
            return
        values = self.library_table.item(selection[0], "values")
        for name, value in zip(("Title", "Artist", "Album", "Genre"), values[:4]):
            self.song_fields[name].set(value)
        self.song_fields["Rating"].set(str(len(values[4])))

    def clear_song(self):
        for name, variable in self.song_fields.items():
            variable.set("3" if name == "Rating" else "")
        self.library_table.selection_remove(self.library_table.selection())

    def add_song(self):
        self.library.add_song(*self.song_values())
        self.clear_song()
        self.refresh_all()

    def save_song(self):
        song_id = self.selected_id(self.library_table, "a song")
        self.library.update_song(song_id, *self.song_values())
        self.clear_song()
        self.refresh_all()

    def delete_song(self):
        song_id = self.selected_id(self.library_table, "a song")
        if messagebox.askyesno("Delete song", "Delete this song from the library and all playlists?",
                               parent=self.root):
            self.library.delete_song(song_id)
            self.clear_song()
            self.refresh_all()

    def reset_filters(self):
        self.search.set("")
        self.genre_filter.set("")
        self.rating_filter.set("All")
        self.sort.set("Title")
        self.refresh_library()

    def refresh_library(self):
        sorts = {"Title": "title", "Rating: high to low": "rating_high", "Rating: low to high": "rating_low"}
        rating = "" if self.rating_filter.get() == "All" else self.rating_filter.get()
        songs = self.library.list_songs(self.search.get(), self.genre_filter.get(), rating, sorts[self.sort.get()])
        self.fill_songs(self.library_table, songs)

    def selected_playlist(self):
        index = self.playlist_choice.current()
        if index < 0 or index >= len(self.playlist_ids):
            raise ValueError("Select a playlist first.")
        return self.playlist_ids[index]

    def create_playlist(self):
        playlist_id = self.library.create_playlist(self.playlist_name.get())
        self.playlist_name.set("")
        self.refresh_playlists(playlist_id)

    def refresh_playlists(self, selected_id=None):
        if selected_id is None and self.playlist_choice.current() >= 0:
            selected_id = self.selected_playlist()
        playlists = self.library.list_playlists()
        self.playlist_ids = [playlist["id"] for playlist in playlists]
        self.playlist_choice["values"] = [playlist["name"] for playlist in playlists]
        if self.playlist_ids:
            index = self.playlist_ids.index(selected_id) if selected_id in self.playlist_ids else 0
            self.playlist_choice.current(index)
        else:
            self.playlist_choice.set("")
        self.fill_songs(self.available_table, self.library.list_songs())
        self.refresh_playlist_songs()

    def refresh_playlist_songs(self):
        songs = self.library.playlist_songs(self.selected_playlist()) if self.playlist_ids else []
        self.fill_songs(self.playlist_table, songs)

    def add_to_playlist(self):
        self.library.add_to_playlist(self.selected_playlist(), self.selected_id(self.available_table, "a library song"))
        self.refresh_playlist_songs()
        self.refresh_recommendations()

    def remove_from_playlist(self):
        self.library.remove_from_playlist(self.selected_playlist(), self.selected_id(self.playlist_table, "a playlist song"))
        self.refresh_playlist_songs()
        self.refresh_recommendations()

    def refresh_recommendations(self):
        self.fill_songs(self.recommendation_table, self.library.recommendations())

    def refresh_all(self):
        self.refresh_library()
        self.refresh_playlists()
        self.refresh_recommendations()
