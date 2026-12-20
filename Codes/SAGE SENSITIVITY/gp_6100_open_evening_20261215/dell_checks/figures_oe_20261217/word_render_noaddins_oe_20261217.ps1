# Word COM render with add-ins NOT loaded (Word started with /a, then attached): Word's save and PDF export hung on DELL-17
# on 2026-12-17 with add-ins loaded (EndNote's window was present in the hung process). /a changes no setting.
# Renders the figure-only extracts: markup PDF, then Word accept-all and accepted PDF. Step log render\WORD_NOADDINS.log
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$logf = Join-Path $here 'render\WORD_NOADDINS.log'
function Step($m) { ('{0:HH:mm:ss} {1}' -f (Get-Date), $m) | Out-File -Append -Encoding utf8 $logf }
$exe = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Winword.exe').'(default)'
$p = Start-Process -FilePath $exe -ArgumentList '/a', '/q', '/n' -PassThru -WindowStyle Minimized
Step ('started word pid ' + $p.Id)
$w = $null
for ($k = 0; $k -lt 60 -and $w -eq $null; $k++) { Start-Sleep -Seconds 1; try { $w = [Runtime.InteropServices.Marshal]::GetActiveObject('Word.Application') } catch {} }
Step ('attached ' + ($w -ne $null) + '; addins ' + $w.COMAddIns.Count + ' connected ' + (@($w.COMAddIns | Where-Object { $_.Connect }).Count))
$w.DisplayAlerts = 0
$out = @()
try {
  foreach ($n in @('companion_figures_oe_tracked_20261217_FIGURES_ONLY', 'companion_SI_figures_oe_tracked_20261217_FIGURES_ONLY')) {
    $doc = $w.Documents.Open((Join-Path $here ('render\' + $n + '.docx')), $false, $true, $false)
    Step ('opened ' + $n + ' revisions ' + $doc.Revisions.Count + ' shapes ' + $doc.InlineShapes.Count)
    $doc.ExportAsFixedFormat((Join-Path $here ('render\' + $n + '_markup.pdf')), 17, $false, 0, 0, 1, 1, 7)
    Step 'markup pdf'
    $doc.AcceptAllRevisions()
    $doc.ExportAsFixedFormat((Join-Path $here ('render\' + $n + '_accepted.pdf')), 17, $false, 0, 0, 1, 1, 0)
    Step ('accepted pdf; shapes ' + $doc.InlineShapes.Count)
    $doc.Close($false)
  }
} catch { Step ('ERROR ' + $_) } finally { $w.Quit(); Step 'quit' }
