# Quellen-Symbole links in rekordbox (Sammlung, SoundCloud, Geraete ...) ueber die Windows-Bedienhilfen ausloesen: kein Mauszeiger noetig.
# Die Knoepfe haben keine Namen; welcher es ist, ergibt sich aus dem festen Platz im Symbolstreifen (18 Plaetze).
# Eingabe je Zeile:  <Fenster-Handle> liste   |   <Fenster-Handle> <Platz>      Ausgabe je Zeile: ok ... | fehler ...
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$A = [System.Windows.Automation.AutomationElement]; $W = [System.Windows.Automation.TreeWalker]::ControlViewWalker
function Balken($e, $xmin, $d) {
  $c = $W.GetFirstChild($e)
  while ($c) {
    $i = $c.Current; $r = $i.BoundingRectangle
    if ($i.ControlType -eq [System.Windows.Automation.ControlType]::ScrollBar) { if ($r.X -gt $xmin -and $r.Height -gt 100) { $script:lb = $c } }
    elseif ($i.ControlType -eq [System.Windows.Automation.ControlType]::Custom -and $d -lt 12 -and $r.Right -gt $xmin -and $r.Height -gt 60) { Balken $c $xmin ($d + 1) }
    $c = $W.GetNextSibling($c)
  }
}
function Knoepfe($hwnd) {      # rekordbox meldet alle Teile als flache Liste: erst der hohe Symbolstreifen, direkt danach seine Knoepfe
  $script:sr = $null; $script:bar = $null; $script:o = @{}; $root = $A::FromHandle([IntPtr]$hwnd); Such $root $root.Current.BoundingRectangle.X 0 | Out-Null
  if (-not $script:sr) { throw 'Symbolstreifen nicht gefunden' }
  $script:o
}
function Such($e, $x0, $d) {      # der letzte hohe, schmale Bereich vor den ersten namenlosen Knoepfen ist der Symbolstreifen; seine Huellen sind in der grossen Ansicht ebenfalls hoch und schmal
  $c = $W.GetFirstChild($e)
  while ($c) {
    $i = $c.Current; $r = $i.BoundingRectangle; $isB = $i.ControlType -eq [System.Windows.Automation.ControlType]::Button
    if ($isB) {
      if ($script:sr -and -not $i.Name -and $r.X -ge $script:sr.X -and $r.Right -le $script:sr.Right + 2) { $script:o[[int][math]::Floor(($r.Y + $r.Height / 2 - $script:sr.Y) / ($script:sr.Height / 18))] = $c }
    } elseif ($script:o.Count) {
      if ($i.ControlType -eq [System.Windows.Automation.ControlType]::ScrollBar -and $r.X -lt $script:sr.X + 100) { $script:bar = $c }
      return $true
    } elseif ($r.Width -gt 30 -and $r.Width -lt 70 -and $r.Height -gt 600 -and $r.X -lt $x0 + 450) { $script:sr = $r }
    if ($d -lt 12 -and $r.X -lt $x0 + 450 -and -not $isB) { if (Such $c $x0 ($d + 1)) { return $true } }
    $c = $W.GetNextSibling($c)
  }
  return $false
}
[Console]::Out.WriteLine('bereit')
while ($null -ne ($l = [Console]::In.ReadLine())) {
  try {
    $h, $was = $l.Trim() -split ' '
    if ($was -eq 'wert' -or $was -like 'rolle:*') {      # Rollbalken der Trackliste: rollen verschiebt nur die Ansicht, nicht die Markierung
      for ($try = 0; $try -lt 2; $try++) {
        try {
          if (-not $script:lb -or $script:lbh -ne $h -or $try) { $script:lb = $null; $script:lbh = $h; $root = $A::FromHandle([IntPtr][int64]$h); Balken $root ($root.Current.BoundingRectangle.X + $root.Current.BoundingRectangle.Width / 2) 0 }
          if (-not $script:lb) { $a1 = 'ok 0 0 0'; break }
          $v = $script:lb.GetCurrentPattern([System.Windows.Automation.RangeValuePattern]::Pattern)
          if ($was -ne 'wert') { $v.SetValue([math]::Min([double]($was.Substring(6)), $v.Current.Maximum)) }
          $c = $v.Current; $a1 = 'ok ' + [int]$c.Value + ' ' + [int]$c.Maximum + ' ' + [int]$c.SmallChange; break
        } catch { $a1 = 'fehler ' + ($_.Exception.Message -replace '\s+', ' ') }
      }
      [Console]::Out.WriteLine($a1); continue
    }
    $k = Knoepfe ([int64]$h)
    if ($was -ne 'liste' -and -not $k.ContainsKey([int]$was) -and $script:bar) {      # Symbolstreifen dorthin rollen
      $v = $script:bar.GetCurrentPattern([System.Windows.Automation.RangeValuePattern]::Pattern); $v.SetValue($(if ([int]$was -lt 7) { $v.Current.Minimum } else { $v.Current.Maximum })); Start-Sleep -Milliseconds 120; $k = Knoepfe ([int64]$h)
    }
    if ($was -eq 'liste') { [Console]::Out.WriteLine('ok ' + (($k.Keys | Sort-Object | ForEach-Object { "$_@$([int]$k[$_].Current.BoundingRectangle.Y)" }) -join ' ')) }
    elseif ($k.ContainsKey([int]$was)) { $k[[int]$was].GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); [Console]::Out.WriteLine('ok') }
    else { [Console]::Out.WriteLine('fehler Symbol nicht sichtbar, vorhanden: ' + (($k.Keys | Sort-Object) -join ' ')) }
  } catch { [Console]::Out.WriteLine('fehler ' + ($_.Exception.Message -replace '\s+', ' ')) }
}
