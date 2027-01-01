# Read-only evidence for an explicitly authorized, sanitized application.
# Run with Windows PowerShell 5.1. No desktop capture or input simulation.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateRange(1,2147483647)][int]$ProcessId,
    [Parameter(Mandatory)][string]$ExpectedExe,
    [Parameter(Mandatory)][string]$OutDir,
    [Parameter(Mandatory)][ValidatePattern('^[\p{L}\p{Nd}][\p{L}\p{Nd}_-]{0,63}$')][string]$Stem,
    [ValidateRange(0,30)][int]$WaitSeconds=0,
    [long]$ExpectedStartTicks=0,
    [switch]$AllowStableBackground
)
$ErrorActionPreference='Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop' -or ![Environment]::Is64BitProcess) {
    throw 'Use 64-bit Windows PowerShell 5.1 (powershell.exe -NoProfile -File ...).'
}

function Resolve-EvidencePath([string]$Value) {
    if ($Value -notmatch '^[A-Za-z]:[\\/]' -or $Value.Substring(2).Contains(':') -or
        $Value -match '(^|[\\/])\.{1,2}([\\/]|$)' -or $Value -match '[. ]([\\/]|$)') {
        throw 'Use an absolute, local path without traversal, streams or ambiguous suffixes.'
    }
    $full=[IO.Path]::GetFullPath($Value)
    $drive=[IO.DriveInfo]::new([IO.Path]::GetPathRoot($full))
    if ($drive.DriveType -notin 'Fixed','Removable') { throw 'Local drives only.' }
    for ($p=$full; $p; $p=[IO.Path]::GetDirectoryName($p)) {
        if (([IO.File]::Exists($p) -or [IO.Directory]::Exists($p)) -and
            ([IO.File]::GetAttributes($p) -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Use a path without links or junctions.'
        }
    }
    return $full
}

$exe=Resolve-EvidencePath $ExpectedExe
$folder=Resolve-EvidencePath $OutDir
if (![IO.File]::Exists($exe) -or [IO.Path]::GetExtension($exe) -ne '.exe') { throw 'ExpectedExe must be an existing executable.' }
if ($Stem -match '^(CON|PRN|AUX|NUL|COM\d|LPT\d)$' -or $Stem -match '\s') { throw 'Invalid evidence name.' }
$prefix=[IO.Path]::Combine($folder,$Stem)
foreach ($suffix in '.png','.txt') {
    if (Test-Path -LiteralPath ($prefix+$suffix)) { throw 'Evidence exists. Choose a new Stem.' }
}
$process=Get-Process -Id $ProcessId -ErrorAction Stop
$start=$process.StartTime.ToUniversalTime().Ticks
if (($ExpectedStartTicks -ne 0 -and $ExpectedStartTicks -ne $start) -or
    $process.MainModule.FileName -ne $exe -or $process.SessionId -ne [Diagnostics.Process]::GetCurrentProcess().SessionId) {
    throw 'Process identity mismatch.'
}

if (!('LocalEvidence.Frame' -as [type])) {
    Add-Type -AssemblyName System.Drawing,WindowsBase,UIAutomationTypes,UIAutomationClient
    $assemblies=@('System.dll','System.Core.dll',[Drawing.Bitmap].Assembly.Location,
        [Windows.Rect].Assembly.Location,[Windows.Automation.AutomationElement].Assembly.Location,
        [Windows.Automation.ControlType].Assembly.Location,[Windows.Automation.AutomationElementIdentifiers].Assembly.Location)
    Add-Type -ReferencedAssemblies ($assemblies | Select-Object -Unique) -TypeDefinition @'
using System;
using System.IO;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Text;
using System.Text.RegularExpressions;
using System.Security.Principal;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Automation;
using E = System.Windows.Automation.AutomationElement;

namespace LocalEvidence {
public class Frame {
    public byte[] Png;
    public string Report;
    public bool Background;
    [StructLayout(LayoutKind.Sequential)]
    struct Rect { public int L,T,R,B; public int Width {get{return R-L;}} public int Height {get{return B-T;}} }
    delegate bool CheckWindow(IntPtr h,IntPtr param);
    [DllImport("user32.dll")] static extern bool EnumChildWindows(IntPtr h,CheckWindow check,IntPtr param);
    [DllImport("user32.dll")] static extern bool EnumWindows(CheckWindow check,IntPtr param);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h,out Rect r);
    [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h,uint flag);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsWindowEnabled(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsHungAppWindow(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr GetDesktopWindow();
    [DllImport("user32.dll")] static extern IntPtr GetShellWindow();
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out int pid);
    [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h,IntPtr dc,uint flags);
    [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr h,int attr,out Rect value,int size);
    [DllImport("advapi32.dll")] static extern bool OpenProcessToken(IntPtr proc,int flags,out IntPtr token);
    [DllImport("advapi32.dll")] static extern bool GetTokenInformation(IntPtr token,int kind,out int value,int size,out int len);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);

    static void Need(bool ok,string message) { if(!ok) throw new InvalidOperationException(message); }
    static int Pid(IntPtr h) { int p; GetWindowThreadProcessId(h,out p); return p; }
    static void CheckOwner(Process p) {
        IntPtr token;
        Need(OpenProcessToken(p.Handle,8,out token),"Cannot verify process owner.");
        try {
            int high,len;
            Need(GetTokenInformation(token,20,out high,4,out len) && high==0,"Elevated targets are excluded.");
            using(var owner=new WindowsIdentity(token))
            using(var caller=WindowsIdentity.GetCurrent())
                Need(owner.User==caller.User,"Process is not owned by this user.");
        } finally { CloseHandle(token); }
    }
    static void Check(Process p,long stamp,string path,IntPtr h,IntPtr foreground,out Rect full,out Rect clip) {
        p.Refresh();
        Need(!p.HasExited && p.StartTime.ToUniversalTime().Ticks==stamp &&
             String.Equals(p.MainModule.FileName,path,StringComparison.OrdinalIgnoreCase) &&
             h!=IntPtr.Zero && h==p.MainWindowHandle && h!=GetDesktopWindow() && h!=GetShellWindow() &&
             Pid(h)==p.Id && GetAncestor(h,3)==h,"Process or main window changed.");
        Need(IsWindowVisible(h) && !IsIconic(h) && IsWindowEnabled(h) && !IsHungAppWindow(h),
            "Target must be responsive, visible and not minimized.");
        Need(foreground==GetForegroundWindow(),"Foreground changed during capture.");
        bool clean=true;
        EnumChildWindows(h,delegate(IntPtr x,IntPtr ignored) {
            if(IsWindowVisible(x) && Pid(x)!=p.Id) clean=false;
            return clean;
        },IntPtr.Zero);
        EnumWindows(delegate(IntPtr x,IntPtr ignored) {
            if(x!=h && IsWindowVisible(x) && GetAncestor(x,3)==h) clean=false;
            return clean;
        },IntPtr.Zero);
        Need(clean,"Close owned popups and exclude cross-process views.");
        Need(GetWindowRect(h,out full) && full.Width>0 && full.Height>0 &&
             (long)full.Width*full.Height<=40000000,"Window bounds unavailable or too large.");
        Need(DwmGetWindowAttribute(h,9,out clip,Marshal.SizeOf(typeof(Rect)))==0 &&
             clip.Width>0 && clip.Height>0 && clip.L>=full.L && clip.R<=full.R &&
             clip.T>=full.T && clip.B<=full.B,"Cannot establish visible window bounds.");
    }

    static readonly Regex Private=new Regex(
        @"password|passwd|pinCode|secret|api[_ -]?key|access[_ -]?token|verification[_ -]?code|credit[_ -]?card|passphrase|private[_ -]?key|\b(otp|cvv|pin|ssn)\b|"+
        @"\u5bc6\u7801|\u53e3\u4ee4|\u8eab\u4efd\u8bc1|\u9a8c\u8bc1\u7801|\u94f6\u884c\u5361|\u624b\u673a\u53f7|\u79c1\u94a5|\u5bc6\u94a5|\u90ae\u7bb1|"+
        @"\b1[3-9][0-9]{9}\b|\b[0-9]{15,19}[Xx]?\b|[\w.-]+@[\w.-]+\.[a-z]{2,}",
        RegexOptions.IgnoreCase|RegexOptions.CultureInvariant,TimeSpan.FromMilliseconds(100));
    static string Clean(object value) {
        string text=value as string ?? "";
        Need(text.Length<4096 && !Private.IsMatch(text),"Sensitive or oversized control. Use a sanitized test screen.");
        return text.Replace('\r',' ').Replace('\n',' ').Replace('\t',' ');
    }
    static string Inventory(IntPtr h,Rect bounds,int pid) {
        var root=E.FromHandle(h);
        Need(root.Current.ProcessId==pid,"Unexpected automation owner.");
        Need(root.FindFirst(TreeScope.Subtree,new PropertyCondition(E.IsPasswordProperty,true))==null,
            "A password control was found. Use a different view.");
        var rows=new StringBuilder();
        var cache=new CacheRequest();
        cache.TreeScope=TreeScope.Element;
        cache.AutomationElementMode=AutomationElementMode.None;
        foreach(var a in new[]{E.ProcessIdProperty,E.NameProperty,E.AutomationIdProperty,E.ControlTypeProperty,
                E.IsEnabledProperty,E.IsPasswordProperty,E.IsOffscreenProperty,E.BoundingRectangleProperty,ValuePattern.ValueProperty})
            cache.Add(a);
        using(cache.Activate()) {
            var list=root.FindAll(TreeScope.Descendants,Condition.TrueCondition);
            Need(list.Count>0 && list.Count<5000,"No inspectable controls or tree too large.");
            foreach(E x in list) {
                var c=x.Cached;
                var r=c.BoundingRectangle;
                if(c.IsOffscreen || r.IsEmpty || r.Width<1 || r.Height<1 || r.Right<=bounds.L ||
                   r.Bottom<=bounds.T || r.Left>=bounds.R || r.Top>=bounds.B) continue;
                Need(c.ProcessId==pid && !c.IsPassword,"Unexpected control owner or password field.");
                string id=Clean(c.AutomationId), name=Clean(c.Name);
                string val=Clean(x.GetCachedPropertyValue(ValuePattern.ValueProperty,true));
                string type=c.ControlType.ProgrammaticName.Replace("ControlType.","");
                rows.AppendFormat("{0},{1},{2},{3}\t{4}\t{5}\t{6}\t{7}\t{8}\r\n",
                    Math.Round(r.Left)-bounds.L,Math.Round(r.Top)-bounds.T,Math.Round(r.Width),Math.Round(r.Height),
                    type,id,name,val,c.IsEnabled);
            }
        }
        Need(rows.Length>0,"No visible control data.");
        return rows.ToString();
    }

    static Frame Read(int pid,long stamp,string path,int wait,bool allowBackground) {
        using(var p=Process.GetProcessById(pid)) {
            CheckOwner(p);
            IntPtr h=p.MainWindowHandle;
            for(int i=0;i<wait*10 && GetForegroundWindow()!=h;i++) Thread.Sleep(100);
            Rect full,clip;
            IntPtr foreground=GetForegroundWindow();
            Need(foreground==h || allowBackground,"Target is not in the foreground.");
            Check(p,stamp,path,h,foreground,out full,out clip);
            string before=Inventory(h,clip,pid);
            Action stable=delegate {
                Rect a,b;
                Check(p,stamp,path,h,foreground,out a,out b);
                Need(a.Equals(full) && b.Equals(clip),"Window moved or resized.");
            };
            var frame=new Frame { Background=foreground!=h };
            using(var bitmap=new Bitmap(full.Width,full.Height,PixelFormat.Format24bppRgb)) {
                using(var graphics=Graphics.FromImage(bitmap)) {
                    stable();
                    IntPtr dc=graphics.GetHdc();
                    try { Need(PrintWindow(h,dc,2),"Application did not render its window."); }
                    finally { graphics.ReleaseHdc(dc); }
                }
                stable();
                var crop=new Rectangle(clip.L-full.L,clip.T-full.T,clip.Width,clip.Height);
                using(var image=bitmap.Clone(crop,PixelFormat.Format24bppRgb))
                using(var stream=new MemoryStream()) {
                    image.Save(stream,ImageFormat.Png);
                    frame.Png=stream.ToArray();
                }
            }
            Need(Inventory(h,clip,pid)==before,"Visible content changed. Wait for a stable view.");
            stable();
            frame.Report=String.Format("PID {0} | {1}x{2} | startTicks {3} | UTC {4:O} | {5}\r\n",pid,clip.Width,clip.Height,stamp,DateTime.UtcNow,frame.Background?"background":"foreground")
                +"x,y,w,h\tType\tId\tText\tValue\tEnabled\r\n"+before;
            return frame;
        }
    }

    // A stalled provider or PrintWindow may block. Only the caller can publish files.
    public static Frame Capture(int pid,long stamp,string path,int wait,bool allowBackground) {
        Exception failure=null;
        Frame frame=null;
        var thread=new Thread(new ThreadStart(delegate {
            IntPtr old=IntPtr.Zero;
            try {
                old=SetThreadDpiAwarenessContext(new IntPtr(-4));
                Need(old!=IntPtr.Zero,"Per-monitor DPI v2 unavailable.");
                frame=Read(pid,stamp,path,wait,allowBackground);
            } catch(Exception e) { failure=e; }
            finally { if(old!=IntPtr.Zero) SetThreadDpiAwarenessContext(old); }
        }));
        thread.SetApartmentState(ApartmentState.MTA);
        thread.IsBackground=true;
        thread.Start();
        Need(thread.Join((wait+12)*1000),"Window or automation provider timed out.");
        if(failure!=null) throw failure;
        return frame;
    }
}
}
'@
}

