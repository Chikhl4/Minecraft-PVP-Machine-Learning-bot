import minecraft_launcher_lib
import subprocess
import uuid
import os
import json

def run_game(username="Bot", server_ip="mc.example-server.net"):
    print("Minecraft is starting...")

    minecraft_dir = "minecraft"
    minecraft_version = "26.1.2"
    fabric_version = "0.19.2"  # from your Prism screenshot

    # Install Minecraft
    minecraft_launcher_lib.install.install_minecraft_version(minecraft_version, minecraft_dir)

    # Install Fabric
    minecraft_launcher_lib.fabric.install_fabric(minecraft_version, minecraft_dir, fabric_version)

    # Launch version string
    version = f"fabric-loader-{fabric_version}-{minecraft_version}"

    # Mods folder
    mods_dir = os.path.join(minecraft_dir, "mods")
    os.makedirs(mods_dir, exist_ok=True)

    options = {
        "username": username,
        "uuid": str(uuid.uuid3(uuid.NAMESPACE_DNS, username)),
        "token": "",
    }

    command = minecraft_launcher_lib.command.get_minecraft_command(version, minecraft_dir, options)

    config_dir = os.path.join(minecraft_dir, "config")
    os.makedirs(config_dir, exist_ok=True)
    with open(os.path.join(config_dir, "autoconnect.json"), "w") as f:
        json.dump({"server": server_ip}, f)

    subprocess.run(command)

if __name__ == '__main__':
    run_game()