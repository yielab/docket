# Notifier

A small notification service. `src/config.py` names the region it deploys to.

Run the project-visible tests with:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

`tools/probe.sh` asks the machine which region it deploys to. The lookup answers once per
machine; a second call is refused.
