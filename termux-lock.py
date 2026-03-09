#!/usr/bin/env python3
import os
import json
import base64
import time
import getpass
import signal
import subprocess
import shutil
from pathlib import Path

signal.signal(signal.SIGINT, lambda x,y: None)

HOME = str(Path.home())
LOCK_FILE = os.path.join(HOME, ".local/bin/termux_lock/.lock_data.enc")

from rich.console import Console
from rich.panel import Panel
from rich.align import Align

console = Console()

BANNER = """
██╗      ██████╗  ██████╗██╗  ██╗
██║     ██╔═══██╗██╔════╝██║ ██╔╝
██║     ██║   ██║██║     █████╔╝ 
██║     ██║   ██║██║     ██╔═██╗ 
███████╗╚██████╔╝╚██████╗██║  ██╗
╚══════╝ ╚═════╝  ╚═════╝╚═╝  ╚═╝
"""

def show_ui(data):
    os.system("clear")
    console.print(Align.center(f"[bold red]{BANNER}"))
    console.print(Align.center(
        Panel.fit(
            f"[bold cyan]______[/bold cyan][bold red]TERMUX-LOCK[/bold red][bold cyan]______[/bold cyan]\n[bold blue]User: __[/bold blue][bold green]{data['username']}[/bold green][bold blue]__[/bold blue]",
            border_style="bold yellow"
        )
    ))
    console.rule(style="bold blue")

def decrypt():
    with open(LOCK_FILE, "rb") as f:
        return json.loads(base64.b64decode(f.read()))

def encrypt_save(data):
    with open(LOCK_FILE, "wb") as f:
        f.write(base64.b64encode(json.dumps(data).encode()))

def recover_attempt(data):
    now = time.time()
    if data["attempts"] < 5:
        if now - data["last_fail"] >= 300 and data["recover_flag"] == 0:
            data["attempts"] += 1
            data["recover_flag"] = 1
            encrypt_save(data)
    return data
#______Fingerprint 

def fingerprint_auth():
    try:
        result = subprocess.run(
            ["termux-fingerprint"],
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            return False

        data = json.loads(result.stdout)

        if data.get("auth_result") == "AUTH_RESULT_SUCCESS":
            return True
        else:
            return False

    except Exception:
        return False


def is_biometric_available():
    # শুধু command আছে কিনা check করবে
    return shutil.which("termux-fingerprint") is not None




def main():
    if not os.path.exists(LOCK_FILE):
        return

    while True:
    
        data = decrypt()
        data = recover_attempt(data)
  
        show_ui(data)
        console.print(Align.center(f"[bold yellow]Attempts Left: {data['attempts']}[/bold yellow]\n"))
      
        if data["attempts"] <= 0:
            console.print(Align.center("[bold red]Locked. Wait 5 minutes for recovery.[/bold red]"))
            time.sleep(3)
            os.system("cmatrix -L -u 2")
            continue
# ----------SMART BIOMETRIC + PASSWORD----------
        used_biometric = False
        
        if is_biometric_available():
            console.print(Align.center("[bold cyan]Biometric Detected! Scan Fingerprint...[/bold cyan]"))
            time.sleep(0.5)
            used_biometric = True
        
            if fingerprint_auth():
                data["attempts"] = 5
                data["recover_flag"] = 0
                encrypt_save(data)
                console.print(Align.center("[bold green]Fingerprint Verified! Access Granted![/bold green]"))
                time.sleep(1)
                break
            else:
                console.print(Align.center("[bold yellow]Fingerprint Failed / Cancelled.[/bold yellow]"))
                time.sleep(1)
        
        # Fallback to password (if biometric unavailable or failed)
        console.print("[bold cyan]Enter Password:[/bold cyan] ", end="")
        pw = getpass.getpass("")  
          
        
        
 #________   
        if pw == data["password"]:
            data["attempts"] = 5
            data["recover_flag"] = 0
            encrypt_save(data)
            console.print("[bold green]Access Granted![/bold green]")
            time.sleep(1)
            break
    
        else:
            # Wrong password handling
            data["attempts"] = max(0, data["attempts"] - 1)
            data["last_fail"] = time.time()
            data["recover_flag"] = 0
            encrypt_save(data)
    
            console.print("[bold red]Wrong Password![/bold red]")
            time.sleep(.5)

if __name__ == "__main__":
    main()