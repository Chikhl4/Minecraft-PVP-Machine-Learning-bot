import joblib
import pandas as pd
import numpy as np
import warnings
import socket
from sklearn.exceptions import InconsistentVersionWarning

warnings.filterwarnings("ignore", category=InconsistentVersionWarning)

movement_model = joblib.load("movement_model.pkl")
aim_model = joblib.load("aiming_model.pkl")

PYTHON_PORT = 9999
movement_labels = ["forward", "back", "left", "right", "jump", "sprint", "attack"]
AIM_SCALE = 0.1

# =========================
# MODEL TESTS
# =========================
def test_models():
    print("=== MODEL TESTS ===\n")

    print("--- Aim: variance check (PRED should change with input) ---")
    test_cases = [
        {"dx": -10, "dy": -5, "dz":  5, "distance":  5, "health": 20, "enemyHealth": 20},
        {"dx":   0, "dy":  0, "dz": 10, "distance": 10, "health": 20, "enemyHealth": 20},
        {"dx":  10, "dy":  5, "dz": 20, "distance": 20, "health": 20, "enemyHealth": 20},
        {"dx":  -5, "dy":  2, "dz":  8, "distance":  8, "health": 10, "enemyHealth":  5},
        {"dx":  15, "dy": -3, "dz": 30, "distance": 30, "health":  5, "enemyHealth": 20},
    ]
    preds = []
    for i, case in enumerate(test_cases):
        pred = aim_model.predict(pd.DataFrame([case]))[0]
        preds.append(pred)
        print(f"  Case {i+1}: dx={case['dx']:4d} dy={case['dy']:3d} dist={case['distance']:4d} "
              f"→ yaw={pred[0]:8.2f}  pitch={pred[1]:8.2f}")

    yaw_var   = np.var([p[0] for p in preds])
    pitch_var = np.var([p[1] for p in preds])
    print(f"\n  Yaw variance:   {yaw_var:.4f}  (0.0 = dead model)")
    print(f"  Pitch variance: {pitch_var:.4f}  (0.0 = dead model)")
    if yaw_var < 0.01 and pitch_var < 0.01:
        print("  !! AIM MODEL IS DEAD — outputting constant !!")
    else:
        print("  Aim model is responding to inputs.")

    print()
    print("--- Aim: feature importance ---")
    try:
        features = ["dx", "dy", "dz", "distance", "health", "enemyHealth"]
        for feat, imp in sorted(zip(features, aim_model.feature_importances_), key=lambda x: -x[1]):
            bar = "#" * int(imp * 50)
            print(f"  {feat:12s}: {imp:.4f} {bar}")
    except Exception as e:
        print(f"  Could not get feature importance: {e}")

    print()
    print("--- Movement: sample predictions ---")
    move_cases = [
        {"health": 20, "enemyHealth": 20, "distance":  5, "dx":  0, "dy": 0, "dz":  5, "velX": 0, "velY": 0, "velZ": 0, "relYaw":   0, "relPitch":  0},
        {"health": 20, "enemyHealth": 20, "distance": 20, "dx": 10, "dy": 0, "dz": 20, "velX": 0, "velY": 0, "velZ": 0, "relYaw":  45, "relPitch": 10},
        {"health":  5, "enemyHealth": 20, "distance": 30, "dx": 15, "dy": 0, "dz": 30, "velX": 0, "velY": 0, "velZ": 0, "relYaw": -30, "relPitch":  5},
    ]
    for i, case in enumerate(move_cases):
        pred = movement_model.predict(pd.DataFrame([case]))[0]
        active = [label for label, val in zip(movement_labels, pred) if val]
        print(f"  Case {i+1}: dist={case['distance']:4d} relYaw={case['relYaw']:5.0f} → {active}")

    print("\n=== END TESTS ===\n")

test_models()