import pandas as pd
import requests
import time
import tkinter as tk
from tkinter import ttk, messagebox
import re

def fetch_nba_data(last_n="0", measure_type="Base"):
    url = "https://stats.nba.com/stats/leaguedashplayerstats"
    params = {
        "MeasureType": measure_type,
        "PerMode": "PerGame",
        "PlusMinus": "N",
        "PaceAdjust": "N",
        "Rank": "N",
        "LeagueID": "00",
        "Season": "2025-26",
        "SeasonType": "Regular Season",
        "PORound": "0",
        "Outcome": "",
        "Location": "",
        "Month": "0",
        "SeasonSegment": "",
        "DateFrom": "",
        "DateTo": "",
        "OpponentTeamID": "0",
        "VsConference": "",
        "VsDivision": "",
        "TeamID": "0",
        "Conference": "",
        "Division": "",
        "GameSegment": "",
        "Period": "0",
        "ShotClockRange": "",
        "LastNGames": last_n,
        "GameScope": "",
        "PlayerExperience": "",
        "PlayerPosition": "",
        "StarterBench": "",
        "DraftYear": "",
        "DraftPick": "",
        "College": "",
        "Country": "",
        "Height": "",
        "Weight": ""
    }
    headers = {
        "Host": "stats.nba.com",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.nba.com/",
        "Connection": "keep-alive",
        "x-nba-stats-origin": "stats",
        "x-nba-stats-token": "true"
    }

    for attempt in range(3):
        try:
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            headers_list = data["resultSets"][0]["headers"]
            rows = data["resultSets"][0]["rowSet"]
            return pd.DataFrame(rows, columns=headers_list)
        except Exception as e:
            if attempt == 2:
                messagebox.showerror("Error", f"Failed to fetch data:\n{e}")
                return pd.DataFrame()
            time.sleep(5)


def fetch_player_gamelog(player_id):
    """Fetch recent games for a single player."""
    url = "https://stats.nba.com/stats/playergamelog"
    params = {"PlayerID": str(int(player_id)), "Season": "2025-26", "SeasonType": "Regular Season"}
    headers = {
        "Host": "stats.nba.com",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.nba.com/",
        "Connection": "keep-alive",
        "x-nba-stats-origin": "stats",
        "x-nba-stats-token": "true"
    }
    try:
        r = requests.get(url, headers=headers, params=params, timeout=30)
        r.raise_for_status()
        js = r.json()
        headers_list = js["resultSets"][0]["headers"]
        rows = js["resultSets"][0]["rowSet"]
        return pd.DataFrame(rows, columns=headers_list)
    except Exception as e:
        messagebox.showerror("Error", f"Could not fetch game log:\n{e}")
        return pd.DataFrame()


def build_trend_data():
    base_stats = ["PTS", "REB", "AST", "STL", "BLK"]

    full = fetch_nba_data("0")
    last3 = fetch_nba_data("3")

    if full.empty or last3.empty:
        return pd.DataFrame()

    full = full.rename(columns={s: f"{s}_Full" for s in base_stats})
    last3 = last3.rename(columns={s: f"{s}_3" for s in base_stats})

    merged = (
        full[["PLAYER_ID", "PLAYER_NAME", "TEAM_ABBREVIATION"] + [f"{s}_Full" for s in base_stats]]
        .merge(last3[["PLAYER_ID"] + [f"{s}_3" for s in base_stats]], on="PLAYER_ID", how="left")
    )

    for s in base_stats:
        merged[f"{s}_Diff"] = merged[f"{s}_3"].astype(float) - merged[f"{s}_Full"].astype(float)

    merged["ChangeScore"] = merged[[f"{s}_Diff" for s in base_stats]].abs().sum(axis=1)
    return merged

root = tk.Tk()
root.title("🏀 NBA 2025-26 Trend Explorer")
root.geometry("1250x700")
root.configure(bg="#0a0a0a")  

style = ttk.Style()
style.theme_use("clam")

