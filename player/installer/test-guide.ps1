# Tries every situation of the start window without any hardware: does the right one come for these facts? Takes a few seconds.
Add-Type -Path "$PSScriptRoot\..\app\guide.cs", "$PSScriptRoot\..\app\choices.cs" -ReferencedAssemblies System.Web.Extensions
$script:bad = 0; $ui = Get-Content -LiteralPath "$PSScriptRoot\..\app\ui\guide.js" -Raw
function New-Facts([hashtable]$h) { $f = New-Object Facts; $f.Controller = 'DDJ-1000'; $f.Stick = 'ok'; $f.Saved = 'two'; $f.Version = '1'; foreach ($k in $h.Keys) { $f.$k = $h[$k] }; $f }
function New-Guide([hashtable]$h = @{}) { $g = New-Object Guide; $g.Version = '1'; $g.TapOk = -not $script:last; $g.CloseOk = -not $script:last; foreach ($k in $h.Keys) { $g.$k = $h[$k] }; $g }
function Is([string]$what, [string]$got, [string]$want) { $ok = $got -eq $want -and $ui.Contains("`n  ${want}: {"); if (-not $ok) { $script:bad++ }; Write-Host "  [$(if ($ok) { ' OK ' } else { 'FAIL' })] $what -> $got$(if ($got -ne $want) { ", expected $want" } elseif (-not $ok) { ', but guide.js does not know it' })" -ForegroundColor $(if ($ok) { 'Green' } else { 'Red' }) }
$run = @{ On = $true; Sound = $true }
$cases = @(
  @('everything is there', @{}, @{}, 'ready'), @('player.exe is gone', @{ Exe = $false; Rekordbox = $true }, @{}, 'broken'), @('rekordbox is open', @{ Rekordbox = $true; Controller = '' }, @{}, 'rekordbox'),
  @('no controller', @{ Controller = '' }, @{}, 'controller'), @('another controller', @{ Controller = ''; Other = 'DDJ-400' }, @{}, 'foreign'), @('no driver', @{ Driver = $false }, @{}, 'driver'), @('no Chrome', @{ Chrome = $false }, @{}, 'chrome'),
  @('no extra screen yet', @{ Saved = ''; Extra = 0 }, @{}, 'noScreen'), @('one extra screen', @{ Saved = ''; Extra = 1 }, @{}, 'oneScreen'), @('two screens, never chosen', @{ Saved = '' }, @{}, 'assign'), @('both show the same', @{ Saved = ''; Extra = 0; Mirror = $true }, @{}, 'mirror'),
  @('three screens, choose the left one', @{ Saved = ''; Extra = 3 }, @{ Pick = $true; PickSide = 'left' }, 'pickLeft'), @('then the right one', @{ Saved = ''; Extra = 3 }, @{ Pick = $true; PickSide = 'right' }, 'pickRight'), @('a screen goes away while choosing', @{ Saved = ''; Extra = 1 }, @{ Pick = $true }, 'oneScreen'),
  @('on the laptop on purpose', @{ Saved = 'laptop' }, @{}, 'ready'), @('laptop closed at the very first start', @{ Saved = ''; Here = $true }, @{}, 'assignHere'), @('screens connected while playing on the laptop', @{ On = $true; Sound = $true; New = $true; Saved = '' }, @{}, 'newScreens'), @('on the laptop, no screens', @{ Saved = 'laptop'; Extra = 0 }, @{}, 'ready'), @('change the screens', @{}, @{ Change = $true }, 'assign'),
  @('no stick', @{ Stick = '' }, @{}, 'stick'), @('empty stick', @{ Stick = 'empty' }, @{}, 'empty'), @('go on without a stick', @{ Stick = '' }, @{ NoStick = $true }, 'ready'),
  @('before the start: no word about the lid', @{ Lid = $true; Laptop = $true }, @{}, 'ready'), @('decks in a window on the laptop', @{ Lid = $true; Saved = 'laptop'; Extra = 0 }, @{}, 'ready'),
  @('before the first start', @{}, @{ Full = $true }, 'full'), @('starting', @{}, @{ Busy = 'starting' }, 'starting'), @('the start did not work', @{}, @{ Failed = $true }, 'failed'),
  @('playing', $run, @{}, 'live'), @('playing with an older version', @{ On = $true; Sound = $true; Version = '0' }, @{}, 'old'), @('left screen unplugged', @{ On = $true; Sound = $true; Lost = 'left' }, @{}, 'lostLeft'), @('right screen unplugged', @{ On = $true; Sound = $true; Lost = 'right' }, @{}, 'lostRight'),
  @('change screens while playing', $run, @{ Change = $true }, 'assign'), @('quit while a track plays', @{ On = $true; Sound = $true; Playing = 1 }, @{ AskStop = $true }, 'stop'), @('quit while nothing plays', $run, @{ AskStop = $true }, 'live'))

