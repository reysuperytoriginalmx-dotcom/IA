Set-Location "C:\JarvisIA"
git add .
$fecha = Get-Date -Format "yyyy-MM-dd HH:mm"
git commit -m "Actualizacion $fecha"
git push
Write-Host "
[LISTO] Repositorio actualizado correctamente." -ForegroundColor Green
Pause
