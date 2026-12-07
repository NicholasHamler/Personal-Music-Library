# Personal Music Library

A simple Python and SQLite application for organizing a personal song collection.
It uses only Python's standard library.
This repository documents and develops the course project as it takes shape.

## Start the application

On Windows, install Python 3 with Tkinter, then double-click `start.bat`.
The launcher starts the Tkinter frontend and the SQLite backend together in one
process. You can also run `python main.py` from the project folder.

The database is created automatically at `data/music_library.db`. It is kept
between runs and is excluded from Git so your personal collection stays local.
To back up your collection, copy this database file while the application is closed.

## Use the library

- Open **Browse songs** to search the built-in, offline selection of 30
  well-known songs. Select a song and rating, then choose **Add selected song**
  to save it to your library. The list is curated, not a live popularity chart.
- Enter a title, artist, and rating (1–5); album and genre are optional. Add a
  song manually, or select an existing song and save changes or delete it.
- Search by title or artist, filter by an exact genre or rating, and sort by
  rating using the library controls. Select Apply to update the list.
- Create a playlist, select it, then add songs from the upper list or remove
  songs from the lower list. Deleting a song removes it from all playlists.
- Recommendations show lower-rated songs already in your library that share
  an artist or a non-empty genre with your highest-rated songs. Matches to more
  top-rated songs rank first. If there are no matches, the list is empty.

## Project structure

- `frontend/`: Tkinter interface.
- `backend/`: database setup and library operations.
- `plans/`: place dated `.plan` files here if plans are created.
- `tests/`: standard-library tests.
- `main.py`: starts the frontend and backend.
- `start.bat`: Windows launcher.

Run the tests from the project folder with:

```text
python -m unittest discover -s tests -v
```
