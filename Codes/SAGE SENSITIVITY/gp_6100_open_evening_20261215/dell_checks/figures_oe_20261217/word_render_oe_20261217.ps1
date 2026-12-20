# Word COM render of the figure-only extracts (render\*_FIGURES_ONLY.docx), with a step log (render\WORD_STEPS.log).
# Exports: markup view PDF; then accepts all revisions in a saved copy and exports that PDF. DELL-17, 2026-12-17.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$logf = Join-Path $here 'render\WORD_STEPS.log'
function Step($m) { ('{0:HH:mm:ss} {1}' -f (Get-Date), $m) | Out-File -Append -Encoding utf8 $logf }
Step 'start'
$w = New-Object -ComObject Word.Application
Step 'word started'
$w.Visible = $false; $w.DisplayAlerts = 0
try { $w.AutomationSecurity = 3 } catch { Step ('automationsecurity: ' + $_) }
$out = @()
try {
  foreach ($n in @('companion_figures_oe_tracked_20261217_FIGURES_ONLY', 'companion_SI_figures_oe_tracked_20261217_FIGURES_ONLY')) {
    $src = Join-Path $here ('render\' + $n + '.docx')
    Step ('open ' + $n)
    $doc = $w.Documents.Open($src, $false, $true, $false)
    Step 'opened'
    $revs = $doc.Revisions.Count; $shapes = $doc.InlineShapes.Count
    Step ('revisions ' + $revs + ' inline shapes ' + $shapes)
    $doc.ExportAsFixedFormat((Join-Path $here ('render\' + $n + '_markup.pdf')), 17, $false, 0, 0, 1, 1, 7)
    Step 'markup pdf'
    $doc.AcceptAllRevisions()
    $shapesAcc = $doc.InlineShapes.Count
    Step ('accepted; inline shapes ' + $shapesAcc)
    $doc.ExportAsFixedFormat((Join-Path $here ('render\' + $n + '_accepted.pdf')), 17, $false, 0, 0, 1, 1, 0)
    Step 'accepted pdf'
    $doc.Close($false)
    $out += ('{0} revisions={1} inline_shapes_markup={2} inline_shapes_after_accept={3}' -f $n, $revs, $shapes, $shapesAcc)
  }
} catch { Step ('ERROR ' + $_) } finally { $w.Quit(); Step 'quit' }
$out | Out-File -Encoding utf8 (Join-Path $here 'render\WORD_COM.txt')
$out
