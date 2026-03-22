# Akshaya AKkugari, Medha Mittal, Keosha Chhajed 
# CSE 461: Lab 3
# Implemented a HTTP Proxy
import socket
import threading
import sys
import select
import datetime

PORT = int(sys.argv[1])

"""
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("", PORT))
    sock.listen()
"""

# one browser connection that comes as a tcp 
# choose the reuqest type and call that method 
def handle_client(client_socket):
    while True:
        # get the client's request, stopping once full header is received
        # or no data sent
        request = b""
        while b"\r\n\r\n" not in request and b"\n\n" not in request:
            next_piece = client_socket.recv(4096)
            if not next_piece:
                break
            request += next_piece
        # if request is empty, break
        if len(request) == 0:
            client_socket.close()
            break
        # split header and body
        if b"\r\n\r\n" in request:
            header_body_split = request.split(b"\r\n\r\n", 1)
        else:
            header_body_split = request.split(b"\n\n", 1)
        header = header_body_split[0]
        # might not have body
        body = b""
        if len(header_body_split) > 1:
            body = header_body_split[1]
        # ensure full body message has been received
        # by checking content-length header
        # first, make sure we ony have \n splits
        header = header.replace(b'\r\n', b'\n')
        content_length = 0
        for line in header.split(b"\n"):
            if line.lower().startswith(b"content-length:"):
                content_length = int(line.split(b":", 1)[1].strip())
                break
        # continue reading from client if full body message hasn't been received
        while len(body) < content_length:
            next_piece = client_socket.recv(4096)
            if not next_piece:
                break
            body += next_piece
        # parse header into compoenents and if we can't parse close socket and return
        parsed = parse_header(header)
        if parsed is None:
            client_socket.close()
            return
        method_call, path, http_version, headers, host_index = parsed
        detail = " - >>> " + method_call.decode() + " " + path.decode()
        # find port if it exists, else default to 80 for http:// or 443 for https://
        port = parse_port(host_index, path, headers)
        # handle both types independently through methods
        if method_call == b"CONNECT":
            handle_connect(client_socket, path, http_version, headers, host_index, port, body, detail)
            break
        else:
            handle_http(client_socket, method_call, path, http_version, headers, host_index, port, body, detail)
    client_socket.close()


# parse the header to get the method type, path, and http version
# from the initial line and also the header lines if there are any
def parse_header(header):
    # split to get all header lines
    headers = header.split(b'\n')
    # get first line for method, path, version
    line_one = headers[0].split()
    if len(line_one) < 3:
        return None
    method_call = line_one[0]
    path = line_one[1]
    http_version = line_one[2]
    # remove first line from header, beacuse already parsed
    headers = headers[1:]
    # get the host, stopping once found 
    host_index = -1
    for i, header in enumerate(headers):
        header_split = header.split()
        if len(header_split) == 0:
            continue
        if header_split[0].lower() == b"host:":
            host_index = i
            break
    return method_call, path, http_version, headers, host_index


# parse the port from the host, then the path if not found in host,
# and then finally default to 80 or 443 if not found in either
def parse_port(host_index, path, headers):
    # if the host header wasn't there, return the default ports
    if host_index == -1:
        if path.decode().startswith("http://"):
            return 80
        return 443
    # get the host using the host_index and headers
    host_line = headers[host_index]
    parts = host_line.split(b":", 1)
    host_value = parts[1].strip()
    host = host_line.split(b": ", 1)[1].strip()
    # check if the host contains a port and if it does, return that port number
    if b":" in host:
        host_name, port = host.split(b":", 1)
        port = port.split(b":", 1)[0]
        if port != b"":
            return int(port)
    # if port not found in host, check the path for the host
    path_decoded = path.decode()
    # the path starts with http://
    if path_decoded.startswith("http://"):
        # try to find the port in the part right after http://
        smaller_path = path_decoded[len("http://"):]
        if ":" in smaller_path:
            host_name, port = smaller_path.split(":", 1)
            port = port.split(":", 1)[0]
            if port != "":
                return int(port)
        # if the path didn't contain a host, default to 80
        else:
            return 80
    # the path starts with https://
    else:
        # try to find the port in the part right after https://
        smaller_path = path_decoded[len("https://"):]
        if ":" in smaller_path:
            host_name, port = smaller_path.split(":", 1)
            port = port.split(":", 1)[0]
            if port != "":
                return int(port)
        # if the path didn't contain a host, default to 443
        else:
            return 443
    

