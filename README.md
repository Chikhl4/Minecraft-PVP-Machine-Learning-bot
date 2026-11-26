# Machine Learning - Minecraft PvP Bot

La Salle Machine Learning 25/26 project by **Daviti Chikhladze** & **Matthew Vital**

Three ML-powered bots that fight in Minecraft PvP, controlled through a Flask web dashboard.

---

## Before You Start - Install These First

You need the following tools installed before anything else works.

### Git
Used to download (clone) this project.
- Download from [git-scm.com/downloads](https://git-scm.com/downloads)
- Install with default options - no extra configuration needed
- Verify: open a terminal and run `git --version`

### Python 3.10+
The bots and the web dashboard run on Python.
- Download from [python.org/downloads](https://www.python.org/downloads/)
- **Important:** during installation check the box that says **"Add Python to PATH"**
- Verify: `python --version`

### Java 17+
Required to run Minecraft.
- Download from [adoptium.net](https://adoptium.net/) (free, open-source)
- Install with default options
- Verify: `java -version`

### Fabric Mod Loader
The custom bot mod runs on Fabric. Install it into your Minecraft client.
- Download the Fabric installer from [fabricmc.net/use/installer](https://fabricmc.net/use/installer/)
- Run the installer, select Minecraft version **1.21.x** (Fabric 26.1.2), and click Install
- Launch Minecraft once with the new Fabric profile to finish setup

---

## How It Works

A custom **Fabric mod** (Java) runs inside Minecraft and sends game-state data (position, health, distance to enemy, etc.) over a socket to a Python ML server. The Python server predicts actions and sends them back. A web dashboard lets you launch bots, stream live logs, and view fight statistics.

```
Minecraft (Fabric Mod) --socket:9999--> Python ML Server --> action back to mod
                                              |
                                         Flask Dashboard  (browser)
```

---

## Bots

| Bot | Algorithm | Model file | Notes |
|-----|-----------|-----------|-------|
| **TechnoBOB** | Q-Learning (SARSA, pre-trained) | `web/models/q_table_*.npy` | Three difficulty levels: Easy / Medium / Hard |
| **Many_PacBOT** | Random Forest (supervised) | `web/models/movement_model.pkl` | Trained on recorded PvP data (`pvp_data.csv`) |
| **Mahobot** | SARSA (online / adaptive) | `web/models/q_table_1_1700.npy` | Keeps learning during gameplay; saves checkpoints every 50 fights |

### State & Action Space (RL bots)
- **States:** health x enemy_health x distance x relative_yaw -> 1680 states
- **Actions:** 32 combinations of movement direction + attack + jump + sprint

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/Chikhl4/Machine_Learning.git
cd Machine_Learning
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure ngrok (optional - only needed for remote access)

Set your ngrok auth token once:

```bash
ngrok config add-authtoken <YOUR_TOKEN>
```

### 4. Set up a Minecraft server

You need a Minecraft Java Edition server for the bots to connect to. The dashboard lets you type in any server IP directly - no config file edits needed.

**Free option - Aternos (recommended):**

[Aternos](https://aternos.org) is a completely free Minecraft server hosting service, no credit card required.

1. Create a free account at [aternos.org](https://aternos.org)
2. Create a new server and choose **Java Edition**, version **Fabric 26.1.2**
3. Go to **Options** in the Aternos panel and set **online-mode** to **false** - this allows the bot (which uses an offline mode account) to connect
4. Start the server and copy the address shown (e.g. `yourname.aternos.me:12345`)
5. Paste that address into the server IP field in the dashboard when launching a bot

> **Note:** Aternos servers sleep when no players are online. Start it and wait for it to fully load before launching a bot.

### 5. Run the dashboard

```bash
cd web
python main.py
```

Open `http://localhost:5000` in your browser (or the ngrok URL printed in the terminal for remote access).

---

## Dashboard

| Page | URL | Description |
|------|-----|-------------|
| TechnoBOB | `/` | Launch TechnoBOB, choose difficulty, stream logs |
| Many_PacBOT | `/manypac` | Launch Many_PacBOT |
| Mahobot | `/maho` | Launch Mahobot (adaptive RL) |
| Metrics | `/metrics` | Fight statistics and charts |

---

## Project Structure

```
Machine_Learning/
├── web/
│   ├── main.py                   # Flask server + bot orchestration
│   ├── technoml.py               # TechnoBOB - Q-learning inference server
│   ├── mlserver.py               # Many_PacBOT - Random Forest inference server
│   ├── mahobot_ml.py             # Mahobot - online SARSA server
│   ├── game.py                   # Minecraft launcher (Fabric)
│   ├── models/                   # Trained model files (.npy, .pkl)
│   ├── minecraft/                # Minecraft runtime - Java, assets, libraries (~500 MB+)
│   ├── templates/                # HTML pages
│   └── static/                   # CSS + JavaScript
├── Java mods/                    # Fabric mod source (sends game state, receives actions)
├── Q-tables/                     # Q-table training checkpoints
├── py files used for testing/    # Dev utilities (socket client, model tester)
├── pvp_data.csv                  # Recorded PvP gameplay used to train Many_PacBOT
├── requirements.txt
└── .gitignore
```

> **Note:** `web/minecraft/` contains the full Minecraft runtime (Java JRE, game assets, libraries). It is included in the repo for convenience but is large - expect a slow clone (~500 MB or more). If you already have Minecraft installed you can delete this folder and point `game.py` at your own installation.

---

## Java Mod

The Fabric mod lives in `Java mods/`. It must be built and placed in your Minecraft `mods/` folder. The mod:
- Reads game state every tick (position, health, enemy data, etc.)
- Sends it as JSON over a socket to `localhost:9999`
- Receives action commands and applies them to the player

---

## Authors

- Daviti Chikhladze - daviti.chikhladze@students.salle.url.edu
- Matthew Vital - m.vital@students.salle.url.edu
