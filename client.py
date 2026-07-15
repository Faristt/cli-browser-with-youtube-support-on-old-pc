import socket
import json
import os
import sys

# Semak jenis OS untuk kawalan kursor CMD legacy
IS_WIN_XP = os.name == 'nt' and sys.getwindowsversion().major < 6

def safe_print(text_string):
    """
    Memaksa string ditukar ke format CP437 dengan mengabaikan 
    karakter unicode moden yang tidak disokong oleh Windows XP.
    """
    if IS_WIN_XP:
        try:
            safe_text = text_string.encode('cp437', 'ignore').decode('cp437')
            sys.stdout.write(safe_text)
        except Exception:
            sys.stdout.write(text_string.encode('ascii', 'ignore').decode('ascii'))
    else:
        sys.stdout.write(text_string)

def clear_and_reset_cursor():
    """Mengalihkan kursor ke atas kiri skrin mengikut keserasian OS"""
    if IS_WIN_XP:
        os.system('cls')
    else:
        sys.stdout.write("\033[H")

def build_browser_ui(current_url, content_lines, current_page=1, total_pages=1, status_msg="Ready"):
    width = 80
    output = []
    
    output.append("+" + "-" * (width - 2) + "+\n")
    output.append("| MOYEN TERMINAL BROWSER v1.0 [XP PORTABLE SUITE]                              |\n")
    output.append("+" + "-" * (width - 2) + "+\n")
    
    url_display = current_url[:65].ljust(65)
    output.append("| NAV: [ {0} ] |\n".format(url_display))
    output.append("+" + "-" * (width - 2) + "+\n")
    
    viewport_height = 20
    for i in range(viewport_height):
        if i < len(content_lines):
            line = content_lines[i].replace('\n', '').replace('\r', '')
            line_display = line[:76].ljust(76)
            output.append("| {0} |\n".format(line_display))
        else:
            output.append("| " + " " * 76 + " |\n")
            
    output.append("+" + "-" * (width - 2) + "+\n")
    nav_status = "PG: {0}/{1} | STATUS: {2}".format(current_page, total_pages, status_msg)
    status_display = nav_status[:74].ljust(74)
    output.append("| {0} |\n".format(status_display))
    output.append("+" + "-" * (width - 2) + "+\n")
    return "".join(output)

