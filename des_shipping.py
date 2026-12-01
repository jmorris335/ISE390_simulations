"""Discrete event simulation of shipping one truckload of freight (SimPy).

Call ``simulate_shipment(...)`` to get ``(total_hours, total_cost)``.

Events
------
1. Loading the truck
2. Driving (in legs, interrupted by the two events below)
3. Refueling, whenever the tank drops to its reserve level
4. Sleeping, whenever the driver would be on the road at night
5. Unloading the truck

Units: kilometres, hours, litres, cubic metres and dollars.

Time is measured from the start of loading to the end of unloading.
Cost = fuel burned x fuel price
     + driver wage x on-duty hours (loading, driving, refueling, unloading;
       sleep is unpaid)
     + overhead rate x total elapsed hours (truck lease, insurance, etc.)
"""

from dataclasses import dataclass

import simpy

# Hours of day are rounded to this many decimals so that floating-point
# error can't leave the truck stuck a hair before nightfall or a refuel.
_HOUR_DECIMALS = 9
_EPS = 1e-6


@dataclass(frozen=True)
class TruckConfig:
    """Fixed properties of the truck, driver schedule and loading dock."""

    CAPACITY: float = 90.0                 # trailer volume (m3)
    TANK_VOLUME: float = 500.0             # fuel tank size
    MIN_PROP_FUEL: float = 0.15            # refuel when tank falls to this
    AVG_SPEED: float = 85.0                # average highway speed (km/h)
    NOMINAL_FUEL_ECONOMY: float = 30.0        # fuel burn when empty
    FUEL_ECONOMY_PER_VOLUME: float = 0.10       # extra burn per m^3 of freight
    LOADING_RATE: float = 30.0            # loading speed
    UNLOADING_RATE: float = 35.0          # unloading speed
    TIME_AT_DOCK: float = 0.5              # fixed time at each dock (h)
    REFUEL_DURATION: float = 0.5                  # time for one fuel stop
    SLEEP_START: float = 22.0              # driver stops driving at 22:00
    SLEEP_END: float = 6.0                 # ...and starts again at 06:00


