# Mo n8n tren VM qua duong ham SSH: http://localhost:5679 tren may nay -> n8n trong VM.
# Giu cua so nay mo trong luc dung; dong cua so = dong duong ham. Khong can mo cong nao ra internet.
#   powershell -ExecutionPolicy Bypass -File deploy\gcp\mo_n8n.ps1
param([string]$Zone = "asia-southeast1-b", [string]$Vm = "autoads-n8n", [int]$Port = 5679)
Write-Host "n8n:            http://localhost:$Port"
Write-Host "Form tu khoa:   http://localhost:$Port/form/chon-tu-khoa"
# PowerShell nuot dau "--" khi goi gcloud.ps1 -> truyen co SSH bang --ssh-flag
gcloud compute ssh $Vm --zone=$Zone --quiet --strict-host-key-checking=no "--ssh-flag=-N" "--ssh-flag=-L ${Port}:localhost:5678"
