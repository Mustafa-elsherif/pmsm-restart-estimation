# History-Truncation-Aware Rotor Temperature Estimation after Monitoring Restarts

Mustafa Nabil Abdelraheem

---

## 1. Problem definition

**What is predicted.** The temperature of the permanent magnets in the rotor (`pm`) of a permanent magnet synchronous motor (PMSM), estimated every 10 seconds from measurements that exist in a real motor: voltages, currents, speed, ambient temperature and coolant temperature.

**The specific case.** A monitoring system can start or restart while the motor is already running and warm (for example after a controller reset or a software update). At that moment it does not know the earlier history of the motor. The rotor heats and cools slowly, so its temperature depends on this missing history. We call this *history truncation*. If the estimator assumes that the rotor starts at ambient temperature, the error can be very large: in profile 17, at minute 60, the rotor is at about 69 °C while ambient is about 25 °C.

**Why it matters.** Magnets that get too hot can lose part of their magnetism for good. Saying that the rotor is cooler than it really is (underestimation) is the dangerous error.

**Who would use it.** The motor control and monitoring software in electric drives, and the engineers who design its protection limits.

**How success is measured.**
- Error in the first 10 minutes after a restart (MAE, °C).
- Overall error after a restart (MAE, °C).
- Underestimation when the rotor is very hot.
- Time until the error stays below 5 °C.
- For intervals: coverage (how often the true value is inside) and width. The target coverage is 90%, and it should hold right after the restart too.

---

## 2. Related work

| # | Work | What it did | Data | Key result |
|---|---|---|---|---|
| [1] | Wallscheid and Böcker, 2016 | Low-order lumped-parameter thermal network (LPTN) with parameters identified from measurements | Same PMSM test bench (Paderborn) | MSE 5.73 K² on this dataset, as reported in [2] |
| [2] | Kirchgässner et al., 2020 | Compared linear regression, SVR, k-NN, random forests and MLPs with history features | Earlier version of this dataset (139 h, 2 Hz) | Best own model: linear regression, MSE 3.10 K² |
| [3] | Kirchgässner et al., 2021 | Deep recurrent and convolutional networks with residual connections | This dataset | Best: temporal CNN, MSE 1.52 K² |
| [4] | Kirchgässner et al., 2023 | Thermal neural network (TNN): an LPTN whose parameters are learned by neural networks | This dataset | MSE 3.18 K², worst-case error 5.84 K, 64 parameters. Training starts from the true temperatures, real use is suggested to start from ambient. With a wrong start, the rotor estimate needs up to 45 min to get within ±10 °C |
| [5] | Aguilar-Zamorate et al., 2025 | Two-node thermal network for the rotor of an outer-rotor PMSM, with winding temperature feedback | 200 kW in-wheel PMSM test bench, 5 Hz | RMSE 1.09 °C on validation. Rotor start set to the average of coolant and ambient: initial MAE 2.4 °C instead of 8.95 °C with an ambient start. Largest tuning error (8.5 °C) came mainly from the initial condition |
| [6] | Angelopoulos and Bates, 2021 | Conformal prediction: intervals for any trained model, calibrated on held-out data | General method | Intervals that contain the true value with a chosen probability, for example 90% |

---

## 3. Research gap

- All thermal models above need a starting temperature. They use either the true value [4] or one fixed guess: ambient [4] or the average of coolant and ambient [5]. None of them handles a start that is really unknown.
- The start is a main source of error. In [4] a wrong start needs up to 45 minutes to recover, and in [5] the largest error came mainly from the initial condition.
- None of these works gives an interval that shows how unsure the estimate is right after a restart.
- The works on this dataset [1]–[4] evaluate complete profiles. In the papers I reviewed, I did not find an evaluation of restarts in the middle of a profile on this dataset.

---

## 4. Contribution

**My own work:**
- A restart evaluation on this dataset: simulated history truncations at minutes 30, 60 and 90 of held-out profiles, with early-restart error, underestimation in hot cases, time to accuracy, coverage and width.
- A thermal model that separates the effect of the unknown start (which fades over time) from the effect of the measured inputs, and an estimator that uses the whole range of possible starts instead of one guess. Its interval is wide right after a restart and narrows only as the start is forgotten.
- A comparison showing that a standard fixed-width interval is overconfident right after a restart (82% coverage), while the proposed interval keeps 100% coverage in the first 10 minutes and 91% overall.

**Reused:** the dataset [3], Ridge regression and the EWMA history features used in [2], and the conformal idea of calibrating an interval on held-out data [6].

---

## 5. Data and preprocessing

**Source and license.** Electric Motor Temperature dataset, LEA, Paderborn University, published on Kaggle: https://www.kaggle.com/datasets/wkirgsn/electric-motor-temperature. License: CC BY-SA 4.0 (Creative Commons Attribution-ShareAlike 4.0).

**Size and features.** 1,330,816 rows recorded at 2 Hz (about 185 hours) in 69 profiles. 13 columns: `u_d`, `u_q` (V), `i_d`, `i_q` (A), `motor_speed` (rpm), `torque` (Nm), `ambient`, `coolant`, `stator_yoke`, `stator_tooth`, `stator_winding`, `pm` (°C) and `profile_id`.