class _Shipment:
    """State and SimPy processes for one shipment."""

    def __init__(self, env, volume_m3, distance_km, start_hour, truck: TruckConfig, verbose: bool):
        self.env = env
        self.volume = volume_m3
        self.distance = distance_km
        self.start_hour = start_hour
        self.truck = truck
        self.verbose = verbose

        self.FUEL_ECONOMY = (truck.NOMINAL_FUEL_ECONOMY
                              + truck.FUEL_ECONOMY_PER_VOLUME * volume_m3) / 100
        self.VOL_TO_REFUEL = truck.MIN_PROP_FUEL * truck.TANK_VOLUME
        self.fuel_level = truck.TANK_VOLUME           # start with a full tank
        self.fuel_used_l = 0.0
        self.on_duty_h = 0.0

    # ----- clock helpers -------------------------------------------------
    def hour_of_day(self):
        return round((self.start_hour + self.env.now) % 24, _HOUR_DECIMALS)

    def is_night(self, hour):
        start, end = self.truck.SLEEP_START, self.truck.SLEEP_END
        return (hour >= start or hour < end) if start > end else (start <= hour < end)

    def daylight_left_h(self):
        """Hours the driver may keep driving before night starts."""
        hod = self.hour_of_day()
        if self.is_night(hod):
            return 0.0
        return (self.truck.SLEEP_START - hod) % 24

    def log(self, message):
        if self.verbose:
            t = self.start_hour + self.env.now
            day = int(t // 24) + 1
            hh, mm = divmod(round((t % 24) * 60), 60)
            print(f"[{self.env.now:7.2f} h | Day {day} {hh % 24:02d}:{mm:02d}] "
                  f"{message}")

    # ----- events --------------------------------------------------------
    def load(self):
        hours = self.truck.TIME_AT_DOCK + self.volume / self.truck.LOADING_RATE
        self.log(f"Loading {self.volume:.1f} m^3 ({hours:.2f} h)")
        yield self.env.timeout(hours)
        self.on_duty_h += hours

    def drive(self, km):
        hours = km / self.truck.AVG_SPEED
        litres = km * self.FUEL_ECONOMY
        self.log(f"Driving {km:.1f} km ({hours:.2f} h)")
        yield self.env.timeout(hours)
        self.on_duty_h += hours
        self.fuel_level -= litres
        self.fuel_used_l += litres

    def refuel(self):
        self.log(f"Refueling ({self.fuel_level:.0f} L left)")
        yield self.env.timeout(self.truck.REFUEL_DURATION)
        self.on_duty_h += self.truck.REFUEL_DURATION
        self.fuel_level = self.truck.TANK_VOLUME

    def sleep(self):
        hours = (self.truck.SLEEP_END - self.hour_of_day()) % 24
        self.log(f"Driver sleeping ({hours:.2f} h)")
        yield self.env.timeout(hours)          # unpaid

    def unload(self):
        hours = self.truck.TIME_AT_DOCK + self.volume / self.truck.UNLOADING_RATE
        self.log(f"Unloading ({hours:.2f} h)")
        yield self.env.timeout(hours)
        self.on_duty_h += hours

    # ----- main process --------------------------------------------------
    def run(self):
        yield from self.load()

        remaining = self.distance
        while remaining > _EPS:
            daylight = self.daylight_left_h()
            usable_l = self.fuel_level - self.VOL_TO_REFUEL
            if daylight < _EPS:
                yield from self.sleep()
            elif usable_l < _EPS:
                yield from self.refuel()
            else:
                # Drive until arrival, low fuel or nightfall, whichever is first
                leg = min(remaining,
                          usable_l / self.FUEL_ECONOMY,
                          daylight * self.truck.AVG_SPEED)
                yield from self.drive(leg)
                remaining -= leg

        yield from self.unload()
        self.log("Delivered")


def simulate_shipment(volume_m3, distance_km, start_hour, wage_per_hour,
                      fuel_price_per_l, overhead_per_hour,
                      truck=TruckConfig(), verbose=False):
    """Simulate one truckload and return ``(total_hours, total_cost)``.

    Parameters
    ----------
    volume_m3 : float
        Volume of freight (m^3), 0 < volume <= ``truck.CAPACITY``.
    distance_km : float
        Trip distance (km), >= 0.
    start_hour : float
        Hour of day loading starts, 0 <= start_hour < 24.
    wage_per_hour : float
        Driver wage ($/h), paid for on-duty time only.
    fuel_price_per_l : float
        Fuel price ($/L).
    overhead_per_hour : float
        Overhead ($/h) charged for the whole elapsed time.
    truck : TruckConfig, optional
        Truck, schedule and dock settings.
    verbose : bool, optional
        Print each event as it happens.

    Returns
    -------
    (float, float)
        Total time from start of loading to end of unloading (hours),
        and total cost ($).
    """
    if not 0 < volume_m3 <= truck.CAPACITY:
        raise ValueError(f"volume_m3 must be in (0, {truck.CAPACITY}].")
    if distance_km < 0:
        raise ValueError("distance_km must be non-negative.")
    if not 0 <= start_hour < 24:
        raise ValueError("start_hour must be in [0, 24).")
    if min(wage_per_hour, fuel_price_per_l, overhead_per_hour) < 0:
        raise ValueError("Wage, fuel price and overhead must be non-negative.")

    env = simpy.Environment()
    shipment = _Shipment(env, float(volume_m3), float(distance_km),
                         float(start_hour), truck, verbose)
    env.process(shipment.run())
    env.run()

    total_hours = env.now
    total_cost = (shipment.fuel_used_l * fuel_price_per_l
                  + shipment.on_duty_h * wage_per_hour
                  + total_hours * overhead_per_hour)
    return total_hours, total_cost
