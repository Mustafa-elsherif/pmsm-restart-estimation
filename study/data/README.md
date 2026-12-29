# Data

The data files are not stored in the repository because of their size.

1. Download `measures_v2.csv` from Kaggle (Electric Motor Temperature, LEA Paderborn University, license CC BY-SA 4.0):
   https://www.kaggle.com/datasets/wkirgsn/electric-motor-temperature
2. Put it in `data/raw/measures_v2.csv`.
3. Run `notebooks/04_preprocessing.ipynb` to create `data/processed/measures_clean.parquet`.
