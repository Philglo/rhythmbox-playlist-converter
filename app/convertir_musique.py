#!/usr/bin/env python3

import xml.etree.ElementTree as ET
import subprocess
import os
import threading
from urllib.parse import unquote
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

PLAYLIST_FILE = os.path.expanduser("~/.local/share/rhythmbox/playlists.xml")
SMB_BASE = "/run/user/1000/gvfs/smb-share:server=philippe.local,share=backup12to"

FORMATS = {
    "MP3": {"ext": "mp3", "codec": "libmp3lame", "bitrates": ["128k", "192k", "256k", "320k"]},
    "OGG": {"ext": "ogg", "codec": "libvorbis", "bitrates": ["128k", "192k", "256k", "320k"]},
    "FLAC": {"ext": "flac", "codec": "flac", "bitrates": []},
    "AAC": {"ext": "m4a", "codec": "aac", "bitrates": ["128k", "192k", "256k", "320k"]},
}

def get_playlists():
    tree = ET.parse(PLAYLIST_FILE)
    root = tree.getroot()
    playlists = {}
    for playlist in root.findall('playlist'):
        name = playlist.get('name')
        locations = [loc.text for loc in playlist.findall('location')]
        if locations:
            playlists[name] = locations
    return playlists

def convertir(playlist_name, locations, destination, format_name, bitrate, progress_var, status_label, btn_convertir):
    os.makedirs(destination, exist_ok=True)
    fmt = FORMATS[format_name]
    total = len(locations)
    for i, url in enumerate(locations):
        chemin = unquote(url)
        chemin_local = chemin.replace("smb://philippe.local/backup12to", SMB_BASE)
        nom = os.path.splitext(os.path.basename(chemin_local))[0] + "." + fmt["ext"]
        dest_fichier = os.path.join(destination, nom)
        status_label.config(text=f"Conversion : {nom}")
        
        cmd = ["ffmpeg", "-i", chemin_local, "-codec:a", fmt["codec"]]
        if bitrate and fmt["bitrates"]:
            cmd += ["-b:a", bitrate]
        cmd += [dest_fichier, "-y"]
        
        subprocess.run(cmd, capture_output=True)
        progress_var.set((i + 1) / total * 100)
    
    status_label.config(text="Terminé !")
    btn_convertir.config(state=tk.NORMAL)
    messagebox.showinfo("Terminé", f"{total} fichiers convertis dans :\n{destination}")

def choisir_dossier():
    dossier = filedialog.askdirectory()
    if dossier:
        destination_var.set(dossier)

def creer_dossier():
    nom = nouveau_dossier_var.get().strip()
    parent = destination_var.get().strip()
    if not nom:
        messagebox.showwarning("Attention", "Entrez un nom de dossier !")
        return
    if not parent:
        parent = os.path.expanduser("~")
    chemin = os.path.join(parent, nom)
    os.makedirs(chemin, exist_ok=True)
    destination_var.set(chemin)
    status_label.config(text=f"Dossier créé : {chemin}")

def on_format_change(event=None):
    fmt = format_var.get()
    if FORMATS[fmt]["bitrates"]:
        bitrate_menu.config(state="readonly")
        bitrate_var.set(FORMATS[fmt]["bitrates"][-1])
    else:
        bitrate_menu.config(state=tk.DISABLED)
        bitrate_var.set("Non applicable")

def lancer_conversion():
    playlist_name = playlist_var.get()
    destination = destination_var.get()
    format_name = format_var.get()
    bitrate = bitrate_var.get() if FORMATS[format_name]["bitrates"] else None
    
    if not playlist_name or not destination:
        messagebox.showwarning("Attention", "Choisissez une playlist et un dossier de destination !")
        return
    
    locations = playlists[playlist_name]
    btn_convertir.config(state=tk.DISABLED)
    progress_var.set(0)
    
    thread = threading.Thread(target=convertir, args=(
        playlist_name, locations, destination, format_name, bitrate,
        progress_var, status_label, btn_convertir
    ))
    thread.start()

# Interface
root = tk.Tk()
root.title("Convertisseur de playlists")
root.geometry("520x480")
root.resizable(False, False)

playlists = get_playlists()

# Playlist
tk.Label(root, text="Playlist :", font=("Arial", 11, "bold")).pack(pady=(15, 3))
playlist_var = tk.StringVar()
playlist_menu = ttk.Combobox(root, textvariable=playlist_var, values=list(playlists.keys()), width=50)
playlist_menu.pack()

# Format
tk.Label(root, text="Format de sortie :", font=("Arial", 11, "bold")).pack(pady=(12, 3))
format_var = tk.StringVar(value="MP3")
format_menu = ttk.Combobox(root, textvariable=format_var, values=list(FORMATS.keys()), width=20, state="readonly")
format_menu.pack()
format_menu.bind("<<ComboboxSelected>>", on_format_change)

# Bitrate
tk.Label(root, text="Taux de compression :", font=("Arial", 11, "bold")).pack(pady=(12, 3))
bitrate_var = tk.StringVar(value="320k")
bitrate_menu = ttk.Combobox(root, textvariable=bitrate_var, values=FORMATS["MP3"]["bitrates"], width=20, state="readonly")
bitrate_menu.pack()

# Destination
tk.Label(root, text="Dossier de destination :", font=("Arial", 11, "bold")).pack(pady=(12, 3))
destination_frame = tk.Frame(root)
destination_frame.pack()
destination_var = tk.StringVar()
tk.Entry(destination_frame, textvariable=destination_var, width=38).pack(side=tk.LEFT)
tk.Button(destination_frame, text="Parcourir", command=choisir_dossier).pack(side=tk.LEFT, padx=5)

# Créer un nouveau dossier
nouveau_frame = tk.Frame(root)
nouveau_frame.pack(pady=5)
tk.Label(nouveau_frame, text="Nouveau dossier :").pack(side=tk.LEFT)
nouveau_dossier_var = tk.StringVar()
tk.Entry(nouveau_frame, textvariable=nouveau_dossier_var, width=25).pack(side=tk.LEFT, padx=5)
tk.Button(nouveau_frame, text="Créer", command=creer_dossier).pack(side=tk.LEFT)

# Progression
tk.Label(root, text="Progression :", font=("Arial", 11, "bold")).pack(pady=(12, 3))
progress_var = tk.DoubleVar()
ttk.Progressbar(root, variable=progress_var, maximum=100, length=420).pack()

# Status
status_label = tk.Label(root, text="", font=("Arial", 9), wraplength=480)
status_label.pack(pady=5)

# Bouton
btn_convertir = tk.Button(root, text="🎵 Convertir", command=lancer_conversion,
                          font=("Arial", 12, "bold"), bg="#4CAF50", fg="white", padx=20, pady=8)
btn_convertir.pack(pady=10)

root.mainloop()
