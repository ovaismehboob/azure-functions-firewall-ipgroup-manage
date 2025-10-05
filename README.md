# Azure Functions Blob Trigger - Firewall IP Group Manager

This Azure Function automatically processes blacklist files uploaded to Azure Blob Storage and updates Azure IP Groups for firewall management. When a blacklist.txt file is uploaded to the `rules` container, the function processes the IP addresses and distributes them across multiple IP Groups (max 5000 IPs per group).

## Features

- **Blob Trigger**: Automatically processes files when uploaded to Azure Storage
- **IP Validation**: Validates IPv4 addresses and filters out invalid entries
- **Batch Processing**: Handles large files with progress logging
- **Azure Integration**: Updates Azure IP Groups using Azure Resource Manager
- **Smart Updates**: Clears existing IP Groups and repopulates (doesn't delete resources)
- **Authentication**: Uses Azure CLI credentials for local development

## Prerequisites

### Required Software

1. **Python 3.10 or 3.11**
   - Download from [python.org](https://www.python.org/downloads/)
   - Ensure Python is added to your PATH

2. **Azure CLI**
   - Install from [docs.microsoft.com](https://docs.microsoft.com/en-us/cli/azure/install-azure-cli)
   - Login with: `az login`

3. **Azure Functions Core Tools**
   ```powershell
   npm install -g azure-functions-core-tools@4 --unsafe-perm true
   ```

4. **Node.js and npm**
   - Download from [nodejs.org](https://nodejs.org/)
   - Required for Azure Functions Core Tools

### Azure Resources Required

1. **Azure Storage Account**
   - Storage account with blob container named `rules`
   - Example: `mystorageaccount`

2. **Azure Resource Group**
   - Resource group for IP Groups
   - Example: `myresourcegroup`

3. **Azure Permissions**
   - Network Contributor role or equivalent
   - Storage Blob Data Contributor on storage account

## Local Development Setup

### 1. Clone and Navigate to Project
```powershell
cd c:\Engagements\FAB\python_funcblobtrigger
```

### 2. Create Virtual Environment
```powershell
python -m venv .venv
.venv\Scripts\Activate
```

### 3. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 4. Configure Local Settings

**Note**: The repository includes a template `local.settings.json` with dummy values for security. You'll need to create your own configuration file.

#### Option A: Copy and Rename Template
```powershell
# Copy the template and customize it
Copy-Item "local.settings.json" "my.local.settings.json"
```
Then edit `my.local.settings.json` with your actual Azure values and rename it back:
```powershell
# After editing, rename it for local development
Rename-Item "my.local.settings.json" "local.settings.json"
```

#### Option B: Create New Configuration File
Create or update `local.settings.json` with your Azure configuration:

```json
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage__accountName": "YOUR_STORAGE_ACCOUNT_NAME",
    "AzureWebJobsStorage__credential": "azurecli",
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "FUNCTIONS_EXTENSION_VERSION": "~4",
    "YOUR_STORAGE_ACCOUNT_STORAGE__accountName": "YOUR_STORAGE_ACCOUNT_NAME",
    "YOUR_STORAGE_ACCOUNT_STORAGE__credential": "azurecli",
    "AzureWebJobsSecretStorageType": "Files",
    "FirewallSettingsSubscriptionId": "YOUR_SUBSCRIPTION_ID",
    "FirewallSettingsResourceGroupName": "YOUR_RESOURCE_GROUP",
    "FirewallSettingsIpGroupName": "allowed-ips",
    "FirewallSettingsLocation": "YOUR_AZURE_REGION"
  }
}
```

**Replace the following values:**
- `YOUR_STORAGE_ACCOUNT_NAME`: Your Azure Storage account name (appears twice)
- `YOUR_SUBSCRIPTION_ID`: Your Azure subscription ID
- `YOUR_RESOURCE_GROUP`: Resource group where IP Groups will be created
- `YOUR_AZURE_REGION`: Azure region (e.g., "uaenorth", "eastus")

**Security Note**: Never commit `local.settings.json` with real values to version control. The `.gitignore` file is configured to exclude this file.

### 5. Authenticate with Azure
```powershell
az login
```

Ensure you have the correct subscription selected:
```powershell
az account set --subscription "YOUR_SUBSCRIPTION_ID"
```

### 6. Start the Function Locally
```powershell
$env:PYTHONPATH = "C:\Engagements\FAB\python_funcblobtrigger\.venv\Lib\site-packages"
func start
```

## Testing the Function

### 1. Prepare Test File
Create a test blacklist file (e.g., `test_blacklist.txt`) with IP addresses:
```
192.168.1.1
10.0.0.1
172.16.0.1
# This is a comment and will be ignored
203.0.113.1
```

### 2. Upload to Azure Storage
```powershell
az storage blob upload \
  --account-name YOUR_STORAGE_ACCOUNT_NAME \
  --container-name rules \
  --name test_blacklist.txt \
  --file test_blacklist.txt \
  --auth-mode login \
  --overwrite
```

### 3. Monitor Function Logs
The function will automatically trigger and process the file. Monitor the console output for:
- Blob detection and processing
- IP address validation and counting
- IP Group updates
- Execution time and results

## File Structure

```
python_funcblobtrigger/
├── function_app.py              # Main Azure Function entry point
├── firewall_manager.py          # Azure IP Group management logic
├── requirements.txt             # Python dependencies
├── host.json                   # Azure Functions host configuration
├── local.settings.json         # Local development settings
├── README.md                   # This file
├── blacklist.txt              # Sample blacklist file
├── test_blacklist.txt         # Test file for development
└── .venv/                     # Virtual environment (created locally)
```

## Configuration Details

### Environment Variables
- `FirewallSettingsSubscriptionId`: Azure subscription ID
- `FirewallSettingsResourceGroupName`: Resource group for IP Groups
- `FirewallSettingsLocation`: Azure region for resources
- `AzureWebJobsStorage__accountName`: Storage account name
- `AzureWebJobsStorage__credential`: Authentication method (azurecli for local)

### IP Group Naming Convention
- IP Groups are named: `IPGroup1`, `IPGroup2`, ..., `IPGroup10`
- Each group can contain up to 5000 IP addresses
- Maximum 10 groups supported (50,000 total IPs)

## Troubleshooting

### Common Issues

1. **Import Errors**
   - Ensure virtual environment is activated
   - Verify all packages are installed: `pip install -r requirements.txt`

2. **Authentication Errors**
   - Run `az login` to authenticate
   - Verify correct subscription: `az account show`
   - Check Azure permissions on resources

3. **Storage Connection Issues**
   - Verify storage account name in `local.settings.json`
   - Ensure `rules` container exists
   - Check storage account permissions

4. **Function Not Triggering**
   - Verify blob files end with `blacklist.txt`
   - Check function logs for errors
   - Ensure storage connection is configured correctly

### Debug Mode
To enable verbose logging, add to `local.settings.json`:
```json
{
  "Values": {
    "AzureFunctionsJobHost__logging__LogLevel__Default": "Debug"
  }
}
```

## Deploying to Azure Function App

This section covers deploying the function to Azure for production use.

### Prerequisites for Deployment

1. **Azure CLI authenticated** with deployment permissions
2. **Function tested locally** and working correctly
3. **Azure resources created** (Storage Account, Resource Group)
4. **Proper Azure permissions** for the deployment user

### Deployment Options

#### Option 1: Using Bicep Template (Recommended)

A Bicep template (`deploy-python-function.bicep`) is included for infrastructure-as-code deployment.

```powershell
# Deploy infrastructure and function app
az deployment group create \
  --resource-group YOUR_RESOURCE_GROUP \
  --template-file deploy-python-function.bicep \
  --parameters \
    functionAppName="fab-firewall-function" \
    storageAccountName="YOUR_STORAGE_ACCOUNT" \
    subscriptionId="YOUR_SUBSCRIPTION_ID"
```

#### Option 2: Manual Azure Function App Creation

##### 1. Create Function App
```powershell
# Set variables
$resourceGroup = "YOUR_RESOURCE_GROUP"
$functionAppName = "fab-firewall-function"
$storageAccount = "YOUR_STORAGE_ACCOUNT"
$location = "uaenorth"  # or your preferred region

# Create Function App
az functionapp create \
  --resource-group $resourceGroup \
  --consumption-plan-location $location \
  --runtime python \
  --runtime-version "3.11" \
  --functions-version 4 \
  --name $functionAppName \
  --storage-account $storageAccount \
  --disable-app-insights false
```

##### 2. Enable System Managed Identity
```powershell
az functionapp identity assign \
  --name $functionAppName \
  --resource-group $resourceGroup
```

##### 3. Configure Application Settings
```powershell
# Configure function app settings
az functionapp config appsettings set \
  --name $functionAppName \
  --resource-group $resourceGroup \
  --settings \
    "FirewallSettingsSubscriptionId=YOUR_SUBSCRIPTION_ID" \
    "FirewallSettingsResourceGroupName=YOUR_RESOURCE_GROUP" \
    "FirewallSettingsLocation=uaenorth" \
    "FUNCTIONS_EXTENSION_VERSION=~4" \
    "FUNCTIONS_WORKER_RUNTIME=python" \
    "SCM_DO_BUILD_DURING_DEPLOYMENT=1" \
    "ENABLE_ORYX_BUILD=1"
```

##### 4. Grant Permissions to Managed Identity
```powershell
# Get the managed identity principal ID
$principalId = az functionapp identity show \
  --name $functionAppName \
  --resource-group $resourceGroup \
  --query principalId \
  --output tsv

# Assign Network Contributor role for IP Group management
az role assignment create \
  --assignee $principalId \
  --role "Network Contributor" \
  --scope "/subscriptions/YOUR_SUBSCRIPTION_ID/resourceGroups/YOUR_RESOURCE_GROUP"

# Assign Storage Blob Data Contributor for blob access
az role assignment create \
  --assignee $principalId \
  --role "Storage Blob Data Contributor" \
  --scope "/subscriptions/YOUR_SUBSCRIPTION_ID/resourceGroups/YOUR_RESOURCE_GROUP/providers/Microsoft.Storage/storageAccounts/YOUR_STORAGE_ACCOUNT"
```

### Deploy Function Code

#### Method 1: Using Azure Functions Core Tools
```powershell
# Ensure you're in the function directory
cd c:\Engagements\FAB\python_funcblobtrigger

# Ensure virtual environment is activated
.venv\Scripts\Activate

# Deploy to Azure
func azure functionapp publish $functionAppName --python
```

#### Method 2: Using Azure CLI with ZIP deployment
```powershell
# Create deployment package (exclude .venv and other unnecessary files)
Compress-Archive -Path function_app.py,firewall_manager.py,requirements.txt,host.json -DestinationPath deployment.zip -Force

# Deploy the ZIP file
az functionapp deployment source config-zip \
  --resource-group $resourceGroup \
  --name $functionAppName \
  --src deployment.zip
```

### Post-Deployment Configuration

#### 1. Configure Storage Connection
```powershell
# Set the storage connection for blob trigger
az functionapp config appsettings set \
  --name $functionAppName \
  --resource-group $resourceGroup \
  --settings "YOUR_STORAGE_ACCOUNT_STORAGE__serviceUri=https://YOUR_STORAGE_ACCOUNT.blob.core.windows.net"
```

#### 2. Verify Deployment
```powershell
# Check function status
az functionapp list-functions \
  --name $functionAppName \
  --resource-group $resourceGroup

# View logs
az functionapp log tail \
  --name $functionAppName \
  --resource-group $resourceGroup
```

### Testing in Production

#### 1. Upload Test File
```powershell
# Upload a test blacklist file to trigger the function
az storage blob upload \
  --account-name YOUR_STORAGE_ACCOUNT \
  --container-name rules \
  --name production_test_blacklist.txt \
  --file test_blacklist.txt \
  --auth-mode login \
  --overwrite
```

#### 2. Monitor Function Execution
```powershell
# View function logs in real-time
az functionapp log tail \
  --name $functionAppName \
  --resource-group $resourceGroup

# Check Application Insights (if enabled)
# Navigate to Azure Portal → Function App → Application Insights → Logs
```

### Production Considerations

#### Security
- **Managed Identity**: Function uses system-assigned managed identity (no keys/secrets)
- **RBAC**: Minimal permissions - only Network Contributor and Storage Blob Data Contributor
- **Network Security**: Consider using Private Endpoints for storage account
- **Function Authentication**: Enable if the function app needs to be secured

#### Monitoring
- **Application Insights**: Enabled by default for monitoring and alerting
- **Log Analytics**: Configure for centralized logging
- **Alerts**: Set up alerts for function failures or performance issues

#### Performance
- **Consumption Plan**: Automatically scales based on demand
- **Timeout**: Default 5-minute timeout (configurable up to 10 minutes)
- **Memory**: Automatically allocated based on usage patterns

#### Cost Optimization
- **Consumption Billing**: Pay only for execution time
- **Storage Costs**: Monitor blob storage usage and implement lifecycle policies
- **Resource Cleanup**: Regularly review and clean unused resources

### Troubleshooting Production Issues

#### Common Deployment Issues
1. **Build Failures**: Check SCM_DO_BUILD_DURING_DEPLOYMENT setting
2. **Permission Errors**: Verify managed identity role assignments
3. **Storage Issues**: Check storage connection strings and container permissions
4. **Import Errors**: Ensure requirements.txt includes all dependencies

#### Monitoring and Logging
```powershell
# View detailed logs
az monitor activity-log list \
  --resource-group $resourceGroup \
  --resource $functionAppName \
  --start-time "2024-01-01T00:00:00Z"

# Check function app health
az functionapp show \
  --name $functionAppName \
  --resource-group $resourceGroup \
  --query "{state:state,hostNames:defaultHostName}"
```

### Cleanup Resources
```powershell
# Delete function app (if needed)
az functionapp delete \
  --name $functionAppName \
  --resource-group $resourceGroup

# Delete resource group (WARNING: Deletes all resources)
az group delete --name $resourceGroup --yes
```

## ⚠️ Production Readiness Disclaimer

**IMPORTANT**: This code is currently **NOT production ready** and requires thorough testing and additional development before being deployed in a production environment. Please conduct comprehensive testing to ensure it meets your specific requirements and operational standards.

**Remember**: Production readiness is not just about code functionality—it encompasses security, reliability, maintainability, and operational excellence. Always validate that the solution meets your organization's specific requirements and standards before deployment.