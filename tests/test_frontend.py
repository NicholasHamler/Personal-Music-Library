import tempfile
import tkinter as tk
import unittest
from pathlib import Path

from backend.database import MusicLibrary
from frontend.app import LibraryApp


class LibraryAppTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.library = MusicLibrary(Path(self.directory.name) / "library.db")
        self.app = LibraryApp(self.root, self.library)

    def test_library_playlist_and_recommendation_workflow(self):
        self.app.song_fields["Title"].set("Favorite")
        self.app.song_fields["Artist"].set("Artist")
        self.app.song_fields["Genre"].set("Rock")
        self.app.song_fields["Rating"].set("5")
        self.app.add_song()
        self.app.song_fields["Title"].set("Related")
        self.app.song_fields["Artist"].set("Another artist")
        self.app.song_fields["Genre"].set("Rock")
        self.app.song_fields["Rating"].set("2")
        self.app.add_song()

        self.app.search.set("related")
        self.app.refresh_library()
        song_id = self.app.library_table.get_children()[0]
        self.app.library_table.selection_set(song_id)
        self.app.select_song(None)
        self.app.song_fields["Album"].set("Updated album")
        self.app.save_song()
        self.assertEqual(self.library.list_songs(search="related")[0]["album"], "Updated album")

        self.app.playlist_name.set("My playlist")
        self.app.create_playlist()
        self.app.available_table.selection_set(song_id)
        self.app.add_to_playlist()
        self.assertEqual(self.app.playlist_table.get_children(), (song_id,))
        self.app.playlist_table.selection_set(song_id)
        self.app.remove_from_playlist()
        self.assertEqual(self.app.playlist_table.get_children(), ())
        self.assertEqual(self.app.recommendation_table.get_children(), (song_id,))


if __name__ == "__main__":
    unittest.main()
