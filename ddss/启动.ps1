Write-Host "正在启动词频统计服务..." -ForegroundColor Green

$scriptPath = Join-Path $PSScriptRoot "start.py"

if (Test-Path $scriptPath) {
    & py $scriptPath
} else {
    Write-Host "错误: 找不到 start.py 文件" -ForegroundColor Red
    Read-Host "按回车键退出"
}
