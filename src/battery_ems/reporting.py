from pathlib import Path
import pandas as pd
from .analytics import strategy_kpis,daily_kpis,alarm_summary,maintenance_priorities
from .config import SiteConfig

def _excel_safe(df):
    out=df.copy()
    for c in out.columns:
        if str(out[c].dtype).startswith('datetime64[ns,'):
            out[c]=out[c].dt.tz_localize(None)
    return out

def write_excel(path,telemetry,alarms,health,cfg=SiteConfig()):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    kpis=strategy_kpis(telemetry,cfg); daily=daily_kpis(telemetry,cfg)
    with pd.ExcelWriter(path,engine="openpyxl") as writer:
        _excel_safe(kpis).to_excel(writer,sheet_name="Strategy KPIs",index=False)
        _excel_safe(daily).to_excel(writer,sheet_name="Daily KPIs",index=False)
        _excel_safe(alarms).to_excel(writer,sheet_name="Alarm Events",index=False)
        _excel_safe(alarm_summary(alarms)).to_excel(writer,sheet_name="Alarm Summary",index=False)
        _excel_safe(health).to_excel(writer,sheet_name="Asset Health",index=False)
        _excel_safe(maintenance_priorities(alarms,health)).to_excel(writer,sheet_name="Maintenance Actions",index=False)
        _excel_safe(telemetry[telemetry.strategy=="value_stack"].head(500)).to_excel(writer,sheet_name="Telemetry Sample",index=False)
        for ws in writer.book.worksheets:
            ws.freeze_panes="A2"; ws.auto_filter.ref=ws.dimensions
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width=min(34,max(12,len(str(col[0].value))+2))
    return path

def write_pdf(path,telemetry,alarms,health,cfg=SiteConfig()):
    """Sample engineering report using Matplotlib (no proprietary dependency)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    kpis=strategy_kpis(telemetry,cfg)
    vs=kpis[kpis.strategy=="value_stack"].iloc[0]
    with PdfPages(path) as pdf:
        fig,ax=plt.subplots(figsize=(11.7,8.3)); ax.axis("off")
        text=(f"Battery EMS & SCADA Analytics\nSynthetic UK Solar + BESS Site — 30-Day Sample Report\n\n"
              f"Author: Atigbi Egbaseimokumor\nSite: {cfg.solar_capacity_mwp:g} MWp solar + {cfg.battery_power_mw:g} MW / {cfg.battery_energy_mwh:g} MWh BESS\n"
              f"Export limit: {cfg.export_limit_mw:g} MW | Resolution: {cfg.interval_minutes} minutes\n\n"
              f"Value-stacking net value: £{vs.net_value_gbp:,.0f}\n"
              f"Incremental value vs solar-only: £{vs.incremental_value_vs_no_battery_gbp:,.0f}\n"
              f"Charged / discharged: {vs.charged_mwh:,.1f} / {vs.discharged_mwh:,.1f} MWh\n"
              f"Curtailment avoided: {vs.curtailment_avoided_mwh:,.1f} MWh\n"
              f"Availability: {vs.availability_pct:.1f}% | Data completeness: {vs.data_completeness_pct:.2f}%\n\n"
              "Important: synthetic SCADA data for portfolio/analytics demonstration.\n"
              "Not connected to real plant and not a control, protection or safety system.")
        ax.text(.06,.92,text,va="top",fontsize=15,family="sans-serif"); pdf.savefig(fig); plt.close(fig)
        fig,ax=plt.subplots(figsize=(11.7,8.3))
        ax.barh(kpis.strategy_name,kpis.incremental_value_vs_no_battery_gbp,color="#0f766e")
        ax.set_xlabel("Incremental net value vs no battery (£ / 30 days)"); ax.set_title("EMS strategy comparison"); ax.grid(axis="x",alpha=.25)
        fig.tight_layout(); pdf.savefig(fig); plt.close(fig)
        fig,ax=plt.subplots(figsize=(11.7,8.3)); ax.axis("off")
        cols=["strategy_name","charged_mwh","discharged_mwh","curtailment_mwh","net_value_gbp","availability_pct"]
        table=ax.table(cellText=kpis[cols].round(1).values,colLabels=["Strategy","Charged MWh","Discharged MWh","Curtailment MWh","Net value £","Availability %"],
                       loc="center",cellLoc="center"); table.auto_set_font_size(False); table.set_fontsize(9); table.scale(1,1.7)
        ax.set_title("Strategy KPI summary",fontsize=16,pad=20); pdf.savefig(fig); plt.close(fig)
        fig,ax=plt.subplots(figsize=(11.7,8.3)); ax.axis("off")
        s=alarm_summary(alarms)
        table=ax.table(cellText=s.round(2).values,colLabels=list(s.columns),loc="center",cellLoc="center")
        table.auto_set_font_size(False); table.set_fontsize(9); table.scale(1,1.7)
        ax.set_title("SCADA alarm summary — value-stacking operation",fontsize=16,pad=20); pdf.savefig(fig); plt.close(fig)
    return path
