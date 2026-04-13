"""
Assignment: Evaluating Network Switch Scheduling Algorithms
3×3 Crossbar Switch Simulation

Parts:
  1 – Standard FIFO with Head-of-Line (HoL) Blocking
  2 – VOQ with Exhaustive / Optimal Matching
  3 – VOQ with iSLIP Scheduling
  4 – Matplotlib: Bar Chart + Backlog Line Graph
"""

from collections import deque
from itertools import product
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# ─────────────────────────────────────────────────────────────────────────────
# Input Trace  (packet_id, arrival_time, src_input, dst_output)
# ─────────────────────────────────────────────────────────────────────────────
TRACE = [
    ("p1",  0, 0, 0),
    ("p2",  0, 0, 1),
    ("p3",  0, 1, 0),
    ("p4",  0, 1, 2),
    ("p5",  0, 2, 0),
    ("p6",  1, 0, 2),
    ("p7",  1, 2, 1),
    ("p8",  2, 1, 1),
    ("p9",  2, 2, 2),
    ("p10", 3, 0, 1),
    ("p11", 3, 1, 0),
    ("p12", 3, 2, 1),
    ("p13", 4, 0, 0),
    ("p14", 4, 1, 2),
    ("p15", 4, 2, 2),
    ("p16", 5, 0, 2),
    ("p17", 5, 1, 1),
    ("p18", 5, 2, 0),
]
N            = 3           # switch dimension
TOTAL_PKTS   = len(TRACE)  # 18


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────
def inject_fifo(t, fifo):
    for pid, arr, src, dst in TRACE:
        if arr == t:
            fifo[src].append((pid, arr, src, dst))

def inject_voq(t, voq):
    for pid, arr, src, dst in TRACE:
        if arr == t:
            voq[src][dst].append((pid, arr, src, dst))

def total_fifo(fifo):
    return sum(len(fifo[i]) for i in range(N))

def total_voq(voq):
    return sum(len(voq[i][j]) for i in range(N) for j in range(N))

def separator(char='=', w=65):
    print(char * w)


# ─────────────────────────────────────────────────────────────────────────────
# PART 1 – Standard FIFO with HoL Blocking
# ─────────────────────────────────────────────────────────────────────────────
def simulate_fifo():
    separator()
    print(" PART 1 – Standard FIFO Queue with HoL Blocking")
    separator()

    fifo    = [deque() for _ in range(N)]
    backlog = []
    sent    = 0
    t       = 0

    while sent < TOTAL_PKTS or total_fifo(fifo) > 0:
        inject_fifo(t, fifo)

        if total_fifo(fifo) > 0:
            print(f"\nt={t}:")

            # Determine winner for each output (lowest-numbered input wins)
            winner = {}
            for out in range(N):
                for inp in range(N):
                    if fifo[inp] and fifo[inp][0][3] == out:
                        if out not in winner:
                            winner[out] = inp

            for inp in range(N):
                if not fifo[inp]:
                    continue
                pid, arr, src, dst = fifo[inp][0]

                if winner.get(dst) == inp:
                    fifo[inp].popleft()
                    sent += 1
                    print(f"  SEND    {pid:<5}  [I{inp} -> O{dst}]")
                else:
                    w = winner.get(dst, '?')
                    print(f"  BLOCKED {pid:<5}  [I{inp} -> O{dst}, won by I{w}]")

                    for k in range(1, len(fifo[inp])):
                        bdst = fifo[inp][k][3]
                        if bdst not in winner:
                            print(f"  ** HoL!  {fifo[inp][k][0]} (I{inp}->O{bdst}) "
                                  f"trapped behind {pid} — O{bdst} is IDLE")

        backlog.append(total_fifo(fifo))   # record AFTER transmission
        t += 1

    print(f"\n>> FIFO Total Service Time: {t} time slots\n")
    return t, backlog


# ─────────────────────────────────────────────────────────────────────────────
# PART 2 – VOQ with Exhaustive / Optimal Search
# ─────────────────────────────────────────────────────────────────────────────
def all_valid_matchings():
    """Pre-generate every valid bipartite matching for an N×N switch."""
    matchings = [[]]  # start with the empty matching
    edges = [(i, j) for i in range(N) for j in range(N)]
    for mask in range(1, 1 << (N * N)):
        m         = []
        in_used   = [False] * N
        out_used  = [False] * N
        valid     = True
        for e in range(N * N):
            if mask >> e & 1:
                i, j = edges[e]
                if in_used[i] or out_used[j]:
                    valid = False
                    break
                in_used[i] = out_used[j] = True
                m.append((i, j))
        if valid:
            matchings.append(m)
    return matchings

ALL_MATCHINGS = all_valid_matchings()


