using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Text.RegularExpressions;
using System.Windows.Forms;

class App : Form {
    TextBox path = new TextBox(), target = new TextBox();
    Button browse = new Button(), go = new Button();
    ProgressBar bar = new ProgressBar();
    Label status = new Label();
    BackgroundWorker worker = new BackgroundWorker();
    static string ffmpeg = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "ffmpeg.exe");

    App() {
        Text = "Video Compressor"; ClientSize = new Size(460, 200);
        FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        path.SetBounds(15, 18, 340, 24); path.ReadOnly = true;
        browse.Text = "Browse"; browse.SetBounds(365, 16, 80, 26);
        Label l = new Label(); l.Text = "Target size (MB)"; l.SetBounds(15, 58, 110, 20);
        target.Text = "2"; target.SetBounds(130, 55, 60, 24);
        go.Text = "Compress"; go.SetBounds(180, 88, 100, 30);
        bar.SetBounds(15, 128, 430, 16);
        status.Text = "Select a video."; status.SetBounds(15, 152, 430, 45);
        Controls.AddRange(new Control[] { path, browse, l, target, go, bar, status });
        browse.Click += delegate {
            OpenFileDialog d = new OpenFileDialog();
            d.Filter = "Video|*.mp4;*.mov;*.mkv;*.avi;*.webm;*.wmv|All files|*.*";
            if (d.ShowDialog() == DialogResult.OK) path.Text = d.FileName;
        };
        go.Click += delegate {
            double mb;
            if (path.Text == "") { MessageBox.Show("Please select a video first."); return; }
            if (!double.TryParse(target.Text, NumberStyles.Float, CultureInfo.InvariantCulture, out mb) || mb <= 0) {
                MessageBox.Show("Enter a number, for example 2"); return; }
            if (new FileInfo(path.Text).Length <= mb * 1048576) {
                MessageBox.Show("This video is already smaller than the target size."); return; }
            go.Enabled = browse.Enabled = false; bar.Style = ProgressBarStyle.Marquee;
            status.Text = "Compressing... please wait.";
            worker.RunWorkerAsync(new object[] { path.Text, mb });
        };
        worker.DoWork += delegate(object s, DoWorkEventArgs e) {
            object[] a = (object[])e.Argument;
            e.Result = Compress((string)a[0], (double)a[1]);
        };
        worker.RunWorkerCompleted += delegate(object s, RunWorkerCompletedEventArgs e) {
            go.Enabled = browse.Enabled = true; bar.Style = ProgressBarStyle.Blocks;
            if (e.Error != null) { status.Text = "Failed."; MessageBox.Show(e.Error.Message, "Error"); return; }
            string o = (string)e.Result;
            status.Text = "Done: " + (new FileInfo(o).Length / 1048576.0).ToString("0.00") + " MB\n" + o;
        };
        FormClosing += delegate(object s, FormClosingEventArgs e) {
            if (worker.IsBusy) { e.Cancel = true; MessageBox.Show("Please wait until compression finishes."); }
        };
    }

    static string Run(string args, bool check) {
        ProcessStartInfo p = new ProcessStartInfo(ffmpeg, args);
        p.UseShellExecute = false; p.CreateNoWindow = true; p.RedirectStandardError = true;
        using (Process x = Process.Start(p)) {
            string err = x.StandardError.ReadToEnd(); x.WaitForExit();
            if (check && x.ExitCode != 0)
                throw new Exception(err.Length > 800 ? err.Substring(err.Length - 800) : err);
            return err;
        }
    }

    static string Q(string s) { return "\"" + s + "\""; }

    static string Compress(string src, double mb) {
        Match m = Regex.Match(Run("-hide_banner -i " + Q(src), false), @"Duration: (\d+):(\d+):(\d+(\.\d+)?)");
        if (!m.Success) throw new Exception("Could not read the video length.");
        double sec = int.Parse(m.Groups[1].Value) * 3600 + int.Parse(m.Groups[2].Value) * 60
                   + double.Parse(m.Groups[3].Value, CultureInfo.InvariantCulture);
        double total = mb * 1048576 * 8 / sec / 1000;
        int audio = total > 200 ? 64 : 32;
        int video = (int)(total * 0.95) - audio;
        if (video < 30) throw new Exception("The video is too long for this size. Enter a bigger size.");
        int h = video < 150 ? 240 : video < 400 ? 360 : video < 900 ? 480 : video < 2500 ? 720 : 1080;
        string stem = Path.Combine(Path.GetDirectoryName(src), Path.GetFileNameWithoutExtension(src) + "_compressed");
        string o = stem + ".mp4";
        for (int n = 2; File.Exists(o); n++) o = stem + "_" + n + ".mp4";
        string log = Path.Combine(Path.GetTempPath(), "vc_" + Guid.NewGuid().ToString("N"));
        bool ok = false;
        try {
            for (int t = 0; t < 3; t++) {
                string b = "-hide_banner -loglevel error -y -i " + Q(src) + " -vf \"scale=-2:'trunc(min(" + h
                    + ",ih)/2)*2'\" -c:v libx264 -b:v " + video + "k -pix_fmt yuv420p -passlogfile " + Q(log);
                Run(b + " -pass 1 -an -f mp4 NUL", true);
                Run(b + " -pass 2 -c:a aac -b:a " + audio + "k -movflags +faststart " + Q(o), true);
                if (new FileInfo(o).Length <= mb * 1048576) { ok = true; return o; }
                video = (int)(video * 0.85);
            }
            throw new Exception("Could not reach the target size. Enter a bigger size.");
        } finally {
            if (!ok && File.Exists(o)) File.Delete(o);
            foreach (string f in Directory.GetFiles(Path.GetTempPath(), Path.GetFileName(log) + "*")) File.Delete(f);
        }
    }

    [STAThread]
    static void Main() { Application.EnableVisualStyles(); Application.Run(new App()); }
}
