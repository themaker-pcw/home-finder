# kakao_send.ps1 - send one text file to ONE fixed KakaoTalk (PC) chat room.
# ASCII only on purpose (Windows PowerShell 5.1 reads BOM-less files as ANSI). Korean values come from kakao-send.json (UTF-8).
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File kakao_send.ps1 [-Config kakao-send.json] -File runs\...\message.txt [-DryRun] [-NotBefore 10:00] [-IdleSec 20] [-MaxWaitMin 60] [-Detach]
# kakao-send.json : { "room": "<exact chat window title>", "search": "<text typed into the friend search box - optional, defaults to room>" }
#   No -Config = %USERPROFILE%\home-finder\kakao-send.json (the plugin's data folder, outside ~/.claude so it can be written without
#   a permission prompt); if that file is missing, the kakao-send.json NEXT TO THIS SCRIPT. Each PC keeps its own room and the
#   config never travels with the tool.
# Result line (stdout and <File>.sendlog): SENT | DRYRUN_OK | NO_MESSAGE | ALREADY_SENT | NO_CONFIG | NO_KAKAO | NO_SEARCH_BOX | NO_ROOM | DRAFT_PRESENT | NOT_CLEARED
# Rules: sends only when the opened window title equals "room" exactly; never overwrites a draft in the input box; never retries.
param([string]$Config, [string]$File, [switch]$DryRun, [string]$NotBefore = "", [int]$IdleSec = 20, [int]$MaxWaitMin = 60, [switch]$Detach)

if (-not $Config) {
  $Config = Join-Path $env:USERPROFILE "home-finder\kakao-send.json"
  if (-not (Test-Path $Config)) { $Config = Join-Path $PSScriptRoot "kakao-send.json" }
}
if (-not (Test-Path $Config)) {
  if ($File) { try { Add-Content -Path ($File + ".sendlog") -Value ((Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " NO_CONFIG kakao-send.json not found") -Encoding UTF8 } catch {} }
  "NO_CONFIG"; exit 1
}

if ($Detach) {
  $a = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-WindowStyle', 'Hidden', '-File', $PSCommandPath, '-Config', $Config, '-File', $File, '-IdleSec', $IdleSec, '-MaxWaitMin', $MaxWaitMin)
  if ($NotBefore) { $a += @('-NotBefore', $NotBefore) }
  Start-Process powershell -ArgumentList $a -WindowStyle Hidden | Out-Null
  "DETACHED"; exit 0
}

Add-Type @"
using System; using System.Text; using System.Runtime.InteropServices; using System.Collections.Generic;
public class KS {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [StructLayout(LayoutKind.Sequential)] public struct LASTINPUTINFO { public uint cbSize; public uint dwTime; }
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc p, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, EnumProc p, IntPtr l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, string l);
  [DllImport("user32.dll", EntryPoint="SendMessageW")] public static extern IntPtr SendMessageI(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll", EntryPoint="SendMessageW", CharSet=CharSet.Unicode)] public static extern IntPtr SendMessageT(IntPtr h, uint m, IntPtr w, StringBuilder l);
  public static string Text(IntPtr h) { var t = new StringBuilder(4096); SendMessageT(h, 0x000D, (IntPtr)4096, t); return t.ToString(); }
  [DllImport("user32.dll")] public static extern bool GetLastInputInfo(ref LASTINPUTINFO i);
  public static string Title(IntPtr h) { var t = new StringBuilder(512); GetWindowText(h, t, 512); return t.ToString(); }
  public static string Cls(IntPtr h) { var t = new StringBuilder(128); GetClassName(h, t, 128); return t.ToString(); }
  public static List<IntPtr> Tops(uint pid) { var r = new List<IntPtr>(); EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p); if (p == pid && IsWindowVisible(h)) r.Add(h); return true; }, IntPtr.Zero); return r; }
  public static List<IntPtr> Kids(IntPtr h, string cls) { var r = new List<IntPtr>(); EnumChildWindows(h, (c, l) => { if (IsWindowVisible(c) && Cls(c) == cls) r.Add(c); return true; }, IntPtr.Zero); return r; }
  public static uint IdleMs() { var i = new LASTINPUTINFO(); i.cbSize = (uint)Marshal.SizeOf(i); GetLastInputInfo(ref i); return (uint)Environment.TickCount - i.dwTime; }
}
"@