$frame=[LocalEvidence.Frame]::Capture($ProcessId,$start,$exe,$WaitSeconds,$AllowStableBackground.IsPresent)
if ($frame.Background) { Write-Warning 'Background render. Check image and app state before using this evidence.' }
[void][IO.Directory]::CreateDirectory($folder)
[void](Resolve-EvidencePath $folder)
$png=$null
$txt=$null
$done=$false
try {
    $png=[IO.File]::Open($prefix+'.png','CreateNew','Write','None')
    $txt=[IO.File]::Open($prefix+'.txt','CreateNew','Write','None')
    $png.Write($frame.Png,0,$frame.Png.Length)
    $body=[Text.Encoding]::UTF8.GetBytes([char]0xfeff+$frame.Report)
    $txt.Write($body,0,$body.Length)
    $png.Flush()
    $txt.Flush()
    $done=$true
} finally {
    if ($null -ne $png) { $png.Dispose() }
    if ($null -ne $txt) { $txt.Dispose() }
    if (!$done) {
        if ($null -ne $png) { [IO.File]::Delete($prefix+'.png') }
        if ($null -ne $txt) { [IO.File]::Delete($prefix+'.txt') }
    }
}
[pscustomobject]@{ProcessId=$ProcessId; StartTicks=$start; Image=$prefix+'.png'; Controls=$prefix+'.txt'}
