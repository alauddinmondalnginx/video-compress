# video-compress

Compress a video to a target size (default 2 MB) using FFmpeg.

## Python version
    pip install imageio-ffmpeg
    python video_compressor.py
    python video_compressor.py input.mp4 --size 2

## Windows app and installer
`App.cs` is the Windows app and `setup.nsi` builds the installer.
Put a Windows `ffmpeg.exe` next to them, then:

    mcs -target:winexe -r:System.Windows.Forms.dll -r:System.Drawing.dll -out:VideoCompressor.exe App.cs
    makensis setup.nsi
