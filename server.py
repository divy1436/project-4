#!/usr/bin/env python
import socket
import struct
import os

HOST = "0.0.0.0"
PORT = 5001
BUF_SIZE = 64 * 1024


def recv_all(sock, size: int) -> bytes:
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("Socket closed while receiving data")
        data.extend(chunk)
    return bytes(data)


def handle_client(conn: socket.socket, addr):
    try:
        # Read name length
        raw = recv_all(conn, 2)
        name_len = struct.unpack("!H", raw)[0]
        name = recv_all(conn, name_len).decode("utf-8", errors="replace")
        filesize = struct.unpack("!Q", recv_all(conn, 8))[0]

        out_path = os.path.join(os.getcwd(), f"received_{name}")
        received = 0
        with open(out_path, "wb") as f:
            while received < filesize:
                to_read = min(BUF_SIZE, filesize - received)
                chunk = conn.recv(to_read)
                if not chunk:
                    break
                f.write(chunk)
                received += len(chunk)

        resp = f"OK Received {name} ({received} bytes)"
        resp_bytes = resp.encode("utf-8")
        conn.sendall(struct.pack("!H", len(resp_bytes)) + resp_bytes)
        print(f"[{addr}] {resp}")

    except Exception as e:
        try:
            err = f"ERROR: {e}".encode("utf-8")
            conn.sendall(struct.pack("!H", len(err)) + err)
        except Exception:
            pass
    finally:
        conn.close()


def run():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen(5)
        print(f"Listening on {HOST}:{PORT}")
        while True:
            conn, addr = s.accept()
            print(f"Connection from {addr}")
            handle_client(conn, addr)


if __name__ == "__main__":
    run()
# server.py
import socket
import os
import struct

HOST = "0.0.0.0"
PORT = 5001
DEST_DIR = "uploads"
BUF_SIZE = 64 * 1024  # 64 KiB

def recv_all(sock, n):
    data = bytearray()
    while len(data) < n:
        chunk = sock.recv(n - len(data))
        if not chunk:
            raise ConnectionError("Connection closed unexpectedly")
        data.extend(chunk)
    return bytes(data)

def main():
    os.makedirs(DEST_DIR, exist_ok=True)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen(1)
        print(f"[LISTENING] {HOST}:{PORT}")
        conn, addr = s.accept()
        with conn:
            print(f"[NEW CONNECTION] {addr}")
            # Header format:
            # 2-byte unsigned short for filename length (N), big-endian
            # N bytes filename (utf-8)
            # 8-byte unsigned long long filesize, big-endian
            header_len = 2
            n_bytes = recv_all(conn, header_len)
            (name_len,) = struct.unpack("!H", n_bytes)
            filename_bytes = recv_all(conn, name_len)
            filename = filename_bytes.decode("utf-8")
            (filesize,) = struct.unpack("!Q", recv_all(conn, 8))

            safe_name = os.path.basename(filename)
            dest_path = os.path.join(DEST_DIR, safe_name)
            print(f"[RECEIVE] '{safe_name}' ({filesize} bytes) -> {dest_path}")

            received = 0
            with open(dest_path, "wb") as f:
                while received < filesize:
                    to_read = min(BUF_SIZE, filesize - received)
                    chunk = conn.recv(to_read)
                    if not chunk:
                        raise ConnectionError("Connection closed before receiving full file")
                    f.write(chunk)
                    received += len(chunk)

            # Send confirmation
            msg = f"OK Received {safe_name} ({filesize} bytes)"
            msg_bytes = msg.encode("utf-8")
            conn.sendall(struct.pack("!H", len(msg_bytes)) + msg_bytes)
            print("[DONE] Transfer complete")

if __name__ == "__main__":
    main()
