# Starter Workspace — `browser-selection-range-mutations-22794`

Deterministic Python 3.12 DOM Tree & Selection/Range engine (`engine.py`) passing 8 baseline static tree & selection tests (`test_base.py`), but lacking live `anchor`/`focus` and Range consistency updates across DOM text and tree mutations (`insert_data`, `delete_data`, `replace_data`, `split_text`, `merge_text`, `normalize`, `insert_node`, `remove_node`).

```bash
python3 -m unittest test_base.py -v
python3 engine.py sample.json
```

See `../task.md` for full specification. Use Python 3.12 standard library only.
