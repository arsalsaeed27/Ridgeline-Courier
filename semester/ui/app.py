"""Semester interactive UI: Smart City Delivery Control Tower (Task 4 part 5).

Run from the repo root:  venv\\Scripts\\streamlit run semester/ui/app.py

Tabs: Map and parcels, Routes, Schedule, Risk, Rival, Dispatcher. Every number comes from the same code the
experiments use. The first load takes about two minutes (the cost table and the schedule); after that it is cached.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from oel.stamp import stamp
from semester import api
from semester.csp.model import SLOT_LENGTH, Problem
from semester.dispatcher import tools as dtools
from semester.dispatcher.agent import load_requests
from semester.risk.riskcost import planner_route, risk_lambda, risk_terrain, route_cells
from semester.rival.race import race_intercepts
from semester.rival.window import rival_move
from semester.ui.data import load_world, slot_label

TERRAIN = {-1: "blocked", 0: "road", 1: "grass", 2: "mud", 3: "ford"}
TERRAIN_COLOUR = {-1: "#1B1A17", 0: "#F3EEE3", 1: "#CFE3C4", 2: "#C9A27A", 3: "#9CC3DC"}
CLASS_COLOUR = {"standard": "#7A7263", "cold_chain": "#2F6B3A", "fragile": "#E8590C"}
TRACE_DIR = ROOT / "semester" / "report" / "llm_traces" / "semester"
REQUESTS_MD = ROOT / "semester" / "dispatcher" / "requests.md"
RIVAL_TABLE = ROOT / "semester" / "report" / "tables" / "rival_games_v2.md"

st.set_page_config(page_title="Smart City Delivery Control Tower", layout="wide")
st.markdown("<div style='background:#1B1A17;color:#F3EEE3;padding:6px 10px;font-family:monospace;'>"
            "<b>Smart City Delivery Control Tower</b> &nbsp;|&nbsp; " + stamp() + "</div>", unsafe_allow_html=True)

@st.cache_resource(show_spinner="Loading the city, the parcels and the schedule (about two minutes the first time)...")
def get_world():
    """Loaded once per server process; every later click reuses it."""
    return load_world()


W = get_world()
cfg = W["cfg"]
DEPOT = W["depot"]
PARCELS = W["parcels"]
SCHEDULE = W["schedule"]
HORIZON = W["daily"]["horizon"]


def base_figure(title):
    """The city as a terrain map, with the depot and the stops marked."""
    grid = np.asarray(cfg.grid)
    fig = go.Figure()
    codes = [-1, 0, 1, 2, 3]
    fig.add_trace(go.Heatmap(z=grid, colorscale=[[0, TERRAIN_COLOUR[-1]], [0.2, TERRAIN_COLOUR[-1]],
                                                 [0.2, TERRAIN_COLOUR[0]], [0.4, TERRAIN_COLOUR[0]],
                                                 [0.4, TERRAIN_COLOUR[1]], [0.6, TERRAIN_COLOUR[1]],
                                                 [0.6, TERRAIN_COLOUR[2]], [0.8, TERRAIN_COLOUR[2]],
                                                 [0.8, TERRAIN_COLOUR[3]], [1, TERRAIN_COLOUR[3]]],
                             zmin=-1, zmax=3, showscale=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[DEPOT[1]], y=[DEPOT[0]], mode="markers+text", text=["depot"],
                             textposition="top center", marker=dict(size=14, symbol="star", color="#B7791F"),
                             name="depot"))
    stops = [tuple(s) for s in cfg.stops]
    fig.add_trace(go.Scatter(x=[s[1] for s in stops], y=[s[0] for s in stops], mode="markers+text",
                             text=[f"stop {i}" for i in range(len(stops))], textposition="top center",
                             marker=dict(size=12, symbol="diamond", color="#2F6B3A"), name="stops"))
    fig.update_layout(title=title, height=560, margin=dict(l=10, r=10, t=40, b=10),
                      yaxis=dict(autorange="reversed", title="row", scaleanchor="x"),
                      xaxis=dict(title="column"), legend=dict(orientation="h"))
    return fig


def add_route(fig, cells, name, colour):
    """Draw a route (a list of (row, col) cells) on a figure."""
    if cells:
        fig.add_trace(go.Scatter(x=[c[1] for c in cells], y=[c[0] for c in cells], mode="lines+markers",
                                 line=dict(color=colour, width=3), marker=dict(size=4, color=colour), name=name))


def route_cost(cells, terrain=None):
    """Sum of the cost of entering each cell on the route, under the OEL terrain map or a given map."""
    costs = terrain if terrain is not None else cfg.terrain_cost
    total = 0.0
    for r, c in cells[1:]:
        code = int(cfg.grid[r][c])
        total += float(costs[["road", "grass", "mud", "ford"][code]]) if code >= 0 else 0.0
    return total


tab_map, tab_route, tab_sched, tab_risk, tab_rival, tab_disp = st.tabs(
    ["Map and parcels", "Routes", "Schedule", "Risk", "Rival", "Dispatcher"])

# ------------------------------------------------------------------ Map and parcels
with tab_map:
    st.subheader("The city and the parcels")
    st.caption("Depot, stops, terrain and the 43 parcels of the day. Pick a parcel to highlight it.")
    options = ["none"] + [f"parcel {p['id']} ({p['class']})" for p in PARCELS]
    choice = st.selectbox("highlight a parcel", options, key="map_pick")
    fig = base_figure("Terrain (blue ford, brown mud, green grass, cream road, dark blocked)")
    colours = {"standard": "#7A7263", "cold_chain": "#2F6B3A", "fragile": "#E8590C"}
    for cls in ("standard", "cold_chain", "fragile"):
        pts = [p for p in PARCELS if p["class"] == cls]
        fig.add_trace(go.Scatter(x=[p["origin"][1] for p in pts], y=[p["origin"][0] for p in pts],
                                 mode="markers", marker=dict(size=7, color=colours[cls], symbol="circle"),
                                 name=f"origin ({cls})",
                                 text=[f"parcel {p['id']}, window {p['window']}" for p in pts],
                                 hovertemplate="%{text}<extra></extra>"))
        fig.add_trace(go.Scatter(x=[p["destination"][1] for p in pts], y=[p["destination"][0] for p in pts],
                                 mode="markers", marker=dict(size=7, color=colours[cls], symbol="x"),
                                 name=f"destination ({cls})", text=[f"parcel {p['id']}" for p in pts],
                                 hovertemplate="%{text}<extra></extra>"))
    if choice != "none":
        pid = int(choice.split()[1])
        p = PARCELS[pid]
        fig.add_trace(go.Scatter(x=[p["origin"][1], p["destination"][1]], y=[p["origin"][0], p["destination"][0]],
                                 mode="lines+markers", line=dict(color="#E8590C", width=4), name=f"parcel {pid}"))
    st.plotly_chart(fig, width="stretch")
    c1, c2, c3 = st.columns(3)
    c1.metric("parcels in the day", len(PARCELS))
    c2.metric("scheduled by the CSP", len(SCHEDULE))
    c3.metric("left out (with reason)", len(W["reasons"]))
    if choice != "none":
        pid = int(choice.split()[1])
        p = PARCELS[pid]
        st.write(f"Parcel {pid}: origin {tuple(p['origin'])}, destination {tuple(p['destination'])}, "
                 f"class {p['class']}, window slots {p['window'][0]} to {p['window'][1]}.")
        if pid in SCHEDULE:
            v, s = SCHEDULE[pid]
            st.success(f"Scheduled: vehicle {v}, slot {s}.")
        else:
            st.warning(f"Not scheduled: {W['reasons'].get(pid, 'left out')}.")
    st.caption(stamp())

# ------------------------------------------------------------------ Routes
with tab_route:
    st.subheader("Planned routes")
    st.caption("Depot -> origin -> destination for one parcel, from the OEL planner through semester/api.py. "
               "Turn on risk-aware costs to see the C2 route for a chosen slot.")
    pid = st.selectbox("parcel", list(range(len(PARCELS))), key="route_pid")
    p = PARCELS[pid]
    risk_on = st.checkbox("risk-aware (C2) route", key="route_risk")
    slot = st.slider("slot (sets the risk factor)", 0, HORIZON - 1, 0, key="route_slot", disabled=not risk_on)
    factor = 1.0 + W["lambda"] * W["pdelay"][slot] if risk_on else 1.0
    if risk_on:
        st.info(f"Slot {slot}: {slot_label(slot)}. P(delay) = {W['pdelay'][slot]:.3f}; "
                f"road factor = 1 + {W['lambda']} x P(delay) = {factor:.3f}.")
    leg1 = planner_route(DEPOT, tuple(p["origin"]), factor)
    leg2 = planner_route(tuple(p["origin"]), tuple(p["destination"]), factor)
    if not (leg1.solved and leg2.solved):
        st.error("The planner found no route for this parcel.")
    else:
        cells1, cells2 = route_cells(leg1), route_cells(leg2)
        full = cells1 + cells2[1:]
        fig = base_figure(f"Parcel {pid}: depot -> origin -> destination")
        add_route(fig, full, "planned route", "#E8590C")
        st.plotly_chart(fig, width="stretch")
        plain = route_cost(full)
        risky = route_cost(full, risk_terrain(factor)) if risk_on else plain
        c1, c2, c3 = st.columns(3)
        c1.metric("cells", len(full) - 1)
        c2.metric("cost (plain map)", f"{plain:.1f}")
        c3.metric("cost (risk map)", f"{risky:.1f}")
        st.caption("The risk map multiplies road cells by the slot's road factor; grass, mud and ford are unchanged.")
    st.caption(stamp())

# ------------------------------------------------------------------ Schedule
with tab_sched:
    st.subheader("Fleet schedule (CSP)")
    st.caption("Each vehicle's parcels by slot, from the CSP's largest feasible subset of the day. "
               "The checker tests every rule independently.")
    caps = W["daily"]["capabilities"]
    rows = []
    for v in range(len(caps)):
        row = {"vehicle": f"{v} ({', '.join(sorted(caps[v]))})"}
        for s in range(HORIZON):
            ids = [str(p) for p, (vv, ss) in sorted(SCHEDULE.items()) if vv == v and ss == s]
            row[f"slot {s}"] = ", ".join(ids) if ids else "-"
        rows.append(row)
    st.dataframe(rows, width="stretch", hide_index=True)
    times = []
    for v in range(len(caps)):
        seq = W["routes"][v]
        t = W["prob"].route_time(seq) if seq else 0.0
        times.append({"vehicle": v, "parcels": len(seq), "route time": round(t, 1),
                      "limit": HORIZON * SLOT_LENGTH, "within limit": "yes" if t <= HORIZON * SLOT_LENGTH else "no"})
    st.write("Route time per vehicle (depot, every trip, every leg):")
    st.dataframe(times, width="stretch", hide_index=True)
    st.write("Checker results (the rules, tested on the schedule):")
    st.dataframe([{"rule": n, "result": "PASS" if ok else "FAIL", "detail": d} for n, ok, d in W["checks"]],
                 width="stretch", hide_index=True)
    with st.expander(f"Left out of the day ({len(W['reasons'])} parcels) and why"):
        st.dataframe([{"parcel": p, "reason": r} for p, r in sorted(W["reasons"].items())],
                     width="stretch", hide_index=True)
    st.caption(stamp())

# ------------------------------------------------------------------ Risk
with tab_risk:
    st.subheader("Delay risk per slot")
    st.caption("P(delay) is the exact probability from the counted risk network, for each slot's weather and rush hour. "
               "The road factor multiplies road costs in the risk-aware routes.")
    rows = []
    for s in range(HORIZON):
        p = W["pdelay"][s]
        rows.append({"slot": s, "conditions": slot_label(s), "P(delay)": round(p, 4),
                     "road factor": round(1 + W["lambda"] * p, 4)})
    st.dataframe(rows, width="stretch", hide_index=True)
    fig = go.Figure(go.Bar(x=[f"slot {s}" for s in range(HORIZON)], y=[W["pdelay"][s] for s in range(HORIZON)],
                           marker_color=["#E8590C" if W["pdelay"][s] == max(W["pdelay"].values()) else "#7A7263"
                                         for s in range(HORIZON)]))
    fig.update_layout(title="P(delay) by slot", height=340, yaxis_title="P(delay)")
    st.plotly_chart(fig, width="stretch")
    st.info("The slot conditions (rain in slots 3 to 5, rush hour in slots 1 to 2 and 5 to 6) are our assumption; "
            "the instance file gives no schedule. lambda = " + str(W["lambda"]) + " comes from the instance file.")
    st.caption(stamp())

# ------------------------------------------------------------------ Rival
with tab_rival:
    st.subheader("The rival (blocker, 7x7 window around the vehicle)")
    st.caption("Pick a parcel: the vehicle is at its origin and follows its planned route to the destination. "
               "The rival starts where you put it. The rival searches with Alpha-Beta at depth "
               f"{cfg.rival_depth} (assumed from the OEL instance).")
    pid = st.selectbox("parcel for the vehicle's route", list(range(len(PARCELS))), key="rival_pid")
    p = PARCELS[pid]
    leg = planner_route(tuple(p["origin"]), tuple(p["destination"]), 1.0)
    if not leg.solved:
        st.error("No route for this parcel.")
    else:
        route = route_cells(leg)
        vehicle = route[0]
        ahead = route[1:]
        c1, c2 = st.columns(2)
        start_r, start_c = next(((vehicle[0] + dr, vehicle[1] + dc) for dr, dc in
                                 [(4, 0), (-4, 0), (0, 4), (0, -4), (3, 3), (-3, -3), (3, -3), (-3, 3)]
                                 if 0 <= vehicle[0] + dr < 40 and 0 <= vehicle[1] + dc < 40
                                 and cfg.is_free((vehicle[0] + dr, vehicle[1] + dc))), vehicle)
        rr = c1.number_input("rival row", 0, int(cfg.grid.shape[0]) - 1, int(start_r), key="riv_r")
        rc = c2.number_input("rival column", 0, int(cfg.grid.shape[1]) - 1, int(start_c), key="riv_c")
        rival = (int(rr), int(rc))
        if not cfg.is_free(rival):
            st.error("The rival must start on a free cell.")
        else:
            inside = abs(vehicle[0] - rival[0]) <= 3 and abs(vehicle[1] - rival[1]) <= 3
            move = rival_move(W["ctx"], cfg, vehicle, ahead, rival, cfg.rival_depth)
            intercept = race_intercepts(cfg.is_free, rival, ahead)
            fig = base_figure(f"Parcel {pid}: vehicle (V), rival (R) and the 7x7 window")
            add_route(fig, route, "vehicle route", "#2F6B3A")
            fig.add_trace(go.Scatter(x=[vehicle[1]], y=[vehicle[0]], mode="markers+text", text=["V"],
                                     textposition="middle center", marker=dict(size=22, color="#2F6B3A"),
                                     name="vehicle"))
            fig.add_trace(go.Scatter(x=[rival[1]], y=[rival[0]], mode="markers+text", text=["R"],
                                     textposition="middle center", marker=dict(size=22, color="#A8322D"),
                                     name="rival"))
            fig.add_shape(type="rect", x0=vehicle[1] - 3.5, x1=vehicle[1] + 3.5, y0=vehicle[0] - 3.5,
                          y1=vehicle[0] + 3.5, line=dict(color="#E8590C", dash="dot"))
            st.plotly_chart(fig, width="stretch")
            c1, c2, c3 = st.columns(3)
            c1.metric("rival inside the 7x7 window", "yes" if inside else "no")
            c2.metric("rival's next move", move or "stays")
            c3.metric("race rule: intercepts?", "yes" if intercept else "no")
            st.write("**Race rule:** the rival intercepts if it can reach a cell on the vehicle's remaining route "
                     "no later than the vehicle does (ties go to the vehicle). Under this rule a rival near the route "
                     "usually wins, which is why the rival won every game in the 30-game set below.")
    if RIVAL_TABLE.exists():
        with st.expander("The 30-game result (rival_games_v2)"):
            st.markdown(RIVAL_TABLE.read_text(encoding="utf-8"))
    st.caption(stamp())

# ------------------------------------------------------------------ Dispatcher
with tab_disp:
    st.subheader("Dispatcher: four tools and the ten requests")
    st.caption("The tools are the only things the dispatcher can call: plan_route, simulate, reschedule and query_risk. "
               "Below you can call each tool yourself, and read the saved traces of the ten requests (no API key needed).")
    st.markdown("**Tool playground**")
    tool = st.selectbox("tool", ["plan_route", "simulate", "reschedule", "query_risk"], key="tool_name")
    if tool == "plan_route":
        c1, c2, c3, c4 = st.columns(4)
        sr = c1.number_input("start row", 0, 39, DEPOT[0], key="pr_sr")
        sc = c2.number_input("start column", 0, 39, DEPOT[1], key="pr_sc")
        gr = c3.number_input("goal row", 0, 39, int(cfg.stops[0][0]), key="pr_gr")
        gc = c4.number_input("goal column", 0, 39, int(cfg.stops[0][1]), key="pr_gc")
        args = {"start": [int(sr), int(sc)], "goal": [int(gr), int(gc)]}
    elif tool == "simulate":
        args = {"route": st.text_input("route id (from a plan_route call in this session)", "R1", key="sim_route")}
    elif tool == "reschedule":
        txt = st.text_input("parcel ids to reschedule, comma separated", "4, 9, 17", key="res_pool")
        args = {"pool": [int(x) for x in re.findall(r"\d+", txt)]}
    else:
        args = {"slot": st.slider("slot", 0, HORIZON - 1, 4, key="qr_slot")}
    if st.button("Call the tool", key="call_tool"):
        st.session_state["last_tool"] = dtools.call(tool, json.dumps(args))
    if "last_tool" in st.session_state:
        st.json(st.session_state["last_tool"])

    st.markdown("**The ten requests (with their saved traces)**")
    reqs = load_requests()
    names = [f"{r['id']}: {r['request']}" for r in reqs]
    pick = st.selectbox("request", names, key="req_pick")
    rid = pick.split(":")[0]
    req = next(r for r in reqs if r["id"] == rid)
    st.write(f"Expected tool calls: {', '.join(req['expected'])}")
    trace = TRACE_DIR / f"{rid}.md"
    if trace.exists():
        st.markdown(trace.read_text(encoding="utf-8"))
    else:
        st.info(f"No saved trace for {rid}.")
    if REQUESTS_MD.exists():
        with st.expander("All requests and results (requests.md)"):
            st.markdown(REQUESTS_MD.read_text(encoding="utf-8"))
    st.caption(stamp())

# ------------------------------------------------------------------ footer
st.divider()
st.caption(f"Assumptions: rival is a blocker at depth {cfg.rival_depth}, assumed from the OEL instance; "
           f"lambda = {W['lambda']} from the instance file; rain and rush-hour slots are our assumption; "
           "planner fuel reserve 0 in the semester code. Not done: the rival's evaluation features and weight tuning.")
st.caption(stamp())
