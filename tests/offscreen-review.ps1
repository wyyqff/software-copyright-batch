# Run in a fresh Windows PowerShell -NoProfile -STA -File process.
# Synthetic detached controls only. No window creation or external application.
param([Parameter(Mandatory=$true)][string]$OutDir)
$ErrorActionPreference='Stop'
if(Test-Path -LiteralPath $OutDir){throw 'Choose a fresh test directory.'}
[void][System.IO.Directory]::CreateDirectory($OutDir)
$refs=@('WindowsBase','PresentationCore','PresentationFramework','System.Xaml')
foreach($ref in $refs){Add-Type -AssemblyName $ref}
$helper=Join-Path $PSScriptRoot '..\skills\software-copyright-batch\assets\OffscreenReview.cs'
Add-Type -TypeDefinition ([IO.File]::ReadAllText($helper)) -ReferencedAssemblies $refs
$root=[System.Windows.Controls.StackPanel]::new()
$root.Background=[System.Windows.Media.Brushes]::White
function New-TestReading([string]$key,[string]$text){
    $el=[System.Windows.Controls.TextBlock]::new()
    [System.Windows.Automation.AutomationProperties]::SetAutomationId($el,$key)
    $el.FontSize=22
    $el.Margin=[System.Windows.Thickness]::new(14)
    $el.Text=$text
    return $el
}
[void]$root.Children.Add((New-TestReading 'label' 'Test fixture'))
$value=New-TestReading 'main' '-'
[void]$root.Children.Add($value)
[void]$root.Children.Add((New-TestReading 'keep' '50'))
$scroller=[System.Windows.Controls.ScrollViewer]::new()
$button=[System.Windows.Controls.Button]::new()
$button.Content="Visible action"
[System.Windows.Automation.AutomationProperties]::SetName($button,"accessibility only")
[void]$root.Children.Add($button)
$entry=[System.Windows.Controls.ListBoxItem]::new()
[System.Windows.Automation.AutomationProperties]::SetName($entry,"Row description")
[System.Windows.Automation.AutomationProperties]::SetAutomationId($entry,"RowA")
$entry.Content=New-TestReading 'RowA.label' 'Visible row'
[void]$root.Children.Add($entry)
$scroller.Height=95
[System.Windows.Automation.AutomationProperties]::SetAutomationId($scroller,'rows')
$items=[System.Windows.Controls.StackPanel]::new()
$scroller.Content=$items
[void]$root.Children.Add($scroller)
foreach($i in 1..8){[void]$items.Children.Add((New-TestReading "r$i" "line $i"))}
foreach($i in 1..4){
    $value.Text=@('31','52','52','47')[$i-1]
    $target=Join-Path $OutDir "f$i"
    [Scb.Review.OffscreenReview]::Save($root,700,400,144,$target)
    $log=[IO.File]::ReadAllText("$target.txt")
    if($log -notmatch 'ListItemName\s+RowA\s+Row description' -or $log -notmatch 'Visible row'){throw "Missing queue context."}
    if($log -match "accessibility only" -or $log -notmatch "Visible action"){throw "Non-visible label reported."}
    if($log -notmatch '1050x600' -or $log -notmatch 'rows\.viewport' -or $log -match 'line 8'){throw 'Units or clipping failed.'}
}
$refused=$false
try{[Scb.Review.OffscreenReview]::Save($root,700,400,144,$target)}catch{$refused=$true}
if(!$refused){throw 'Replacement accepted.'}
'WPF / 4 offline pairs / 144 DPI / clipping / preserve existing files'
