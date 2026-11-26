#    ///////////////////////////////////////////////////////////
#   //   Authors: Matthew Vital, Daviti Chikhladze           //
#  //    Last Modification: 4/06/2026                       //
# //     purpose: Model for SARSA bot with difficulties    //
#///////////////////////////////////////////////////////////
import joblib
import pandas as pd
import numpy as np
import warnings
import socket
import math
from sklearn.exceptions import InconsistentVersionWarning
import random
import queue
import threading

q_tables = {}
q_tables_lock = threading.Lock()

bot_counter = 0
bot_counter_lock = threading.Lock()


health_cat = 4
enemy_health_cat = 4
distance_cat = 7
yaw_cat = 15
movement_labels = ["forward", "back", "left", "right", "jump", "sprint", "attack"]

actions = [
    [],
    ["forward"],
    ["back"],
    ["left"],
    ["right"],
    ["forward", "left"],
    ["forward", "right"],
    ["back", "left"],
    ["back", "right"],
    ["sprint", "forward"],
    ["sprint", "forward", "left"],
    ["sprint", "forward", "right"],
    ["attack"],
    ["attack", "forward"],
    ["attack", "forward", "left"],
    ["attack", "forward", "right"],
    ["jump"],
    ["jump", "forward"],
    ["jump", "forward", "left"],
    ["jump", "forward", "right"],
    ["jump", "sprint", "forward"],
    ["jump", "sprint", "forward", "left"],
    ["jump", "sprint", "forward", "right"],
    ["attack", "sprint", "forward"],
    ["attack", "sprint", "forward", "left"],
    ["attack", "sprint", "forward", "right"],
    ["attack", "jump", "forward"],
    ["attack", "jump", "forward", "left"],
    ["attack", "jump", "forward", "right"],
    ["attack", "jump", "sprint", "forward"],
    ["attack", "jump", "sprint", "forward", "left"],
    ["attack", "jump", "sprint", "forward", "right"],
]



# zero to avoid random actions
epsilon = 0.1

# Q-table file per difficulty swap in real filenames when decided
Q_TABLE_MAP = {
    'Easy':   'models/q_table_default.npy',
    'Medium': 'models/q_table_1_hard.npy',
    'Hard':   'models/q_table_1_extreme.npy',
}


def categorizedata(health, enemy_health, distance, rel_yaw):
    hp = min(int(health / 5), health_cat - 1)
    e_hp = min(int(enemy_health / 5), enemy_health_cat - 1)
    cap_dist = min(distance, 50)
    dist = min(int(cap_dist / 7.14), distance_cat - 1)
    yaw_norm = (rel_yaw + 180) % 360
    yaw = min(int(yaw_norm / 24), yaw_cat - 1)
    return (hp, e_hp, dist, yaw)

def choose_action(state, Q):
    if random.random() < epsilon:
        return random.randint(0, len(actions) - 1)
    else:
        return np.argmax(Q[state])




warnings.filterwarnings("ignore", category=InconsistentVersionWarning)

PYTHON_PORT = 9999 # port that socket server will be run same port is hardcoded in java mod

log_queue = queue.Queue()


def log(msg):
    print(msg)              # prints to terminal
    log_queue.put(msg)      # also sends to web


def handle_bot(conn, addr, bot_id, difficulty='Default'):
    fight_count = 0
    fight_ended = False

    with q_tables_lock:
        if bot_id not in q_tables:
            q_file = Q_TABLE_MAP.get(difficulty, 'q_table_default.npy')
            q_tables[bot_id] = np.load(q_file)
            print(f"Loaded Q-table '{q_file}' for Bot #{bot_id} (difficulty: {difficulty})")

    
    Q = q_tables[bot_id]

    log(f"[Bot #{bot_id}] Connected from {addr}")
    reader = conn.makefile('r')
    try:
        while True:
            line = reader.readline().strip()
            if not line:
                continue

            values = list(map(float, line.split(",")))

            if len(values) < 11:
                print(f"[SKIP] Malformed line: {line}")
                continue

            health = values[0]
            enemy_health = values[1]
            distance = values[2]
            relYaw = values[3]

            state = categorizedata(health, enemy_health, distance, relYaw)



            action = choose_action(state, Q)
            bot_action = actions[action]
            move_cmd = ",".join(bot_action) if bot_action else "stop"

            targetYaw = values[13]
            targetPitch = values[14]

            aim_cmd = f"look:{targetYaw},{targetPitch}"

            print(f"[Bot #{bot_id}] CMD: {move_cmd} | AIM: {aim_cmd}")
            print(f"  [INPUT]  relYaw: {values[9]:7.2f}  relPitch: {values[10]:7.2f}  dist: {values[2]:.2f}  dy: {values[4]:.2f}")
            print(f"  [SEND]   targetYaw: {targetYaw:7.2f}  targetPitch: {targetPitch:7.2f}")
            print()

            conn.sendall((move_cmd + "\n").encode())
            conn.sendall((aim_cmd + "\n").encode())



            if (health <= 0 or enemy_health <= 0) and not fight_ended:
                fight_count += 1
                fight_ended = True
                print(f"[Bot #{bot_id}] Fight ended! Total fights: {fight_count}\n")

            elif not (health <= 0 or enemy_health <= 0):
                fight_ended = False


    except Exception as e:
        log(f"[Bot #{bot_id}] Disconnected: {e}")
    finally:
        conn.close()
        log(f"[Bot #{bot_id}] Connection closed.")



def start_server(difficulty='Default'):
    global bot_counter

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", PYTHON_PORT))
    server.listen(10)
    server.settimeout(1)

    log(f"[TechnoBOB] Q-table server starting on port {PYTHON_PORT}...")

    try:
        while True:
            try:
                conn, addr = server.accept()
            except socket.timeout:
                continue

            # locked counter 
            with bot_counter_lock:
                bot_counter += 1
                bot_id = bot_counter

            t = threading.Thread(target=handle_bot, args=(conn, addr, bot_id, difficulty))
            t.daemon = True
            t.start()
            log(f"[Server] New bot #{bot_id} connected. Active bots: {threading.active_count() - 1}")

    except Exception as e:
        log(f"[Server] Stopped: {e}")
    finally:
        server.close()


if __name__ == "__main__":
    start_server()