def main():
    os.system('cls')
    print("=========================================================")
    print(" MOYEN TERMINAL CLIENT PORTABLE CONFIGURATION (v3.4.0)")
    print("=========================================================")
    print("")
    
    server_ip = input("Enter Server IP Target (Press Enter for localhost): ").strip()
    if not server_ip:
        server_ip = "localhost"
        
    server_port = 9999
    print("\n[CONNECTING] Requesting handshake link to " + server_ip + ":" + str(server_port) + "...")
    
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((server_ip, server_port))
    except Exception as e:
        print("\nCRITICAL FAULT: Unable to link with server gateway -> " + str(e))
        return

    if not IS_WIN_XP: 
        sys.stdout.write("\033[?25l")
        sys.stdout.flush()

    os.system('cls')
    current_url = "Home (Blank)"
    
    raw_document_pool = [
        "",
        "  Welcome to the Moyen Professional CLI Terminal Browser!",
        "  -------------------------------------------------------",
        "  Running successfully inside Windows XP Portable Subsystem.",
        "",
        "  [DOCUMENTATION & CONTROLS]",
        "  - Search Info (Wikipedia) : Type anything (e.g., mechanical engineering)",
        "  - Query YouTube Lists     : Type 'youtube <keyword>' (e.g., youtube michaelmjd)",
        "  - Global Web Images       : Type 'image <keyword>' (e.g., image motor ex5)",
        "  - Select YouTube Index    : Type the number identifier (e.g., 1)",
        "  - View Local Files        : Type the target filename directly (e.g., video.mp4)",
        "",
        "  [NAVIGATION PANEL CONTROLS]",
        "  - Type 'next' to scroll down pages / images.",
        "  - Type 'prev' to scroll back up pages / images.",
        "  - Type 'exit' to cleanly close the program.",
        "",
    ]
    
    view_page = 1
    total_pages = 1
    viewport_size = 20
    
    try:
        while True:
            start_idx = (view_page - 1) * viewport_size
            end_idx = start_idx + viewport_size
            active_viewport_lines = raw_document_pool[start_idx:end_idx]
            
            clear_and_reset_cursor()
            
            ui_buffer = build_browser_ui(current_url, active_viewport_lines, view_page, total_pages, "Awaiting User Input...")
            safe_print(ui_buffer)
            sys.stdout.flush()
            
            if not IS_WIN_XP: sys.stdout.write("\033[?25h")
            user_in = input("\nConsole Command Prompt> ").strip()
            if not IS_WIN_XP: sys.stdout.write("\033[?25l")
            
            if not user_in: continue
            if user_in.lower() == 'exit': break
                
            if user_in.lower() == 'next':
                if view_page < total_pages: view_page += 1
                continue
            elif user_in.lower() == 'prev':
                if view_page > 1: view_page -= 1
                continue
            
            current_url = user_in
            clear_and_reset_cursor()
            
            loading_buffer = build_browser_ui(current_url, ["Processing request... Please wait."], 1, 1, "LOADING...")
            safe_print(loading_buffer)
            sys.stdout.flush()
            
            msg = user_in + "\n"
            client.sendall(msg.encode('utf-8'))
            
            response_buffer = ""
            while True:
                chunk = client.recv(4096).decode('utf-8')
                if not chunk: break
                response_buffer += chunk
                if "\n" in chunk: break
                
            if response_buffer:
                try:
                    payload = json.loads(response_buffer.strip())
                    
                    if payload["type"] == "dual_image":
                        ascii_img = payload["ascii"]
                        w, h = payload["w"], payload["h"]
                        http_img_path = payload["path"]
                        
                        raw_document_pool = [ascii_img[x:(x + w)] for x in range(0, len(ascii_img), w)]
                        view_page = 1
                        total_pages = max(1, (len(raw_document_pool) + viewport_size - 1) // viewport_size)
                        
                        # Membuka paparan grafik HTTP terus ke VLC Portable tempatan
                        portable_vlc_path = os.path.join(".", "vlc", "vlc.exe")
                        os.system('start /b "" "' + portable_vlc_path + '" "' + http_img_path + '"')
                    
                    elif payload["type"] == "native_video":
                        http_stream_url = payload["path"]
                        raw_document_pool = [
                            "SUCCESS: Remote Core successfully resolved streaming path!",
                            "Invoking embedded portable VLC Media Player pipeline...",
                            "",
                            "Please check your Windows XP desktop taskbar.",
                            "Streaming over localized pure HTTP broadcast network..."
                        ]
                        view_page = 1
                        total_pages = 1
                        
                        # Dapatkan absolute path fail vlc.exe tempatan
                        absolute_vlc_path = os.path.abspath(os.path.join(".", "vlc", "vlc.exe"))
                        
                        # Sintaks selamat untuk parser Windows XP CMD
                        vlc_cmd = 'start /b "" "{0}" "{1}"'.format(absolute_vlc_path, http_stream_url)
                        os.system(vlc_cmd)
                            
                    elif payload["type"] == "text":
                        raw_document_pool = payload["data"].split('\n')
                        view_page = 1
                        total_pages = max(1, (len(raw_document_pool) + viewport_size - 1) // viewport_size)
                        
                except Exception as e:
                    raw_document_pool = ["CLIENT ERROR: Unpacking failure -> " + str(e)]
                    view_page = 1
                    total_pages = 1
    finally:
        if not IS_WIN_XP: sys.stdout.write("\033[?25h\n")
        client.close()

if __name__ == "__main__":
    main()