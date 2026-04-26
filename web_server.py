#!/usr/bin/env python3
"""
Multi-threaded Web Server
COMP 2322 Computer Networking Project

This module implements a multi-threaded web server that:
- Handles multiple concurrent HTTP requests
- Supports GET and HEAD methods
- Returns appropriate HTTP status codes (200, 400, 403, 404, 304)
- Handles Last-Modified/If-Modified-Since headers
- Supports HTTP persistent (keep-alive) and non-persistent (close) connections
"""

import socket
import threading
import os
import datetime
import mimetypes
from urllib.parse import urlparse, unquote

# Server configuration
HOST = '127.0.0.1'
PORT = 8080
ROOT_DIR = os.path.dirname(os.path.abspath(__file__)) + '/www'
LOG_FILE = 'server.log'

# Thread-safe log file lock
log_lock = threading.Lock()


def log_request(client_addr, filename, status_code, method):
    """Log HTTP requests to file in a thread-safe manner."""
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"{client_addr[0]} - [{timestamp}] {method} {filename} - {status_code}\n"
    
    with log_lock:
        with open(LOG_FILE, 'a') as f:
            f.write(log_entry)
    
    print(f"[LOG] {log_entry.strip()}")


def get_mime_type(filename):
    """Determine the MIME type based on file extension."""
    mime_type, _ = mimetypes.guess_type(filename)
    return mime_type if mime_type else 'application/octet-stream'


def get_file_modification_time(filepath):
    """Get the last modification time of a file."""
    try:
        return os.path.getmtime(filepath)
    except OSError:
        return None


def parse_http_request(request_data):
    """Parse HTTP request and extract method, path, headers, and body."""
    try:
        lines = request_data.split('\r\n')
        if not lines:
            return None, None, {}, None
        
        # Parse request line
        request_line = lines[0].split(' ')
        if len(request_line) < 2:
            return None, None, {}, None
        
        method = request_line[0]
        path = request_line[1]
        
        # Parse headers
        headers = {}
        body = None
        body_start = -1
        
        for i, line in enumerate(lines[1:], 1):
            if line == '':
                body_start = i + 1
                break
            if ':' in line:
                key, value = line.split(':', 1)
                headers[key.strip()] = value.strip()
        
        # Extract body if present
        if body_start > 0 and body_start < len(lines):
            body = '\r\n'.join(lines[body_start:])
        
        return method, path, headers, body
    except Exception:
        return None, None, {}, None


def create_http_response(status_code, status_message, headers, body=None):
    """Create a complete HTTP response message."""
    response_line = f"HTTP/1.1 {status_code} {status_message}\r\n"
    
    response_headers = response_line
    for key, value in headers.items():
        response_headers += f"{key}: {value}\r\n"
    
    response_headers += "\r\n"
    
    if body:
        if isinstance(body, str):
            body = body.encode('utf-8')
        return response_headers.encode('utf-8') + body
    else:
        return response_headers.encode('utf-8')


