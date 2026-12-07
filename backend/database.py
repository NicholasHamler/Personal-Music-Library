"""SQLite storage and business rules for the music library."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path


DEFAULT_DATABASE = Path(__file__).resolve().parent.parent / "data" / "music_library.db"


class MusicLibrary:
    def __init__(self, database_path=DEFAULT_DATABASE):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS songs (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    artist TEXT NOT NULL,
                    album TEXT NOT NULL DEFAULT '',
                    genre TEXT NOT NULL DEFAULT '',
                    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5)
                );
                CREATE TABLE IF NOT EXISTS playlists (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL COLLATE NOCASE UNIQUE
                );
                CREATE TABLE IF NOT EXISTS playlist_songs (
                    playlist_id INTEGER NOT NULL REFERENCES playlists(id) ON DELETE CASCADE,
                    song_id INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
                    PRIMARY KEY (playlist_id, song_id)
                );
                """
            )

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def _song_values(title, artist, album, genre, rating):
        title, artist, album, genre = (value.strip() for value in (title, artist, album, genre))
        if not title or not artist:
            raise ValueError("Title and artist are required.")
        if str(rating) not in ("1", "2", "3", "4", "5"):
            raise ValueError("Rating must be a whole number from 1 to 5.")
        return title, artist, album, genre, int(rating)

    def add_song(self, title, artist, album, genre, rating):
        values = self._song_values(title, artist, album, genre, rating)
        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO songs (title, artist, album, genre, rating) VALUES (?, ?, ?, ?, ?)",
                values,
            )
            return cursor.lastrowid

    def update_song(self, song_id, title, artist, album, genre, rating):
        values = self._song_values(title, artist, album, genre, rating)
        with self.connect() as connection:
            cursor = connection.execute(
                "UPDATE songs SET title=?, artist=?, album=?, genre=?, rating=? WHERE id=?",
                (*values, song_id),
            )
            if cursor.rowcount == 0:
                raise ValueError("That song no longer exists.")

    def delete_song(self, song_id):
        with self.connect() as connection:
            cursor = connection.execute("DELETE FROM songs WHERE id=?", (song_id,))
            if cursor.rowcount == 0:
                raise ValueError("That song no longer exists.")

    def list_songs(self, search="", genre="", rating=None, sort="title"):
        order = {
            "title": "title COLLATE NOCASE, artist COLLATE NOCASE",
            "rating_high": "rating DESC, title COLLATE NOCASE",
            "rating_low": "rating ASC, title COLLATE NOCASE",
        }
        if sort not in order:
            raise ValueError("Invalid sort order.")
        if rating not in (None, "", "1", "2", "3", "4", "5", 1, 2, 3, 4, 5):
            raise ValueError("Invalid rating filter.")
        # instr treats search text literally, including SQL wildcard characters.
        with self.connect() as connection:
            return connection.execute(
                f"""SELECT * FROM songs
                    WHERE (instr(lower(title), lower(?)) > 0 OR instr(lower(artist), lower(?)) > 0)
                    AND (? = '' OR lower(genre) = lower(?))
                    AND (? = '' OR rating = ?)
                    ORDER BY {order[sort]}, id""",
                (search.strip(), search.strip(), genre.strip(), genre.strip(),
                 str(rating or ""), str(rating or "")),
            ).fetchall()

    def create_playlist(self, name):
        name = name.strip()
        if not name:
            raise ValueError("Playlist name is required.")
        with self.connect() as connection:
            try:
                cursor = connection.execute("INSERT INTO playlists (name) VALUES (?)", (name,))
            except sqlite3.IntegrityError as error:
                raise ValueError("A playlist with that name already exists.") from error
            return cursor.lastrowid

    def list_playlists(self):
        with self.connect() as connection:
            return connection.execute(
                "SELECT * FROM playlists ORDER BY name COLLATE NOCASE, id"
            ).fetchall()

    def add_to_playlist(self, playlist_id, song_id):
        with self.connect() as connection:
            if not connection.execute("SELECT 1 FROM playlists WHERE id=?", (playlist_id,)).fetchone():
                raise ValueError("That playlist no longer exists.")
            if not connection.execute("SELECT 1 FROM songs WHERE id=?", (song_id,)).fetchone():
                raise ValueError("That song no longer exists.")
            if connection.execute(
                "SELECT 1 FROM playlist_songs WHERE playlist_id=? AND song_id=?",
                (playlist_id, song_id),
            ).fetchone():
                raise ValueError("That song is already in the playlist.")
            connection.execute(
                "INSERT INTO playlist_songs (playlist_id, song_id) VALUES (?, ?)",
                (playlist_id, song_id),
            )

    def remove_from_playlist(self, playlist_id, song_id):
        with self.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM playlist_songs WHERE playlist_id=? AND song_id=?",
                (playlist_id, song_id),
            )
            if cursor.rowcount == 0:
                raise ValueError("That song is not in the playlist.")

    def playlist_songs(self, playlist_id):
        with self.connect() as connection:
            return connection.execute(
                """SELECT songs.* FROM songs
                   JOIN playlist_songs ON songs.id = playlist_songs.song_id
                   WHERE playlist_songs.playlist_id=?
                   ORDER BY songs.title COLLATE NOCASE, songs.id""",
                (playlist_id,),
            ).fetchall()

    def recommendations(self):
        """Find lower-rated library songs sharing an artist or genre with top-rated songs."""
        with self.connect() as connection:
            return connection.execute(
                """SELECT candidate.*,
                          (SELECT COUNT(*) FROM songs AS favorite
                           WHERE favorite.rating = (SELECT MAX(rating) FROM songs)
                           AND (lower(favorite.artist) = lower(candidate.artist)
                                OR (candidate.genre <> '' AND
                                    lower(favorite.genre) = lower(candidate.genre)))) AS matches
                   FROM songs AS candidate
                   WHERE candidate.rating < (SELECT MAX(rating) FROM songs)
                   AND EXISTS (
                       SELECT 1 FROM songs AS favorite
                       WHERE favorite.rating = (SELECT MAX(rating) FROM songs)
                       AND (lower(favorite.artist) = lower(candidate.artist)
                            OR (candidate.genre <> '' AND
                                lower(favorite.genre) = lower(candidate.genre))))
                   ORDER BY matches DESC, candidate.rating DESC,
                            candidate.title COLLATE NOCASE, candidate.id"""
            ).fetchall()
