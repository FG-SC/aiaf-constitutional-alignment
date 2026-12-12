# Insert the recorded narration into the 3-minute animation.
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

# The video is exactly 3:00. Pad a short narration with silence and trim a long one to 180 s,
# so the final MP4 never falls below the 3-minute cut or exceeds it.
ffmpeg -y -i $Video -i $Audio `
  -filter_complex "[1:a]apad[a]" `
  -map 0:v -map "[a]" `
  -c:v copy -c:a aac -b:a 192k -t 180 $Out
Write-Host "wrote $Out"
