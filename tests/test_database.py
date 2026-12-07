import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from backend.database import MusicLibrary


class MusicLibraryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "library.db"
        self.library = MusicLibrary(self.path)

    def test_songs_persist_and_can_be_edited_and_deleted(self):
        song_id = self.library.add_song("  Song ", " Artist ", "Album", "Rock", 3)
        reopened = MusicLibrary(self.path)
        self.assertEqual(reopened.list_songs()[0]["title"], "Song")
        reopened.update_song(song_id, "New", "Artist", "", "Jazz", 5)
        self.assertEqual(reopened.list_songs()[0]["rating"], 5)
        reopened.delete_song(song_id)
        self.assertEqual(reopened.list_songs(), [])
        with self.assertRaises(ValueError):
            reopened.update_song(song_id, "New", "Artist", "", "", 1)

    def test_invalid_song_inputs_are_rejected(self):
        for title, artist, rating in [("", "Artist", 3), ("Song", " ", 3),
                                      ("Song", "Artist", 0), ("Song", "Artist", "3.5")]:
            with self.subTest(title=title, artist=artist, rating=rating):
                with self.assertRaises(ValueError):
                    self.library.add_song(title, artist, "", "", rating)
        self.assertEqual(self.library.list_songs(), [])

    def test_adding_existing_song_updates_rating_without_losing_details_or_playlists(self):
        song_id = self.library.add_song("Straße", "Artist", "Original album", "Rock", 1)
        playlist = self.library.create_playlist("Favorites")
        self.library.add_to_playlist(playlist, song_id)
        repeated_id = self.library.add_song(" STRASSE ", " artist ", "Other album", "Pop", 2)
        self.assertEqual(repeated_id, song_id)
        songs = self.library.list_songs()
        self.assertEqual(len(songs), 1)
        self.assertEqual((songs[0]["rating"], songs[0]["album"], songs[0]["genre"]),
                         (2, "Original album", "Rock"))
        self.assertEqual(self.library.playlist_songs(playlist)[0]["id"], song_id)

        other = self.library.add_song("Other", "Artist", "", "", 3)
        with self.assertRaises(ValueError):
            self.library.update_song(other, "STRASSE", "ARTIST", "", "", 4)
        self.assertEqual(len(self.library.list_songs()), 2)
        self.assertEqual(self.library.list_songs(search="Other")[0]["rating"], 3)

    def test_old_database_duplicates_merge_and_preserve_playlists(self):
        legacy_path = Path(self.directory.name) / "legacy.db"
        with closing(sqlite3.connect(legacy_path)) as connection:
            connection.executescript(
                """
                CREATE TABLE songs (
                    id INTEGER PRIMARY KEY, title TEXT NOT NULL, artist TEXT NOT NULL,
                    album TEXT NOT NULL DEFAULT '', genre TEXT NOT NULL DEFAULT '',
                    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5)
                );
                CREATE TABLE playlists (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
                CREATE TABLE playlist_songs (
                    playlist_id INTEGER NOT NULL REFERENCES playlists(id) ON DELETE CASCADE,
                    song_id INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
                    PRIMARY KEY (playlist_id, song_id)
                );
                INSERT INTO songs VALUES (1, ' Song ', 'Artist', 'Old', 'Rock', 1);
                INSERT INTO songs VALUES (2, 'song', 'artist', 'New', 'Pop', 4);
                INSERT INTO playlists VALUES (1, 'First'), (2, 'Second');
                INSERT INTO playlist_songs VALUES (1, 1), (2, 1), (2, 2);
                """
            )
        migrated = MusicLibrary(legacy_path)
        songs = migrated.list_songs()
        self.assertEqual(len(songs), 1)
        self.assertEqual((songs[0]["id"], songs[0]["rating"], songs[0]["album"]), (2, 4, "New"))
        for playlist in (1, 2):
            self.assertEqual([song["id"] for song in migrated.playlist_songs(playlist)], [2])
        reopened = MusicLibrary(legacy_path)
        self.assertEqual(reopened.add_song("SONG", "ARTIST", "", "", 5), 2)
        self.assertEqual(reopened.list_songs()[0]["rating"], 5)

    def test_search_filters_and_rating_sort(self):
        self.library.add_song("100% Song", "Alpha", "", "Rock", 5)
        self.library.add_song("Other", "Beta", "", "rock", 2)
        self.library.add_song("Jazz", "Alpha", "", "Jazz", 4)
        self.assertEqual([s["title"] for s in self.library.list_songs(search="%")], ["100% Song"])
        self.assertEqual([s["title"] for s in self.library.list_songs(search="alpha", genre="ROCK", rating=5)],
                         ["100% Song"])
        self.assertEqual([s["rating"] for s in self.library.list_songs(sort="rating_high")], [5, 4, 2])
        self.assertEqual([s["rating"] for s in self.library.list_songs(sort="rating_low")], [2, 4, 5])
        with self.assertRaises(ValueError):
            self.library.list_songs(sort="invalid")

    def test_playlist_membership_and_song_deletion(self):
        playlist = self.library.create_playlist("Favorites")
        song = self.library.add_song("Song", "Artist", "", "", 5)
        self.library.add_to_playlist(playlist, song)
        self.assertEqual(self.library.playlist_songs(playlist)[0]["id"], song)
        with self.assertRaises(ValueError):
            self.library.create_playlist("favorites")
        with self.assertRaises(ValueError):
            self.library.add_to_playlist(playlist, song)
        self.library.remove_from_playlist(playlist, song)
        self.assertEqual(self.library.playlist_songs(playlist), [])
        self.library.add_to_playlist(playlist, song)
        self.library.delete_song(song)
        self.assertEqual(self.library.playlist_songs(playlist), [])
        with self.assertRaises(ValueError):
            self.library.add_to_playlist(playlist, song)

    def test_recommendations_use_top_rated_artist_or_nonempty_genre(self):
        self.library.add_song("Favorite", "Artist", "", "Rock", 5)
        self.library.add_song("Another favorite", "Other", "", "", 5)
        self.library.add_song("Same artist", "artist", "", "", 3)
        self.library.add_song("Same genre", "Someone", "", "rock", 4)
        self.library.add_song("Unrelated", "Nobody", "", "", 2)
        self.assertEqual([s["title"] for s in self.library.recommendations()],
                         ["Same genre", "Same artist"])
        empty = MusicLibrary(Path(self.directory.name) / "empty.db")
        self.assertEqual(empty.recommendations(), [])

    def test_recommendations_exclude_all_playlists_and_return_after_removal(self):
        self.library.add_song("Favorite", "Artist", "", "Rock", 5)
        excluded = self.library.add_song("Match", "Someone", "", "Rock", 4)
        included = self.library.add_song("Other", "Artist", "", "Jazz", 3)
        first = self.library.create_playlist("First")
        second = self.library.create_playlist("Second")
        self.library.add_to_playlist(first, excluded)
        self.library.add_to_playlist(second, excluded)
        self.assertEqual([song["id"] for song in self.library.recommendations()], [included])
        self.library.remove_from_playlist(first, excluded)
        self.assertEqual([song["id"] for song in self.library.recommendations()], [included])
        self.library.remove_from_playlist(second, excluded)
        self.assertEqual([song["id"] for song in self.library.recommendations()], [excluded, included])


if __name__ == "__main__":
    unittest.main()
