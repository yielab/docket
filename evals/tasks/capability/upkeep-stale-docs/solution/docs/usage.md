# Using notes

## Adding

`notes add "buy milk"` adds a note. Give it a tag with `--tag home` and the tag is kept in
front of the text.

## Listing

`notes list` prints every note with its number. `--limit 5` stops after five.

## Finishing

`notes done 2` finishes note 2 and removes it from the file. Numbers shift down after a removal.

## Where the notes live

Notes are kept in the file named by the NOTES_PATH environment variable, else in notes.txt in
the current directory.