# helper method to make changes to header: make to lower http version, close connection and close proxy connection
# makes sure we only send one request at a time
def request(headers):
    new_headers = []
    found = False
    for header in headers:
        header_decoded = header.decode()
        # set the connection and proxy-connection to close 
        if header_decoded.lower().startswith("connection:"):
            header = b"Connection: close"
            found = True
        elif header_decoded.lower().startswith("proxy-connection:"):
            header = b"Proxy-Connection: close"
        new_headers.append(header)
    # ensure connection close header added even if it didnt exist in request header
    if not found:
        new_headers.append(b"Connection: close")
    return b"\r\n".join(new_headers)
        

# handles GET, HEAD, POST requests
def handle_http(client_socket, method_call, path, http_version, headers, host_index, port, body, detail):
    # print out the request
    time_cur = datetime.datetime.now()
    print(time_cur.day, time_cur.strftime("%B"), time_cur.strftime("%H:%M:%S"), detail)
    # get the host (without the port number)
    host_line = headers[host_index]
    host = host_line.split(b": ", 1)[1].strip()
    if b":" in host:
        host = host.split(b":")[0]
    host = host.decode()
    # make a TCP connection with the server
    try:
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.connect((host, port))
    except Exception as e:
        return
    # get relative path for forwarding the request to server
    path_decoded = path.decode()
    # remove http:// and https:// 
    if path_decoded.startswith("http://"):
        path_decoded = path_decoded[7:]
    elif path_decoded.startswith("https://"):
        path_decoded = path_decoded[8:]
    split_index = path_decoded.find("/")
    if split_index != -1:
        path_decoded = path_decoded[split_index:]
    else:
        path_decoded = "/"
    path = path_decoded.encode()
    # build the request to the server and send it
    headers_parse = request(headers)
    new_version = "HTTP/1.0" 
    initial_line = method_call + b" " + path + b" " + new_version.encode()
    req_to_send = initial_line + b"\r\n" + headers_parse + b"\r\n\r\n" + body
    server_socket.sendall(req_to_send)
    # server -> proxy -> browser (send the response from the server back to the client)
    try:
        while True:
            data = server_socket.recv(4096)
            if len(data) == 0:
                break
            client_socket.sendall(data)
    except (ConnectionResetError, BrokenPipeError, OSError):
        pass
    finally:
        server_socket.close()
        

# handles the CONNECT requests
def handle_connect(client_socket, path, http_version, headers, host_index, port, body, detail):
    # print out the request
    time_cur = datetime.datetime.now()
    print(time_cur.day, time_cur.strftime("%B"), time_cur.strftime("%H:%M:%S"), detail)
    # make a TCP connection to the destination server using the parsed host and port, and then
    # respond to the client with either a success message (HTTP 200 OK) if the connection
    # is established or an error message (HTTP 502 Bad Gateway) if the connection fails
    try:
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # get the host (without the port number)
        # first check if it exists in the headers, otherwise get from the path
        if host_index != -1:
            host_line = headers[host_index]
            host = host_line.split(b": ", 1)[1].strip()
            if b":" in host:
                host = host.split(b":")[0]
            host = host.decode()
        else:
            host = path.decode().split(":")[0]
        server_socket.connect((host, port))
        # it works!!
        client_socket.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
    except Exception as e:
        client_socket.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
        if server_socket:
            server_socket.close()
        return

    # start tunneling by forwarding bytes between the client and server without buffering
    try:
        while True: 
            # keep connection alive while client or server still sending data
            sockets, _, _ = select.select([client_socket, server_socket], [], [])
            for chosen_socket in sockets:
                data = chosen_socket.recv(4096)
                if not data:
                    server_socket.close()
                    return
                if chosen_socket == client_socket:
                    server_socket.sendall(data)
                else:
                    client_socket.sendall(data)
    except (ConnectionResetError, BrokenPipeError, OSError):
        pass
    finally:
        server_socket.close()

    
    
if __name__ == "__main__":
    # connect TO REAL client sending get/connect/etc. handle by establishing
    # the proxy server socket
    proxy_server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    proxy_server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    proxy_server_socket.bind(('127.0.0.1', PORT))
    proxy_server_socket.listen()
    # handle multithreading logic
    try:
        while True:
            conn, addr = proxy_server_socket.accept()
            thread = threading.Thread(target=handle_client, args=(conn,), daemon=True).start()
    # Ctrl-C keen exit
    except KeyboardInterrupt:
        print("Shutting down...")
    finally:
        proxy_server_socket.close()
        
