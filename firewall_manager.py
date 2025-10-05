import logging
import uuid
import asyncio
from typing import List, Dict, Any
from azure.identity import DefaultAzureCredential
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.network.models import IpGroup


class FirewallManager:
    """
    Manages Azure IP Groups using the Azure Resource Manager SDK for Python.
    Handles creating, deleting, and updating IP Groups for firewall management.
    """
    
    def __init__(self):
        """Initialize the FirewallManager with Azure credentials and configuration."""
        try:
            # Use DefaultAzureCredential for authentication (works with managed identity)
            self.credential = DefaultAzureCredential()
            
            # Get configuration from environment variables
            self.subscription_id = self._get_env_variable("FirewallSettingsSubscriptionId")
            self.resource_group_name = self._get_env_variable("FirewallSettingsResourceGroupName")
            self.location = self._get_env_variable("FirewallSettingsLocation")
            
            # Initialize the Network Management Client
            self.network_client = NetworkManagementClient(
                credential=self.credential,
                subscription_id=self.subscription_id
            )
            
            logging.info("FirewallManager initialized successfully")
            
        except Exception as e:
            logging.error(f"Failed to initialize FirewallManager: {str(e)}")
            raise
    
    def _get_env_variable(self, var_name: str) -> str:
        """Get environment variable with error handling."""
        import os
        value = os.environ.get(var_name)
        if not value:
            raise ValueError(f"Environment variable {var_name} is not set")
        return value
    
    def process_blacklist_and_create_ip_groups(self, ip_addresses: List[str]) -> Dict[str, Any]:
        """
        Process a blacklist of IP addresses and update IP Groups.
        First clears IP addresses from existing IP Groups (IPGroup1-IPGroup10), then repopulates them.
        
        Args:
            ip_addresses: List of IP addresses to process
            
        Returns:
            Dictionary with processing results including groups updated and their details
        """
        correlation_id = str(uuid.uuid4()).replace('-', '')
        
        try:
            logging.info(f'[{correlation_id}] Starting ProcessBlacklistAndCreateIPGroups with {len(ip_addresses)} addresses')
            
            # Step 1: Clear IP addresses from existing IP Groups (but keep the resources)
            logging.info(f'[{correlation_id}] Clearing IP addresses from existing IP Groups (IPGroup1-IPGroup10)')
            self._clear_existing_ip_groups(correlation_id)
            
            # Step 2: Update IP Groups with new batches of 5000 IPs
            batch_size = 5000
            groups_updated = []
            
            for i in range(0, len(ip_addresses), batch_size):
                batch = ip_addresses[i:i + batch_size]
                group_number = (i // batch_size) + 1
                group_name = f"IPGroup{group_number}"
                
                logging.info(f'[{correlation_id}] Updating {group_name} with {len(batch)} addresses')
                
                # Update the IP Group with new addresses
                ip_group_result = self.create_or_update_firewall_ip_group(group_name, batch)
                
                groups_updated.append({
                    'name': group_name,
                    'ip_count': len(batch),
                    'resource_id': ip_group_result.get('id', '')
                })
                
                # Stop after 10 groups (as per original logic)
                if group_number >= 10:
                    break
            
            # Step 3: Clear any remaining IP Groups that weren't updated
            if len(groups_updated) < 10:
                logging.info(f'[{correlation_id}] Clearing remaining empty IP Groups')
                for group_number in range(len(groups_updated) + 1, 11):
                    group_name = f"IPGroup{group_number}"
                    try:
                        self.create_or_update_firewall_ip_group(group_name, [])  # Empty IP list
                        logging.info(f'[{correlation_id}] Cleared {group_name}')
                    except Exception as e:
                        logging.warning(f'[{correlation_id}] Could not clear {group_name}: {str(e)}')
            
            logging.info(f'[{correlation_id}] Successfully processed blacklist and updated {len(groups_updated)} IP Groups')
            
            return {
                'success': True,
                'groups_updated': len(groups_updated),
                'groups': groups_updated,
                'total_ips_processed': len(ip_addresses)
            }
            
        except Exception as e:
            logging.error(f'[{correlation_id}] Error in ProcessBlacklistAndCreateIPGroups: {str(e)}')
            raise
    
    def _clear_existing_ip_groups(self, correlation_id: str):
        """Clear IP addresses from existing IP Groups (IPGroup1-IPGroup10) but keep the resources."""
        for i in range(1, 11):  # IPGroup1 to IPGroup10
            group_name = f"IPGroup{i}"
            try:
                # Update the IP Group with empty IP addresses list to clear it
                self.create_or_update_firewall_ip_group(group_name, [])
                logging.info(f'[{correlation_id}] Cleared IP addresses from {group_name}')
            except Exception as e:
                # Log but don't fail if group doesn't exist - it will be created later
                logging.warning(f'[{correlation_id}] Could not clear {group_name}: {str(e)}')
    
    def create_or_update_firewall_ip_group(self, group_name: str, ip_addresses: List[str]) -> Dict[str, Any]:
        """
        Create or update an Azure IP Group with the specified IP addresses.
        
        Args:
            group_name: Name of the IP Group to create/update
            ip_addresses: List of IP addresses to include in the group
            
        Returns:
            Dictionary with the created IP Group details
        """
        correlation_id = str(uuid.uuid4()).replace('-', '')
        
        try:
            logging.info(f'[{correlation_id}] Starting CreateOrUpdateFirewallIPGroup: {group_name} in {self.resource_group_name}')
            logging.info(f'[{correlation_id}] Creating/updating IP Group: {group_name}')
            
            # Create the IP Group parameters
            ip_group_params = IpGroup(
                location=self.location,
                ip_addresses=ip_addresses,
                tags={
                    'CreatedBy': 'PythonAzureFunction',
                    'Purpose': 'BlacklistProcessing',
                    'CreatedAt': str(uuid.uuid4())  # Simple timestamp alternative
                }
            )
            
            # Create or update the IP Group
            operation = self.network_client.ip_groups.begin_create_or_update(
                resource_group_name=self.resource_group_name,
                ip_groups_name=group_name,
                parameters=ip_group_params
            )
            
            # Wait for the operation to complete
            result = operation.result()
            
            logging.info(f'[{correlation_id}] Successfully created/updated IP Group. Id: {result.id}')
            
            return {
                'id': result.id,
                'name': result.name,
                'location': result.location,
                'ip_count': len(ip_addresses)
            }
            
        except Exception as e:
            logging.error(f'[{correlation_id}] Error creating/updating IP Group {group_name}: {str(e)}')
            raise
    
    def delete_firewall_ip_group(self, group_name: str) -> bool:
        """
        Delete an Azure IP Group.
        
        Args:
            group_name: Name of the IP Group to delete
            
        Returns:
            True if deletion was successful, False otherwise
        """
        correlation_id = str(uuid.uuid4()).replace('-', '')
        
        try:
            logging.info(f'[{correlation_id}] Starting DeleteFirewallIPGroup: {group_name} in {self.resource_group_name}')
            
            # Delete the IP Group
            operation = self.network_client.ip_groups.begin_delete(
                resource_group_name=self.resource_group_name,
                ip_groups_name=group_name
            )
            
            # Wait for the operation to complete
            operation.result()
            
            logging.info(f'[{correlation_id}] Successfully deleted IP Group: {group_name}')
            return True
            
        except Exception as e:
            logging.error(f'[{correlation_id}] Error deleting IP Group {group_name}: {str(e)}')
            # Don't raise the exception for delete operations
            # The group might not exist, which is acceptable
            return False