def handle_client(client_socket, client_addr):
    """Handle a single client connection in a separate thread."""
    print(f"[+] New connection from {client_addr}")
    
    try:
        while True:
            # Receive request data
            request_data = client_socket.recv(4096).decode('utf-8', errors='ignore')
            
            if not request_data:
                break
            
            # Parse the request
            method, path, headers, body = parse_http_request(request_data)
            
            # Check for invalid request
            if method not in ['GET', 'HEAD']:
                response = create_http_response(
                    400, "Bad Request",
                    {'Content-Type': 'text/html', 'Connection': 'close'},
                    "<html><body><h1>400 Bad Request</h1><p>Unsupported method</p></body></html>"
                )
                client_socket.sendall(response)
                log_request(client_addr, path, 400, method or "UNKNOWN")
                break
            
            # Decode URL path
            parsed_path = urlparse(path)
            filename = unquote(parsed_path.path)
            
            # Default to index.html
            if filename == '/':
                filename = '/index.html'
            
            # Construct full file path
            filepath = ROOT_DIR + filename
            
            # Security check: prevent directory traversal
            if '..' in filepath:
                response = create_http_response(
                    403, "Forbidden",
                    {'Content-Type': 'text/html', 'Connection': 'close'},
                    "<html><body><h1>403 Forbidden</h1><p>Access denied</p></body></html>"
                )
                client_socket.sendall(response)
                log_request(client_addr, filename, 403, method)
                continue
            
            # Check if file exists
            if not os.path.isfile(filepath):
                response = create_http_response(
                    404, "File Not Found",
                    {'Content-Type': 'text/html', 'Connection': 'close'},
                    "<html><body><h1>404 Not Found</h1><p>The requested file was not found</p></body></html>"
                )
                client_socket.sendall(response)
                log_request(client_addr, filename, 404, method)
                continue
            
            # Check Last-Modified header
            file_mtime = get_file_modification_time(filepath)
            file_mtime_http = datetime.datetime.fromtimestamp(file_mtime).strftime('%a, %d %b %Y %H:%M:%S GMT')
            
            if_modified_since = headers.get('If-Modified-Since', '')
            
            if if_modified_since:
                # Parse If-Modified-Since header
                try:
                    ims_parts = if_modified_since.split(',')[0].strip().split(' ')
                    ims_str = ' '.join(ims_parts[:4])
                    ims_time = datetime.datetime.strptime(ims_str, '%a, %d %b %Y %H:%M:%S')
                    server_time = datetime.datetime.fromtimestamp(file_mtime)
                    
                    if ims_time >= server_time:
                        # File not modified
                        response = create_http_response(
                            304, "Not Modified",
                            {'Last-Modified': file_mtime_http, 'Connection': headers.get('Connection', 'close')},
                        )
                        client_socket.sendall(response)
                        log_request(client_addr, filename, 304, method)
                        
                        # Close connection if not keep-alive
                        if headers.get('Connection', 'close').lower() == 'close':
                            break
                        continue
                except ValueError:
                    pass  # Invalid date format, proceed with normal response
            
            # Read file content
            try:
                with open(filepath, 'rb') as f:
                    file_content = f.read()
            except IOError:
                response = create_http_response(
                    500, "Internal Server Error",
                    {'Content-Type': 'text/html', 'Connection': 'close'},
                    "<html><body><h1>500 Internal Server Error</h1><p>Error reading file</p></body></html>"
                )
                client_socket.sendall(response)
                log_request(client_addr, filename, 500, method)
                continue
            
            # Determine content type
            mime_type = get_mime_type(filepath)
            
            # Build response headers
            response_headers = {
                'Content-Type': mime_type,
                'Content-Length': len(file_content),
                'Last-Modified': file_mtime_http,
                'Connection': headers.get('Connection', 'close')
            }
            
            # Create and send response
            response = create_http_response(200, "OK", response_headers, file_content)
            client_socket.sendall(response)
            log_request(client_addr, filename, 200, method)
            
            # Close connection if not keep-alive
            if headers.get('Connection', 'close').lower() == 'close':
                break
                
    except Exception as e:
        print(f"[-] Error handling client {client_addr}: {e}")
    finally:
        client_socket.close()
        print(f"[-] Connection closed: {client_addr}")


def start_server(host=HOST, port=PORT):
    """Start the multi-threaded web server."""
    # Create www directory if it doesn't exist
    if not os.path.exists(ROOT_DIR):
        os.makedirs(ROOT_DIR)
        print(f"[+] Created web root directory: {ROOT_DIR}")
        
        # Create a sample index.html
        sample_html = """<!DOCTYPE html>
<html>
<head>
    <title>COMP 2322 Web Server</title>
</head>
<body>
    <h1>Welcome to COMP 2322 Web Server</h1>
    <p>This is a sample page served by the multi-threaded web server.</p>
</body>
</html>"""
        with open(os.path.join(ROOT_DIR, 'index.html'), 'w') as f:
            f.write(sample_html)
        print(f"[+] Created sample index.html")
    
    # Create log file if it doesn't exist
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'w') as f:
            f.write("# Web Server Log\n")
    
    # Create server socket
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        server_socket.bind((host, port))
        server_socket.listen(5)
        print(f"[+] Multi-threaded Web Server started on {host}:{port}")
        print(f"[+] Serving files from: {ROOT_DIR}")
        print(f"[+] Log file: {LOG_FILE}")
        print(f"[+] Press Ctrl+C to stop the server")
        
        # Initialize log file with server start
        with open(LOG_FILE, 'a') as f:
            f.write(f"\n[{datetime.datetime.now()}] Server started on {host}:{port}\n")
        
        while True:
            # Accept incoming connections
            client_socket, client_addr = server_socket.accept()
            print(f"[+] Accepted connection from {client_addr}")
            
            # Create a new thread to handle the client
            client_thread = threading.Thread(
                target=handle_client,
                args=(client_socket, client_addr)
            )
            client_thread.daemon = True
            client_thread.start()
            
    except KeyboardInterrupt:
        print("\n[!] Server shutting down...")
    except Exception as e:
        print(f"[-] Server error: {e}")
    finally:
        server_socket.close()
        print("[+] Server stopped")


if __name__ == '__main__':
    start_server()
