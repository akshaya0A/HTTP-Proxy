# HTTP-Proxy
This project implements a **multi-threaded HTTP proxy server** that handles communication between web clients (browsers) and web servers using raw TCP sockets.
The proxy supports:
- Standard HTTP requests (GET, POST, etc.)
- HTTPS tunneling via the CONNECT method

The goal is to understand how web traffic flows, how HTTP works at a low level, and how proxies intercept and forward data.

---

## Features
- Multi-threaded proxy handling concurrent clients
- Supports both:
  - Non-CONNECT HTTP requests
  - CONNECT tunneling (HTTPS)
- Streams data (no full buffering of responses)
- Modifies HTTP headers for compatibility
- Handles real browser traffic (tested with Firefox)
- Graceful socket handling and connection closing

---

## ⚙️ How It Works

### Non-CONNECT Requests (HTTP)
1. Client sends HTTP request to proxy
2. Proxy:
   - Parses request line and headers
   - Extracts destination host
   - Modifies headers:
     - Converts HTTP/1.1 → HTTP/1.0
     - Replaces `Connection: keep-alive` → `Connection: close`
   - Forwards request to web server
3. Server responds
4. Proxy streams response back to client

---
### CONNECT Requests (HTTPS Tunneling)
1. Client sends `CONNECT host:port`
2. Proxy:
   - Opens TCP connection to target server
   - Sends `HTTP/1.0 200 OK` to client
3. Proxy enters tunnel mode:
   - Forwards all bytes client → server
   - Forwards all bytes server → client

## 🌍 Browser Setup

To use the proxy, configure your browser to route traffic through it.

### Firefox Setup
1. Open **Settings**
2. Search for **"proxy"**
3. Click **Settings** under *Network Settings*
4. Select **Manual proxy configuration**
5. Enter:
   - **HTTP Proxy:** `localhost`
   - **Port:** `<your_port>` (e.g., 1234)
6. Check:
   - ✅ "Use this proxy server for all protocols"
7. Click **OK**

---

### Verify It Works
- Open any website (e.g., `google.com`)
- Check your proxy terminal — you should see logs like: GET http://example.com/


---

### Disable Proxy (Important)
When you're done testing:
1. Go back to **Network Settings**
2. Select **No proxy**
3. Click **OK**

This restores normal internet access.