def simulate_voq_optimal():
    separator()
    print(" PART 2 – VOQ with Exhaustive / Optimal Matching")
    separator()

    voq     = [[deque() for _ in range(N)] for _ in range(N)]
    backlog = []
    sent    = 0
    t       = 0

    while sent < TOTAL_PKTS or total_voq(voq) > 0:
        inject_voq(t, voq)

        if total_voq(voq) > 0:
            print(f"\nt={t}:")

            # Find maximum-cardinality feasible matching
            best = []
            for m in ALL_MATCHINGS:
                if all(voq[i][j] for i, j in m) and len(m) > len(best):
                    best = m

            if best:
                edges_str = "  ".join(f"I{i}->O{j}" for i, j in best)
                print(f"  Matching: {edges_str}")
                for i, j in best:
                    pid = voq[i][j].popleft()[0]
                    sent += 1
                    print(f"  SEND    {pid:<5}  [I{i} -> O{j}]")
            else:
                print("  (no feasible matching this slot)")

        backlog.append(total_voq(voq))   # record AFTER transmission
        t += 1

    print(f"\n>> Optimal VOQ Total Service Time: {t} time slots\n")
    return t, backlog


# ─────────────────────────────────────────────────────────────────────────────
# PART 3 – VOQ with iSLIP Scheduling  (3 iterations per round)
# ─────────────────────────────────────────────────────────────────────────────
ISLIP_ITERS = 3   # number of Request-Grant-Accept iterations per time slot

def simulate_islip():
    separator()
    print(f" PART 3 – VOQ with iSLIP Scheduling  ({ISLIP_ITERS} iterations/round)")
    separator()

    voq        = [[deque() for _ in range(N)] for _ in range(N)]
    grant_ptr  = [0] * N
    accept_ptr = [0] * N
    backlog    = []
    sent       = 0
    t          = 0

    while sent < TOTAL_PKTS or total_voq(voq) > 0:
        inject_voq(t, voq)

        if total_voq(voq) > 0:
            print(f"\nt={t}:")
            print(f"  Grant  ptrs (start): {grant_ptr}")
            print(f"  Accept ptrs (start): {accept_ptr}")

            matched_i = [-1] * N   # matched_i[i] = output i is matched to
            matched_o = [-1] * N   # matched_o[j] = input  j is matched to

            for itr in range(ISLIP_ITERS):
                print(f"\n  ── Iteration {itr + 1} ──")

                # REQUEST – only unmatched inputs, only non-empty VOQs
                req = [
                    [len(voq[i][j]) > 0 and matched_i[i] == -1
                     for j in range(N)]
                    for i in range(N)
                ]
                req_str = " ".join(
                    f"I{i}->O{j}" for i in range(N) for j in range(N) if req[i][j]
                )
                print(f"  Requests: {req_str if req_str else '(none)'}")
                if not req_str:
                    break

                # GRANT – each unmatched output picks first requesting input
                grant = [-1] * N
                for j in range(N):
                    if matched_o[j] != -1:
                        continue
                    for k in range(N):
                        i = (grant_ptr[j] + k) % N
                        if req[i][j]:
                            grant[j] = i
                            break
                grant_str = " ".join(
                    f"O{j}->I{grant[j]}" for j in range(N) if grant[j] != -1
                )
                print(f"  Grants:   {grant_str if grant_str else '(none)'}")

                # ACCEPT – each unmatched input picks first grant
                for i in range(N):
                    if matched_i[i] != -1:
                        continue
                    for k in range(N):
                        j = (accept_ptr[i] + k) % N
                        if grant[j] == i:
                            matched_i[i] = j
                            matched_o[j] = i
                            grant_ptr[j]  = (i + 1) % N
                            accept_ptr[i] = (j + 1) % N
                            break

                accept_str = " ".join(
                    f"I{i}->O{matched_i[i]}"
                    for i in range(N) if matched_i[i] != -1
                )
                print(f"  Accepts:  {accept_str if accept_str else '(none)'}")

            # TRANSMIT all matched pairs
            print()
            for i in range(N):
                j = matched_i[i]
                if j == -1:
                    continue
                pid = voq[i][j].popleft()[0]
                sent += 1
                print(f"  SEND    {pid:<5}  [I{i} -> O{j}]")

            print(f"  Grant  ptrs (end):   {grant_ptr}")
            print(f"  Accept ptrs (end):   {accept_ptr}")

        backlog.append(total_voq(voq))   # record AFTER transmission
        t += 1

    print(f"\n>> iSLIP ({ISLIP_ITERS}-iter) Total Service Time: {t} time slots\n")
    return t, backlog


