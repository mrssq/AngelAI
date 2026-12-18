// One user-initiated deployment on the local server. Use normal Windows elevation.
using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Management;
using System.Net.NetworkInformation;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Windows.Forms;
using System.Reflection;


class Server {
    const string Title="AngelAI | Windows Server 2025";
    static string Wmi(string table,string name) {
        using(var q=new ManagementObjectSearcher("SELECT "+name+" FROM "+table))
        using(var rows=q.Get())
            foreach(ManagementObject row in rows) return Convert.ToString(row[name]);
        throw new Exception("No response from "+table);
    }
    static string Hash(string path) {
        using(var sha=SHA256.Create())
        using(var f=File.OpenRead(path))
            return BitConverter.ToString(sha.ComputeHash(f)).Replace("-","").ToLowerInvariant();
    }
    static void Check(string path) {
        if ((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)
            throw new Exception("A linked installation path is not allowed.");
    }
    static void Ensure(string d) {
        Directory.CreateDirectory(d);
        Check(d);
    }
    static string Gate() {
        if (!new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator))
            throw new Exception("An elevated Windows administrator token is required.");
        var product=Wmi("Win32_OperatingSystem","ProductType");
        if((product!="2" && product!="3") || Wmi("Win32_OperatingSystem","BuildNumber")!="26100")throw new Exception("Server product or build mismatch.");
        if(!String.Equals(Wmi("Win32_ComputerSystem","Name"),Environment.MachineName,StringComparison.OrdinalIgnoreCase))
            throw new Exception("Windows computer name mismatch.");
        var up=NetworkInterface.GetAllNetworkInterfaces().Count(n=>n.NetworkInterfaceType!=NetworkInterfaceType.Loopback && n.OperationalStatus==OperationalStatus.Up);
        string count="unavailable";
        try {
            using(var q=new ManagementObjectSearcher("SELECT Name FROM Win32_ServerFeature WHERE ParentID=0"))
            using(var rows=q.Get()) count=rows.Count.ToString();
        } catch(ManagementException) {}
        return "Build 26100   |   WMI top-level server features: "+count+"   |   Active NICs: "+up;
    }
    static void CopyVerified(string src,string dst,string hash) {
        Check(src);
        if(!File.Exists(dst)) File.Copy(src,dst,false);
        Check(dst);
        if(Hash(dst)!=hash)throw new Exception("Digest mismatch for "+Path.GetFileName(dst)+". Launch refused.");
    }
    [STAThread] static int Main() {
        try {
            string facts=Gate();
            string root=AppDomain.CurrentDomain.BaseDirectory;
            string src=Path.Combine(root,"Server Files");
            string manifest;
            using(var r=new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.sha256")))
                manifest=r.ReadToEnd();
            var entries=manifest.Split(new[]{'\n'},StringSplitOptions.RemoveEmptyEntries);
            var target=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),"AngelAI");
            Ensure(target);
            var dest=Path.Combine(target,"Server-"+entries[0].Substring(0,12));
            Ensure(dest);
            using(var f=new Form()){
                f.Text=Title;
                f.FormBorderStyle=FormBorderStyle.FixedDialog;
                f.StartPosition=FormStartPosition.CenterScreen;
                f.ControlBox=false;
                f.Width=540; f.Height=148;
                var label=new Label(){Left=20,Top=15,Width=485,Height=60,Text=facts+"\n\nVerifying the local installation. This may take a few minutes."};
                var progress=new ProgressBar(){Left=20,Top=78,Width=485,Maximum=entries.Length};
                f.Controls.Add(label); f.Controls.Add(progress); f.Show();
                Application.DoEvents();
                var existing=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"AngelAIRelease");
                var previous=Directory.GetDirectories(target,"Server-*")
                    .Where(p=>p!=dest && (File.GetAttributes(p)&FileAttributes.ReparsePoint)==0)
                    .OrderByDescending(p=>Directory.GetLastWriteTimeUtc(p)).FirstOrDefault();
                foreach(string raw in entries) {
                    var n=raw.Substring(66).TrimEnd('\r').Replace('/','\\');
                    if(n.Contains("..") || Path.IsPathRooted(n))throw new Exception("Invalid installation path.");
                    var name=Path.Combine(src,n);
                    var dst=Path.Combine(dest,n);
                    string dir=dest;
                    foreach(var component in (Path.GetDirectoryName(n)??"").Split(new[]{'\\'},StringSplitOptions.RemoveEmptyEntries)) {
                        dir=Path.Combine(dir,component);
                        if(!Directory.Exists(dir))Ensure(dir);else Check(dir);
                    }
                    // Only reuse source bytes after checking against the embedded build manifest.
                    if(previous!=null && !File.Exists(dst)) {
                        var local=previous;
                        foreach(var part in n.Split('\\')) {
                            local=Path.Combine(local,part);
                            if(!File.Exists(local) && !Directory.Exists(local))break;
                            Check(local);
                        }
                        if(File.Exists(local) && Hash(local)==raw.Substring(0,64)) name=local;
                    }
                    if(name==Path.Combine(src,n) && n.StartsWith("Offline AI\\") && !File.Exists(dst)){
                        var local=Path.Combine(existing,n);
                        if(File.Exists(local)&&Hash(local)==raw.Substring(0,64)) name=local;
                    }
                    if(File.Exists(dst)) {
                        Check(dst);
                        if(Hash(dst)!=raw.Substring(0,64))throw new Exception("Unexpected existing file: "+n);
                    } else CopyVerified(name,dst,raw.Substring(0,64));
                    progress.Value++;
                    if(progress.Value%20==0 || n.StartsWith("Offline AI\\"))Application.DoEvents();
                }
                var logs=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"AngelAI");
                Directory.CreateDirectory(logs);
                File.AppendAllText(Path.Combine(logs,"server-preflight.txt"), DateTime.UtcNow.ToString("o")+"  "+facts+"  Verified "+entries.Length+" files. Local Windows Server checks passed.\r\n");
            }
            Process.Start(new ProcessStartInfo(Path.Combine(dest,"AngelAI.exe"),"--enroll"){UseShellExecute=false,WorkingDirectory=dest});
            return 0;
        } catch(Exception e) {MessageBox.Show(e.Message,Title,MessageBoxButtons.OK,MessageBoxIcon.Error);return 1;}
    }
}
