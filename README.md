# Sefarim

The Android app, and the list of seforim that stands on its shelves. To install, download [sefarim.apk](sefarim.apk) and open it on the tablet.

## Changing the bookcase

1. Open **[books.csv](books.csv)** and tap the pencil (Edit this file). To find a sefer there, press Ctrl+F.
2. Change what you want and press **Commit changes**.

That is all. It is checked and published by itself in about a minute, and the tablet takes it the next time the app is opened.
If something is wrong, nothing is published, the tablet keeps the last good list, and GitHub emails you which line to fix.

Each line is one sefer. The lines stand in the same order as the seforim on the shelf, so move a line up to move the sefer to the front.

| Column | What it is |
|---|---|
| `name` | The name on the sefer. If it has a comma in it, put "quotes" around the name. |
| `shelf` | Which shelf: one of the short words in [shelves.csv](shelves.csv) |
| `volume` | For a sefer that stands inside a volume: the name on the back of that volume, such as רשב״א. All the lines of a shelf with the same word here share one volume. Leave it empty and the sefer stands on the shelf by itself. |
| `opens` | The link to its first page, starting with https://. For HebrewBooks, `hebrewbooks:` and its number there, such as `hebrewbooks:1344`; a pasted link to the sefer works too. |
| `group` | The heading it stands under when the whole shelf, or its volume, is open |
| `show` | `yes`, or `no` to take it off the shelf. Better than deleting the line: you can bring it back. |
| `binding` | Leave empty for the shelf's own color, or: wine, brown, green, blue, black, purple, tan, teal |
| `photo` | Leave empty for a leather cover. For a real photo, upload it to the [covers](covers) folder and write its file name here. |
| `id` | Do not change it: it is how the app remembers where he stopped. Leave it empty for a new sefer. |
| `other_names` | Other spellings that should find it |

**[shelves.csv](shelves.csv)** is the shelves themselves, from top to bottom: their names, colors and order. The binding `mixed` gives every sefer its own color.

**[sections.csv](sections.csv)** is our own list of what is on which page, one line for each piece: `book` (the `id` of the sefer), `name`, and `page` (the number of the page at Kvius:
`2` for `kvius.com/sefarim/<sefer>/2`; for a sefer that opens with `sefaria:`, the number of the perek). A sefer that is in it asks first which perek he wants. The Yerushalmi, the Tosefta and the Masechtos Ketanos are in it.
You can change a name or a page here, and it publishes itself like the rest. The app does not use it yet for seforim at HebrewBooks.

**The folder [parts](parts)** does the same for the other seforim at Kvius, one small list for each, named by the `id` of the sefer. `part` is what he is asked first, such as the hilchos or the
chelek; `name` is the piece in it, such as the siman; `page` is as above. Without a part he is asked only once. To let a sefer open at its beginning without asking, delete its file.

**The folder [parts/sefaria](parts/sefaria)** is the same for the seforim from Sefaria. There `page` is the address of the piece at Sefaria, such as `Ibn Ezra on Genesis 6:9` or `Rashba on Berakhot 20a`.

**[titlepages.csv](titlepages.csv)** is the שער בלאט: for a sefer that opens as type, which printed edition at HebrewBooks shows its title page. `book` is the `id` of the sefer and
`opens` is `hebrewbooks:` and the number there. `name` is only for you to read. Change the number for another edition, or delete the line to take the button away.

Every Monday the list also looks for new seforim at Kvius and puts them on their shelves, without their section of modern authors.

`books.sqlite` and `books.json` are the last list for version 0.9 of the app, and no longer change.
`bookcase.sqlite` is the finished database the tablet reads. It is made from the lists, so change the lists and not that file.
It holds names, links and cover photos only, never the words of a sefer. The seforim open on their owners' own websites, or live from Sefaria
with its name on the page. This app is not made by, or connected with, any of those libraries.
