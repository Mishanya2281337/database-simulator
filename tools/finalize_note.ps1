$ErrorActionPreference = "Stop"

$docx = Join-Path "E:\PBZ\docs" "Пояснительная_записка_АРМ_аквапарка.docx"
$finalPdf = [System.IO.Path]::ChangeExtension($docx, ".pdf")
$tmpPdf = "E:\Temp\opencode\note_final.pdf"
$patchScript = Join-Path $PSScriptRoot "patch_toc_styles.py"

Write-Output "DOCX=$docx"
Write-Output "PDF=$finalPdf"

function Update-Document($path) {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $doc = $null
    try {
        $doc = $word.Documents.Open($path, $false, $false)
        Start-Sleep -Milliseconds 1200
        $ok = $false
        for ($i = 0; $i -lt 5 -and -not $ok; $i++) {
            try {
                $doc.Fields.Update() | Out-Null
                if ($doc.TablesOfContents.Count -gt 0) {
                    $doc.TablesOfContents.Item(1).Update()
                }
                $ok = $true
            } catch {
                Start-Sleep -Seconds 2
            }
        }
        if (-not $ok) { throw "Could not update fields/TOC after 5 attempts" }
        $pages = $doc.ComputeStatistics(2)
        $words = $doc.ComputeStatistics(0)
        $doc.Save()
        Write-Output "updated pages=$pages words=$words"
    } finally {
        if ($doc -ne $null) {
            try { $doc.Close($false) } catch {}
        }
        try { $word.Quit() } catch {}
    }
}

Update-Document $docx
Start-Sleep -Milliseconds 1500
python $patchScript $docx
Update-Document $docx
Start-Sleep -Milliseconds 1500

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$doc = $null
try {
    $doc = $word.Documents.Open($docx, $false, $true)
    Start-Sleep -Milliseconds 1000
    if (Test-Path $tmpPdf) { Remove-Item $tmpPdf -Force }
    $exported = $false
    for ($i = 0; $i -lt 5 -and -not $exported; $i++) {
        try {
            $doc.ExportAsFixedFormat($tmpPdf, 17)
            if (Test-Path $tmpPdf) { $exported = $true }
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    if (-not $exported) { throw "Could not export PDF after 5 attempts" }
    Write-Output "exported=True"
} finally {
    if ($doc -ne $null) {
        try { $doc.Close($false) } catch {}
    }
    try { $word.Quit() } catch {}
}
Copy-Item $tmpPdf $finalPdf -Force
Write-Output ("final size=" + (Get-Item $finalPdf).Length)
