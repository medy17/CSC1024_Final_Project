param([string]$Pptx, [string]$Pdf)
# Export a .pptx to PDF with the user's own PowerPoint (real fonts, real layout).
$app = New-Object -ComObject PowerPoint.Application
try {
    $pres = $app.Presentations.Open($Pptx, $true, $false, $false)  # read-only, no window
    $pres.SaveAs($Pdf, 32)  # ppSaveAsPDF
    $pres.Close()
} finally {
    $app.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($app) | Out-Null
}
