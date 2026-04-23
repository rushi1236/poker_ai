# tools/test_socket_latency.py
"""
Robust Socket.IO / HTTP diagnostic for local server.
Try: python tools/test_socket_latency.py
"""

import socketio
import time
import requests
import traceback
import sys

SERVER_URL = "http://127.0.0.1:8000"
SOCKETIO_PATH = "socket.io"   # keep same as server socketio_path
TIMEOUT = 5.0

def check_http_health():
    try:
        print(f"[HTTP] Checking {SERVER_URL}/health ...")
        r = requests.get(f"{SERVER_URL}/health", timeout=TIMEOUT)
        print(f"[HTTP] Status: {r.status_code}, Body: {r.text}")
        return True
    except Exception as e:
        print("[HTTP] Health check failed:", repr(e))
        return False

def try_socketio(transports):
    print(f"\n[WS] Trying Socket.IO transports={transports} ...")
    sio = socketio.Client(logger=False, engineio_logger=True, reconnection=False)

    times = {}
    start = time.time()

    @sio.event
    def connect():
        times['handshake'] = time.time() - start
        print(f"[WS] connect() fired (handshake) in {times['handshake']:.4f}s, sid={sio.sid}")

    @sio.event
    def connect_error(err):
        print("[WS] connect_error:", err)

    @sio.on("welcome")
    def on_welcome(data):
        times['welcome'] = time.time() - start
        print(f"[WS] received welcome in {times['welcome']:.4f}s -> {data}")
        sio.disconnect()

    @sio.event
    def disconnect():
        times['disconnect'] = time.time() - start
        print(f"[WS] disconnected after {times['disconnect']:.4f}s")

    try:
        sio.connect(SERVER_URL, transports=transports, socketio_path=SOCKETIO_PATH, wait=True, wait_timeout=TIMEOUT)
        sio.wait(seconds=TIMEOUT)
    except Exception as e:
        print("[WS] Exception during connect/wait:")
        traceback.print_exc()
        return False
    finally:
        try:
            sio.disconnect()
        except Exception:
            pass
    return True

def main():
    print("==== Test Socket/HTTP Diagnostics ====")
    ok = check_http_health()
    if not ok:
        print("[!] HTTP health check failed. Ensure server is running and reachable at", SERVER_URL)
        print("    Try: curl -i", SERVER_URL + "/health")
    else:
        print("[+] HTTP OK; proceed to Socket.IO tests.")

    # Try direct websocket transport first (fastest when supported)
    success = try_socketio(["websocket"])
    if not success:
        # Try polling fallback (useful if websockets blocked)
        print("[*] websocket transport failed; trying polling fallback (long-poll).")
        success = try_socketio(["polling"])
        if not success:
            print("[!] Both websocket and polling transports failed.")
            print("Server logs, firewall, or socketio path might be wrong.")
            print("Check server started message (Uvicorn) and the socket.io path.")
            print("Also check you are running script from repo root (PYTHONPATH).")
            return 1

    print("\nAll done. If socket connection still looks slow in the browser:")
    print(" - check frontend console for repeated `io()` creations")
    print(" - check Network (WS) frames for welcome event")
    return 0

if __name__ == "__main__":
    sys.exit(main())
