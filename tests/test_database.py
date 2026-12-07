import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
