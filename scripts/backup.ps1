
$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $PSScriptRoot
$BackupDir = Join-Path $ProjectDir "backup"

New-Item -ItemType Directory -Force -Path $BackupDir | Out-Null

$Timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$FileName = "polyclinic_$Timestamp.dump"
$ContainerFile = "/tmp/$FileName"
$LocalFile = Join-Path $BackupDir $FileName

Push-Location $ProjectDir

try {
    Write-Host "Создание резервной копии PostgreSQL..."

    docker compose exec -T db pg_dump `
        -U postgres `
        -d polyclinic_db `
        -Fc `
        -f $ContainerFile

    if ($LASTEXITCODE -ne 0) {
        throw "Ошибка создания дампа PostgreSQL"
    }

    docker compose cp "db:$ContainerFile" $LocalFile

    if ($LASTEXITCODE -ne 0) {
        throw "Ошибка копирования дампа на компьютер"
    }

    if (-not (Test-Path $LocalFile)) {
        throw "Файл резервной копии не найден"
    }

    if ((Get-Item $LocalFile).Length -eq 0) {
        throw "Файл резервной копии пуст"
    }

    docker compose exec -T db rm -f $ContainerFile

    Get-ChildItem $BackupDir -Filter "polyclinic_*.dump" |
        Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-14) } |
        Remove-Item -Force

    Write-Host "Резервная копия успешно создана:"
    Write-Host $LocalFile
}
finally {
    Pop-Location
}
