import json
import sys
import re
import subprocess
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

def resource_path(relative_path):
    meipass = getattr(sys, "_MEIPASS", None)

    if meipass is not None:
        return Path(meipass) / relative_path

    return Path(__file__).parent / relative_path


FFMPEG_PATH = resource_path("ffmpeg.exe")


VIDEO_EXTENSIONS = [".mp4", ".mkv", ".mov", ".webm", ".avi", ".flv"]


class Track:
    def __init__(self, path, semitones=0):
        self.path = Path(path)
        self.semitones = semitones
        self.status = "Pendente"


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Conversor de Trilhas - MP3 e Vídeo Normalizado")
        self.root.geometry("1200x1000")

        self.tracks = []
        self.output_dir = Path("output")

        self.create_widgets()

    def create_widgets(self):
        frame = ttk.Frame(self.root, padding=15)
        frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(
            frame,
            columns=("arquivo", "semitons", "status"),
            show="headings",
            height=10
        )

        self.tree.heading("arquivo", text="Arquivo")
        self.tree.heading("semitons", text="Semitons")
        self.tree.heading("status", text="Status")

        self.tree.column("arquivo", width=650)
        self.tree.column("semitons", width=100, anchor="center")
        self.tree.column("status", width=160, anchor="center")

        self.tree.pack(fill="x", pady=5)
        self.tree.bind("<<TreeviewSelect>>", self.on_track_selected)

        buttons_frame = ttk.Frame(frame)
        buttons_frame.pack(fill="x", pady=5)

        ttk.Button(buttons_frame, text="Adicionar arquivos", command=self.add_files).pack(side="left", padx=5)
        ttk.Button(buttons_frame, text="Adicionar pasta", command=self.add_folder).pack(side="left", padx=5)
        ttk.Button(buttons_frame, text="Remover selecionado", command=self.remove_selected).pack(side="left", padx=5)
        ttk.Button(buttons_frame, text="Limpar lista", command=self.clear_tracks).pack(side="left", padx=5)

        edit_frame = ttk.LabelFrame(frame, text="Tom por trilha", padding=10)
        edit_frame.pack(fill="x", pady=10)

        ttk.Label(edit_frame, text="Semitons:").pack(side="left")

        self.selected_semitones_var = tk.StringVar(value="0")
        ttk.Entry(edit_frame, textvariable=self.selected_semitones_var, width=10).pack(side="left", padx=8)

        ttk.Button(edit_frame, text="Aplicar na selecionada", command=self.apply_to_selected).pack(side="left", padx=5)
        ttk.Button(edit_frame, text="Aplicar em todas", command=self.apply_to_all).pack(side="left", padx=5)

        ttk.Label(
            edit_frame,
            text="Ex: -2 desce um tom | +1 sobe meio tom | 0 mantém original"
        ).pack(side="left", padx=10)

        export_frame = ttk.LabelFrame(frame, text="Saída", padding=10)
        export_frame.pack(fill="x", pady=10)

        self.output_mode_var = tk.StringVar(value="both")

        ttk.Radiobutton(export_frame, text="Gerar apenas MP3", variable=self.output_mode_var, value="mp3").pack(anchor="w")
        ttk.Radiobutton(export_frame, text="Gerar apenas vídeo com áudio novo", variable=self.output_mode_var, value="video").pack(anchor="w")
        ttk.Radiobutton(export_frame, text="Gerar MP3 e vídeo", variable=self.output_mode_var, value="both").pack(anchor="w")

        output_folder_frame = ttk.Frame(frame)
        output_folder_frame.pack(fill="x", pady=10)

        ttk.Label(output_folder_frame, text="Pasta de saída:").pack(anchor="w")

        self.output_label = ttk.Label(output_folder_frame, text=str(self.output_dir))
        self.output_label.pack(anchor="w")

        ttk.Button(
            output_folder_frame,
            text="Escolher pasta de saída",
            command=self.choose_output
        ).pack(anchor="w", pady=5)

        ttk.Label(frame, text="Log:").pack(anchor="w")

        self.log_text = tk.Text(frame, height=10)
        self.log_text.pack(fill="both", expand=True, pady=5)

        self.progress = ttk.Progressbar(frame, mode="determinate")
        self.progress.pack(fill="x", pady=5)

        ttk.Button(
            frame,
            text="Processar trilhas",
            command=self.start_processing
        ).pack(pady=10)

    def refresh_tree(self):
        self.tree.delete(*self.tree.get_children())

        for index, track in enumerate(self.tracks):
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(str(track.path), track.semitones, track.status)
            )

    def add_track(self, path):
        path = Path(path)

        if path.suffix.lower() not in VIDEO_EXTENSIONS:
            return

        if any(track.path == path for track in self.tracks):
            return

        self.tracks.append(Track(path))
        self.refresh_tree()

    def add_files(self):
        selected = filedialog.askopenfilenames(
            title="Selecione vídeos",
            filetypes=[
                ("Vídeos", "*.mp4 *.mkv *.mov *.webm *.avi *.flv"),
                ("Todos os arquivos", "*.*")
            ]
        )

        for file in selected:
            self.add_track(file)

    def add_folder(self):
        folder = filedialog.askdirectory(title="Selecione uma pasta com vídeos")

        if not folder:
            return

        for file in Path(folder).iterdir():
            self.add_track(file)

    def remove_selected(self):
        selected = self.tree.selection()

        if not selected:
            return

        indexes = sorted([int(item) for item in selected], reverse=True)

        for index in indexes:
            del self.tracks[index]

        self.refresh_tree()

    def clear_tracks(self):
        self.tracks.clear()
        self.progress["value"] = 0
        self.log_text.delete("1.0", tk.END)
        self.refresh_tree()

    def on_track_selected(self, event=None):
        selected = self.tree.selection()

        if not selected:
            return

        index = int(selected[0])
        self.selected_semitones_var.set(str(self.tracks[index].semitones))

    def parse_semitones(self):
        try:
            return float(self.selected_semitones_var.get().replace(",", "."))
        except ValueError:
            raise Exception("Valor inválido. Use números como -2, 0, 1.5 ou 3.")

    def apply_to_selected(self):
        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning("Aviso", "Selecione uma trilha primeiro.")
            return

        try:
            semitones = self.parse_semitones()

            for item in selected:
                index = int(item)
                self.tracks[index].semitones = semitones
                self.tracks[index].status = "Pendente"

            self.refresh_tree()

        except Exception as error:
            messagebox.showerror("Erro", str(error))

    def apply_to_all(self):
        try:
            semitones = self.parse_semitones()

            for track in self.tracks:
                track.semitones = semitones
                track.status = "Pendente"

            self.refresh_tree()

        except Exception as error:
            messagebox.showerror("Erro", str(error))

    def choose_output(self):
        folder = filedialog.askdirectory(title="Selecione a pasta de saída")

        if folder:
            self.output_dir = Path(folder)
            self.output_label.config(text=str(self.output_dir))

    def log(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()

    def update_status(self, index, status):
        self.tracks[index].status = status
        self.refresh_tree()

    def run_command(self, command):
        return subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

    def check_ffmpeg_rubberband(self):
        result = self.run_command([str(FFMPEG_PATH), "-hide_banner", "-filters"])
        return "rubberband" in result.stdout or "rubberband" in result.stderr

    def get_pitch_ratio(self, semitones):
        return 2 ** (semitones / 12)

    def get_pre_filter(self, semitones, has_rubberband):
        if semitones == 0:
            return ""

        if not has_rubberband:
            raise Exception(
                "Seu FFmpeg não possui suporte ao filtro rubberband.\n"
                "Instale uma versão full do FFmpeg ou deixe os semitons em 0."
            )

        pitch = self.get_pitch_ratio(semitones)
        return f"rubberband=pitch={pitch:.6f},"

    def build_loudnorm_filter(self, loudness_data, semitones, has_rubberband):
        pre_filter = self.get_pre_filter(semitones, has_rubberband)

        return (
            f"{pre_filter}"
            f"loudnorm="
            f"I=-16:"
            f"TP=-1.5:"
            f"LRA=11:"
            f"measured_I={loudness_data['input_i']}:"
            f"measured_TP={loudness_data['input_tp']}:"
            f"measured_LRA={loudness_data['input_lra']}:"
            f"measured_thresh={loudness_data['input_thresh']}:"
            f"offset={loudness_data['target_offset']}:"
            f"linear=true:"
            f"print_format=summary"
        )

    def analyze_loudness(self, input_file, semitones, has_rubberband):
        pre_filter = self.get_pre_filter(semitones, has_rubberband)

        command = [
            str(FFMPEG_PATH),
            "-i", str(input_file),
            "-af", f"{pre_filter}loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
            "-f", "null",
            "-"
        ]

        result = self.run_command(command)
        match = re.search(r"\{[\s\S]*?\}", result.stderr)

        if not match:
            raise Exception("Não foi possível analisar o áudio.")

        return json.loads(match.group(0))

    def export_mp3(self, input_file, output_file, loudness_data, semitones, has_rubberband):
        audio_filter = self.build_loudnorm_filter(loudness_data, semitones, has_rubberband)

        command = [
            str(FFMPEG_PATH),
            "-y",
            "-i", str(input_file),
            "-vn",
            "-af", audio_filter,
            "-codec:a", "libmp3lame",
            "-b:a", "320k",
            str(output_file)
        ]

        result = self.run_command(command)

        if result.returncode != 0:
            raise Exception(result.stderr)

    def export_video_with_new_audio(self, input_file, output_file, loudness_data, semitones, has_rubberband):
        audio_filter = self.build_loudnorm_filter(loudness_data, semitones, has_rubberband)

        command = [
            str(FFMPEG_PATH),
            "-y",
            "-i", str(input_file),
            "-map", "0:v:0",
            "-map", "0:a:0",
            "-c:v", "copy",
            "-af", audio_filter,
            "-c:a", "aac",
            "-b:a", "320k",
            "-shortest",
            str(output_file)
        ]

        result = self.run_command(command)

        if result.returncode != 0:
            raise Exception(result.stderr)

    def process_files(self):
        try:
            has_rubberband = self.check_ffmpeg_rubberband()

            if any(track.semitones != 0 for track in self.tracks) and not has_rubberband:
                raise Exception(
                    "O filtro rubberband não foi encontrado no seu FFmpeg.\n"
                    "Sem ele, não dá para mudar o tom mantendo a velocidade."
                )

            self.output_dir.mkdir(exist_ok=True)

            total = len(self.tracks)
            self.progress["maximum"] = total
            self.progress["value"] = 0

            output_mode = self.output_mode_var.get()

            for index, track in enumerate(self.tracks):
                try:
                    file = track.path
                    semitones = track.semitones

                    suffix = f"{semitones:+g}st" if semitones != 0 else "original"

                    mp3_output = self.output_dir / f"{file.stem}_{suffix}_normalizado.mp3"
                    video_output = self.output_dir / f"{file.stem}_{suffix}_video_normalizado.mp4"

                    self.update_status(index, "Analisando")
                    self.log(f"\nAnalisando: {file.name} | Semitons: {semitones}")

                    loudness_data = self.analyze_loudness(file, semitones, has_rubberband)

                    if output_mode in ["mp3", "both"]:
                        self.update_status(index, "Gerando MP3")
                        self.log(f"Gerando MP3: {mp3_output.name}")
                        self.export_mp3(file, mp3_output, loudness_data, semitones, has_rubberband)

                    if output_mode in ["video", "both"]:
                        self.update_status(index, "Gerando vídeo")
                        self.log(f"Gerando vídeo: {video_output.name}")
                        self.export_video_with_new_audio(file, video_output, loudness_data, semitones, has_rubberband)

                    self.update_status(index, "Concluído")
                    self.log(f"Finalizado: {file.name}")

                except Exception as error:
                    self.update_status(index, "Erro")
                    self.log(f"Erro em {track.path.name}: {error}")

                self.progress["value"] = index + 1

            self.log("\nProcessamento concluído.")
            messagebox.showinfo("Concluído", "Processamento finalizado.")

        except Exception as error:
            messagebox.showerror("Erro", str(error))
            self.log(f"Erro geral: {error}")

    def start_processing(self):
        if not self.tracks:
            messagebox.showwarning("Aviso", "Adicione arquivos ou uma pasta primeiro.")
            return

        thread = threading.Thread(target=self.process_files)
        thread.start()


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()