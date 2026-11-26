import socket

mod_port = int(input("Enter mod port (from !port in chat): "))

# 1. Listen for game data FROM the mod (port 9999)
server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("127.0.0.1", 9999))
server.listen(1)
print("Waiting for Minecraft to connect...")
conn, _ = server.accept()
print("Minecraft connected!")

# 2. Connect TO the mod to send commands
cmd_sock = socket.socket()
cmd_sock.connect(("127.0.0.1", mod_port))
print("Connected to mod!")

while True:
    data = conn.recv(4096).decode().strip()
    if not data:
        continue
    fields = data.split(",")
    print(fields)

    # Example: send a command back
    cmd_sock.sendall(b"stop\n")