style.configure("TFrame", background="#0a0a0a")
style.configure("TLabel", background="#0a0a0a", foreground="#f2f2f2", font=("Helvetica", 12))

style.configure("TButton",
                background="#007aff",  # royal blue
                foreground="#ffffff",
                font=("Helvetica", 11, "bold"),
                borderwidth=0,
                padding=8)
style.map("TButton",
          background=[("active", "#0096ff"), ("pressed", "#0060cc")])

style.configure("TEntry", fieldbackground="#101820", background="#101820", foreground="#f2f2f2")
style.configure("TCombobox",
                fieldbackground="#101820", background="#101820",
                foreground="#f2f2f2")
style.map("TCombobox",
          fieldbackground=[("readonly", "#101820")],
          foreground=[("readonly", "#f2f2f2")])

style.configure("Treeview",
                background="#101820",
                fieldbackground="#101820",
                foreground="#f2f2f2",
                rowheight=26,
                font=("Helvetica", 11))
style.configure("Treeview.Heading",
                background="#1e1e1e",
                foreground="#00aaff",
                font=("Helvetica", 12, "bold"))
style.map("Treeview",
          background=[("selected", "#007aff")],
          foreground=[("selected", "#ffffff")])

tk.Label(
    root,
    text="NBA 2025-26 Player Stats: Last 3 Games vs Full Season",
    font=("Helvetica", 17, "bold"),
    fg="#ffffff",
    bg="#0a0a0a"
).pack(pady=10)

controls = ttk.Frame(root)
controls.pack(pady=5)

def make_label(frame, text):
    return tk.Label(frame, text=text, font=("Helvetica", 12), fg="#f2f2f2", bg="#0a0a0a")

make_label(controls, "Search Player:").pack(side="left", padx=5)
search_var = tk.StringVar()
search_entry = ttk.Entry(controls, textvariable=search_var, width=20)
search_entry.pack(side="left", padx=5)

make_label(controls, "Sort by:").pack(side="left", padx=5)
sort_var = tk.StringVar(value="Total Change")
sort_dropdown = ttk.Combobox(
    controls,
    textvariable=sort_var,
    values=[
        "Total Change",
        "Change in Points",
        "Change in Rebounds",
        "Change in Assists",
        "Change in Steals",
        "Change in Blocks"
    ],
    width=22,
    state="readonly"
)
sort_dropdown.pack(side="left", padx=5)

make_label(controls, "Filter:").pack(side="left", padx=5)
filter_var = tk.StringVar(value="All Players")
filter_dropdown = ttk.Combobox(
    controls,
    textvariable=filter_var,
    values=["All Players", "Players Trending Up", "Players Trending Down"],
    width=22,
    state="readonly"
)
filter_dropdown.pack(side="left", padx=5)

refresh_btn = ttk.Button(controls, text="🔄 Refresh Data")
refresh_btn.pack(side="left", padx=10)

cols = (
    "Player", "Team",
    "PTS (Full)", "PTS (Last 3)",
    "REB (Full)", "REB (Last 3)",
    "AST (Full)", "AST (Last 3)",
    "STL (Full)", "STL (Last 3)",
    "BLK (Full)", "BLK (Last 3)",
    "Total Δ"
)

tree = ttk.Treeview(root, columns=cols, show="headings", height=22)
for col in cols:
    tree.heading(col, text=col)
    tree.column(col, anchor="center", width=95)
tree.pack(pady=10, fill="both", expand=True)

scrollbar = ttk.Scrollbar(root, orient="vertical", command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side="right", fill="y")

tree.tag_configure("up", background="#003d2b", foreground="#f2f2f2")     # dark green
tree.tag_configure("down", background="#3d0000", foreground="#f2f2f2")   # dark red
tree.tag_configure("neutral", background="#101820", foreground="#f2f2f2")# table default

df = pd.DataFrame()

def safe_float(val):
    try:
        return float(val)
    except Exception:
        return 0.0

