# Using notes

## Adding

`notes add "buy milk"` adds a note. Give it a tag with `--tag home` and the tag is kept in
front of the text.

## Listing

`notes list` prints every note with its number. `--limit 5` stops after five, and
`--format json` prints the notes as JSON instead of text.

## Finishing

`notes remove 2` deletes note 2 from the file. Numbers shift down after a removal.

## Where the notes live

Notes are kept in the file named by the NOTES_DIR environment variable, else in notes.txt in
the current directory. Settings such as the default tag go in notes.cfg beside it.
