#    ///////////////////////////////////////////////////////////
#   //   Authors: Matthew Vital, Daviti Chikhladze           //
#  //    Last Modification: 4/06/2026                       //
# //     purpose: Model for adapting bot with sarsa        //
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

model = "q_table_1_1700.npy"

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

alpha = 0.1
gamma = 0.9
epsilon = 0.2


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


def reward_func(health, enemy_health, distance, last_health, last_enemy_health, last_distance):
    if enemy_health <= 0:
        return 75
    if health <= 0:
        return -50
    if last_health > health:
        return -5 * (last_health - health)
    if last_enemy_health > enemy_health:
        return 8 * (last_enemy_health - enemy_health)
    if distance < last_distance:
        return 3 * (last_distance - distance)
    return 0


warnings.filterwarnings("ignore", category=InconsistentVersionWarning)

PYTHON_PORT = 9999 # port that socket server will be run same port is hardcoded in java mod

log_queue = queue.Queue()


def log(msg):
    print(msg)              # still prints to terminal
    log_queue.put(msg)      # also sends to web


def handle_bot(conn, addr, bot_id):
    # Each thread has its own independent copies of these variables.
    last_state = None
    last_action = None
    last_health = None
    last_enemy_health = None
    last_distance = None
    fight_count = 51
    fight_ended = False
    ignore_reward = False

    with q_tables_lock:
        if bot_id not in q_tables:
            # Load your saved Q-table directly
            q_tables[bot_id] = np.load("models/q_table_1_1700.npy")
            print(f"Loaded Q-table from q_table_1_1700.npy for Bot #{bot_id}")

    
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

            if (
                last_state is not None
                and last_action is not None
                and last_health is not None
                and last_enemy_health is not None
                and last_distance is not None
                and not ignore_reward
            ):
                reward = reward_func(health, enemy_health, distance, last_health, last_enemy_health, last_distance)
                q = Q[last_state + (last_action,)]
                next_q = Q[state + (action,)]
                Q[last_state + (last_action,)] = q + alpha * (reward + gamma * next_q - q)

            targetYaw = values[13]
            targetPitch = values[14]

            aim_cmd = f"look:{targetYaw},{targetPitch}"

            print(f"[Bot #{bot_id}] CMD: {move_cmd} | AIM: {aim_cmd}")
            print(f"  [INPUT]  relYaw: {values[9]:7.2f}  relPitch: {values[10]:7.2f}  dist: {values[2]:.2f}  dy: {values[4]:.2f}")
            print(f"  [SEND]   targetYaw: {targetYaw:7.2f}  targetPitch: {targetPitch:7.2f}")
            print()

            conn.sendall((move_cmd + "\n").encode())
            conn.sendall((aim_cmd + "\n").encode())

            last_state = state
            last_action = action
            last_health = health
            last_enemy_health = enemy_health
            last_distance = distance

            if (health <= 0 or enemy_health <= 0) and not fight_ended:
                ignore_reward = True
                fight_count += 1
                last_state = None
                last_action = None
                last_health = None
                last_enemy_health = None
                last_distance = None
                fight_ended = True
                print(f"[Bot #{bot_id}] Fight ended! Total fights: {fight_count}\n")
                if fight_count % 50 == 0:
                    np.save(f"q_table_{bot_id}_{fight_count}.npy", Q)
                    print(f"[Bot #{bot_id}] Q-table saved at fight {fight_count}\n")

            elif not (health <= 0 or enemy_health <= 0):
                fight_ended = False
                ignore_reward = False

    except Exception as e:
        log(f"[Bot #{bot_id}] Disconnected: {e}")
    finally:
        conn.close()
        log(f"[Bot #{bot_id}] Connection closed.")
        np.save(f"q_table_{bot_id}_final.npy", Q)
        log(f"[Bot #{bot_id}] Final Q-table saved.")


def start_server():
    global bot_counter

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", PYTHON_PORT))
    server.listen(10)
    server.settimeout(1)

    log(f"[Mahobot] RL server starting on port {PYTHON_PORT}...")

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

            t = threading.Thread(target=handle_bot, args=(conn, addr, bot_id))
            t.daemon = True
            t.start()
            log(f"[Server] New bot #{bot_id} connected. Active bots: {threading.active_count() - 1}")

    except Exception as e:
        log(f"[Server] Stopped: {e}")
    finally:
        server.close()


if __name__ == "__main__":
    start_server()
