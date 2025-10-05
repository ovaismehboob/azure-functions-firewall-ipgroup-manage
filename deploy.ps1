# Deploy Python Azure Function for Blacklist Processing
# This script deploys the Python Azure Function with proper configuration

param(
    [Parameter(Mandatory=$true)]
    [string]$ResourceGroupName,
    
    [Parameter(Mandatory=$false)]
    [string]$Location = "East US",
    
    [Parameter(Mandatory=$false)]
    [string]$FunctionAppName,
    
    [Parameter(Mandatory=$false)]
    [string]$StorageAccountName
)

# Set error action preference
$ErrorActionPreference = "Stop"

Write-Host "🚀 Starting deployment of Python Azure Function..." -ForegroundColor Green

try {
    # Get current subscription context
    $context = az account show --query "{subscriptionId:id, tenantId:tenantId}" -o json | ConvertFrom-Json
    $subscriptionId = $context.subscriptionId
    $tenantId = $context.tenantId
    
    Write-Host "📋 Using subscription: $subscriptionId" -ForegroundColor Cyan
    Write-Host "📋 Using tenant: $tenantId" -ForegroundColor Cyan
    
    # Generate unique names if not provided
    if (-not $FunctionAppName) {
        $uniqueString = (Get-Random -Minimum 1000 -Maximum 9999)
        $FunctionAppName = "fab-python-func-$uniqueString"
    }
    
    if (-not $StorageAccountName) {
        $uniqueString = (Get-Random -Minimum 1000 -Maximum 9999)
        $StorageAccountName = "fabpystg$uniqueString"
    }
    
    Write-Host "📦 Function App Name: $FunctionAppName" -ForegroundColor Yellow
    Write-Host "📦 Storage Account Name: $StorageAccountName" -ForegroundColor Yellow
    
    # Deploy the Bicep template
    Write-Host "🔧 Deploying Azure resources..." -ForegroundColor Blue
    
    $deploymentResult = az deployment group create `
        --resource-group $ResourceGroupName `
        --template-file "deploy-python-function.bicep" `
        --parameters `
            functionAppName=$FunctionAppName `
            storageAccountName=$StorageAccountName `
            location=$Location `
            ipGroupResourceGroup=$ResourceGroupName `
            subscriptionId=$subscriptionId `
        --query "{functionAppName:properties.outputs.functionAppName.value, storageAccountName:properties.outputs.storageAccountName.value, principalId:properties.outputs.functionAppPrincipalId.value}" `
        -o json | ConvertFrom-Json
    
    if (-not $deploymentResult) {
        throw "Failed to deploy Azure resources"
    }
    
    Write-Host "✅ Azure resources deployed successfully!" -ForegroundColor Green
    Write-Host "📦 Function App: $($deploymentResult.functionAppName)" -ForegroundColor Cyan
    Write-Host "📦 Storage Account: $($deploymentResult.storageAccountName)" -ForegroundColor Cyan
    Write-Host "🔐 Managed Identity Principal ID: $($deploymentResult.principalId)" -ForegroundColor Cyan
    
    # Deploy the function code
    Write-Host "📤 Deploying function code..." -ForegroundColor Blue
    
    $publishResult = func azure functionapp publish $($deploymentResult.functionAppName) --python
    
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Function deployment may have encountered issues. Check the output above."
    } else {
        Write-Host "✅ Function code deployed successfully!" -ForegroundColor Green
    }
    
    # Display connection information
    Write-Host "" -ForegroundColor White
    Write-Host "🎉 Deployment completed!" -ForegroundColor Green
    Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
    Write-Host "Function App URL: https://$($deploymentResult.functionAppName).azurewebsites.net" -ForegroundColor Cyan
    Write-Host "Storage Account: $($deploymentResult.storageAccountName)" -ForegroundColor Cyan
    Write-Host "Resource Group: $ResourceGroupName" -ForegroundColor Cyan
    Write-Host "" -ForegroundColor White
    Write-Host "📝 Next Steps:" -ForegroundColor Yellow
    Write-Host "1. Upload blacklist.txt files to the 'rules' container in the storage account" -ForegroundColor White
    Write-Host "2. Monitor the function logs in the Azure portal" -ForegroundColor White
    Write-Host "3. Check the created IP Groups in the Azure portal" -ForegroundColor White
    Write-Host "" -ForegroundColor White
    Write-Host "🔍 To test locally:" -ForegroundColor Yellow
    Write-Host "1. Update local.settings.json with the storage connection string" -ForegroundColor White
    Write-Host "2. Run 'func start' to start the function locally" -ForegroundColor White
    Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Gray
    
} catch {
    Write-Error "❌ Deployment failed: $($_.Exception.Message)"
    exit 1
}