foreach ($c in $cases) { Is $c[0] (New-Guide $c[2]).Next((New-Facts $c[1]), 0) $c[3] }

# which choice counts for these screens? (report "Einrichtung", findings 2 to 4)
function Same([string]$what, $got, $want) { if ("$got" -ne "$want") { $script:bad++ }; Write-Host "  [$(if ("$got" -eq "$want") { ' OK ' } else { 'FAIL' })] $what -> '$got'" -ForegroundColor $(if ("$got" -eq "$want") { 'Green' } else { 'Red' }) }
Same 'tried on the laptop, then two screens: ask' ([Guide]::Choice('laptop', $false, $false, 2)) ''; Same 'the same screens as when it was answered: keep' ([Guide]::Choice('laptop', $false, $true, 2)) 'laptop'
Same 'one screen, then a second one: ask' ([Guide]::Choice('one', $false, $false, 2)) ''; Same 'one of two is missing: ask' ([Guide]::Choice('two', $true, $false, 1)) ''; Same 'laptop closed, both deck screens there: keep' ([Guide]::Choice('two', $false, $false, 1)) 'two'; Same 'a TV on top of two deck screens: keep' ([Guide]::Choice('two', $false, $false, 3)) 'two'
function At([string[]]$s) { $l = New-Object 'System.Collections.Generic.List[int[]]'; foreach ($x in $s) { $l.Add([int[]]($x -split ',')) }; , $l }
Same 'laptop open: work on its screen' ([Guide]::Work((At '0,0,1920,1080', '-1024,0,1024,600', '1920,0,1024,600'), 0)) 0; Same 'laptop open, a deck screen is the main one' ([Guide]::Work((At '0,0,1024,600', '1024,0,1920,1080'), 1)) 1
Same 'laptop closed, only deck screens: nowhere' ([Guide]::Work((At '0,0,1024,600', '1024,0,1024,600'), -1)) -1; Same 'laptop closed at a desk with a monitor' ([Guide]::Work((At '0,0,1024,600', '1024,0,2560,1440', '3584,0,1024,600'), -1)) 1; Same 'only one screen at all' ([Guide]::Work((At '0,0,1024,600'), -1)) 0

# whole evenings: which screens are connected, what is shown, what is remembered
$tmp = Join-Path ([IO.Path]::GetTempPath()) "uyd-choices-$PID"
function New-Evening { if (Test-Path $tmp) { Remove-Item $tmp -Recurse }; New-Object Choices $tmp }
function Now($c, [string]$ids, [int]$extra) { $l = New-Object 'System.Collections.Generic.List[string]'; $ids -split ' ' | ForEach-Object { $l.Add($_) }; $c.Look($l, $extra); "$($c.Kind)$(if ($c.New) { '+new' })$(if ($c.Lost) { " -$($c.Lost)" })" }
function Choose($c, [object[]]$what) { $l = New-Object 'System.Collections.Generic.List[System.Collections.Generic.Dictionary[string,object]]'; foreach ($w in $what) { $d = New-Object 'System.Collections.Generic.Dictionary[string,object]'; $d['role'] = [int]$w[0]; $d['id'] = [string]$w[1]; $d['main'] = [bool]$w[2]; $d['at'] = '0,0,1,1'; $d['turn'] = 0; $l.Add($d) }; $c.Save($l) }
function File-Roles { (@((Get-Content "$tmp\screens.json" -Raw | ConvertFrom-Json).screens) | Sort-Object role | ForEach-Object { "$($_.role)$($_.id)" }) -join ' ' }
$c = New-Evening; Same 'first start' (Now $c 'lap a b' 2) ''
$c = New-Evening; Now $c 'lap' 0 | Out-Null; Choose $c @(, @(3, 'lap', $true)); Same 'finding 2: tried on the laptop' (Now $c 'lap' 0) 'laptop'; Same 'finding 2: then two screens, ask' (Now $c 'lap a b' 2) '+new'; $c.Stay(); Same 'leave it: not asked again' (Now $c 'lap a b' 2) 'laptop'
$c = New-Evening; Now $c 'lap a b' 2 | Out-Null; Choose $c @(@(1, 'a', $false), @(2, 'b', $false)); Same 'finding 3: two screens' (Now $c 'lap a b' 2) 'two'; Same 'finding 3: one is missing, ask' (Now $c 'lap a' 1) ' -right'; Choose $c @(, @(3, 'a', $false)); Same 'finding 3: only one tonight' (Now $c 'lap a' 1) 'one'
Same 'finding 3: both are back' (Now $c 'lap a b' 2) 'two+new'; $c.Use(); Same 'finding 3: the old setup is used again' (File-Roles) '1a 2b'; Same 'finding 3: nothing to ask' (Now $c 'lap a b' 2) 'two'; Same 'laptop closed afterwards' (Now $c 'a b' 2) 'two'; Same 'both decks and a TV' (Now $c 'lap a b tv' 3) 'two'
$c = New-Evening; Now $c 'a b' 2 | Out-Null; Choose $c @(@(1, 'b', $false), @(2, 'a', $false)); Same 'finding 4: closed at the first start, both full screen' (Now $c 'a b' 2) 'two'; Same 'finding 4: later the laptop is open' (Now $c 'lap a b' 2) 'two'
$c = New-Evening; New-Item -ItemType Directory $tmp | Out-Null; Set-Content "$tmp\screens.json" '{"screens":[{"id":"a","role":3}],"with":"a|b|lap"}'; Same 'chosen with Setup.cmd: counts at the first look' (Now $c 'lap a b' 2) 'one'; Same 'and at the second' (Now $c 'lap a b' 2) 'one'
$c = New-Evening; Now $c 'lap a' 1 | Out-Null; Choose $c @(, @(3, 'a', $false)); Same 'one screen, unplugged while playing' (Now $c 'lap' 0) ' -both'
Set-Content "$tmp\screens.json" 'broken {' ; Same 'a broken file only means: known sets still count' (Now $c 'lap a' 1) 'one'
Remove-Item $tmp -Recurse
Is 'the only screen is unplugged while playing' (New-Guide).Next((New-Facts @{ On = $true; Sound = $true; Lost = 'both' }), 0) 'lostOne'; Is 'laptop closed: no word about closing it' (New-Guide).Next((New-Facts @{ Lid = $true; Here = $true }), 0) 'ready'