function Write-Result([string]$code, [string]$note = "") {
  $line = (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " " + $code + $(if ($note) { " " + $note } else { "" })
  if ($File) { try { Add-Content -Path ($File + ".sendlog") -Value $line -Encoding UTF8 } catch {} }
  $code
}
function Send-Enter([IntPtr]$h) { [KS]::PostMessage($h, 0x0100, [IntPtr]0x0D, [IntPtr]0x001C0001) | Out-Null; Start-Sleep -Milliseconds 60; [KS]::PostMessage($h, 0x0101, [IntPtr]0x0D, [IntPtr]([long]0xC01C0001)) | Out-Null }
function Set-Typed([IntPtr]$h, [string]$text) { [KS]::SendMessage($h, 0x000C, [IntPtr]0, "") | Out-Null; [KS]::SendMessage($h, 0x00C2, [IntPtr]1, $text) | Out-Null }
# An empty input box is not empty for Win32: KakaoTalk keeps its grey hint text ("enter a message" in Korean, 6 chars) in the control.
$hint = -join ([char]0xBA54, [char]0xC2DC, [char]0xC9C0, [char]0x20, [char]0xC785, [char]0xB825)
function Test-InputEmpty([IntPtr]$h) { $t = [KS]::Text($h); return ($t.Length -eq 0 -or $t -eq $hint) }

# 1. message
if (-not $File -or -not (Test-Path $File)) { Write-Result "NO_MESSAGE" | Out-Host; exit 0 }
$msg = (Get-Content -Path $File -Raw -Encoding UTF8)
if ($null -eq $msg -or $msg.Trim().Length -eq 0) { Write-Result "NO_MESSAGE" | Out-Host; exit 0 }
if (-not $DryRun -and (Test-Path ($File + ".sent"))) { Write-Result "ALREADY_SENT" | Out-Host; exit 0 }
$msg = ($msg.Trim() -replace "`r`n", "`n") -replace "`n", "`r`n"
$cfg = Get-Content -Path $Config -Raw -Encoding UTF8 | ConvertFrom-Json
$room = [string]$cfg.room; $search = [string]$cfg.search
if (-not $room) { Write-Result "NO_CONFIG" "room is empty in kakao-send.json" | Out-Host; exit 1 }
if (-not $search) { $search = $room }

# 2. wait: not before HH:mm, then until keyboard and mouse are idle
if ($NotBefore) { $t = [datetime]::ParseExact($NotBefore, "HH:mm", $null); while ((Get-Date) -lt (Get-Date).Date.Add($t.TimeOfDay)) { Start-Sleep -Seconds 20 } }
$deadline = (Get-Date).AddMinutes($MaxWaitMin)
while ([KS]::IdleMs() -lt ($IdleSec * 1000) -and (Get-Date) -lt $deadline) { Start-Sleep -Seconds 2 }

# 3. KakaoTalk main window (class EVA_Window_Dblclk, title = "KakaoTalk" in Korean, built from char codes)
$mainTitle = -join ([char]0xCE74, [char]0xCE74, [char]0xC624, [char]0xD1A1)
$p = Get-Process KakaoTalk -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Write-Result "NO_KAKAO" "process not running" | Out-Host; exit 1 }
$main = [KS]::Tops([uint32]$p.Id) | Where-Object { [KS]::Title($_) -eq $mainTitle } | Select-Object -First 1
if (-not $main) { Start-Process $p.Path; Start-Sleep -Seconds 3; $main = [KS]::Tops([uint32]$p.Id) | Where-Object { [KS]::Title($_) -eq $mainTitle } | Select-Object -First 1 }
if (-not $main) { Write-Result "NO_KAKAO" "main window not found (locked or logged out?)" | Out-Host; exit 1 }

# 4. open the room: already open? else type into the search box and press Enter
$wasOpen = $true
$win = [KS]::Tops([uint32]$p.Id) | Where-Object { [KS]::Title($_) -eq $room } | Select-Object -First 1
$box = $null
if (-not $win) {
  $wasOpen = $false
  $box = [KS]::Kids($main, "Edit") | Select-Object -First 1
  if (-not $box) { Write-Result "NO_SEARCH_BOX" | Out-Host; exit 1 }
  Set-Typed $box $search; Start-Sleep -Milliseconds 1500; Send-Enter $box; Start-Sleep -Milliseconds 2000
  $win = [KS]::Tops([uint32]$p.Id) | Where-Object { [KS]::Title($_) -eq $room } | Select-Object -First 1
  Set-Typed $box ""
}
if (-not $win) { Write-Result "NO_ROOM" "no window titled exactly as room" | Out-Host; exit 1 }

# 5. input box must be empty (never overwrite a draft)
$edit = [KS]::Kids($win, "RICHEDIT50W") | Select-Object -First 1
if (-not $edit) { Write-Result "NO_ROOM" "input box not found" | Out-Host; exit 1 }
if (-not (Test-InputEmpty $edit)) { if (-not $wasOpen) { [KS]::PostMessage($win, 0x0010, [IntPtr]0, [IntPtr]0) | Out-Null }; Write-Result "DRAFT_PRESENT" "input box not empty - nothing sent" | Out-Host; exit 1 }

if ($DryRun) { if (-not $wasOpen) { [KS]::PostMessage($win, 0x0010, [IntPtr]0, [IntPtr]0) | Out-Null }; Write-Result "DRYRUN_OK" ("chars=" + $msg.Length) | Out-Host; exit 0 }

# 6. send, verify the box emptied, close the window we opened
Set-Typed $edit $msg; Start-Sleep -Milliseconds 400; Send-Enter $edit; Start-Sleep -Milliseconds 1500
$cleared = Test-InputEmpty $edit
if (-not $wasOpen) { [KS]::PostMessage($win, 0x0010, [IntPtr]0, [IntPtr]0) | Out-Null }
if (-not $cleared) { Write-Result "NOT_CLEARED" "text still in the input box - check the chat" | Out-Host; exit 1 }
Set-Content -Path ($File + ".sent") -Value (Get-Date -Format "yyyy-MM-dd HH:mm:ss") -Encoding UTF8
Write-Result "SENT" ("chars=" + $msg.Length) | Out-Host
