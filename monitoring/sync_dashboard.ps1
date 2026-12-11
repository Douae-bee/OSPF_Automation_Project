$key = "$env:USERPROFILE\.ssh\gns3_dashboard"
$vm = "gns3@192.168.56.101"
$file = "$PSScriptRoot\logs\monitoring.csv"

while ($true) {

    # Find the Docker container
    $id = ssh -i $key -o BatchMode=yes $vm "sudo -n docker ps -q --filter name=ospf-automation-1"

    if ($LASTEXITCODE -eq 0 -and $id) {

        # Retrieve monitoring results
        $data = ssh -i $key -o BatchMode=yes $vm "sudo -n docker exec $id cat /workspace/logs/monitoring.csv"

        if ($LASTEXITCODE -eq 0 -and $data) {

            $data | Set-Content "$file.tmp" -Encoding ASCII
            Move-Item "$file.tmp" $file -Force

            Write-Host "[OK] CSV updated - $(Get-Date)" -ForegroundColor Green

        } else {
            Write-Host "[ERROR] CSV transfer failed" -ForegroundColor Red
        }

    } else {
        Write-Host "[ERROR] Docker container unavailable" -ForegroundColor Red
    }

    Start-Sleep -Seconds 30
}