def refresh_data():
    global df
    df = build_trend_data()
    if df.empty:
        return

    sort_key = sort_var.get()
    sort_col = {
        "Total Change": "ChangeScore",
        "Change in Points": "PTS_Diff",
        "Change in Rebounds": "REB_Diff",
        "Change in Assists": "AST_Diff",
        "Change in Steals": "STL_Diff",
        "Change in Blocks": "BLK_Diff"
    }.get(sort_key, "ChangeScore")

    df = df.sort_values(sort_col, key=lambda x: x.abs(), ascending=False)

    selected_filter = filter_var.get()
    if selected_filter == "Players Trending Up":
        df = df[df[[f"{s}_Diff" for s in ["PTS", "REB", "AST", "STL", "BLK"]]].sum(axis=1) > 0]
    elif selected_filter == "Players Trending Down":
        df = df[df[[f"{s}_Diff" for s in ["PTS", "REB", "AST", "STL", "BLK"]]].sum(axis=1) < 0]

    query = search_var.get().strip().lower()
    if query:
        df = df[df["PLAYER_NAME"].str.lower().str.contains(query)]

    tree.delete(*tree.get_children())
    for _, row in df.head(50).iterrows():
        total_raw = sum([safe_float(row[f"{s}_Diff"]) for s in ["PTS", "REB", "AST", "STL", "BLK"]])
        tag = "up" if total_raw > 0 else "down" if total_raw < 0 else "neutral"
        def fmt(val): return f"{safe_float(val):.1f}"
        tree.insert(
            "",
            "end",
            values=(
                row["PLAYER_NAME"],
                row["TEAM_ABBREVIATION"],
                fmt(row["PTS_Full"]), fmt(row["PTS_3"]),
                fmt(row["REB_Full"]), fmt(row["REB_3"]),
                fmt(row["AST_Full"]), fmt(row["AST_3"]),
                fmt(row["STL_Full"]), fmt(row["STL_3"]),
                fmt(row["BLK_Full"]), fmt(row["BLK_3"]),
                f"{row['ChangeScore']:.1f}"
            ),
            tags=(tag,)
        )

search_entry.bind("<KeyRelease>", lambda e: refresh_data())
refresh_btn.configure(command=refresh_data)


