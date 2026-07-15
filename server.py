import socket
import cv2
import json
import os
import urllib.parse
import urllib.request
import re
import numpy as np
import yt_dlp
import threading
from http.server import SimpleHTTPRequestHandler
from socketserver import TCPServer

ASCII_CHARS = [" ", ".", ",", "-", "~", ":", ";", "=", "!", "*", "+", "$", "#", "%", "@"]
current_video_links = {}
HTTP_PORT = 8080

# Menyimpan konteks URL YouTube aktif untuk thread HTTP pelayan web
active_stream_context = {"target_url": None}

class LiveStreamHandler(SimpleHTTPRequestHandler):
    """Pelayan HTTP dinamik yang menyalurkan strim langsung secara real-time"""
    def do_GET(self):
        # Menggunakan laluan .bin untuk menipu engine internal VLC XP supaya tidak mengesan pautan YouTube
        if self.path.startswith("/live_stream.bin"):
            url = active_stream_context["target_url"]
            if not url:
                self.send_error(404, "No active video stream context set.")
                return
                
            print(f"[LIVE PIPELINE] Windows XP connected! Piping stream via binary passthrough...")
            
            ydl_opts = {'format': 'best[ext=mp4]/best', 'quiet': True}
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                try:
                    info = ydl.extract_info(url, download=False)
                    direct_url = info['url']
                except Exception as e:
                    self.send_error(500, f"Extraction failed: {e}")
                    return

            self.send_response(200)
            self.send_header('Content-Type', 'video/mp4') # Tetap hantar MIME type mp4 asli
            self.end_headers()

            req = urllib.request.Request(direct_url, headers={'User-Agent': 'Mozilla/5.0'})
            try:
                with urllib.request.urlopen(req) as stream_response:
                    while True:
                        chunk = stream_response.read(64 * 1024) # Baca 64KB chunk
                        if not chunk:
                            break
                        self.wfile.write(chunk) # Hantar chunk terus ke soket rangkaian
            except Exception as e:
                print(f"[LIVE PIPELINE] Stream disconnected or ended: {e}")
            return
            
        return SimpleHTTPRequestHandler.do_GET(self)

    def log_message(self, format, *args):
        pass

def start_http_server():
    TCPServer.allow_reuse_address = True
    try:
        httpd = TCPServer(("0.0.0.0", HTTP_PORT), LiveStreamHandler)
        print(f"[HTTP SERVER] Instant Live Stream Pipeline active on port {HTTP_PORT}...")
        httpd.serve_forever()
    except Exception as e:
        print(f"[HTTP SERVER] Error: {e}")

