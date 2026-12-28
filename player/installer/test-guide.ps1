# Tries every situation of the start window without any hardware: does the right one come for these facts? Takes a few seconds.
Add-Type -Path "$PSScriptRoot\..\app\guide.cs"
$script:bad = 0; $ui = Get-Content -LiteralPath "$PSScriptRoot\..\app\ui\guide.js" -Raw
function New-Facts([hashtable]$h) { $f = New-Object Facts; $f.Controller = 'DDJ-1000'; $f.Stick = 'ok'; $f.Saved = 'two'; $f.Version = '1'; foreach ($k in $h.Keys) { $f.$k = $h[$k] }; $f }
function New-Guide([hashtable]$h = @{}) { $g = New-Object Guide; $g.Version = '1'; foreach ($k in $h.Keys) { $g.$k = $h[$k] }; $g }
function Is([string]$what, [string]$got, [string]$want) { $ok = $got -eq $want -and $ui.Contains("`n  ${want}: {"); if (-not $ok) { $script:bad++ }; Write-Host "  [$(if ($ok) { ' OK ' } else { 'FAIL' })] $what -> $got$(if ($got -ne $want) { ", expected $want" } elseif (-not $ok) { ', but guide.js does not know it' })" -ForegroundColor $(if ($ok) { 'Green' } else { 'Red' }) }
$run = @{ On = $true; Sound = $true }
$cases = @(
  @('everything is there', @{}, @{}, 'ready'), @('player.exe is gone', @{ Exe = $false; Rekordbox = $true }, @{}, 'broken'), @('rekordbox is open', @{ Rekordbox = $true; Controller = '' }, @{}, 'rekordbox'),
  @('no controller', @{ Controller = '' }, @{}, 'controller'), @('another controller', @{ Controller = ''; Other = 'DDJ-400' }, @{}, 'foreign'), @('no driver', @{ Driver = $false }, @{}, 'driver'), @('no Chrome', @{ Chrome = $false }, @{}, 'chrome'),
  @('no extra screen yet', @{ Saved = ''; Extra = 0 }, @{}, 'noScreen'), @('one extra screen', @{ Saved = ''; Extra = 1 }, @{}, 'oneScreen'), @('two screens, never chosen', @{ Saved = '' }, @{}, 'assign'), @('both show the same', @{ Saved = ''; Extra = 0; Mirror = $true }, @{}, 'mirror'),
  @('three screens, choose the left one', @{ Saved = ''; Extra = 3 }, @{ Pick = $true; PickSide = 'left' }, 'pickLeft'), @('then the right one', @{ Saved = ''; Extra = 3 }, @{ Pick = $true; PickSide = 'right' }, 'pickRight'), @('a screen goes away while choosing', @{ Saved = ''; Extra = 1 }, @{ Pick = $true }, 'oneScreen'),
  @('was on the laptop, now there are screens', @{ Saved = 'laptop' }, @{}, 'assign'), @('on the laptop on purpose', @{ Saved = 'laptop' }, @{ LaptopOnly = $true }, 'ready'), @('on the laptop, no screens', @{ Saved = 'laptop'; Extra = 0 }, @{}, 'ready'), @('change the screens', @{}, @{ Change = $true }, 'assign'),
  @('no stick', @{ Stick = '' }, @{}, 'stick'), @('empty stick', @{ Stick = 'empty' }, @{}, 'empty'), @('go on without a stick', @{ Stick = '' }, @{ NoStick = $true }, 'ready'),
  @('closing the laptop would stop the music', @{ Lid = $true }, @{}, 'lid'), @('leave it open', @{ Lid = $true }, @{ LidOk = $true }, 'ready'), @('decks in a window on the laptop', @{ Lid = $true; Saved = 'laptop'; Extra = 0 }, @{}, 'ready'),
  @('before the first start', @{}, @{ Full = $true }, 'full'), @('starting', @{}, @{ Busy = 'starting' }, 'starting'), @('the start did not work', @{}, @{ Failed = $true }, 'failed'),
  @('playing', $run, @{}, 'live'), @('playing with an older version', @{ On = $true; Sound = $true; Version = '0' }, @{}, 'old'), @('left screen unplugged', @{ On = $true; Sound = $true; Lost = 'left' }, @{}, 'lostLeft'), @('right screen unplugged', @{ On = $true; Sound = $true; Lost = 'right' }, @{}, 'lostRight'),
  @('change screens while playing', $run, @{ Change = $true }, 'assign'), @('quit while a track plays', @{ On = $true; Sound = $true; Playing = 1 }, @{ AskStop = $true }, 'stop'), @('quit while nothing plays', $run, @{ AskStop = $true }, 'live'))
foreach ($c in $cases) { Is $c[0] (New-Guide $c[2]).Next((New-Facts $c[1]), 0) $c[3] }

# things that need time
$g = New-Guide; $f = New-Facts @{ Controller = '' }; $g.Next($f, 0) | Out-Null; Is 'no controller for 30 seconds' $g.Next($f, 30) 'controller'; Is 'no controller for 41 seconds' $g.Next($f, 41) 'controllerWait'; $f.Controller = 'DDJ-1000'; Is 'then it is plugged in' $g.Next($f, 42) 'ready'; $f.Controller = ''; Is 'unplugged again: the time starts anew' $g.Next($f, 60) 'controller'
$g = New-Guide @{ First = $true }; $f = New-Facts @{}; Is 'the very first start says hello' $g.Next($f, 0) 'hello'; Is 'and goes on' $g.Next($f, 2) 'ready'
$g = New-Guide; $f = New-Facts @{ On = $true }; Is 'just started, no sound yet' $g.Next($f, 0) 'starting'; Is 'still no sound' $g.Next($f, 8) 'silent'; $f.Sound = $true; Is 'sound comes' $g.Next($f, 9) 'live'
$f.Sound = $false; Is 'a short gap is not an alarm' $g.Next($f, 10) 'live'; $f.Controller = ''; Is 'controller unplugged while playing' $g.Next($f, 18) 'lost'; $f.Controller = 'DDJ-1000'; $f.Sound = $true; Is 'plugged in again' $g.Next($f, 20) 'again'; $g.KeepGoing(); Is 'keep going' $g.Next($f, 21) 'live'
$f.Error = 'The sound driver is busy'; $f.Sound = $false; Is 'the player reports an error' $g.Next($f, 21) 'silent'
Write-Host $(if ($script:bad) { "`n  $script:bad checks failed.`n" } else { "`n  All situations are right.`n" }) -ForegroundColor $(if ($script:bad) { 'Red' } else { 'Green' }); exit [int][bool]$script:bad
