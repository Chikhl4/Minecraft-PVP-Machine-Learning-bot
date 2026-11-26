import socket
import time

ports = [51242]
bots = []

time.sleep(5)  # wait for Minecraft clients

# CONNECT
for port in ports:
    try:
        s = socket.socket()
        s.connect(("127.0.0.1", port))
        bots.append(s)
        print(f"Connected {port}")
    except Exception as e:
        print(f"Failed {port}: {e}")

print("Total bots:", len(bots))

# CONTROL LOOP
while True:
    cmd = input("> ")

    for bot in bots:
        try:
            bot.sendall((cmd + "\n").encode())
        except:
            print("Bot disconnected")