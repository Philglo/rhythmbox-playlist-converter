import gi
gi.require_version('RB', '3.0')
gi.require_version('Gtk', '3.0')
gi.require_version('Peas', '1.0')
from gi.repository import RB, GObject, Gtk, Gio, Peas
import subprocess
import os
import threading
from urllib.parse import unquote

SMB_BASE = "/run/user/1000/gvfs/smb-share:server=philippe.local,share=backup12to"

FORMATS = {
    "MP3": {"ext": "mp3", "codec": "libmp3lame", "bitrates": ["128k", "192k", "256k", "320k"]},
    "OGG": {"ext": "ogg", "codec": "libvorbis", "bitrates": ["128k", "192k", "256k", "320k"]},
    "FLAC": {"ext": "flac", "codec": "flac", "bitrates": []},
    "AAC": {"ext": "m4a", "codec": "aac", "bitrates": ["128k", "192k", "256k", "320k"]},
}

class PlaylistConverterPlugin(GObject.Object, Peas.Activatable):
    __gtype_name__ = 'PlaylistConverterPlugin'
    object = GObject.Property(type=GObject.Object)

    def __init__(self):
        GObject.Object.__init__(self)

    def do_activate(self):
        shell = self.object
        
        # Ajouter un bouton dans la barre d'outils
        self.button = Gtk.Button(label="🎵 Convertir playlist")
        self.button.connect("clicked", self.on_button_clicked)
        self.button.show()
        
        toolbar = shell.props.window.get_children()[0]
        try:
            shell.add_widget(self.button, RB.ShellUILocation.SIDEBAR, False, 0)
        except:
            pass

        self.action = Gio.SimpleAction(name="convert-playlist")
        self.action.connect("activate", self.convert_playlist)
        shell.props.window.add_action(self.action)

    def do_deactivate(self):
        shell = self.object
        try:
            shell.remove_widget(self.button, RB.ShellUILocation.SIDEBAR)
        except:
            pass
        shell.props.window.remove_action("convert-playlist")

    def on_button_clicked(self, button):
        self.convert_playlist(None, None)

    def convert_playlist(self, action, data):
        shell = self.object
        page = shell.props.selected_page
        try:
            model = page.get_entry_view().props.model
            entries = []
            model.foreach(lambda m, p, i: entries.append(m.get_value(i, 0)))
            self.show_dialog(entries)
        except Exception as e:
            dialog = Gtk.MessageDialog(
                message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.OK,
                text=f"Sélectionnez d'abord une playlist !\n{e}"
            )
            dialog.run()
            dialog.destroy()

    def show_dialog(self, entries):
        dialog = Gtk.Dialog(title="Convertir la playlist", flags=0)
        dialog.add_buttons(
            Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
            "Convertir", Gtk.ResponseType.OK
        )
        dialog.set_default_size(400, 320)
        box = dialog.get_content_area()
        box.set_spacing(10)
        box.set_margin_top(10)
        box.set_margin_bottom(10)
        box.set_margin_start(10)
        box.set_margin_end(10)

        box.add(Gtk.Label(label="Format :"))
        format_combo = Gtk.ComboBoxText()
        for fmt in FORMATS.keys():
            format_combo.append_text(fmt)
        format_combo.set_active(0)
        box.add(format_combo)

        box.add(Gtk.Label(label="Taux de compression :"))
        bitrate_combo = Gtk.ComboBoxText()
        for b in FORMATS["MP3"]["bitrates"]:
            bitrate_combo.append_text(b)
        bitrate_combo.set_active(3)
        box.add(bitrate_combo)

        def on_format_change(combo):
            fmt = combo.get_active_text()
            bitrate_combo.remove_all()
            if FORMATS[fmt]["bitrates"]:
                for b in FORMATS[fmt]["bitrates"]:
                    bitrate_combo.append_text(b)
                bitrate_combo.set_active(len(FORMATS[fmt]["bitrates"]) - 1)
                bitrate_combo.set_sensitive(True)
            else:
                bitrate_combo.append_text("Non applicable")
                bitrate_combo.set_active(0)
                bitrate_combo.set_sensitive(False)

        format_combo.connect("changed", on_format_change)

        box.add(Gtk.Label(label="Dossier de destination :"))
        dest_box = Gtk.Box(spacing=5)
        dest_entry = Gtk.Entry()
        dest_btn = Gtk.Button(label="Parcourir")
        dest_box.pack_start(dest_entry, True, True, 0)
        dest_box.pack_start(dest_btn, False, False, 0)
        box.add(dest_box)

        def on_browse(btn):
            fc = Gtk.FileChooserDialog(
                title="Choisir un dossier",
                action=Gtk.FileChooserAction.SELECT_FOLDER
            )
            fc.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                          Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
            if fc.run() == Gtk.ResponseType.OK:
                dest_entry.set_text(fc.get_filename())
            fc.destroy()

        dest_btn.connect("clicked", on_browse)

        new_box = Gtk.Box(spacing=5)
        new_entry = Gtk.Entry()
        new_entry.set_placeholder_text("Nom du nouveau dossier")
        new_btn = Gtk.Button(label="Créer")
        new_box.pack_start(new_entry, True, True, 0)
        new_box.pack_start(new_btn, False, False, 0)
        box.add(new_box)

        def on_create(btn):
            nom = new_entry.get_text().strip()
            parent = dest_entry.get_text().strip() or os.path.expanduser("~")
            if nom:
                chemin = os.path.join(parent, nom)
                os.makedirs(chemin, exist_ok=True)
                dest_entry.set_text(chemin)

        new_btn.connect("clicked", on_create)

        progress = Gtk.ProgressBar()
        box.add(progress)
        status = Gtk.Label(label="")
        box.add(status)

        dialog.show_all()
        response = dialog.run()

        if response == Gtk.ResponseType.OK:
            fmt = format_combo.get_active_text()
            bitrate = bitrate_combo.get_active_text()
            destination = dest_entry.get_text()
            if destination:
                pass  # dialog reste ouverte
                self.do_convert(entries, fmt, bitrate, destination, progress, status, dialog)
            else:
                dialog.destroy()
        else:
            dialog.destroy()

    def do_convert(self, entries, format_name, bitrate, destination, progress, status, dialog):
        def run():
            os.makedirs(destination, exist_ok=True)
            fmt = FORMATS[format_name]
            total = len(entries)
            db = self.object.props.db
            for i, entry in enumerate(entries):
                url = entry.get_string(RB.RhythmDBPropType.LOCATION)
                chemin = unquote(url)
                chemin_local = chemin.replace("smb://philippe.local/backup12to", SMB_BASE)
                nom = os.path.splitext(os.path.basename(chemin_local))[0] + "." + fmt["ext"]
                dest_fichier = os.path.join(destination, nom)
                GObject.idle_add(status.set_text, f"Conversion : {nom}")
                cmd = ["ffmpeg", "-i", chemin_local, "-codec:a", fmt["codec"]]
                if bitrate and fmt["bitrates"]:
                    cmd += ["-b:a", bitrate]
                cmd += [dest_fichier, "-y"]
                subprocess.run(cmd, capture_output=True)
                GObject.idle_add(progress.set_fraction, (i + 1) / total)
            GObject.idle_add(status.set_text, "Termine !")
            GObject.idle_add(dialog.destroy)

        thread = threading.Thread(target=run)
        thread.start()