**Target.** `pm`, from 21 to 114 °C, most values around 65 °C. Values above 97 °C are rare. This is a regression task, so there are no classes; the imbalance here is that very hot cases are rare.

**Inputs.** `u_d`, `u_q`, `i_d`, `i_q`, `motor_speed`, `ambient`, `coolant`. Not used: stator temperatures (extra sensors, left for a separate setup), `torque` (correlation 1.00 with `i_q`), and `profile_id` (only a recording number).

**Cleaning.** No missing values and no duplicated rows. 5 ambient values below 15 °C (4 in profile 44, 1 in profile 68) were short sensor errors. They were replaced by linear interpolation inside the same profile, so no rows were removed and the time steps stay regular.

**Encoding.** Not needed: all inputs are numbers.

**Feature engineering.** Current magnitude `i_s`, voltage magnitude `u_s`, `i_s²` (copper losses grow with the square of the current), speed and speed² (iron losses), and speed × `i_s²`. The data is averaged over 10-second steps (20 rows), which gives 66,577 steps. The model then builds low-pass filtered versions of these inputs (Section 6).

**Scaling.** Each model feature is divided by its standard deviation on the training data inside the model. The Ridge baseline uses a StandardScaler inside a pipeline. In both cases scaling is learned from training data only.

**Split and leakage.** Complete profiles are split before anything else: 39 train, 8 tuning, 8 calibration and 14 test profiles (109.5 / 22.8 / 17.2 / 35.3 hours). The split is stratified by coolant level and warm start, with a fixed seed (42), and saved in `configs/profile_split.csv`. The start range is learned from training profiles only, the interval margin from calibration profiles only, and the test set is used once. The true `pm` is used only to train and to evaluate, never as an input or a start for the deployed estimator.

---

## 6. Method and model design

![Pipeline](figures/pipeline.png)

**Baseline (Ridge).** Ridge regression on the 7 inputs plus `i_s` and `u_s`, each with EWMA history features of 1, 10, 30 and 60 minutes (45 features). Alpha was chosen on the tuning set from 1000, 10000, 100000 and 1000000; the best was 10000 (tuning MAE 3.94 °C with full history). After a restart, the EWMA features start again from the restart point. Its interval is the prediction ± 10.89 °C, the 90% quantile of its absolute error on the calibration restarts.

**Thermal model.** The rotor temperature is written as two parts:

temperature(k) = a^k × start temperature + input part(k)

- The start part fades over time (a < 1, time constant `start_tau`).
- The input part is a Ridge regression on low-pass filtered inputs with several time constants (`taus`). The filters start from zero at the restart, so the model does not guess the past.
- For training, the start part is removed from the true `pm` using the true first value, and Ridge learns the rest.

**Why this model fits.** Heat builds up and fades slowly, which the low-pass filters and the fading start part describe directly. It is linear, fast and easy to explain, and it keeps the unknown start as a separate term that can be handled on its own.

**Proposed estimator.** From the training data, the rotor is always between ambient − 3.9 °C and ambient + 84.0 °C. After a restart, the model is run from the lowest and from the highest possible start. The estimate is the middle, and the interval goes from the lowest to the highest run, plus a margin of 2.93 °C (the 90% quantile of the distance outside the interval on calibration restarts). As the start part fades, the two runs meet, so the interval narrows only when the start is really forgotten.

**Hyperparameter tuning.** Grid search on the tuning set, scoring the true-start MAE: `taus` in {(5, 20), (2, 10, 30), (3, 15, 45)}, `start_tau` in {15, 20, 30} min, alpha in {100, 1000}. Best: `taus` = (2, 10, 30), `start_tau` = 20 min, alpha = 1000 (2.79 °C). The best 5 settings are between 2.79 and 2.88 °C, so the model is not sensitive to these choices.

**Compared methods.** Ridge (baseline), the thermal model started from ambient (the usual assumption), the proposed estimator, and the thermal model started from the true value (reference only, not usable in practice).

---

## 7. Results and discussion

36 simulated restarts (minutes 30, 60 and 90) in the 14 test profiles. Mean ± std over restarts.

| Metric | Ambient start | Proposed | Ridge | True start (reference) |
|---|---|---|---|---|
| MAE after restart (°C) | 8.79 ± 5.50 | 4.25 ± 1.80 | 3.85 ± 2.16 | 3.25 ± 2.58 |
| MAE first 10 min (°C) | 28.30 ± 12.55 | 10.76 ± 7.08 | 6.21 ± 5.36 | 2.94 ± 2.39 |
| Underestimation when hot (°C) | 18.71 ± 14.92 | 6.25 ± 4.51 | 3.45 ± 2.55 | 1.07 ± 1.73 |
| Minutes to stay below 5 °C | 49.1 ± 43.1 | 47.2 ± 43.5 | 59.8 ± 75.1 | 37.0 ± 51.4 |
| Never below 5 °C (of 36) | 7 | 4 | 4 | 6 |
| Coverage | - | 0.91 ± 0.15 | 0.97 ± 0.09 | - |
| Coverage first 10 min | - | 1.00 ± 0.00 | 0.82 ± 0.32 | - |
| Interval width (°C) | - | 26.8 ± 11.7 | 21.8 ± 0.0 | - |