def open_player_detail(event):
    selected_item = tree.focus()
    if not selected_item:
        return
    player_name = tree.item(selected_item)["values"][0]
    player_row = df[df["PLAYER_NAME"] == player_name]
    if player_row.empty:
        return
    player_id = player_row.iloc[0]["PLAYER_ID"]
    team = player_row.iloc[0]["TEAM_ABBREVIATION"]

    win = tk.Toplevel(root)
    win.title(f"{player_name} - Player Details")
    win.geometry("900x700")
    win.configure(bg="#0a0a0a")

    tk.Label(win, text=f"{player_name} ({team})", font=("Helvetica", 16, "bold"),
             fg="#00aaff", bg="#0a0a0a").pack(pady=10)

    base_stats = ["PTS", "REB", "AST", "STL", "BLK"]
    tk.Label(win, text="Average Stats", font=("Helvetica", 14, "bold"),
             fg="#ffffff", bg="#0a0a0a").pack()
    table = tk.Frame(win, bg="#0a0a0a")
    table.pack(pady=5)

    tk.Label(table, text="Stat", font=("Helvetica", 12, "bold"), width=12,
             fg="#00aaff", bg="#0a0a0a").grid(row=0, column=0)
    tk.Label(table, text="Full Season", font=("Helvetica", 12, "bold"), width=15,
             fg="#00aaff", bg="#0a0a0a").grid(row=0, column=1)
    tk.Label(table, text="Last 3 Games", font=("Helvetica", 12, "bold"), width=15,
             fg="#00aaff", bg="#0a0a0a").grid(row=0, column=2)
    tk.Label(table, text="Last 7 Games", font=("Helvetica", 12, "bold"), width=15,
             fg="#00aaff", bg="#0a0a0a").grid(row=0, column=3)

    last7 = fetch_nba_data("7")
    for i, s in enumerate(base_stats, start=1):
        full = safe_float(player_row[f"{s}_Full"])
        last3 = safe_float(player_row[f"{s}_3"])
        v7 = 0
        if not last7.empty:
            sub = last7[last7["PLAYER_ID"] == player_id]
            if not sub.empty:
                v7 = safe_float(sub[s].iloc[0])

        tk.Label(table, text=s, width=12, fg="#f2f2f2", bg="#0a0a0a").grid(row=i, column=0)
        tk.Label(table, text=f"{full:.1f}", width=15, fg="#f2f2f2", bg="#0a0a0a").grid(row=i, column=1)
        tk.Label(table, text=f"{last3:.1f}", width=15, fg="#f2f2f2", bg="#0a0a0a").grid(row=i, column=2)
        tk.Label(table, text=f"{v7:.1f}", width=15, fg="#f2f2f2", bg="#0a0a0a").grid(row=i, column=3)

    tk.Label(win, text="Recent Games", font=("Helvetica", 14, "bold"),
             fg="#ffffff", bg="#0a0a0a").pack(pady=10)
    cols = ("Date", "Opponent", "PTS", "REB", "AST", "STL", "BLK")
    game_tree = ttk.Treeview(win, columns=cols, show="headings", height=10)
    for c in cols:
        game_tree.heading(c, text=c)
        game_tree.column(c, anchor="center", width=100)
    game_tree.pack(fill="both", expand=True)

    game_log = fetch_player_gamelog(player_id)
    if not game_log.empty:
        for _, r in game_log.head(10).iterrows():
            game_tree.insert("", "end", values=(
                r.get("GAME_DATE", ""),
                r.get("MATCHUP", ""),
                r.get("PTS", ""),
                r.get("REB", ""),
                r.get("AST", ""),
                r.get("STL", ""),
                r.get("BLK", "")
            ))
    else:
        tk.Label(win, text="No recent game log data available", fg="red", bg="#0a0a0a").pack(pady=10)

tree.bind("<Double-1>", open_player_detail)

