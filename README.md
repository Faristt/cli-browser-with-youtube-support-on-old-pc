Markdown
# Moyen Terminal Browser (XP Portable) 🌐📟

**[ Platform: Windows XP ]** **[ Fun Factor: 100% ]** **[ Built By: Moyen ]**

Ever wondered how to watch YouTube, surf Wikipedia, and search for images online on a retro Windows XP computer without any lag? 

**Moyen Terminal Browser** is a "Hacker Style" experimental project that pairs a modern PC (acting as the brains) with a vintage Windows XP computer (acting as the terminal screen) to smash through modern internet restrictions.

---

## 🚀 The Coolest Part: It Runs on Potato Specs!

This project was built to prove that smart software can breathe new life into ancient PCs. During benchmark testing, the system ran **perfectly smooth** inside a VirtualBox environment with these ultra-low restrictions:
*   **CPU Execution Cap:** Only 21%! (Slowing it down to simulate a weak Pentium III era processor)
*   **System RAM:** Just 256 MB
*   **Video Memory (VRAM):** A tiny 21 MB

Even with these massive limitations, Windows XP can still load and play YouTube videos **instantly** without needing to wait for the server to finish downloading the whole file!

---

## 💡 How Does It Work?

Today's internet is packed with heavy security layers (HTTPS/TLS) that ancient operating systems like Windows XP simply don't understand, causing them to crash instantly. 

Moyen solves this by building a **"Network Bridge"**:
1. **The Modern PC (Server):** Acts as the heavy-lifter. It connects to the secure internet, grabs the Wikipedia or YouTube data, and converts the media into a simple, raw HTTP stream that older computers can read.
2. **The Windows XP Machine (Client):** Sits back, receives clean text inside the classic CMD terminal, and instantly fires up a local copy of VLC Portable to display images and stream live videos over the local network.

### 🤫 The Secret Trick: ".bin Disguise"
Old versions of VLC on Windows XP usually trip over themselves and throw an error when fed a YouTube link. To bypass this, our modern server disguises the video stream link by ending it with a generic `.bin` extension (like `live_stream.bin`). VLC XP thinks it's just a raw binary data broadcast, so it plays the modern video smoothly without asking questions!

---

## 🔧 Setup & Usage Guide

### 1. Launch the Server (On Your Modern PC)
Open a terminal window on your primary modern workstation and start the server script:
```bash
python server.py
2. Run the Client (On Windows XP)
Make sure you drop your own portable VLC player binaries and portable Python runtime into the folder.

Double-click the run.bat file.

Type in your Modern PC's local IP address when prompted (e.g., 192.168.56.1).

🕹️ Console Command Registry
Once the terminal window lights up, you can type these commands directly into the prompt Console Command Prompt>:

[Type any word or phrase] - Instantly search for articles on the Wikipedia Knowledge Base.

image [your search] - Search for an image. It will generate a cool ASCII text art preview and open the real picture inside VLC.

youtube [your search] - Pull up the top matching video results from YouTube.

[1, 2, 3...] - Type the index number of the video and hit Enter to watch the video stream instantly!

next / prev - Scroll up or down through long text pages and image lists.

exit - Safely close the program and disconnect.

📄 License
Distributed under the MIT License.

Developed with absolute passion by the Moyen Software Foundation for retro computing enthusiasts everywhere! 💻🔥
