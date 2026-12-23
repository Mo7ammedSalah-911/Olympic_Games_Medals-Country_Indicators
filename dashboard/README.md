<p align="center"><img src="../assets/readme/f-dashboard.gif" width="100%" alt="dashboard/ · Static HTML Dashboard"></p>

<p align="center"><a href="../README.md">🏠 Project home</a></p>

A second, static dashboard in plain HTML and JavaScript. **Its data copy is older than `data/final`** (for example 1,003 ranking rows against 1,007), so use the Streamlit app for current numbers.

<h2><img src="../assets/readme/h-inside.gif" width="100%" alt="What Is Inside"></h2>

| File or folder | What it holds |
|---|---|
| `index.html` | Page shell. Open it in a browser. |
| `assets/` | CSS, JavaScript and fonts. [Details](assets/README.md) |
| `data/` | Generated data and its builder. [Details](data/README.md) |

<h2><img src="../assets/readme/h-role.gif" width="100%" alt="How It Fits"></h2>

Linked from `landing/`.

<h2><img src="../assets/readme/h-use.gif" width="100%" alt="How To Use It"></h2>

```bash
cd dashboard
python data/build_dashboard_data.py   # reads dashboard/data/final
```

| Page | Question it answers |
|---|---|
| Overview | How big is the record, and how did it grow? |
| Nations | Who wins, for how long, and with what medal mix? |
| Efficiency | Who beats their own size, per person and per dollar? |
| Egypt | What does Egypt's century look like? |
| Hosts | Do hosts win more than they otherwise would? |
| Data quality | Where are the gaps, and which checks prove the table? |

Move between pages with the side rail or the arrow keys.
