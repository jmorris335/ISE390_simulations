"""Monte Carlo driver for des_shipping.simulate_shipment.

Draws random shipment parameters, runs the discrete event simulation for
each one, prints summary statistics and plots histograms of the outputs.
"""

import numpy as np
import matplotlib.pyplot as plt

from des_shipping import simulate_shipment
from shipping_time import plot_histogram


def lognormal_from_mean_std(rng, mean, std, n):
    """Lognormal samples with the given mean and standard deviation."""
    sigma = np.sqrt(np.log(1 + (std / mean) ** 2))
    mu = np.log(mean) - sigma ** 2 / 2
    return rng.lognormal(mu, sigma, n)


def generate_parameters(n, rng):
    """Return a dict of n random values for each simulation parameter."""
    return {
        "volume_m3": rng.uniform(10, 90, n),
        "distance_km": lognormal_from_mean_std(rng, 800, 400, n),
        "start_hour": rng.integers(0, 24, n),
        "wage_per_hour": rng.normal(28, 4, n).clip(min=15),
        "fuel_price_per_l": rng.normal(1.05, 0.10, n).clip(min=0.5),
        "overhead_per_hour": rng.normal(40, 8, n).clip(min=0),
    }


def run_simulations(params):
    """Run one simulation per parameter set; return (times, costs) arrays."""
    n = len(params["volume_m3"])
    results = np.array([
        simulate_shipment(**{name: values[i] for name, values in params.items()})
        for i in range(n)
    ])
    return results[:, 0], results[:, 1]


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    n = 2000

    params = generate_parameters(n, rng)

    # Show the event log for the first shipment so the DES steps are visible
    print("Example shipment:")
    example = {name: values[0] for name, values in params.items()}
    for name, value in example.items():
        print(f"  {name:>18} = {value:.2f}")
    simulate_shipment(**example, verbose=True)

    times, costs = run_simulations(params)

    print(f"\n{n} simulated shipments")
    print(f"Shipping time: mean {times.mean():.1f} h, std {times.std():.1f} h")
    print(f"Cost:          mean ${costs.mean():,.0f}, std ${costs.std():,.0f}")

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    plot_histogram(times, title="Simulated Shipping Times",
                   xlabel="Total shipping time (hours)", ax=axes[0],
                   show=False)
    plot_histogram(costs, title="Simulated Shipping Costs",
                   xlabel="Total cost ($)", ax=axes[1], show=False)
    fig.tight_layout()
    plt.show()
