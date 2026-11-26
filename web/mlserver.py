#    ///////////////////////////////////////////////////////////
#   //   Authors: Matthew Vital, Daviti Chikhladze           //
#  //    Last Modification: 4/06/2026                       //
# //     purpose: Model for Random forest bot              //
#///////////////////////////////////////////////////////////
import joblib
import pandas as pd
import queue
import warnings
import socket
import threading
from sklearn.exceptions import InconsistentVersionWarning

warnings.filterwarnings("ignore", category=InconsistentVersionWarning)

movement_model = joblib.load("models/movement_model.pkl")

PYTHON_PORT = 9999
movement_labels = ["forward", "back", "left", "right", "jump", "sprint", "attack"]

log_queue = queue.Queue()

def log(msg):
    print(msg)              # prints to terminal
    log_queue.put(msg)      # also sends to web

def handle_bot(conn, addr, bot_id):
    log(f"[Bot #{bot_id}] Connected from {addr}")
    reader = conn.makefile('r')
    try:
        while True:
            line = reader.readline().strip()
            if not line:
                continue
            values = list(map(float, line.split(",")))
            if len(values) < 11:
                log(f"[Bot #{bot_id}] [SKIP] Malformed line: {line}")
                continue

            movement_input = pd.DataFrame([{
                "health":      values[0],
                "enemyHealth": values[1],
                "distance":    values[2],
                "relYaw":      values[3],
            }])

            movement_pred = movement_model.predict(movement_input)[0]
            actions = {label: bool(val) for label, val in zip(movement_labels, movement_pred)}
            active = [label for label, val in actions.items() if val]

            if "sprint" in active and "forward" not in active:
                active.append("forward")

            move_cmd = ",".join(active) if active else "stop"
            targetYaw   = values[13]
            targetPitch = values[14]
            aim_cmd = f"look:{targetYaw},{targetPitch}"

            log(f"[Bot #{bot_id}] CMD: {move_cmd} | AIM: {aim_cmd}")
            log(f"[Bot #{bot_id}]   [INPUT]  relYaw: {values[9]:7.2f}  relPitch: {values[10]:7.2f}  dist: {values[2]:.2f}  dy: {values[4]:.2f}")
            log(f"[Bot #{bot_id}]   [SEND]   targetYaw: {targetYaw:7.2f}  targetPitch: {targetPitch:7.2f}")
            log("")

            conn.sendall((move_cmd + "\n").encode())
            conn.sendall((aim_cmd + "\n").encode())

    except Exception as e:
        log(f"[Bot #{bot_id}] Disconnected: {e}")
    finally:
        conn.close()
        log(f"[Bot #{bot_id}] Connection closed.")

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", PYTHON_PORT))
    server.listen(10)
    server.settimeout(1)

    log(f"[Many_PacBOT] ML server starting on port {PYTHON_PORT}...")

    try:
        while True:
            try:
                conn, addr = server.accept()
            except socket.timeout:
                continue

            bot_id = threading.active_count()
            t = threading.Thread(target=handle_bot, args=(conn, addr, bot_id))
            t.daemon = True
            t.start()
            log(f"[Server] Active bots: {threading.active_count() - 1}")

    except Exception as e:
        log(f"[Server] Stopped: {e}")
    finally:
        server.close()