import plotly.express as px
import plotly.graph_objects as go
import pandas as pd

def dispatch_chart(df):
    fig=go.Figure()
    for col,name in [("solar_mw","Solar MW"),("battery_power_mw","Battery MW (+ discharge)"),("export_mw","Export MW")]:
        fig.add_trace(go.Scatter(x=df.timestamp,y=df[col],name=name,mode="lines"))
    fig.add_trace(go.Scatter(x=df.timestamp,y=df.soc_pct,name="SOC %",yaxis="y2",mode="lines",line=dict(dash="dot")))
    fig.update_layout(title="EMS dispatch, solar output and state of charge",xaxis_title="Time",yaxis_title="MW",
                      yaxis2=dict(title="SOC %",overlaying="y",side="right",range=[0,100]),height=480,legend_orientation="h")
    return fig

def price_soc_chart(df):
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=df.timestamp,y=df.grid_price_gbp_mwh,name="Price £/MWh",mode="lines"))
    fig.add_trace(go.Bar(x=df.timestamp,y=df.battery_power_mw,name="Battery MW",yaxis="y2",opacity=.55))
    fig.update_layout(title="Price signal versus battery dispatch",yaxis_title="£/MWh",
                      yaxis2=dict(title="MW",overlaying="y",side="right"),height=420,legend_orientation="h")
    return fig

def strategy_value_chart(kpis):
    return px.bar(kpis,x="strategy_name",y="incremental_value_vs_no_battery_gbp",
                  title="Incremental net value versus solar-only baseline (£, 30 days)",
                  labels={"strategy_name":"EMS strategy","incremental_value_vs_no_battery_gbp":"Incremental value (£)"})

def soc_heatmap(df):
    d=df.copy(); d["date"]=pd.to_datetime(d.timestamp).dt.date; d["hour"]=pd.to_datetime(d.timestamp).dt.hour
    pivot=d.groupby(["date","hour"]).soc_pct.mean().unstack()
    return px.imshow(pivot,aspect="auto",color_continuous_scale="Viridis",
                     title="Average SOC by day and hour (%)",labels={"x":"Hour","y":"Date","color":"SOC %"})

def alarm_chart(summary):
    if summary.empty: return go.Figure()
    return px.bar(summary,x="alarm_code",y="total_duration_h",color="severity",
                  title="Alarm duration Pareto (hours)",labels={"total_duration_h":"Hours"})