def open_line_analyzer():
    win = tk.Toplevel(root)
    win.title("📈 Line Analyzer - Predict Tonight’s Over/Under Hits")
    win.geometry("1100x760")
    win.configure(bg="#0a0a0a")

    tk.Label(win, text="Paste Player Lines Below (PrizePicks/Underdog format):",
             font=("Helvetica", 13, "bold"), fg="#00aaff", bg="#0a0a0a").pack(pady=5)

    text_box = tk.Text(win, wrap="word", height=18, width=120,
                       font=("Helvetica", 11), bg="#101820", fg="#f2f2f2",
                       insertbackground="white")
    text_box.pack(padx=10, pady=5, fill="both", expand=True)

    control_row = tk.Frame(win, bg="#0a0a0a")
    control_row.pack(pady=5)
    tk.Label(control_row, text="Decision threshold (abs(avg - line)):",
             font=("Helvetica", 11), fg="#f2f2f2", bg="#0a0a0a").pack(side="left", padx=6)
    thresh_var = tk.DoubleVar(value=1.0)
    ttk.Entry(control_row, textvariable=thresh_var, width=6).pack(side="left")

    result_frame = tk.Frame(win, bg="#0a0a0a")
    result_frame.pack(fill="both", expand=True, pady=10)

    cols = ("Player", "Team", "Line", "Stat", "Recent Avg (L3)", "Full Avg", "Prediction")
    result_tree = ttk.Treeview(result_frame, columns=cols, show="headings", height=16)

    def sort_column(col, reverse):
        data = [(result_tree.set(k, col), k) for k in result_tree.get_children("")]
        try:
            data.sort(key=lambda t: float(t[0]), reverse=reverse)
        except ValueError:
            data.sort(key=lambda t: t[0].lower(), reverse=reverse)
        for index, (_, k) in enumerate(data):
            result_tree.move(k, "", index)
        result_tree.heading(col, command=lambda: sort_column(col, not reverse))

    for c in cols:
        result_tree.heading(c, text=c, command=lambda _c=c: sort_column(_c, False))
        result_tree.column(c, width=140 if c != "Player" else 180, anchor="center")
    result_tree.pack(fill="both", expand=True)

    scrollbar = ttk.Scrollbar(result_frame, orient="vertical", command=result_tree.yview)
    result_tree.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")

    result_tree.tag_configure("over", background="#003d2b", foreground="#f2f2f2")
    result_tree.tag_configure("under", background="#3d0000", foreground="#f2f2f2")
    result_tree.tag_configure("neutral", background="#101820", foreground="#f2f2f2")

    def parse_lines(raw: str):
        STAT_MAP = {"points": "PTS", "rebounds": "REB", "assists": "AST", "steals": "STL", "blocks": "BLK"}
        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        entries = []
        for i, line in enumerate(lines):
            if re.search(r"(@|vs)", line, re.IGNORECASE) and i > 0:
                player = lines[i - 1].replace("Goblin", "").replace("Trending", "").strip()
                team = ""
                for j in range(max(0, i - 3), i):
                    if " - " in lines[j]:
                        team = lines[j].split(" - ")[0].strip()

                stat_label, line_val = None, None
                for k in range(i + 1, min(i + 8, len(lines))):
                    l = lines[k].lower()
                    if any(stat in l for stat in STAT_MAP):
                        stat_label = [s for s in STAT_MAP if s in l][0].title()
                    if re.match(r"^\d+(\.\d+)?$", lines[k]):
                        try:
                            line_val = float(lines[k])
                        except:
                            pass
                    if stat_label and line_val is not None:
                        entries.append({
                            "player": player,
                            "team": team,
                            "line": line_val,
                            "stat_label": stat_label,
                            "stat_key": STAT_MAP[stat_label.lower()]
                        })
                        break
        return entries

    def pick_best_row(name_query):
        subset = df[df["PLAYER_NAME"].str.lower() == name_query.lower()]
        if subset.empty:
            subset = df[df["PLAYER_NAME"].str.lower().str.contains(name_query.lower())]
        return None if subset.empty else subset.iloc[0]

    def analyze():
        if df.empty:
            messagebox.showerror("Error", "Please refresh player data first (main window).")
            return

        result_tree.delete(*result_tree.get_children())
        raw = text_box.get("1.0", tk.END)
        entries = parse_lines(raw)
        if not entries:
            messagebox.showwarning("No lines parsed", "Could not parse any valid player lines.")
            return

        threshold = thresh_var.get()

        for e in entries:
            stat_key = e["stat_key"]
            player_name = e["player"]
            team = e["team"]
            line_val = e["line"]

            row = pick_best_row(player_name)
            if row is None:
                result_tree.insert("", "end",
                                   values=(player_name, team, f"{line_val:.1f}", e["stat_label"],
                                           "-", "-", "Not Found"),
                                   tags=("neutral",))
                continue

            full_avg = safe_float(row.get(f"{stat_key}_Full", 0))
            recent_avg = safe_float(row.get(f"{stat_key}_3", 0))
            diff = recent_avg - line_val

            if diff >= threshold:
                prediction, tag = "Likely Over", "over"
            elif diff <= -threshold:
                prediction, tag = "Likely Under", "under"
            else:
                prediction, tag = "Neutral", "neutral"

            result_tree.insert("", "end",
                               values=(player_name, team or row.get("TEAM_ABBREVIATION", ""),
                                       f"{line_val:.1f}", e["stat_label"],
                                       f"{recent_avg:.1f}", f"{full_avg:.1f}", prediction),
                               tags=(tag,))

    ttk.Button(win, text="🔍 Analyze Lines", command=analyze).pack(pady=6)

menu_frame = ttk.Frame(root)
menu_frame.pack(pady=4)
ttk.Button(menu_frame, text="📈 Open Line Analyzer", command=open_line_analyzer).pack()

# Run
refresh_data()
root.mainloop()
