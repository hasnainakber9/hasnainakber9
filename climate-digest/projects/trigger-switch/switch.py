"""The arithmetic of moving a drought trigger from one rain record to another. Plain numpy, no network.

A trigger here is: "pay when the rain of the season is at or below the k-th driest season on record", with
k = seasons / N for a trigger that should fire once in N seasons. With rain in whole millimetres two seasons can tie at
that level. Then the trigger fires once more than k. "planned" is always the number of times it really fired on the old record.
"""
import numpy as np

TOO_DRY = 50.0   # mm in an average season: below this a rain trigger says nothing


def parse_season(text):
    """'6-9' -> (6, 4); '11-3' -> (11, 5): first month and number of months."""
    a, b = (int(x) for x in text.split("-"))
    return a, (b - a) % 12 + 1


def season_totals(monthly, months, first, length):
    """Sum monthly rain [areas, months] over a season. The year is the one in which the season starts.
    Seasons that are not complete are left out."""
    index = {(int(y), int(m)): i for i, (y, m) in enumerate(months)}
    years, cols = [], []
    for y in range(int(months[0][0]), int(months[-1][0]) + 1):
        want = [(y + (first - 1 + j) // 12, (first - 1 + j) % 12 + 1) for j in range(length)]
        if all(w in index for w in want):
            years.append(y)
            cols.append([index[w] for w in want])
    return np.array(years), np.stack([monthly[:, c].sum(axis=1) for c in cols], axis=1)


def kth_driest(x, k):
    """k: one number, or one per area."""
    return np.take_along_axis(np.sort(x, axis=1), np.broadcast_to(k, len(x))[:, None] - 1, axis=1)[:, 0]


def compare(old, new, n):
    """old, new: seasonal rain [areas, seasons] of the two versions for the same seasons. n: 'once in n seasons'."""
    seasons = old.shape[1]
    k = max(1, int(np.floor(seasons / n + .5)))
    t_old = kth_driest(old, k)
    d_old = old <= t_old[:, None]
    planned = np.maximum(d_old.sum(axis=1), 1)      # at least k, more when seasons tie
    t_new = kth_driest(new, planned)
    d_new = new <= t_new[:, None]
    fed = new <= t_old[:, None]                     # the mistake: old threshold, new rain
    mean = old.mean(axis=1)
    return dict(k=k, planned=planned, seasons=seasons, old_threshold=t_old, new_threshold=t_new, fires=fed.sum(axis=1), ratio=fed.sum(axis=1) / planned,
                same=(d_old & d_new).sum(axis=1) / planned, wetter=new.mean(axis=1) / np.maximum(mean, 1e-9) - 1,
                usable=(mean >= TOO_DRY) & np.isfinite(old).all(axis=1) & np.isfinite(new).all(axis=1),
                dry_old=d_old, dry_new=d_new, fed=fed)


def threshold_range(new, k, draws=1000, seed=1):
    """How firm is a new threshold? Middle 80% of the k-th driest season when the seasons are drawn again at random."""
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, new.shape[1], (draws, new.shape[1]))
    t = np.stack([kth_driest(new[:, p], k) for p in pick])
    return np.percentile(t, 10, axis=0), np.percentile(t, 90, axis=0)


def rank_corr(a, b):
    """Spearman correlation per row."""
    r = lambda x: np.argsort(np.argsort(x, axis=1), axis=1).astype(float)
    ra, rb = r(a), r(b)
    ra -= ra.mean(axis=1, keepdims=True)
    rb -= rb.mean(axis=1, keepdims=True)
    return (ra * rb).sum(axis=1) / np.sqrt((ra ** 2).sum(axis=1) * (rb ** 2).sum(axis=1))
