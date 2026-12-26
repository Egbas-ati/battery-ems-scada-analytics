import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import pandas as pd
from battery_ems.config import SiteConfig,STRATEGIES
from battery_ems.simulation import generate_exogenous,simulate_strategy,simulate_all,build_alarm_events,build_asset_health
from battery_ems.analytics import strategy_kpis,daily_kpis,alarm_summary,maintenance_priorities
from battery_ems.database import build_database,qa_checks,parse_named_queries,run_query
from battery_ems.reporting import write_excel,write_pdf

class BatteryEmsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg=SiteConfig(days=7)
        cls.telemetry=simulate_all(cls.cfg)
        cls.alarms=build_alarm_events(cls.telemetry)
        cls.health=build_asset_health(cls.telemetry,cls.alarms,cls.cfg)
        cls.kpis=strategy_kpis(cls.telemetry,cls.cfg)

    def test_exogenous_deterministic(self):
        a=generate_exogenous(self.cfg); b=generate_exogenous(self.cfg)
        pd.testing.assert_frame_equal(a,b)
    def test_all_strategies_present(self): self.assertEqual(set(self.telemetry.strategy),set(STRATEGIES))
    def test_soc_bounds(self): self.assertTrue(self.telemetry.soc_pct.between(10,90).all())
    def test_power_limit(self): self.assertTrue((self.telemetry.battery_power_mw.abs()<=5.001).all())
    def test_export_limit(self): self.assertTrue((self.telemetry.export_mw<=8.001).all())
    def test_no_simultaneous_charge_discharge(self):
        self.assertTrue(((self.telemetry.charge_mw==0)|(self.telemetry.discharge_mw==0)).all())
    def test_no_battery_zero_dispatch(self):
        g=self.telemetry[self.telemetry.strategy=="no_battery"]; self.assertEqual(g.battery_power_mw.abs().sum(),0)
    def test_reserve_floor_mostly_respected(self):
        g=self.telemetry[self.telemetry.strategy=="value_stack"]; self.assertGreaterEqual(g.soc_pct.min(),10)
    def test_energy_revenue_identity(self):
        g=self.telemetry.head(100)
        expected=((g.export_mw-g.import_mw)*.25*g.grid_price_gbp_mwh).round(2)
        pd.testing.assert_series_equal(g.energy_revenue_gbp.reset_index(drop=True),expected.reset_index(drop=True),check_names=False)
    def test_net_value_identity(self):
        calc=(self.telemetry.energy_revenue_gbp+self.telemetry.reserve_revenue_gbp-self.telemetry.degradation_cost_gbp).round(2)
        self.assertTrue((calc-self.telemetry.net_value_gbp).abs().max()<=0.02)
    def test_kpi_incremental_baseline_zero(self):
        row=self.kpis[self.kpis.strategy=="no_battery"].iloc[0]; self.assertEqual(row.incremental_value_vs_no_battery_gbp,0)
    def test_daily_grain(self):
        daily=daily_kpis(self.telemetry,self.cfg); self.assertEqual(len(daily),7*len(STRATEGIES))
        self.assertFalse(daily.duplicated(["date","strategy"]).any())
    def test_degradation_reduces_soh(self):
        g=self.telemetry[self.telemetry.strategy=="value_stack"]; self.assertLess(g.soh_pct.iloc[-1],self.cfg.initial_soh_pct)
    def test_efc_monotonic(self):
        g=self.telemetry[self.telemetry.strategy=="value_stack"]; self.assertTrue(g.equivalent_full_cycles.is_monotonic_increasing)
    def test_data_quality_flags_exist(self):
        self.assertTrue({"good","missing","stale","outlier"}.issubset(set(self.telemetry.data_quality_flag)))
    def test_alarm_events_collapsed(self):
        self.assertTrue((self.alarms.duration_h>=0.25).all()); self.assertTrue(self.alarms.alarm_id.is_unique)
    def test_alarm_summary_totals(self):
        s=alarm_summary(self.alarms); self.assertAlmostEqual(s.total_duration_h.sum(),self.alarms.duration_h.sum(),places=2)
    def test_asset_health_assets(self):
        self.assertTrue({"BESS-C01","BESS-C04","PCS-02"}.issubset(set(self.health.asset_id)))
    def test_maintenance_priorities(self): self.assertFalse(maintenance_priorities(self.alarms,self.health).empty)
    def test_sql_database_qa_and_queries(self):
        with tempfile.TemporaryDirectory() as td:
            con=build_database(Path(td)/"test.db",self.telemetry,self.alarms,self.health,self.cfg)
            self.assertTrue(qa_checks(con)["passed"])
            queries=parse_named_queries(); self.assertGreaterEqual(len(queries),12)
            for name in queries: self.assertIsInstance(run_query(con,name),pd.DataFrame)
            views={r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='view'")}
            self.assertTrue({"vw_daily_kpi","vw_strategy_summary","vw_asset_health","vw_alarm_summary","vw_data_quality"}.issubset(views))
    def test_reports_generated(self):
        with tempfile.TemporaryDirectory() as td:
            x=write_excel(Path(td)/"r.xlsx",self.telemetry,self.alarms,self.health,self.cfg)
            p=write_pdf(Path(td)/"r.pdf",self.telemetry,self.alarms,self.health,self.cfg)
            self.assertGreater(x.stat().st_size,1000); self.assertGreater(p.stat().st_size,1000)
    def test_unknown_strategy_rejected(self):
        with self.assertRaises(ValueError): simulate_strategy(generate_exogenous(self.cfg),"bad",self.cfg)

if __name__=="__main__": unittest.main()

class DataSourceTests(unittest.TestCase):
    def test_neso_parser(self):
        from battery_ems.data_sources import parse_neso_carbon
        df=parse_neso_carbon({"data":[{"from":"2026-06-01T00:00Z","intensity":{"forecast":120,"actual":115,"index":"low"}}]})
        self.assertEqual(df.iloc[0].carbon_actual_g_kwh,115)
    def test_elexon_parser(self):
        from battery_ems.data_sources import parse_elexon_market_index
        df=parse_elexon_market_index({"data":[{"startTime":"2026-06-01T00:00Z","settlementPeriod":1,"dataProvider":"N2EX","price":80,"volume":100}]})
        self.assertEqual(df.iloc[0].market_index_price_gbp_mwh,80)
