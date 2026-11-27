import subprocess
import re
import sys
import time
import os
import threading

def consume_stream(stream):
    try:
        for _ in stream:
            pass
    except Exception:
        pass

def start_dev():
    print("=== KHOI DONG HE THONG THONG MINH (ALL-IN-ONE) ===")
    
    # 1. Start Flask backend (direct to terminal so it doesn't block and logs are visible)
    print("[1/4] Dang khoi dong Flask Backend...")
    flask_proc = subprocess.Popen(
        [sys.executable, "backend_flask/app.py"],
        stdout=None,
        stderr=None
    )
    
    # 2. Start Flask SSH Tunnel
    print("[2/4] Dang mo tunnel cho Flask (Port 5000)...")
    flask_tunnel_proc = subprocess.Popen(
        ["ssh", "-o", "StrictHostKeyChecking=no", "-R", "80:127.0.0.1:5000", "nokey@localhost.run"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )
    
    flask_domain = None
    start_time = time.time()
    while time.time() - start_time < 15:
        line = flask_tunnel_proc.stdout.readline()
        if not line:
            break
        match = re.search(r"(\w+\.lhr\.life)", line)
        if match:
            flask_domain = match.group(1)
            break
            
    if not flask_domain:
        print("[Loi] Khong lay duoc domain Flask tu localhost.run!")
        flask_proc.terminate()
        flask_tunnel_proc.terminate()
        return
        
    flask_url = f"https://{flask_domain}"
    print(f"-> FLASK TUNNEL THANH CONG: {flask_url}")
    print(f"*** HAY NHAP LINK NAY VAO O 'CAU HINH SERVER' TREN DIEN THOAI: {flask_url} ***\n")
    
    # Consume remaining output of Flask tunnel to prevent blocking
    threading.Thread(target=consume_stream, args=(flask_tunnel_proc.stdout,), daemon=True).start()
    threading.Thread(target=consume_stream, args=(flask_tunnel_proc.stderr,), daemon=True).start()
    
    # 3. Start Metro SSH Tunnel
    print("[3/4] Dang mo tunnel cho Metro Bundler (Port 8081)...")
    metro_tunnel_proc = subprocess.Popen(
        ["ssh", "-o", "StrictHostKeyChecking=no", "-R", "80:127.0.0.1:8081", "nokey@localhost.run"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )
    
    metro_domain = None
    start_time = time.time()
    while time.time() - start_time < 15:
        line = metro_tunnel_proc.stdout.readline()
        if not line:
            break
        match = re.search(r"(\w+\.lhr\.life)", line)
        if match:
            metro_domain = match.group(1)
            break
            
    if not metro_domain:
        print("[Loi] Khong lay duoc domain Metro tu localhost.run!")
        flask_proc.terminate()
        flask_tunnel_proc.terminate()
        metro_tunnel_proc.terminate()
        return
        
    metro_url = f"https://{metro_domain}"
    print(f"-> METRO TUNNEL THANH CONG: {metro_url}")
    
    # Consume remaining output of Metro tunnel to prevent blocking
    threading.Thread(target=consume_stream, args=(metro_tunnel_proc.stdout,), daemon=True).start()
    threading.Thread(target=consume_stream, args=(metro_tunnel_proc.stderr,), daemon=True).start()
    
    # 4. Start Expo CLI
    print("[4/4] Dang khoi dong Expo Metro Bundler...")
    env = os.environ.copy()
    env["EXPO_PACKAGER_PROXY_URL"] = metro_url
    
    print("\n==================================================")
    print("QUET MA QR BEN DUOI BANG CAMERA DIEN THOAI DE VAO APP:")
    print("==================================================\n")
    
    try:
        # Run expo start in the mobile_app directory
        subprocess.run(
            ["npx", "expo", "start"],
            cwd="mobile_app",
            env=env,
            shell=True
        )
    except KeyboardInterrupt:
        print("\nDang tat cac dich vu...")
    finally:
        flask_proc.terminate()
        flask_tunnel_proc.terminate()
        metro_tunnel_proc.terminate()
        print("Da tat toan bo dich vu.")

if __name__ == "__main__":
    start_dev()

