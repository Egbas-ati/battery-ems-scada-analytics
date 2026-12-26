from dataclasses import dataclass

@dataclass(frozen=True)
class SiteConfig:
    """Representative UK solar + BESS site. All values are assumptions unless
    replaced with metered/site data by the user."""
    solar_capacity_mwp: float = 10.0
    battery_power_mw: float = 5.0
    battery_energy_mwh: float = 10.0
    containers: int = 4
    export_limit_mw: float = 8.0
    peak_export_target_mw: float = 7.0
    auxiliary_load_mw: float = 0.15
    soc_min_pct: float = 10.0
    soc_max_pct: float = 90.0
    soc_initial_pct: float = 50.0
    reserve_soc_min_pct: float = 35.0
    reserve_power_mw: float = 2.0
    round_trip_efficiency: float = 0.88
    ramp_mw_per_interval: float = 2.5
    interval_minutes: int = 15
    days: int = 30
    start_date: str = "2026-06-01"
    seed: int = 42
    reserve_price_gbp_per_mw_h: float = 8.0
    degradation_cost_gbp_per_mwh_throughput: float = 12.0
    initial_soh_pct: float = 98.0
    soh_loss_pct_per_efc: float = 0.004

    @property
    def dt_h(self): return self.interval_minutes / 60.0
    @property
    def charge_efficiency(self): return self.round_trip_efficiency ** 0.5
    @property
    def discharge_efficiency(self): return self.round_trip_efficiency ** 0.5

STRATEGIES = {
    "no_battery": "No battery (solar only)",
    "solar_smoothing": "Solar smoothing / export-limit support",
    "arbitrage": "Price arbitrage",
    "peak_shaving": "Peak-export shaving",
    "reserve": "Reserve readiness",
    "value_stack": "Combined value stacking",
}
