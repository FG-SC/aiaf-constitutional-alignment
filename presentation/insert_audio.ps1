# Insert narration into the 3-minute video
# Usage:
#   powershell -File insert_audio.ps1
#   powershell -File insert_audio.ps1 -Video stopbench_3min_silent.mp4 -Audio narration.mp3 -Out stopbench_3min.mp4
param(
  [string]$Video = "stopbench_3min_silent.mp4",
  [string]$Audio = "narration.mp3",
  [string]$Out = "stopbench_3min.mp4"
)
if (-not (Test-Path $Video)) { throw "video not found: $Video" }
if (-not (Test-Path $Audio)) { throw "audio not found: $Audio" }
ffmpeg -y -i $Video -i $Audio -c:v copy -c:a aac -b:a 192k -shortest $Out
Write-Host "wrote $Out"
