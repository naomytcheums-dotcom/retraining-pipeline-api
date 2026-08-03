"""Simulates a stream of incoming training data batches — e.g. a week's
worth of freshly labeled traffic arriving at each retraining trigger.
Data quality is deliberately *not* monotonically improving across
epochs (label noise varies), so the pipeline gate has honest,
non-trivial decisions to make: some retrains genuinely beat production,
some genuinely don't.

The validation set is fixed forever, generated once with a separate
seed — it represents a stable holdout used to judge every candidate
model consistently, the same way a real CI/CD pipeline should never
change its own test set to match whatever it's currently building.
"""
from sklearn.datasets import make_classification

N_FEATURES = 10
N_INFORMATIVE = 5

VALIDATION_SEED = 999
VALIDATION_SAMPLES = 2000
VALIDATION_FLIP_Y = 0.05

# (n_samples, flip_y, random_state) per epoch — flip_y simulates the
# fraction of mislabeled examples in that batch of incoming data.
EPOCHS = [
    {"n_samples": 800, "flip_y": 0.25, "random_state": 1},
    {"n_samples": 800, "flip_y": 0.10, "random_state": 2},
    {"n_samples": 800, "flip_y": 0.30, "random_state": 3},
    {"n_samples": 800, "flip_y": 0.08, "random_state": 4},
    {"n_samples": 800, "flip_y": 0.35, "random_state": 5},
    {"n_samples": 800, "flip_y": 0.05, "random_state": 6},
]

_validation_set = None


def get_validation_set():
    global _validation_set
    if _validation_set is None:
        X, y = make_classification(
            n_samples=VALIDATION_SAMPLES,
            n_features=N_FEATURES,
            n_informative=N_INFORMATIVE,
            flip_y=VALIDATION_FLIP_Y,
            random_state=VALIDATION_SEED,
        )
        _validation_set = (X, y)
    return _validation_set


def get_epoch_batch(epoch_index: int):
    if epoch_index < 0 or epoch_index >= len(EPOCHS):
        raise IndexError(f"No more data epochs available (have {len(EPOCHS)}, requested index {epoch_index}).")
    params = EPOCHS[epoch_index]
    X, y = make_classification(
        n_samples=params["n_samples"],
        n_features=N_FEATURES,
        n_informative=N_INFORMATIVE,
        flip_y=params["flip_y"],
        random_state=params["random_state"],
    )
    return X, y, params
