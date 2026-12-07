import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.catalog import POPULAR_SONGS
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

    def test_catalog_search_and_add_to_library(self):
        self.app.catalog_search.set("  ADELE ")
        self.app.refresh_catalog()
        results = self.app.catalog_table.get_children()
        self.assertTrue(results)
        self.assertTrue(all("adele" in self.app.catalog_table.item(item, "values")[1].lower()
                            for item in results))
        selected = results[0]
        self.app.catalog_table.selection_set(selected)
        self.app.catalog_rating.set("5")
        with patch("frontend.app.messagebox.showinfo"):
            self.app.add_catalog_song()
        song = self.library.list_songs()[0]
        self.assertEqual((song["title"], song["artist"], song["album"], song["genre"]),
                         POPULAR_SONGS[int(selected)])
        self.assertEqual(song["rating"], 5)
        self.assertEqual(len(self.app.library_table.get_children()), 1)
        self.app.catalog_rating.set("2")
        with patch("frontend.app.messagebox.showinfo"):
            self.app.add_catalog_song()
        self.assertEqual(len(self.library.list_songs()), 1)
        self.assertEqual(self.library.list_songs()[0]["rating"], 2)

        self.app.catalog_search.set("no matching song 123")
        self.app.refresh_catalog()
        self.assertEqual(self.app.catalog_table.get_children(), ())
        with self.assertRaises(ValueError):
            self.app.add_catalog_song()
        self.app.catalog_search.set("")
        self.app.refresh_catalog()
        self.assertEqual(len(self.app.catalog_table.get_children()), len(POPULAR_SONGS))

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
        self.assertEqual(self.app.recommendation_table.get_children(), ())
        self.app.playlist_table.selection_set(song_id)
        self.app.remove_from_playlist()
        self.assertEqual(self.app.playlist_table.get_children(), ())
        self.assertEqual(self.app.recommendation_table.get_children(), (song_id,))


if __name__ == "__main__":
    unittest.main()
