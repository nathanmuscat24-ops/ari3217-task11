"""The late-order watch list (E4). It uses only the given model's prediction and the days already passed."""
import numpy as np
import pandas as pd


def flag_day(predicted, promise, wait):
    """Days after purchase when an order joins the list: `wait` days past its predicted day.

    NaN when that is after the promised day, because the promise is already broken by then.
    """
    day = np.floor(np.asarray(predicted) + wait) + 1
    return np.where(day <= promise, day, np.nan)


def choose_wait(predicted, promise, actual, n_days, capacity):
    """The shortest wait that keeps the average number of new orders a day within the capacity."""
    for wait in np.arange(0, 9.5, 0.5):
        joined = actual >= flag_day(predicted, promise, wait)
        if joined.sum() / n_days <= capacity:
            return float(wait)
    raise ValueError("no wait fits this capacity")


def daily_contacts(orders, capacity):
    """Who is contacted on which day. `orders` has bought (date), flag, promise and actual, in days after purchase.

    Each order is contacted once. On a busy day the orders closest to their promised date go first and the rest wait.
    """
    on = orders[orders.actual >= orders.flag]
    start = on.bought + pd.to_timedelta(on.flag, unit="D")
    contacted, waiting = {}, []
    for day in pd.date_range(start.min(), (on.bought + pd.to_timedelta(on.promise, unit="D")).max()):
        waiting += list(on.index[start == day])
        age = {i: (day - on.bought[i]).days for i in waiting}
        # an order leaves the list when it arrives or when its promised date passes
        waiting = [i for i in waiting if on.actual[i] >= age[i] and age[i] <= on.promise[i]]
        waiting.sort(key=lambda i: on.promise[i] - age[i])
        for i in waiting[:capacity]:
            contacted[i] = day
        waiting = waiting[capacity:]
    return pd.Series(contacted, name="contacted", dtype="datetime64[ns]")
