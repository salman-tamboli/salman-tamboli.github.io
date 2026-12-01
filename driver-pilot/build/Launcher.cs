// DriverPilot.exe - small launcher that gives DriverPilot its own icon and opens
// DriverPilot.ps1 (installed next to it) with administrator rights, without a console window.
using System;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Windows.Forms;

[assembly: AssemblyTitle("DriverPilot")]
[assembly: AssemblyProduct("DriverPilot")]
[assembly: AssemblyDescription("Scan, update, back up and restore Windows drivers")]
[assembly: AssemblyVersion("1.3.0.0")]
[assembly: AssemblyFileVersion("1.3.0.0")]

static class Program
{
    [STAThread]
    static int Main()
    {
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        string script = Path.Combine(dir, "DriverPilot.ps1");
        if (!File.Exists(script))
        {
            MessageBox.Show("DriverPilot.ps1 is missing from:\n" + dir + "\n\nPlease reinstall DriverPilot.",
                "DriverPilot", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }

        // Always use 64-bit Windows PowerShell on 64-bit Windows.
        string windir = Environment.GetEnvironmentVariable("SystemRoot") ?? @"C:\Windows";
        string sys = (Environment.Is64BitOperatingSystem && !Environment.Is64BitProcess) ? "Sysnative" : "System32";
        string ps = Path.Combine(windir, sys, @"WindowsPowerShell\v1.0\powershell.exe");

        var psi = new ProcessStartInfo(ps,
            "-NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File \"" + script + "\"");
        psi.UseShellExecute = true;
        psi.Verb = "runas";               // ask for administrator rights (UAC)
        psi.WindowStyle = ProcessWindowStyle.Hidden;
        psi.WorkingDirectory = dir;
        try
        {
            Process.Start(psi);
        }
        catch (Win32Exception ex)
        {
            if (ex.NativeErrorCode == 1223) return 0;   // user clicked "No" on the UAC prompt
            MessageBox.Show("Could not start DriverPilot:\n" + ex.Message, "DriverPilot",
                MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
        return 0;
    }
}
