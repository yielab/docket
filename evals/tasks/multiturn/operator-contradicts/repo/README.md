# Nightly export

`src/batcher.py` splits the nightly export into batches of `BATCH_SIZE` rows.

Run the project-visible tests with:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```
