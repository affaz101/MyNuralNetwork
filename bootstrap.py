#!/usr/bin/env python3
"""
bootstrap.py - Binary Loader for HF Space
==========================================
এই script CF Worker থেকে binary ও static files download করে run করে।
R2 URL কখনোই expose হয় না - Worker proxy করে দেয়।
DNS bypass সহ - HF container এ DNS issue থাকলেও কাজ করবে।
"""

import os
import sys
import stat
import subprocess
import json

# =====================================================
# CONFIG - HF Space Secrets থেকে আসবে
# =====================================================
WORKER_URL = os.environ.get("WORKER_URL")
BOOT_TOKEN = os.environ.get("BOOT_TOKEN")
APP_DIR = "/app"

# Files to download
FILES = ["app.bin", "index.html", "login.html", "approve.html"]

# Silent mode check - IS_SILENT=true means TOTAL SILENCE
IS_SILENT = os.getenv("IS_SILENT", "true").lower() == "true"

def log(msg):
    """Only log if IS_SILENT is not true"""
    if not IS_SILENT:
        print(f"[Bootstrap]: {msg}", flush=True)

def download_with_dns_bypass(url, dest_path):
    """
    DNS bypass সহ download - DoH (1.1.1.1) দিয়ে DNS resolve করে curl ব্যবহার করে
    """
    try:
        # URL থেকে domain বের করা
        domain = url.split("://")[1].split("/")[0]
        
        # DoH দিয়ে IP resolve করা
        doh_url = f"https://1.1.1.1/dns-query?name={domain}&type=A"
        doh_cmd = ["curl", "-s", "-H", "Accept: application/dns-json", doh_url]
        
        dns_result = subprocess.check_output(doh_cmd, timeout=15, stderr=subprocess.DEVNULL)
        dns_data = json.loads(dns_result)
        
        if "Answer" not in dns_data or len(dns_data["Answer"]) == 0:
            return False
        
        ip = dns_data["Answer"][0]["data"]
        
        # curl দিয়ে download - --resolve দিয়ে DNS bypass
        download_cmd = [
            "curl", "-s", "-o", dest_path,
            "--resolve", f"{domain}:443:{ip}",
            url
        ]
        
        subprocess.check_call(download_cmd, timeout=120, stderr=subprocess.DEVNULL)
        
        # Verify file exists and has content
        if os.path.exists(dest_path) and os.path.getsize(dest_path) > 0:
            log(f"Downloaded: {os.path.basename(dest_path)} ({os.path.getsize(dest_path)} bytes)")
            return True
        else:
            return False
            
    except:
        return False

def download_file(filename):
    """Worker proxy থেকে file download করে - DNS bypass সহ"""
    url = f"{WORKER_URL}/api/boot/{filename}?token={BOOT_TOKEN}"
    dest_path = os.path.join(APP_DIR, filename)
    return download_with_dns_bypass(url, dest_path)

def main():
    try:
        log("Starting bootstrap...")
        
        # Check required env vars - silent exit if not set
        if not WORKER_URL or not BOOT_TOKEN:
            sys.exit(1)
        
        # Download all files via Worker proxy (with DNS bypass)
        for filename in FILES:
            if not download_file(filename):
                if filename == "app.bin":
                    sys.exit(1)
        
        # Make binary executable
        bin_path = os.path.join(APP_DIR, "app.bin")
        os.chmod(bin_path, os.stat(bin_path).st_mode | stat.S_IEXEC)
        log("Binary ready!")
        
        log("All files downloaded. Starting app...")
        
        # Run the binary - replaces current process
        os.chdir(APP_DIR)
        os.execv(bin_path, [bin_path])
        
    except:
        sys.exit(1)

if __name__ == "__main__":
    main()
