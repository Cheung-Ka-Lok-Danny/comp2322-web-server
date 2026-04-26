# COMP 2322 Multi-threaded Web Server

## Overview

This project implements a multi-threaded web server in Python for the COMP 2322 Computer Networking course. The server handles multiple concurrent HTTP requests and supports essential HTTP features.

## Project Structure

```
web_server_project/
├── web_server.py       # Main server program
├── www/                # Web root directory (auto-created)
│   └── index.html      # Sample HTML file (auto-created)
├── server.log          # Request log file (auto-created)
└── README.md           # This file
```

## Requirements

- Python 3.6 or higher
- No external dependencies required (uses only standard library)

## How to Run

### Starting the Server

```bash
cd web_server_project
python3 web_server.py
```

The server will start on `127.0.0.1:8080` by default. You should see:

```
[+] Multi-threaded Web Server started on 127.0.0.1:8080
[+] Serving files from: /path/to/www
[+] Log file: server.log
[+] Press Ctrl+C to stop the server
```

### Configuration

You can modify the server configuration in `web_server.py`:

```python
HOST = '127.0.0.1'   # Server IP address
PORT = 8080          # Server port number
ROOT_DIR = ...        # Web root directory
LOG_FILE = 'server.log'  # Log file path
```

## Features

### Implemented (70 marks)

1. **Multi-threaded Architecture** (5 marks)
   - Each client connection is handled in a separate thread
   - Supports multiple concurrent connections

2. **HTTP Methods** (15 marks)
   - GET: Retrieves files (text and images)
   - HEAD: Retrieves headers only

3. **HTTP Response Status Codes** (25 marks)
   - 200 OK: Successful request
   - 400 Bad Request: Invalid request format
   - 403 Forbidden: Access denied (directory traversal prevention)
   - 404 File Not Found: Requested file does not exist
   - 304 Not Modified: File unchanged since last request

4. **HTTP Headers** (20 marks)
   - Last-Modified: Indicates file modification time
   - If-Modified-Since: Conditional request for cached files
   - Connection: Supports both keep-alive and close

5. **HTTP Persistent Connections** (10 marks)
   - keep-alive: Multiple requests on single connection
   - close: Connection closes after each response

### Additional Features

- Thread-safe request logging
- Automatic MIME type detection
- Directory traversal attack prevention
- Sample HTML page auto-creation

## Testing

### Testing with Browser

1. Start the server
2. Open your browser
3. Navigate to `http://127.0.0.1:8080/`
4. Try different URLs like `http://127.0.0.1:8080/test.html`

### Testing with curl

```bash
# Test GET request
curl -v http://127.0.0.1:8080/index.html

# Test HEAD request
curl -I http://127.0.0.1:8080/index.html

# Test 404 response
curl -i http://127.0.0.1:8080/nonexistent.html

# Test Last-Modified caching
curl -I --header "If-Modified-Since: Sat, 26 Apr 2025 00:00:00 GMT" http://127.0.0.1:8080/index.html

# Test keep-alive
curl -v --keepalive-time 5 http://127.0.0.1:8080/index.html

# Test non-persistent connection
curl -v http://127.0.0.1:8080/index.html --next http://127.0.0.1:8080/
```

### Testing from Different Hosts

To test from other machines on the same network:

1. Find your IP address:
   ```bash
   # macOS/Linux
   ifconfig | grep "inet "
   
   # Windows
   ipconfig
   ```

2. Start server with your IP:
   ```python
   HOST = '192.168.x.x'  # Your IP address
   ```

3. Access from browser on another machine:
   ```
   http://192.168.x.x:8080/
   ```

## Log File Format

Each log entry contains:
- Client IP address
- Timestamp
- Request method
- Requested filename
- Response status code

Example:
```
127.0.0.1 - [2026-04-26 18:00:00] GET /index.html - 200
127.0.0.1 - [2026-04-26 18:00:01] GET /nonexistent.html - 404
```

## Supported File Types

The server automatically detects MIME types for:
- HTML (.html, .htm)
- Text (.txt)
- Images (.jpg, .jpeg, .png, .gif, .ico)
- CSS (.css)
- JavaScript (.js)
- JSON (.json)
- PDF (.pdf)
- And more (using mimetypes module)

## Notes

- Do not use port 80 if another web server is running
- The server runs in the foreground; use separate terminal
- All requests are logged to `server.log`
- Directory traversal attempts are blocked and return 403 Forbidden
