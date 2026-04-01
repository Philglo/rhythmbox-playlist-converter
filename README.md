# Rhythmbox Playlist Converter

Un plugin Rhythmbox et une application standalone pour convertir des playlists en MP3, OGG, FLAC ou AAC et les copier sur un appareil externe.

## Fonctionnalités

- Conversion de playlists Rhythmbox en MP3, OGG, FLAC ou AAC
- Choix du taux de compression
- Choix du dossier de destination
- Création de nouveau dossier de destination
- Barre de progression
- Support des partages SMB (NAS, Mac, etc.)
- Plugin intégré à Rhythmbox
- Application standalone avec interface graphique

## Prérequis

- Rhythmbox
- ffmpeg
- Python 3
- python3-tk (pour l'application standalone)
```bash
sudo apt install rhythmbox ffmpeg python3-tk -y
```

## Installation du plugin Rhythmbox
```bash
mkdir -p ~/.local/share/rhythmbox/plugins/playlist-converter
cp plugin/playlist_converter.py ~/.local/share/rhythmbox/plugins/playlist-converter/
cp plugin/playlist_converter.plugin ~/.local/share/rhythmbox/plugins/playlist-converter/
```

Redémarrez Rhythmbox et activez le plugin dans **Édition** → **Plugins** → **Convertisseur de playlist**.

## Configuration

Dans `playlist_converter.py` et `convertir_musique.py`, modifiez la ligne `SMB_BASE` pour correspondre à votre partage réseau :
```python
SMB_BASE = "/run/user/1000/gvfs/smb-share:server=VOTRE_SERVEUR,share=VOTRE_PARTAGE"
```

## Installation de l'application standalone
```bash
cp app/convertir_musique.py ~/
python3 ~/convertir_musique.py
```

Pour ajouter l'application dans le menu **Son et Vidéo** :
```bash
cp app/convertisseur-playlist.desktop ~/.local/share/applications/
```

## Utilisation du plugin

1. Ouvrez Rhythmbox
2. Sélectionnez une playlist dans le panneau gauche
3. Cliquez sur **"Convertir playlist"** en bas du panneau gauche
4. Choisissez le format, le taux de compression et le dossier de destination
5. Cliquez sur **Convertir**

## Licence

GPL v3

## Auteur

Philippe Glorieux (Philglo)
