# client.py
import socket
import os
import struct
import sys
from typing import Optional
import argparse

# Defaults
SERVER_HOST = "127.0.0.1"
SERVER_PORT = 5001
BUF_SIZE = 64 * 1024  # 64 KiB
SOCKET_TIMEOUT = 10.0  # seconds


def recv_all(sock: socket.socket, size: int) -> bytes:
    """Receive exactly `size` bytes or raise ConnectionError."""
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("Socket closed while receiving data")
        data.extend(chunk)
    return bytes(data)


def send_file(server_host: str, server_port: int, filepath: str) -> Optional[str]:
    if not os.path.isfile(filepath):
        return f"ERROR: file not found: {filepath}"

    filename = os.path.basename(filepath)
    filesize = os.path.getsize(filepath)
    name_bytes = filename.encode("utf-8")

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(SOCKET_TIMEOUT)
            s.connect((server_host, server_port))
            print(f"[CONNECTED] {server_host}:{server_port}")

            # Send header: name length (H), name bytes, filesize (Q)
            header = struct.pack("!H", len(name_bytes)) + name_bytes + struct.pack("!Q", filesize)
            s.sendall(header)

            # Stream file (works for binary files such as images)
            sent = 0
            with open(filepath, "rb") as f:
                while True:
                    buf = f.read(BUF_SIZE)
                    if not buf:
                        break
                    s.sendall(buf)
                    sent += len(buf)
                    # simple progress
                    pct = (sent / filesize) * 100 if filesize else 0
                    print(f"Sent {sent}/{filesize} bytes ({pct:.1f}%)", end="\r")
            print()  # newline after progress

            # Receive confirmation: read 2 bytes length then that many bytes
            raw = recv_all(s, 2)
            resp_len = struct.unpack("!H", raw)[0]
            resp = recv_all(s, resp_len).decode("utf-8", errors="replace")
            print(f"[SERVER] {resp}")
            return resp

    except ConnectionRefusedError:
        return f"ERROR: connection refused to {server_host}:{server_port}"
    except socket.timeout:
        return "ERROR: socket timeout"
    except ConnectionError as e:
        return f"ERROR: connection error: {e}"
    except Exception as e:
        return f"ERROR: unexpected error: {e}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Send a file to the test server")
    parser.add_argument("file", help="Path to file to send (binary files like images supported)")
    parser.add_argument("--host", default=SERVER_HOST, help="Server host (default: 127.0.0.1)")
    parser.add_argument("--port", default=SERVER_PORT, type=int, help="Server port (default: 5001)")
    args = parser.parse_args()

    result = send_file(args.host, args.port, args.file)
    if result and result.startswith("ERROR"):
        print(result)
        sys.exit(2)