# things that need time
$g = New-Guide; $f = New-Facts @{ Controller = '' }; $g.Next($f, 0) | Out-Null; Is 'no controller for 30 seconds' $g.Next($f, 30) 'controller'; Is 'no controller for 41 seconds' $g.Next($f, 41) 'controllerWait'; $f.Controller = 'DDJ-1000'; Is 'then it is plugged in' $g.Next($f, 42) 'ready'; $f.Controller = ''; Is 'unplugged again: the time starts anew' $g.Next($f, 60) 'controller'
$g = New-Guide @{ First = $true }; $f = New-Facts @{}; Is 'the very first start says hello' $g.Next($f, 0) 'hello'; Is 'and goes on' $g.Next($f, 2) 'ready'
$g = New-Guide; $f = New-Facts @{ On = $true }; Is 'just started, no sound yet' $g.Next($f, 0) 'starting'; Is 'still no sound' $g.Next($f, 8) 'silent'; $f.Sound = $true; Is 'sound comes' $g.Next($f, 9) 'live'
$f.Sound = $false; Is 'a short gap is not an alarm' $g.Next($f, 10) 'live'; $f.Controller = ''; Is 'controller unplugged while playing' $g.Next($f, 18) 'lost'; $f.Controller = 'DDJ-1000'; $f.Error = 'Controller connected. The sound is starting.'; Is 'plugged in again: the player connects it by itself' $g.Next($f, 20) 'again'; $f.Error = ''; $f.Sound = $true; Is 'the sound is back, nothing to click' $g.Next($f, 24) 'live'
$f.Sound = $false; $f.Controller = ''; $f.Error = 'Controller disconnected. Check the USB cable.'; Is 'unplugged a second time: said at once' $g.Next($f, 30) 'lost'; $f.Controller = 'DDJ-1000'; $f.Error = 'The audio driver does not answer.'; Is 'plugged in, the driver needs time' $g.Next($f, 40) 'again'; Is 'it takes too long: now it asks for help' $g.Next($f, 56) 'silent'; $f.Error = ''; $f.Sound = $true; Is 'then it works after all' $g.Next($f, 57) 'live'
# the last steps: touch first, then the lid
$script:last = $true      # from here the last steps are not done yet
function Tap([string]$what, $g, $f, [string]$device, [string]$at, [string]$want) { $g.Tapped($f, $device, $at); Is $what $g.Next($f, 1) $want }
function End([hashtable]$h = @{}) { $script:g = New-Guide; $all = @{ On = $true; Sound = $true; Touch = 2; Laptop = $true }; foreach ($k in $h.Keys) { $all[$k] = $h[$k] }; $script:f = New-Facts $all; $script:g.Next($script:f, 1) }
Is 'the sound runs: tap the left one' (End) 'tapLeft'; Tap 'it arrived' $g $f 'a' 'left' 'tapRight'; Tap 'the left one once more changes nothing' $g $f 'a' 'left' 'tapRight'; Tap 'both work: the laptop may be closed' $g $f 'b' 'right' 'canClose'; $g.CloseOk = $true; Is 'got it' $g.Next($f, 2) 'live'
$f.Touch = 1; Is 'later one USB cable is missing' $g.Next($f, 3) 'noTouch'; Same 'one of two' $g.Side 'one'; $f.Touch = 2; Is 'it is back: nothing to tap again' $g.Next($f, 4) 'live'
$h = New-Guide @{ TapOk = $true; Seen = 2; CloseOk = $true }; Is 'the next evening: nothing is asked' $h.Next($f, 1) 'live'
End @{ Lid = $true } | Out-Null; $g.Tapped($f, 'a', 'left'); Tap 'closing it would stop the music' $g $f 'b' 'right' 'lid'; $f.Lid = $false; Is 'the lid was set to do nothing' $g.Next($f, 2) 'canClose'; $f.Lid = $true; $g.LidOk = $true; Is 'leave it open' $g.Next($f, 3) 'live'
End @{ Laptop = $false; Lid = $true } | Out-Null; $g.Tapped($f, 'a', 'left'); Tap 'laptop closed with a third monitor: no word about it' $g $f 'b' 'right' 'live'; Is 'only deck screens, nothing to click' (End @{ Here = $true; Laptop = $false }) 'live'; Is 'decks in a window on the laptop' (End @{ Saved = 'laptop'; Extra = 0; Touch = 0 }) 'live'
Is 'no screen has touch' (End @{ Touch = 0 }) 'noTouch'; Same 'both' $g.Side ''; $g.Skip($f); Is 'go on without: no word about closing' $g.Next($f, 2) 'live'; $f.Touch = 2; Is 'then the cables come' $g.Next($f, 3) 'tapLeft'
Is 'one of two has touch: find out which' (End @{ Touch = 1 }) 'tapLeft'; Tap 'the left one works, so the right one does not' $g $f 'a' 'left' 'noTouch'; Same 'the right one' $g.Side 'right'; $f.Touch = 2; Is 'its cable is in' $g.Next($f, 2) 'tapRight'
End @{ Touch = 1 } | Out-Null; $g.Nothing($f); Is 'nothing happens on the left' $g.Next($f, 2) 'noTouch'; Same 'the left one' $g.Side 'left'; $f.Touch = 2; Is 'its cable is in, once more' $g.Next($f, 3) 'tapLeft'
End | Out-Null; Tap 'the left finger lands on the right' $g $f 'a' 'right' 'tapWrong'; End | Out-Null; $g.Tapped($f, 'a', 'left'); Tap 'both fingers land on the left' $g $f 'b' 'left' 'tapWrong'; End | Out-Null; Tap 'the finger lands on the laptop' $g $f 'a' 'other' 'tapWrong'; $g.Retap(); Is 'fixed: from the start' $g.Next($f, 2) 'tapLeft'
Is 'one screen for both sides' (End @{ Saved = 'one'; Extra = 1; Touch = 1 }) 'tapOne'; Tap 'it works' $g $f 'a' 'left' 'canClose'; Is 'one screen without touch' (End @{ Saved = 'one'; Extra = 1; Touch = 0 }) 'noTouch'
$g = New-Guide; $f = New-Facts @{ On = $true; Rekordbox = $true }; $g.Next($f, 0) | Out-Null; Is 'no sound, and rekordbox is open' $g.Next($f, 9) 'rekordbox'; $script:last = $false

