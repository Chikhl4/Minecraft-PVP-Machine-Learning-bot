#    ///////////////////////////////////////////////////////////
#   //   Author: Daviti Chikhladze                           //
#  //    Last Modification: 4/01/2026                       //
# //     purpose: Web app to use ML project                //
#///////////////////////////////////////////////////////////
from flask import Flask, render_template, request, redirect, url_for, jsonify, Response, stream_with_context, send_from_directory
from pyngrok import ngrok
import json
import os
from datetime import datetime
import threading
from game import run_game
import mlserver     #manypacbot
import mahobot_ml   #mahobot   
import technoml     #technoBoB
from mlserver import start_server

app = Flask(__name__)

# Global Variables

bot_running = False

active_log_queue = mlserver.log_queue  # default
  
# check which color assign to text based on status
color_map = {
    'success': 'var(--green)',
    'warning': 'var(--amber)',
    'failed':  'var(--red)',
}

# Updates page after changes in json file
@app.route('/')
def home():
    # Reads json file
    with open('config.json') as f:
        bot = json.load(f)

    # applies chosen color 
    bot['status_color'] = color_map.get(bot['last_status'], 'var(--text-muted)')

    return render_template('index.html', bot=bot) # renders home page and shows data from json

@app.route('/metrics')
def metrics():
    # reads all images from the pictures folder and passes them to the template
    images = [f for f in os.listdir('pictures') if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp'))]
    return render_template('metrics.html', images=images)

# serves images from the pictures folder
@app.route('/pictures/<filename>')
def pictures(filename):
    return send_from_directory('pictures', filename)

# rout towards page of manypacbot and it's json file
@app.route('/manypac')
def manypac():
    with open('config_manypac.json') as f:
        bot = json.load(f)

    bot['status_color'] = color_map.get(bot['last_status'], 'var(--text-muted)')
    return render_template('manypac.html', bot=bot)

@app.route('/maho')
def maho():
    with open('config_maho.json') as f:
        bot = json.load(f)

    bot['status_color'] = color_map.get(bot['last_status'], 'var(--text-muted)')
    return render_template('maho.html', bot=bot)

# Triggered after user clicks Run Bot
@app.route('/run', methods=['POST'])
def run_bot():
    global bot_running

    data = request.get_json(force=True, silent=True)  # silent=True returns None instead of error
    if data:
        username = data.get('username', 'TechnoBoB')
        server_ip = data.get('server_ip', 'MLPVP.serv.gs')
        bot_type = data.get('bot_type', 'techno') 
        difficulty = data.get('difficulty', 'Default')
    else:
        # fallback if no data sent
        username = 'BOT'
        server_ip = 'MLPVP.serv.gs'
        bot_type = 'techno'  
        difficulty = 'Default'

    # Get current date and time
    now = datetime.now()

    # Set format for time
    now = now.strftime("%Y-%m-%d %H:%M")

    # pick config file based on which bot is running
    config_files = {
        'techno':  'config.json',
        'manypac': 'config_manypac.json',
        'maho':    'config_maho.json',
    }
    config_file = config_files.get(bot_type, 'config.json')

    # read json file
    with open(config_file) as f:
        bot = json.load(f)

    bot['last_status'] = 'success'                                          # saves status
    bot['last_run'] = str(now)                                              # saves time
    bot['total_runs'] = str(int(bot['total_runs'].replace(',', '')) + 1)    # check current total_runs and +1

    # Saves changes to Json files
    with open(config_file , 'w') as f:
        json.dump(bot, f, indent=2)
    
    bot_running = True

    def run_and_update():
        global bot_running, active_log_queue
        # Run Manypac_bot aka random forest 
        if bot_type == 'manypac':
            # start ML server in its own thread
            ml_thread = threading.Thread(target=start_server, daemon=True)
            ml_thread.start()
            active_log_queue = mlserver.log_queue
        # Run mahobot aka adapting/learning bot while playing
        elif bot_type == 'maho':
            # start ML server in its own thread                                             
            ml_thread = threading.Thread(target=mahobot_ml.start_server, daemon=True)
            ml_thread.start()
            active_log_queue = mahobot_ml.log_queue
        elif bot_type == 'techno':
            ml_thread = threading.Thread(target=technoml.start_server, args=(difficulty,), daemon=True)
            ml_thread.start()
            active_log_queue = technoml.log_queue
        # start game
        run_game(username, server_ip) 
        bot_running = False

    # Running game launching function in separate thread to to interfere with main flow
    t = threading.Thread(target=run_and_update)
    t.start()

    return ('', 204)

@app.route('/status')
def status():
    return jsonify({'running': bot_running})

# The inner function generate() yields log lines one by one to the browser in real time
# stream() can't both yield and return a Response, so they have to be split into two functions.
@app.route('/stream')
def stream():
    def generate():
        # just keep waiting indefinitely until something comes
        while True:
            try:
                line = active_log_queue.get(timeout=2)
                yield f"data: {line}\n\n"
            except:
                if not bot_running:
                    yield "data: __done__\n\n"
                    break
                continue

    return Response(stream_with_context(generate()), mimetype='text/event-stream')

if __name__ == '__main__':
    # kills ngrok instance to free it to use same token again
    os.system("taskkill /F /IM ngrok.exe > nul 2>&1")
    
    # Token used for ngrok
    ngrok.set_auth_token("<YOUR_TOKEN>")

    # URL that will be used to access website globaly with ngrok 
    public_url = ngrok.connect(5000)
    print('Public URL:', public_url)
    
    app.run(debug=True, port=5000, use_reloader=False)
