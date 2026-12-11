# Render one prepared shot (tools/ue/11_render.py) outside the editor, in its own -game process.
# Usage (with Unreal closed):  powershell -File tools\ue\render.ps1 aerial      (or shore, aerial_loop...)
param([string]$Shot = "aerial")
$ue = "F:\EpicGames\Ark\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$proj = "E:\Portfolio\lab-ue\LabExterior\LabExterior.uproject"
& $ue $proj "/Game/Lab/Maps/Exterior" -game "-LevelSequence=/Game/Lab/Sequences/SEQ_$Shot" `
  "-MoviePipelineConfig=/Game/Lab/Render/CFG_$Shot" -windowed -ResX=1280 -ResY=720 `
  -NoLoadingScreen -nosplash -log `
  "-dpcvars=r.Nanite.Streaming.StreamingPoolSize=1800,r.Nanite.Streaming.MaxPendingPages=512,r.Streaming.PoolSize=4096" "-abslog=E:\Portfolio\lab-ue\render_$Shot.log"
exit $LASTEXITCODE