**Comparison with the baseline.**
- Starting from ambient is very wrong after a restart (28.3 °C in the first 10 minutes). The proposed estimator reduces this to 10.8 °C.
- Ridge gives a better single value (6.2 °C in the first 10 minutes). Its current load gives it a clue about the temperature, while the proposed estimate starts from the middle of the possible range.
- Ridge's fixed interval is overconfident right after a restart: it covers the truth only 82% of the time in the first 10 minutes, and 97% later, so it is too narrow early and too wide later. The proposed interval covers 100% in the first 10 minutes and 91% overall, close to the 90% target.

![Interval width](figures/interval_width.png)

The proposed interval is about 94 °C wide at the restart, becomes narrower than the Ridge interval after about 34 minutes, and is about 6 °C wide after 2 hours.

**Comparison with related work.** With the true start, the thermal model has a MAE of 2.22 °C on the test profiles. The works in Section 2 report MSE on complete profiles with a known or fixed start and a different split, so the numbers are not directly comparable. None of them reports results after restarts.

**Real warm starts.** Profiles 56 and 59 really start warm. From their first minute, the first 10 minute error goes from 39.6 to 7.9 °C and from 17.3 to 14.3 °C compared with an ambient start. Coverage is 73% and 100%.

**Error analysis.**

![Error examples](figures/error_examples.png)

- Profile 24 (restarts at 30 and 60 min) is one of the hottest profiles (105 to 113 °C, high speed, cold coolant). At minute 60 the rotor is 87.5 °C above ambient, outside the start range learned from training (up to 84 °C). Even with the true start the model error is 12 to 13 °C, because such hot cases are rare in the training data. In its first minutes, the lower edge of the interval rises from about 18 to 80 °C because the heavy load shows the motor cannot be cold.
- Profile 8 (restart at 90 min) is a cool case (38.5 °C). The middle of the range (63 °C) is far from the truth, so the early error is large, but the interval still covers the truth all the time. Here Ridge is about 10 °C too low at the start.

---

## 8. Validation of results

- Profile-based split into train, tuning, calibration and test. Settings were chosen on tuning, the margin on calibration, and the test set was used only once, in notebook 08.
- Results are reported as mean ± std over 36 test restarts.
- Overfitting check (true-start MAE): 1.98 °C on train, 2.79 °C on tuning and 2.22 °C on test. The small gap shows that the model generalizes to unseen profiles.
- Leakage checks: complete profiles are kept together; scaling and the start range use training data only; the margin uses calibration data only; the true `pm` is never an input of the estimator.
- Notebooks run from top to bottom with a fixed seed for the split.

---

## 9. Limitations and future work

**Limitations.**
- All data comes from one motor, so no claim is made about other motors.
- Most restarts are simulated; only 2 test profiles start warm in reality.
- The start range comes from training data, so very hot cases can fall outside it (profile 24).
- The middle of the range is a simple guess, so the single value is worse than Ridge right after a restart.
- The linear model is weaker for very hot, rare cases.
- Restarts were tested only at minutes 30, 60 and 90, at 10-second steps.
- Stator sensors were not used, and recurrent networks and the TNN were not compared.

**Next steps.**
- Use the load right after the restart to narrow the start range, so the single value improves without losing coverage.
- Combine the Ridge value with the proposed interval.
- Test the separate setup with stator temperatures.
- Compare with a recurrent network and the TNN under the same restarts.
- Test more restart positions.

---

## Use of AI tools

AI tools were used to help explain concepts, review code and improve the wording of this report. All code was run, checked and understood by me, and all results come from the submitted notebooks.

---

## References

[1] O. Wallscheid and J. Böcker, "Global identification of a low-order lumped-parameter thermal network for permanent magnet synchronous motors," IEEE Transactions on Energy Conversion, vol. 31, no. 1, pp. 354–365, 2016.

[2] W. Kirchgässner, O. Wallscheid and J. Böcker, "Data-driven permanent magnet temperature estimation in synchronous motors with supervised machine learning," arXiv:2001.06246, 2020.

[3] W. Kirchgässner, O. Wallscheid and J. Böcker, "Estimating electric motor temperatures with deep residual machine learning," IEEE Transactions on Power Electronics, vol. 36, no. 7, pp. 7480–7488, 2021.

[4] W. Kirchgässner, O. Wallscheid and J. Böcker, "Thermal neural networks: Lumped-parameter thermal modeling with state-space machine learning," Engineering Applications of Artificial Intelligence, vol. 117, 105537, 2023.

[5] I. S. Aguilar-Zamorate, R. Galluzzi, S. Pakštys, E. A. Martinez-Ríos and N. Amati, "A practical thermal model for temperature estimation in outer-rotor permanent-magnet synchronous motors," IEEE Access, vol. 13, pp. 201948–201959, 2025.

[6] A. N. Angelopoulos and S. Bates, "A gentle introduction to conformal prediction and distribution-free uncertainty quantification," arXiv:2107.07511, 2021.
