# Word COM, no PDF export (Word's PDF export hung on DELL-17 on 2026-12-17, even for a two-page extract).
# For each FULL tracked copy: count revisions and inline shapes, list the image revisions (type, author), reject-all and accept-all
# in memory and count inline shapes; save the Word-accepted FIGURES_ONLY extract as docx for rendering. Step log: render\WORD_CHECK.log
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$logf = Join-Path $here 'render\WORD_CHECK.log'
function Step($m) { ('{0:HH:mm:ss} {1}' -f (Get-Date), $m) | Out-File -Append -Encoding utf8 $logf }
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
try {
  foreach ($n in @('companion_figures_oe_tracked_20261217', 'companion_SI_figures_oe_tracked_20261217')) {
    $doc = $w.Documents.Open((Join-Path $here ($n + '.docx')), $false, $true, $false)
    $img = @(); $i = 0
    foreach ($r in $doc.Revisions) { $i++; if ($r.Range.InlineShapes.Count -gt 0) { $img += ('#{0} type={1} author={2} shapes={3}' -f $i, $r.Type, $r.Author, $r.Range.InlineShapes.Count) } }
    Step ('{0}: revisions={1} inline_shapes={2} image_revisions=[{3}]' -f $n, $doc.Revisions.Count, $doc.InlineShapes.Count, ($img -join '; '))
    $doc.Revisions.RejectAll(); Step ('{0}: after reject-all inline_shapes={1}' -f $n, $doc.InlineShapes.Count); $doc.Close($false)
    $doc = $w.Documents.Open((Join-Path $here ($n + '.docx')), $false, $true, $false)
    $doc.AcceptAllRevisions(); Step ('{0}: after accept-all inline_shapes={1} revisions_left={2}' -f $n, $doc.InlineShapes.Count, $doc.Revisions.Count); $doc.Close($false)
    $doc = $w.Documents.Open((Join-Path $here ('render\' + $n + '_FIGURES_ONLY.docx')), $false, $true, $false)
    $doc.AcceptAllRevisions(); $doc.SaveAs2((Join-Path $here ('render\' + $n + '_FIGURES_ONLY_WORD_ACCEPTED.docx')), 16); $doc.Close($false)
    Step ('{0}: saved Word-accepted extract' -f $n)
  }
} catch { Step ('ERROR ' + $_) } finally { $w.Quit(); Step 'quit' }
