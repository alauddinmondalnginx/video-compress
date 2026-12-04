"""ভিডিও কম্প্রেসার (Tkinter + FFmpeg)

চালানো:            python video_compressor.py
কমান্ড লাইন থেকে:  python video_compressor.py input.mp4 [-q medium] [--height 720]
                   python video_compressor.py input.mp4 --size 2
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

QUALITY = {"high": 23, "medium": 28, "small": 32}  # CRF: বেশি মানে ছোট ফাইল
HEIGHTS = ["original", "1080", "720", "480"]


def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise RuntimeError("FFmpeg পাওয়া যায়নি। চালান: pip install imageio-ffmpeg")


def output_path(src):
    out = src.with_name(f"{src.stem}_compressed.mp4")
    n = 2
    while out.exists():
        out = src.with_name(f"{src.stem}_compressed_{n}.mp4")
        n += 1
    return out


def run(cmd):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, creationflags=flags)


def duration(src):
    info = run([find_ffmpeg(), "-hide_banner", "-i", str(src)]).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    if not m:
        raise RuntimeError("ভিডিওর দৈর্ঘ্য জানা যায়নি।")
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])


def compress_to_size(src, out, target_mb, height):
    """দুই ধাপে (2-pass) এনকোড করে ফাইল target_mb-র মধ্যে রাখে।"""
    total = target_mb * 1024 * 1024 * 8 / duration(src) / 1000  # kbps
    audio = 64 if total > 200 else 32
    video = int(total * 0.95) - audio
    if video < 30:
        raise RuntimeError("এত লম্বা ভিডিও এই সাইজে নামানো সম্ভব নয়। বড় সাইজ দিন।")
    if height == "original":  # কম বিটরেটে রেজোলিউশন কমালে ছবি ভালো থাকে
        height = 240 if video < 150 else 360 if video < 400 else \
            480 if video < 900 else 720 if video < 2500 else 1080
    scale = f"scale=-2:'trunc(min({int(height)},ih)/2)*2'"
    with tempfile.TemporaryDirectory() as tmp:
        for _ in range(3):
            base = [find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y",
                    "-i", str(src), "-vf", scale, "-c:v", "libx264",
                    "-b:v", f"{video}k", "-pix_fmt", "yuv420p",
                    "-passlogfile", str(Path(tmp) / "log")]
            for extra in (["-pass", "1", "-an", "-f", "mp4", os.devnull],
                          ["-pass", "2", "-c:a", "aac", "-b:a", f"{audio}k",
                           "-movflags", "+faststart", str(out)]):
                result = run(base + extra)
                if result.returncode != 0:
                    out.unlink(missing_ok=True)
                    raise RuntimeError(result.stderr.strip()[-800:])
            if out.stat().st_size <= target_mb * 1024 * 1024:
                return out
            video = int(video * 0.85)
    out.unlink(missing_ok=True)
    raise RuntimeError("টার্গেট সাইজে নামানো গেল না। বড় সাইজ দিন।")


def compress(src, quality="medium", height="original", target_mb=0):
    src = Path(src).resolve()
    if not src.is_file():
        raise RuntimeError(f"ফাইল পাওয়া যায়নি: {src}")
    out = output_path(src)
    if target_mb > 0:
        return compress_to_size(src, out, target_mb, height)
    # libx264-এর জন্য প্রস্থ ও উচ্চতা জোড় সংখ্যা হতে হয়
    if height == "original":
        scale = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
    else:  # ছোট ভিডিওকে বড় করা হবে না
        scale = f"scale=-2:'trunc(min({int(height)},ih)/2)*2'"
    cmd = [find_ffmpeg(), "-hide_banner", "-loglevel", "error", "-n",
           "-i", str(src), "-vf", scale,
           "-c:v", "libx264", "-crf", str(QUALITY[quality]), "-preset", "medium",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
           "-movflags", "+faststart", str(out)]
    result = run(cmd)
    if result.returncode != 0:
        out.unlink(missing_ok=True)
        raise RuntimeError(result.stderr.strip()[-800:])
    return out


def summary(src, out):
    before = Path(src).stat().st_size / 1024 ** 2
    after = out.stat().st_size / 1024 ** 2
    text = f"Before: {before:.2f} MB\nAfter: {after:.2f} MB\n"
    if after < before:
        text += f"Saved: {(1 - after / before) * 100:.0f}%"
    else:
        text += "Not smaller. Try 'small' quality or a lower height."
    return f"{text}\nFile: {out}"


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("Video Compressor")
    root.resizable(False, False)
    frame = ttk.Frame(root, padding=16)
    frame.grid()

    path = tk.StringVar()
    quality = tk.StringVar(value="medium")
    height = tk.StringVar(value="original")
    target = tk.StringVar(value="2")
    status = tk.StringVar(value="Select a video.")

    def browse():
        name = filedialog.askopenfilename(filetypes=[
            ("Video", "*.mp4 *.mov *.mkv *.avi *.webm *.wmv"), ("All files", "*.*")])
        if name:
            path.set(name)

    def finish(message, error=False):
        bar.stop()
        button.config(state="normal")
        status.set("Failed." if error else message)
        if error:
            messagebox.showerror("Error", message)

    def work(src, q, h, mb):
        try:
            message, error = summary(src, compress(src, q, h, mb)), False
        except Exception as exc:
            message, error = str(exc), True
        root.after(0, finish, message, error)

    def start():
        if not path.get():
            messagebox.showwarning("Video", "Please select a video first.")
            return
        try:
            mb = float(target.get() or 0)
        except ValueError:
            messagebox.showwarning("Size", "Enter a number, for example 2")
            return
        button.config(state="disabled")
        status.set("Compressing... please wait.")
        bar.start()
        threading.Thread(target=work, daemon=True,
                         args=(path.get(), quality.get(), height.get(), mb)).start()

    ttk.Entry(frame, textvariable=path, width=48).grid(row=0, column=0, columnspan=2)
    ttk.Button(frame, text="Browse", command=browse).grid(row=0, column=2, padx=6)
    for row, (label, var, values) in enumerate(
            [("Quality", quality, list(QUALITY)), ("Height", height, HEIGHTS)], start=1):
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=6)
        ttk.Combobox(frame, textvariable=var, values=values,
                     state="readonly").grid(row=row, column=1, sticky="w")
    button = ttk.Button(frame, text="Compress", command=start)
    button.grid(row=4, column=0, columnspan=3, pady=8)
    ttk.Label(frame, text="Target MB (0 = off)").grid(row=3, column=0, sticky="w")
    ttk.Entry(frame, textvariable=target, width=10).grid(row=3, column=1, sticky="w")
    bar = ttk.Progressbar(frame, mode="indeterminate", length=380)
    bar.grid(row=5, column=0, columnspan=3)
    ttk.Label(frame, textvariable=status, wraplength=380).grid(
        row=6, column=0, columnspan=3, pady=8)
    root.mainloop()


def main():
    if len(sys.argv) == 1:
        return gui()
    p = argparse.ArgumentParser(description="Compress a video")
    p.add_argument("input")
    p.add_argument("-q", "--quality", choices=QUALITY, default="medium")
    p.add_argument("--height", choices=HEIGHTS, default="original")
    p.add_argument("--size", type=float, default=0, help="target size in MB")
    a = p.parse_args()
    try:
        print(summary(a.input, compress(a.input, a.quality, a.height, a.size)))
    except RuntimeError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
