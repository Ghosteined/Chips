from flask import Flask, send_from_directory, request, jsonify, abort
from flask_socketio import SocketIO, emit
import sys, os, threading, time

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

PACK_SIZE = 130
chips_left = PACK_SIZE
UPNP_PORT = 5000
upnp_enabled = False

# --- Routes ---
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:filename>')
def serve_files(filename):
    if not (filename.endswith('.html') or filename.endswith('.png')):
        abort(403)
    safe_path = os.path.normpath(filename)
    if '..' in safe_path or safe_path.startswith('/'):
        abort(403)
    return send_from_directory('.', filename)

@app.route('/add_chips', methods=['POST'])
def add_chips():
    global chips_left
    if request.remote_addr != '127.0.0.1':
        return jsonify({'message': 'Unauthorized, localhost only'}), 403

    try:
        n = int(request.form.get('amount', 0))
    except ValueError:
        return jsonify({'message': 'Invalid number'}), 400

    if n <= 0:
        return jsonify({'message': 'Cannot remove chips like that...'}), 400

    if chips_left >= PACK_SIZE:
        return jsonify({'message': 'Pack is already full !', 'chips_left': chips_left}), 400

    if chips_left + n > PACK_SIZE:
        added = PACK_SIZE - chips_left
        chips_left = PACK_SIZE
        msg = f"Oops, pack full, only added {added} chips."
    else:
        chips_left += n
        msg = f"Added {n} chips to the pack !"

    socketio.emit('update', {'chips_left': chips_left})
    return jsonify({'message': msg, 'chips_left': chips_left})

@app.route('/renew', methods=['POST'])
def renew_pack():
    global chips_left
    if request.remote_addr != '127.0.0.1':
        return jsonify({'message': 'Unauthorized, localhost only'}), 403

    def renew_sequence():
        global chips_left
        chips_left = 0
        socketio.emit('update', {'chips_left': chips_left})
        time.sleep(3)
        chips_left = PACK_SIZE
        socketio.emit('update', {'chips_left': chips_left})

    threading.Thread(target=renew_sequence).start()
    return jsonify({'message': 'Pack renewal in progress...'})


@socketio.on('connect')
def handle_connect():
    emit('update', {'chips_left': chips_left})

@socketio.on('use_chip')
def handle_use_chip():
    global chips_left
    if chips_left > 0:
        chips_left -= 1
    socketio.emit('update', {'chips_left': chips_left})

# --- CLI helper ---
def run_cli_add():
    import requests
    try:
        amount = int(sys.argv[2])
        resp = requests.post(
            'http://127.0.0.1:5000/add_chips',
            data={'amount': amount},
            timeout=5
        )
        try:
            print(resp.json().get('message', resp.text))
        except Exception:
            print(resp.text)
        if resp.status_code >= 400:
            sys.exit(1)
        sys.exit(0)
    except requests.exceptions.ConnectionError:
        print("Error: could not connect to server at http://127.0.0.1:5000")
        sys.exit(1)
    except Exception as e:
        print("Error:", e)
        sys.exit(1)

def run_cli_renew():
    import requests
    try:
        resp = requests.post('http://127.0.0.1:5000/renew', timeout=5)
        try:
            print(resp.json().get('message', resp.text))
        except Exception:
            print(resp.text)
        if resp.status_code >= 400:
            sys.exit(1)
        sys.exit(0)
    except requests.exceptions.ConnectionError:
        print("Error: could not connect to server at http://127.0.0.1:5000")
        sys.exit(1)
    except Exception as e:
        print("Error:", e)
        sys.exit(1)


# --- UPnP setup ---
def setup_upnp(port):
    global upnp_enabled
    answer = input("Activate UPnP? (y/n): ").strip().lower()
    if answer == 'y':
        upnp_enabled = True
        print("Attempting UPnP...")
        try:
            import miniupnpc
            upnp = miniupnpc.UPnP()
            upnp.discoverdelay = 200
            upnp.discover()
            upnp.selectigd()
            if upnp.addportmapping(port, 'TCP', upnp.lanaddr, port, 'Chips Server', ''):
                print(f"UPnP mapping succeeded: External {port} → {upnp.lanaddr}:{port}")
            else:
                print("UPnP mapping failed.")
        except Exception as e:
            print("UPnP setup failed:", e)
    else:
        print("UPnP not activated.")

# --- Main ---
if __name__ == '__main__':
    if len(sys.argv) >= 2:
        if sys.argv[1] == 'add' and len(sys.argv) >= 3:
            run_cli_add()  # CLI add mode
        elif sys.argv[1] == 'renew':
            run_cli_renew()  # CLI renew mode

    # normal server startup
    while True:
        port = int(input("Select server port: "))
        if not port:
            continue

        setup_upnp(port)
        print(f"Server running. UPnP is {'enabled' if upnp_enabled else 'disabled'}.")
        print("Page and Socket.IO are available to other devices on your LAN.")
        socketio.run(app, host='0.0.0.0', port=port, debug=True, use_reloader=False)
        break