# ─────────────────────────────────────────────────────────────────────────────
# PART 4 – Matplotlib Graphs
# ─────────────────────────────────────────────────────────────────────────────
def plot_graphs(t_fifo, t_voq, t_islip, fb, vb, sb):
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle("Network Switch Scheduling — Performance Comparison\n"
                 "3×3 Crossbar Switch, 18-Packet Trace",
                 fontsize=14, fontweight='bold', y=1.01)

    COLORS = {
        "FIFO":        "#E74C3C",
        "Optimal VOQ": "#2ECC71",
        "iSLIP VOQ\n(3-iter)": "#3498DB",
    }

    # ── Graph 1 : Total Service Time Bar Chart ────────────────────────────
    ax1     = axes[0]
    labels  = list(COLORS.keys())
    values  = [t_fifo, t_voq, t_islip]
    colors  = list(COLORS.values())
    x       = range(len(labels))
    bars    = ax1.bar(x, values, color=colors, width=0.5,
                      edgecolor='white', linewidth=1.5)

    for bar, val in zip(bars, values):
        ax1.text(bar.get_x() + bar.get_width() / 2,
                 bar.get_height() + 0.15,
                 f"{val} slots",
                 ha='center', va='bottom',
                 fontsize=12, fontweight='bold')

    ax1.set_xticks(list(x))
    ax1.set_xticklabels(labels, fontsize=11)
    ax1.set_ylabel("Total Service Time (time slots)", fontsize=11)
    ax1.set_title("Graph 1 – Total Service Time", fontsize=12,
                  fontweight='bold', pad=10)
    ax1.set_ylim(0, max(values) + 2)
    ax1.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax1.grid(axis='y', linestyle='--', alpha=0.5)
    ax1.spines[['top', 'right']].set_visible(False)

    # ── Graph 2 : Backlog over Time Line Graph ────────────────────────────
    ax2   = axes[1]
    maxT  = max(len(fb), len(vb), len(sb))
    ts_f  = list(range(len(fb)))
    ts_v  = list(range(len(vb)))
    ts_s  = list(range(len(sb)))

    ax2.plot(ts_f, fb, color=COLORS["FIFO"],        marker='o',
             markersize=5, linewidth=2, label="FIFO")
    ax2.plot(ts_v, vb, color=COLORS["Optimal VOQ"], marker='s',
             markersize=5, linewidth=2, label="Optimal VOQ")
    ax2.plot(ts_s, sb, color=COLORS["iSLIP VOQ\n(3-iter)"],   marker='^',
             markersize=5, linewidth=2, label="iSLIP VOQ (3-iter)")

    # Annotate HoL events on FIFO line (slots where backlog INCREASES)
    hol_slots = [t for t in range(1, len(fb)) if fb[t] > fb[t-1]]
    for t in hol_slots:
        ax2.annotate("HoL",
                     xy=(t, fb[t]),
                     xytext=(t + 0.2, fb[t] + 0.5),
                     fontsize=7.5, color=COLORS["FIFO"],
                     arrowprops=dict(arrowstyle='->', color=COLORS["FIFO"],
                                     lw=1.2))

    ax2.set_xlabel("Time Slot (t)", fontsize=11)
    ax2.set_ylabel("Packets Remaining in Switch", fontsize=11)
    ax2.set_title("Graph 2 – Backlog Over Time", fontsize=12,
                  fontweight='bold', pad=10)
    ax2.set_xlim(-0.3, maxT - 0.5)
    ax2.set_ylim(0, TOTAL_PKTS + 1)
    ax2.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax2.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax2.grid(linestyle='--', alpha=0.4)
    ax2.legend(fontsize=10, loc='upper right')
    ax2.spines[['top', 'right']].set_visible(False)

    plt.tight_layout()
    plt.savefig("switch_comparison.png", dpi=150, bbox_inches='tight')
    print("  Plot saved as  switch_comparison.png")
    plt.show()


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    separator()
    print(" Network Switch Scheduling Simulation  (3×3 Crossbar)")
    print(" 18-Packet Input Trace  |  Parts 1–4")
    separator()
    print()

    t_fifo,  fb = simulate_fifo()
    t_voq,   vb = simulate_voq_optimal()
    t_islip, sb = simulate_islip()

    separator()
    print(" SUMMARY")
    separator()
    print(f"  FIFO  Total Service Time        : {t_fifo}  slots")
    print(f"  Optimal VOQ Total Service Time  : {t_voq}  slots")
    print(f"  iSLIP (3-iter) Total Svc Time   : {t_islip} slots")
    print()
    print("  Analysis:")
    print("  - FIFO: HoL blocking inflates service time — a blocked head")
    print("    prevents packets behind it from using idle output ports.")
    print("  - Optimal VOQ: separate per-destination queues + exhaustive")
    print("    max-matching eliminate HoL entirely, minimising service time.")
    print("  - iSLIP: practical O(N) round-robin arbiter closely tracks")
    print("    the optimal schedule; single iteration per slot may miss")
    print("    a few opportunities in highly loaded time slots.")
    separator()

    print("\n[Part 4] Generating graphs ...")
    plot_graphs(t_fifo, t_voq, t_islip, fb, vb, sb)