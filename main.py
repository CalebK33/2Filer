import os
import sys
import shutil
import winsound

import customtkinter as ctk
from tkinter import filedialog
from PIL import Image
import threading
import subprocess

# Locate files from relative paths
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception as e:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# Transform PIL image into CTKImage
def ctk_image(image):
    img = ctk.CTkImage(
        light_image=image,
        dark_image=image,
        size=(100, 100)
    )
    return img

ffmpeg_path = resource_path("ffmpeg.exe")
os.environ["IMAGEIO_FFMPEG_EXE"] = ffmpeg_path

from pydub import AudioSegment
import yt_dlp

# Set up ctk app

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.geometry("600x275")
        self.title("2Filer")
        self.icon_path = resource_path("icon.ico")
        self.iconbitmap(self.icon_path)

        self.supported_filetypes = {
            "PNG": ".png", "JPEG": ".jpeg", "PDF": ".pdf", "DOCX": ".docx",
            "MP4": ".mp4", "MOV": ".mov", "MP3": ".mp3", "ICO": ".ico"
        }

        self.save_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        os.makedirs(self.save_dir, exist_ok=True)

        # Uploading file/pasting links

        self.top_row = ctk.CTkFrame(self); self.top_row.pack(pady=(20,10), anchor="center")
        ctk.CTkLabel(self.top_row, text="Convert to:").pack(side="left", padx=(5,5))

        self.combo = ctk.CTkComboBox(self.top_row, values=list(self.supported_filetypes), command=self.set_format)
        self.combo.pack(side="right", padx=(0,0)); self.combo.set("PNG"); self.target_fmt = ".png"

        file_img = Image.open(resource_path("images/file.png"))
        file_img = file_img.resize((20, 20))
        file_ctk_img = ctk.CTkImage(light_image=file_img, dark_image=file_img, size=(20, 20))

        fileframe = ctk.CTkFrame(self)
        fileframe.pack(pady=10)

        self.file_button = ctk.CTkButton(
            fileframe, image=file_ctk_img, text="", width=35,
            command=self.upload_file
        )
        self.file_button.pack(side="left", padx=0)

        self.file = ctk.CTkEntry(fileframe, placeholder_text="Locate file or paste Youtube link", width=400)
        self.file.pack(side="left", padx=(5, 0))

        # Output directory

        self.dir_label = ctk.CTkLabel(self, text=f"Output Directory"); self.dir_label.pack(pady=5)

        folder_img = Image.open(resource_path("images/folder.png"))
        folder_img = folder_img.resize((20, 20))
        folder_ctk_img = ctk.CTkImage(light_image=folder_img, dark_image=folder_img, size=(20, 20))

        frame = ctk.CTkFrame(self)
        frame.pack(pady=10)

        self.change_dir_btn = ctk.CTkButton(
            frame, image=folder_ctk_img, text="", width=30,
            command=self.change_directory
        )
        self.change_dir_btn.pack(side="left", padx=0)

        self.dir = ctk.CTkEntry(frame, placeholder_text="Enter output directory here", width=400)
        self.dir.pack(side="left", padx=(5, 0))
        self.dir.insert(0, f"{self.save_dir}")

        # Convert button

        self.conv_btn = ctk.CTkButton(self, text="Convert", command=self.convert); self.conv_btn.pack(pady=20)

    def set_format(self, choice):
        self.target_fmt = self.supported_filetypes[choice]

    # Replace the file textbox with a chosen location
    def upload_file(self):
        for f in filedialog.askopenfilenames():
            self.file.delete(0, "end")
            self.file.insert(0, f)

    # Replace the directory textbox with a chosen location
    def change_directory(self):
        new_dir = filedialog.askdirectory(initialdir=self.save_dir)
        if new_dir:
            self.save_dir = new_dir; self.dir.delete(0, "end"); self.dir.insert(0, f"{self.save_dir}")
            os.makedirs(self.save_dir, exist_ok=True)

    # Determine type of conversion
    def convert(self):
        userinput = self.file.get()
        if "youtube.com" in userinput:
            self.download_youtube()
        else:
            self.convert_file(userinput)

    # Abort/dismiss the conversion window
    def close(self, win):
        win.destroy()
        return None

    # Convert a file from an existing location

    def convert_file(self, file_path):
        # Create a window for displaying the conversion
        converting_win = ctk.CTkToplevel(app)
        converting_win.iconbitmap(self.icon_path)
        converting_win.title("Converting...")
        converting_win.geometry("300x200+400+500")
        converting_win.resizable(False, False)
        converting_win.attributes('-topmost', True)

        waiting_img = ctk_image(Image.open(resource_path("images/waiting.png")))
        fail_img = ctk_image(Image.open(resource_path("images/fail.png")))
        success_img = ctk_image(Image.open(resource_path("images/success.png")))

        loading_image = ctk.CTkLabel(converting_win, image=waiting_img, text="")
        loading_image.pack(pady=10, anchor="center")

        feedback = ctk.CTkLabel(converting_win, text="Converting...")
        feedback.pack(pady=5)

        loading_button = ctk.CTkButton(
            converting_win,
            text="Abort",
            command=lambda: self.close(converting_win)
        )
        loading_button.pack(pady=5)

        # Will perform the conversion on a seperate thread
        def run_conversion():
            ext = self.target_fmt
            base = os.path.splitext(os.path.basename(file_path))[0]
            save_path = os.path.join(self.save_dir, base + ext)

            # Determine file type and convert
            try:
                if ext in [".png", ".jpeg", ".ico"]:
                    img = Image.open(file_path).convert("RGBA")

                    if ext == ".ico":
                        img.save(
                            save_path,
                            format="ICO",
                            sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
                        )
                    else:
                        img.save(save_path)


                elif ext in [".mp3", ".wav"]:
                    subprocess.run(
                        [
                            ffmpeg_path,
                            "-y",
                            "-i", file_path,
                            "-vn",
                            "-acodec", "libmp3lame" if ext == ".mp3" else "pcm_s16le",
                            save_path
                        ],
                        check=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )

                elif ext in [".mp4", ".mov"]:
                    subprocess.run(
                        [
                            ffmpeg_path,
                            "-y",
                            "-i", file_path,
                            "-c:v", "libx264",
                            "-c:a", "aac",
                            save_path
                        ],
                        check=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )

                else:
                    shutil.copy(file_path, save_path)

                # Display feedback after conversion
                converting_win.after(0, lambda: (
                    loading_image.configure(image=success_img),
                    feedback.configure(text="File converted!"),
                    loading_button.configure(
                        text="Dismiss",
                        fg_color="green",
                        hover_color="lime green"
                    )
                ))

            except Exception as e:
                converting_win.after(0, lambda: (
                    loading_image.configure(image=fail_img),
                    feedback.configure(text="Failed to convert"),
                    loading_button.configure(
                        text="Dismiss",
                        fg_color="red",
                        hover_color="dark red"
                    )
                ))
            winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS)

        # Run conversion on seperate thread; window stays responsive
        threading.Thread(target=run_conversion, daemon=True).start()


    # Convert a file from a youtube link
    def download_youtube(self):

        # Create a window for displaying the conversion
        converting_win = ctk.CTkToplevel(app)
        converting_win.title("Converting...")
        converting_win.geometry("300x200+400+500")
        converting_win.iconbitmap(self.icon_path)
        converting_win.resizable(False, False)
        converting_win.attributes('-topmost', True)

        waiting_img = ctk_image(Image.open(resource_path("images/waiting.png")))
        fail_img = ctk_image(Image.open(resource_path("images/fail.png")))
        success_img = ctk_image(Image.open(resource_path("images/success.png")))

        loading_image = ctk.CTkLabel(converting_win, image=waiting_img, text="")
        loading_image.pack(pady=10, anchor="center")

        feedback = ctk.CTkLabel(converting_win, text="Converting...")
        feedback.pack(pady=5)

        loading_button = ctk.CTkButton(
            converting_win,
            text="Abort",
            command=lambda: self.close(converting_win)
        )
        loading_button.pack(pady=5)

        # Will perform the conversion on a seperate thread
        def run_download():
            url = self.file.get().strip()
            is_audio = self.target_fmt == ".mp3"
            ydl_opts = {
                'format': 'bv*[ext=mp4]+ba[acodec=aac]/b[ext=mp4]',
                'outtmpl': os.path.join(self.save_dir, '%(title)s.%(ext)s'),
                'noplaylist': True,
                'quiet': True,
                'ffmpeg_location': ffmpeg_path,
                'merge_output_format': 'mp4',
                'postprocessors': [{
                    'key': 'FFmpegVideoConvertor',
                    'preferedformat': 'mp4'
                }],
            }
            if is_audio:
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]

            # Attempt to download the youtube video
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])

                # Show success result
                converting_win.after(0, lambda: (
                    loading_image.configure(image=success_img),
                    feedback.configure(text="File converted!"),
                    loading_button.configure(text="Dismiss", fg_color="green", hover_color="lime green")
                ))

            except Exception as e:
                # Show failure result
                converting_win.after(0, lambda: (
                    loading_image.configure(image=fail_img),
                    feedback.configure(text="Failed to convert"),
                    loading_button.configure(text="Dismiss", fg_color="red", hover_color="dark red")
                ))
            winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS)

        # Run conversion on a seperate thread; window stays responsive
        threading.Thread(target=run_download, daemon=True).start()

if __name__ == "__main__":
    app = App()
    app.mainloop()
