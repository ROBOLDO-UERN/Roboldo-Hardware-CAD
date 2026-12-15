# Dismisses only Fusion Electronics "unexpected condition" assertion boxes (OK button) for a limited time,
# and logs each one. Started by Claude while running board-building scripts; touches no other window.
param([int]$Seconds = 240, [string]$Log = "$env:TEMP\fusion_asserts.log")
Add-Type @'
using System;
using System.Text;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public class FusionDlg {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  public static List<IntPtr> Find(uint target, string title) {
    var r = new List<IntPtr>();
    EnumWindows((h, l) => {
      uint pid; GetWindowThreadProcessId(h, out pid);
      if (pid == target && IsWindowVisible(h)) {
        var t = new StringBuilder(256); GetWindowText(h, t, 256);
        if (t.ToString() == title) r.Add(h);
      }
      return true; }, IntPtr.Zero);
    return r;
  }
}
'@
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$p = Get-Process Fusion360 | Select-Object -First 1
$end = (Get-Date).AddSeconds($Seconds)
$btnCond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)
while ((Get-Date) -lt $end) {
  foreach ($h in [FusionDlg]::Find([uint32]$p.Id, 'Fusion')) {
    try {
      $el = [System.Windows.Automation.AutomationElement]::FromHandle($h)
      $txt = ($el.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition) | ForEach-Object { $_.Current.Name }) -join ' '
      if ($txt -like '*Fusion Electronics has detected an unexpected condition*') {
        $m = [regex]::Match($txt, 'File: (\S+), Line (\d+)\. Condition: (\S+)')
        $btn = $el.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $btnCond)
        if ($btn -and $btn.Current.Name -eq 'OK') {
          $btn.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
          Add-Content -Path $Log -Value ("{0:HH:mm:ss} dismissed {1} line {2} {3}" -f (Get-Date), $m.Groups[1].Value, $m.Groups[2].Value, $m.Groups[3].Value)
        }
      }
    } catch { }
  }
  Start-Sleep -Milliseconds 300
}
Add-Content -Path $Log -Value ("{0:HH:mm:ss} watcher stopped" -f (Get-Date))
