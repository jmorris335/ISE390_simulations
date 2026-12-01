"""Estimate shipping time with a logarithmic distance model.

    T = T0 + k * ln(1 + d / d0)
"""

import numpy as np
import matplotlib.pyplot as plt


def shipping_time(d, T0=1.5, k=1.8, d0=500.0):
    """Return an array of estimated shipping times (days).

    Parameters
    ----------
    d : float or array_like
        Shipping distance (km). Must be >= 0.
    T0 : float or array_like
        Fixed handling time (days).
    k : float or array_like
        Distance scaling factor (days).
    d0 : float or array_like
        Taper distance (km). Must be > 0.

    Returns
    -------
    numpy.ndarray
        Estimated times, always at least 1-D, shaped by broadcasting the inputs.
    """
    d, T0, k, d0 = np.broadcast_arrays(
        np.asarray(d, dtype=float),
        np.asarray(T0, dtype=float),
        np.asarray(k, dtype=float),
        np.asarray(d0, dtype=float),
    )
    if np.any(d < 0):
        raise ValueError("Distance d must be non-negative.")
    if np.any(d0 <= 0):
        raise ValueError("Taper distance d0 must be positive.")

    return np.atleast_1d(T0 + k * np.log1p(d / d0))


def plot_histogram(values, bins="auto", title="Histogram", xlabel="Value",
                   ax=None, show=True):
    """Plot a histogram of an array and return the Matplotlib Axes."""
    values = np.asarray(values, dtype=float).ravel()
    values = values[np.isfinite(values)]

    if ax is None:
        _, ax = plt.subplots(figsize=(7, 4))

    ax.hist(values, bins=bins, edgecolor="black", alpha=0.8)
    ax.axvline(values.mean(), color="red", linestyle="--",
               label=f"Mean = {values.mean():.2f}")
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Count")
    ax.legend()

    if show:
        plt.tight_layout()
        plt.show()
    return ax


if __name__ == "__main__":
    rng = np.random.default_rng(0)

    # Constants only
    # print("Single shipment, 500 km:", shipping_time(500, 2))

    n = 10000
    # distances = rng.normal(500, 150, n).clip(min=0)
    # distances = rng.lognormal(6.2, 0.3, n)
    # handling_times = rng.normal(2, 0.5, n).clip(min=0)

    distances = rng.normal(750, 112, n).clip(min=0)
    handling_times = rng.normal(2.04, 0.36, n).clip(min=0)
    
    times = shipping_time(
        d=distances,
        T0=handling_times,
        k=1.5,
        d0=500,
    )

    print(f"Mean shipping time: {times.mean():.2f} days")
    print(f"Standard deviation: {times.std():.2f} days")

    # Top row: distances | handling times; bottom row: times spanning both
    fig, axes = plt.subplot_mosaic([["dist", "handling"],
                                    ["times", "times"]],
                                   figsize=(12, 9))
    plot_histogram(distances, title="Generated Shipping Distances",
                   xlabel="Shipping distance (km)", ax=axes["dist"],
                   show=False)
    plot_histogram(handling_times, title="Generated Handling Times",
                   xlabel="Handling times (days)", ax=axes["handling"],
                   show=False)
    plot_histogram(times, title="Estimated Shipping Times",
                   xlabel="Shipping time (days)", ax=axes["times"],
                   show=False)
    fig.tight_layout()
    plt.show()
