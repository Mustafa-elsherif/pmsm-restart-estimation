# The study

How the 39 weights in [`model.json`](../model.json) were found, and how the model did on motor runs it had never seen. [Report](report.pdf), [slides](slides.pdf).

| Notebook | |
|---|---|
| `01`, `02`, `03` | The recordings: checks, one row per run, distributions |
| `04`, `05` | Cleaning, and a split by whole runs with a fixed seed |
| `06` | Ridge regression, the baseline |
| `07` | The thermal model, its time constants and its margin |
| `08` | The final test, once, on 36 simulated restarts |
| `09` | The diagram of the steps |

## Repeat it

Get the recordings as [data/README.md](data/README.md) says, then, with Python 3.12, from this folder:

```sh
pip install -r requirements.txt     # the exact versions, on Windows
cd notebooks
jupyter nbconvert --to notebook --execute --inplace 0*.ipynb
```

The results are in `reports/`, the trained models in `models/`. Load `.joblib` files only from a source you trust.

## As a service

```sh
uvicorn app.backend.main:app        # POST /predict, described at http://127.0.0.1:8000/docs
```

Data: LEA department, Paderborn University, CC BY-SA 4.0.