$g = New-Guide; $f = New-Facts @{ Saved = ''; Extra = 0; Touch = 2 }; Is 'touch answers, the picture may still come' $g.Next($f, 0) 'noScreen'; Is 'power, but no picture' $g.Next($f, 9) 'noPicture'; $f.Extra = 1; Is 'one picture came' $g.Next($f, 10) 'onePicture'; $f.Extra = 2; Is 'both came' $g.Next($f, 11) 'assign'; $f.Extra = 1; Is 'one goes away: a new wait' $g.Next($f, 12) 'oneScreen'
$g = New-Guide; $f = New-Facts @{ Saved = ''; Extra = 1; Touch = 1 }; $g.Next($f, 0) | Out-Null; Is 'one screen with picture and touch is fine' $g.Next($f, 20) 'oneScreen'; $g = New-Guide; $f = New-Facts @{ Saved = ''; Extra = 0; Touch = 0 }; $g.Next($f, 0) | Out-Null; Is 'nothing is connected' $g.Next($f, 20) 'noScreen'
$g = New-Guide; $f = New-Facts @{ On = $true; Sound = $true }; $g.Next($f, 9) | Out-Null
$f.Error = 'The sound driver is busy'; $f.Sound = $false; Is 'the player reports an error' $g.Next($f, 21) 'silent'
Write-Host $(if ($script:bad) { "`n  $script:bad checks failed.`n" } else { "`n  All situations are right.`n" }) -ForegroundColor $(if ($script:bad) { 'Red' } else { 'Green' }); exit [int][bool]$script:bad
