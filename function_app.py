import azure.functions as func
import logging
import os
import uuid
from datetime import datetime
from firewall_manager import FirewallManager

app = func.FunctionApp()

@app.blob_trigger(arg_name="myblob", path="rules/{name}",
                  connection="AzureWebJobsStorage")
def blob_trigger_function(myblob: func.InputStream) -> None:
    """
    Azure Function that triggers when a blob is uploaded to the 'rules' container.
    Only processes blacklist.txt files and manages Azure IP Groups.
    """
    correlation_id = str(uuid.uuid4()).replace('-', '')
    
    logging.info(f'[{correlation_id}] Python blob trigger function processed blob')
    logging.info(f'Name: {myblob.name}')
    logging.info(f'Blob size: {myblob.length} bytes')
    
    try:
        # Extract filename from the blob path
        blob_name = os.path.basename(myblob.name) if myblob.name else ""
        
        # Only process blacklist.txt files (case-insensitive)
        if not blob_name.lower().endswith('blacklist.txt'):
            logging.info(f'[{correlation_id}] Skipping file {blob_name} - not a blacklist file')
            logging.info(f'[{correlation_id}] Only files ending with "blacklist.txt" will be processed.')
            return
        
        # Log blob processing start
        logging.info(f"Contents of blacklist file '{blob_name}':")
        logging.info("---------------------------------------------")
        logging.info(f'[{correlation_id}] Processing blob {blob_name} ({myblob.length} bytes)')
        
        # Initialize FirewallManager
        firewall_manager = FirewallManager()
        logging.info("FirewallManager initialized with DefaultAzureCredential")
        
        # Read blob content line by line
        logging.info(f'[{correlation_id}] Reading blacklist file {blob_name} line by line:')
        
        ip_addresses = []
        line_count = 0
        valid_ip_count = 0
        
        # Read blob content as text
        blob_content = myblob.read().decode('utf-8')
        lines = blob_content.splitlines()
        
        for line in lines:
            line_count += 1
            
            # Progress logging every 1000 lines
            if line_count % 1000 == 0:
                logging.info(f'[{correlation_id}] Processed {line_count} lines so far')
                logging.info(f'Processed {line_count} lines...')
            
            # Clean up the line
            ip_address = line.strip()
            
            # Skip empty lines or comments
            if not ip_address or ip_address.startswith('#'):
                continue
            
            # Basic IP validation (simple check for IPv4 format)
            if _is_valid_ip(ip_address):
                ip_addresses.append(ip_address)
                valid_ip_count += 1
        
        logging.info("---------------------------------------------")
        logging.info(f"Total lines processed: {line_count}")
        logging.info(f"Total valid IP addresses: {valid_ip_count}")
        
        logging.info(f'[{correlation_id}] Successfully processed blacklist file: {blob_name}. Found {valid_ip_count} valid IP addresses.')
        
        if valid_ip_count > 0:
            # Process the blacklist and create IP Groups
            start_time = datetime.now()
            logging.info(f'[{correlation_id}] Processing {valid_ip_count} IP addresses into multiple IP Groups (5000 per group)')
            
            # Process blacklist and create IP Groups
            result = firewall_manager.process_blacklist_and_create_ip_groups(ip_addresses)
            
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds() * 1000  # Convert to milliseconds
            
            logging.info(f'[{correlation_id}] Total execution time: {execution_time:.0f}ms')
            logging.info(f'[{correlation_id}] Successfully updated {result["groups_updated"]} IP Groups from blacklist')
            
            # Log summary
            logging.info(f"Successfully processed blacklist and updated {result['groups_updated']} IP Groups:")
            for i, group_info in enumerate(result['groups'], 1):
                logging.info(f"  - {group_info['name']}: {group_info['ip_count']} IP addresses")
        else:
            logging.warning(f'[{correlation_id}] No valid IP addresses found in blacklist file: {blob_name}')
    
    except Exception as e:
        logging.error(f'[{correlation_id}] Error processing blob {myblob.name}: {str(e)}', exc_info=True)
        raise


def _is_valid_ip(ip_address: str) -> bool:
    """
    Simple IPv4 validation.
    Returns True if the string appears to be a valid IPv4 address.
    """
    try:
        parts = ip_address.split('.')
        if len(parts) != 4:
            return False
        
        for part in parts:
            if not part.isdigit():
                return False
            num = int(part)
            if num < 0 or num > 255:
                return False
        
        return True
    except:
        return False