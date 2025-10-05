Local file transfer client/server for testing

Files
- `client.py` - improved client with error handling
- `server.py` - simple test server that writes received files to current directory

Run server (in one terminal):

```bash
"D:/project 4/.venv/Scripts/python.exe" "d:/project 4/server.py"
```

Run client (in another terminal):

```bash
"D:/project 4/.venv/Scripts/python.exe" "d:/project 4/client.py" "d:/project 4/test_upload.txt"
```

If you see "OK Received ..." the transfer worked.