def frame_to_ascii(frame, width=76):
    h, w = frame.shape[:2]
    height = int(width * (h / w) * 0.55)
    small_frame = cv2.resize(frame, (width, height))
    gray = cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY)
    pixels = gray.flatten()
    ascii_str = "".join([ASCII_CHARS[(int(pixel) * 14) // 255] for pixel in pixels])
    return ascii_str, width, height

def download_and_dual_process_image(query):
    try:
        token_url = f"https://duckduckgo.com/?q={urllib.parse.quote(query)}"
        req_token = urllib.request.Request(token_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req_token) as res_token:
            html = res_token.read().decode('utf-8', errors='ignore')
            
        vqd_match = re.search(r"vqd=['\"]([^'\"]+)", html)
        if not vqd_match: vqd_match = re.search(r'vqd=([^&]+)', html)
        if not vqd_match: return "text", "SERVER IMAGE ERROR: Token VQD gagal."
            
        vqd = vqd_match.group(1)
        data_url = f"https://duckduckgo.com/i.js?q={urllib.parse.quote(query)}&vqd={vqd}&f=,,,"
        req_data = urllib.request.Request(data_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req_data) as res_data:
            json_response = json.loads(res_data.read().decode('utf-8'))
            
        results = json_response.get("results", [])
        if not results: return "text", f"NO IMAGE ENTRIES: Tiada gambar untuk '{query}'."
            
        raw_img_url = results[0].get("image")
        proxy_url = f"https://wsrv.nl/?url={urllib.parse.quote(raw_img_url)}&output=jpg"
        
        img_req = urllib.request.Request(proxy_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(img_req, timeout=8) as img_res:
            img_array = np.asarray(bytearray(img_res.read()), dtype=np.uint8)
            img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
            
        if img is None: return "text", "IO ERROR: Failed to decode matrix."
            
        cache_filename = "web_cache.jpg"
        cv2.imwrite(cache_filename, img)
        
        ascii_str, w, h = frame_to_ascii(img, width=76)
        return "dual_image", {"ascii": ascii_str, "w": w, "h": h, "path": cache_filename}
    except Exception as e:
        return "text", f"SERVER IMAGE ERROR: {str(e)}"

def search_wikipedia(query):
    try:
        search_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&format=json"
        req = urllib.request.Request(search_url, headers={'User-Agent': 'MoyenTerminalBrowser/1.0'})
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
        search_results = data.get("query", {}).get("search", [])
        if not search_results: return f"NO RESULTS: No database entries found for '{query}'."
        page_title = search_results[0]["title"]
        content_url = f"https://en.wikipedia.org/w/api.php?action=query&prop=extracts&exintro&explaintext&titles={urllib.parse.quote(page_title)}&format=json"
        req_content = urllib.request.Request(content_url, headers={'User-Agent': 'MoyenTerminalBrowser/1.0'})
        with urllib.request.urlopen(req_content) as response_content:
            content_data = json.loads(response_content.read().decode())
        pages = content_data.get("query", {}).get("pages", {})
        page_id = list(pages.keys())[0]
        extract = pages[page_id].get("extract", "Error: Unable to parse document slice.")
        return f"=== KNOWLEDGE BASE: {page_title.upper()} ===\n\n{extract}"
    except Exception as e: return f"SERVER ERROR: Wikipedia API failed -> {str(e)}"

def search_youtube_with_ydl(query_or_url):
    global current_video_links
    current_video_links.clear()
    query = query_or_url[8:] if query_or_url.lower().startswith("youtube ") else query_or_url
    ydl_opts = {'extract_flat': True, 'skip_download': True, 'quiet': True, 'noplaylist': True}
    try:
        search_target = f"ytsearch5:{query}"
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            result = ydl.extract_info(search_target, download=False)
        if 'entries' not in result or not result['entries']: return f"NO VIDEO ENTRIES: No streams matched query '{query}'."
        output_lines = ["=== MOYEN VIDEO STREAM LAYOUT ===", ""]
        index = 1
        for entry in result['entries']:
            title = entry.get('title')
            video_id = entry.get('id')
            if title and video_id:
                full_href = f"https://www.youtube.com/watch?v={video_id}"
                current_video_links[str(index)] = full_href
                output_lines.append(f"[{index}] {title}")
                output_lines.append(f"    Target: {full_href}")
                output_lines.append("-" * 40)
                index += 1
        return "\n".join(output_lines)
    except Exception as e: return f"SERVER ERROR: YouTube indexing pipeline crashed -> {str(e)}"

def handle_client(client_socket, server_ip):
    global current_video_links
    print("[LOG] Remote legacy terminal established socket connection.")
    try:
        while True:
            data = client_socket.recv(1024).decode('utf-8').strip()
            if not data: break
            print(f"[REQUEST] Client Command Input: '{data}'")
            
            if data in current_video_links:
                target_video = current_video_links[data]
                active_stream_context["target_url"] = target_video
                
                # Menggunakan route penyamaran .bin untuk passthrough
                instant_http_url = f"http://{server_ip}:{HTTP_PORT}/live_stream.bin"
                print(f"[STREAM] Instant Live Link Created -> {instant_http_url}")
                
                payload = {"type": "native_video", "path": instant_http_url}
                client_socket.sendall((json.dumps(payload) + "\n").encode('utf-8'))
                
            elif data.lower().endswith(('.mp4', '.avi', '.jpg', '.png', '.jpeg')):
                _, ext = os.path.splitext(data.lower())
                if ext in ['.jpg', '.png', '.jpeg']:
                    if os.path.exists(data):
                        img = cv2.imread(data)
                        ascii_str, w, h = frame_to_ascii(img, width=76)
                        http_img_url = f"http://{server_ip}:{HTTP_PORT}/{data}"
                        payload = {"type": "dual_image", "ascii": ascii_str, "w": w, "h": h, "path": http_img_url}
                    else: payload = {"type": "text", "data": "Fail tidak dijumpai."}
                else:
                    if os.path.exists(data):
                        http_vid_url = f"http://{server_ip}:{HTTP_PORT}/{data}"
                        payload = {"type": "native_video", "path": http_vid_url}
                    else: payload = {"type": "text", "data": "Fail tidak dijumpai."}
                client_socket.sendall((json.dumps(payload) + "\n").encode('utf-8'))

            elif data.lower().startswith("image "):
                query = data[6:]
                dtype, res_data = download_and_dual_process_image(query)
                if dtype == "dual_image":
                    http_img_url = f"http://{server_ip}:{HTTP_PORT}/{res_data['path']}"
                    payload = {"type": "dual_image", "ascii": res_data["ascii"], "w": res_data["w"], "h": res_data["h"], "path": http_img_url}
                else:
                    payload = {"type": "text", "data": res_data}
                client_socket.sendall((json.dumps(payload) + "\n").encode('utf-8'))

            elif data.lower().startswith("youtube ") or "youtube.com" in data or "youtu.be" in data:
                res_text = search_youtube_with_ydl(data)
                payload = {"type": "text", "data": res_text}
                client_socket.sendall((json.dumps(payload) + "\n").encode('utf-8'))

            else:
                query = data[7:] if data.lower().startswith("search ") else data
                result_text = search_wikipedia(query)
                payload = {"type": "text", "data": result_text}
                client_socket.sendall((json.dumps(payload) + "\n").encode('utf-8'))
                    
    except ConnectionResetError: print("[LOG] Connection dropped.")
    finally: client_socket.close()

def main():
    http_thread = threading.Thread(target=start_http_server)
    http_thread.daemon = True
    http_thread.start()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("0.0.0.0", 9999))
    server.listen(5)
    print("=========================================================")
    print(" MOYEN TERMINAL CORE SERVER ENGINE v3.0 STATUS: OPERATIONAL")
    print(" Listening on all interfaces (0.0.0.0) at Port 9999...   ")
    print("=========================================================")
    while True:
        client_sock, addr = server.accept()
        server_hosted_ip = client_sock.getsockname()[0]
        if server_hosted_ip == "127.0.0.1" or server_hosted_ip == "0.0.0.0":
            server_hosted_ip = socket.gethostbyname(socket.gethostname())
        
        client_thread = threading.Thread(target=handle_client, args=(client_sock, server_hosted_ip))
        client_thread.start()

if __name__ == "__main__": main()