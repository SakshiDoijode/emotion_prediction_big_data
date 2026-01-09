Write-Host "========================================" -ForegroundColor Green
Write-Host "   EM System - Advanced Kafka Setup" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green

Write-Host "Stopping any existing containers..." -ForegroundColor Yellow
docker-compose down

Write-Host "Cleaning up..." -ForegroundColor Yellow
docker system prune -f

Write-Host "Building Kafka image..." -ForegroundColor Yellow
docker build -t em-kafka .

Write-Host "Starting services..." -ForegroundColor Yellow
docker-compose up -d

Write-Host "Waiting for services to start (this takes 2-3 minutes)..." -ForegroundColor Yellow
Start-Sleep -Seconds 120

Write-Host "Checking services status..." -ForegroundColor Yellow
docker-compose ps

Write-Host "Initializing Kafka topics..." -ForegroundColor Yellow

# Wait for Kafka to be ready
do {
    Write-Host "Checking if Kafka is ready..." -ForegroundColor Yellow
    $result = docker exec kafka kafka-topics --bootstrap-server localhost:9092 --list 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Kafka is ready!" -ForegroundColor Green
        break
    }
    Write-Host "Kafka not ready yet, waiting 10 seconds..." -ForegroundColor Yellow
    Start-Sleep -Seconds 10
} while ($true)

Write-Host "" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host "   EM System Ready!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host "Kafka UI: http://localhost:8080" -ForegroundColor Cyan
Write-Host "EM Dashboard: http://localhost:5000" -ForegroundColor Cyan
Write-Host "" -ForegroundColor Cyan
Write-Host "Start EM application with: python app.py" -ForegroundColor Cyan