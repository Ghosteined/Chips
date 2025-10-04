# Chips

A simple web app for sharing a virtual chip pack with friends—drag out chips, see the count update for everyone, and have fun! Works on desktop (drag) and mobile (tap).

## Quick Start

1. **Install requirements:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the server:**
   ```bash
   python server.py
   ```
   Choose a port when prompted.
   The server will ask to use UPnP, you can use it if you want to share the page to your friends using your personal IP adress.

3. **Open in your browser:**  
   Go to `http://localhost:PORT/` (replace `PORT` with your chosen port).

4. **Share with friends:**  
   Others on your network can join using your IP and port.

## Files

- `server.py` — Python backend (Flask + Socket.IO)
- `index.html` — The web page
- `images/` — Chip images
- `requirements.txt` — Python dependencies

## Notes

- You can add chips or renew the pack from the command line:
  ```bash
  python server.py add 10
  python server.py renew
  ```
- Maybe I'll add a chat later, idk.

---

*Have fun!*