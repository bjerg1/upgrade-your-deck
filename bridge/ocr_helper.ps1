# Texterkennung von Windows als Dauerhelfer: liest Bildpfade von stdin, schreibt je eine JSON-Zeile mit Woertern
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Storage.StorageFile,Windows.Foundation,ContentType=WindowsRuntime]
$as = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Aw($op, $t) { $k = $as.MakeGenericMethod($t).Invoke($null, @($op)); [void]$k.Wait(); $k.Result }
$e = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
[Console]::Out.WriteLine('{"ready":true}')
while ($null -ne ($p = [Console]::In.ReadLine())) {
  try {
    $ms = New-Object IO.MemoryStream (,[IO.File]::ReadAllBytes($p))
    $s = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($ms)
    $d = Aw ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $b = Aw ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $r = Aw ($e.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult])
    $ms.Dispose()
    $o = New-Object System.Collections.Generic.List[string]
    foreach ($l in $r.Lines) { foreach ($w in $l.Words) { $q = $w.BoundingRect; $o.Add(('[{0},{1},{2},{3},{4}]' -f [int]$q.X, [int]$q.Y, [int]$q.Width, [int]$q.Height, (ConvertTo-Json -Compress ([string]$w.Text)))) } }
    $g = if ($null -ne $r.TextAngle) { ([double]$r.TextAngle).ToString([Globalization.CultureInfo]::InvariantCulture) } else { '0' }
    [Console]::Out.WriteLine('{"g":' + $g + ',"w":[' + ($o -join ',') + ']}')
  } catch { [Console]::Out.WriteLine('{"error":' + (ConvertTo-Json -Compress ([string]$_)) + '}') }
}
