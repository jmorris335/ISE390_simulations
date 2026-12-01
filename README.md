# Shipping Simulations

Two ways to estimate freight shipping time: a closed-form equation and a discrete event simulation (DES). Each has a Monte Carlo script that plots histograms of the results.

## Files

| File | What it is |
|---|---|
| `shipping_time.py` | Equation model `T = T0 + k·ln(1 + d/d0)`. `shipping_time()` takes scalars or arrays; `plot_histogram()` plots any array. Running it samples random distances and handling times and plots the results. |
| `des_shipping.py` | SimPy simulation of one truckload: loading, driving, refueling, overnight sleep and unloading. `simulate_shipment()` returns `(total_hours, total_cost)`. Truck settings live in `TruckConfig`. |
| `run_des_shipping.py` | Draws random shipment parameters, runs `simulate_shipment()` for each, prints one example event log and summary stats, and plots time and cost histograms. |

## Setup
To run the files you'll need to download the libraries [Numpy](https://numpy.org), [Matplotlib](https://matplotlib.org), and [SimPy](https://simpy.readthedocs.io). You can do so by running the following script in your terminal.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Running
Each file can be run by calling the file with python (or clicking "Execute" in an IDE).

From the command line:
```bash
.venv/bin/python shipping_time.py
```
or
```bash
.venv/bin/python run_des_shipping.py
```

## Example for Known Distribution Simulation
```python
rng = np.random.default_rng(0)
n = 10000

distances = rng.normal(500, 150, n).clip(min=0)
handling_times = rng.normal(2, 0.5, n).clip(min=0)

times = shipping_time(
    d=distances,
    T0=handling_times,
    k=1.5,
    d0=500,
)
```

## Example for DES

```python
from des_shipping import simulate_shipment, TruckConfig

hours, cost = simulate_shipment(
    volume_m3=60, distance_km=1200, start_hour=8,
    wage_per_hour=28, fuel_price_per_l=1.05, overhead_per_hour=40,
    truck=TruckConfig(AVG_SPEED=80),  # optional
    verbose=True,                     # print each event
)
```

Units are km, hours, litres, m³ and dollars. Cost is fuel + driver wages (on-duty time only) + overhead (total elapsed time).

You should get a plot out similar to the following:
![](./media/DES_output.png)
