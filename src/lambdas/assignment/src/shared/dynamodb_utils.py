"""
Shared utilities for DynamoDB operations.
"""
import boto3
from typing import Dict, List, Any, Optional
from botocore.exceptions import ClientError
from .config import settings
from .logger import get_logger

logger = get_logger(__name__)


class DynamoDBClient:
    """Wrapper for DynamoDB operations with error handling."""
    
    def __init__(self):
        """Initialize DynamoDB client."""
        self.dynamodb = boto3.resource('dynamodb', region_name=settings.aws_region)
        self.client = boto3.client('dynamodb', region_name=settings.aws_region)
    
    def get_table(self, table_name: str):
        """
        Get DynamoDB table resource.
        
        Args:
            table_name: Name of the table
        
        Returns:
            DynamoDB table resource
        """
        return self.dynamodb.Table(table_name)
    
    def put_item(self, table_name: str, item: Dict[str, Any]) -> bool:
        """
        Put item into DynamoDB table.
        
        Args:
            table_name: Name of the table
            item: Item to insert
        
        Returns:
            True if successful, False otherwise
        """
        try:
            table = self.get_table(table_name)
            table.put_item(Item=item)
            logger.info(f"Successfully put item into {table_name}")
            return True
        except ClientError as e:
            logger.error(f"Error putting item into {table_name}: {e}")
            return False
    
    def get_item(self, table_name: str, key: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Get item from DynamoDB table.
        
        Args:
            table_name: Name of the table
            key: Primary key of the item
        
        Returns:
            Item if found, None otherwise
        """
        try:
            table = self.get_table(table_name)
            response = table.get_item(Key=key)
            return response.get('Item')
        except ClientError as e:
            logger.error(f"Error getting item from {table_name}: {e}")
            return None
    
    def query(
        self,
        table_name: str,
        key_condition_expression: str,
        expression_attribute_values: Dict[str, Any],
        expression_attribute_names: Optional[Dict[str, str]] = None,
        index_name: Optional[str] = None,
        limit: Optional[int] = None,
        scan_index_forward: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Query DynamoDB table.
        
        Args:
            table_name: Name of the table
            key_condition_expression: Key condition expression
            expression_attribute_values: Expression attribute values
            expression_attribute_names: Expression attribute names (optional)
            index_name: GSI name (optional)
            limit: Maximum number of items to return (optional)
            scan_index_forward: Sort order (True for ascending, False for descending)
        
        Returns:
            List of items
        """
        try:
            table = self.get_table(table_name)
            
            query_params = {
                'KeyConditionExpression': key_condition_expression,
                'ExpressionAttributeValues': expression_attribute_values,
                'ScanIndexForward': scan_index_forward
            }
            
            if expression_attribute_names:
                query_params['ExpressionAttributeNames'] = expression_attribute_names
            
            if index_name:
                query_params['IndexName'] = index_name
            
            if limit:
                query_params['Limit'] = limit
            
            response = table.query(**query_params)
            return response.get('Items', [])
        except ClientError as e:
            logger.error(f"Error querying {table_name}: {e}")
            return []
    
    def scan(
        self,
        table_name: str,
        filter_expression: Optional[str] = None,
        expression_attribute_values: Optional[Dict[str, Any]] = None,
        expression_attribute_names: Optional[Dict[str, str]] = None,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Scan DynamoDB table.
        
        Args:
            table_name: Name of the table
            filter_expression: Filter expression (optional)
            expression_attribute_values: Expression attribute values (optional)
            expression_attribute_names: Expression attribute names (optional)
            limit: Maximum number of items to return (optional)
        
        Returns:
            List of items
        """
        try:
            table = self.get_table(table_name)
            
            scan_params = {}
            
            if filter_expression:
                scan_params['FilterExpression'] = filter_expression
            
            if expression_attribute_values:
                scan_params['ExpressionAttributeValues'] = expression_attribute_values
            
            if expression_attribute_names:
                scan_params['ExpressionAttributeNames'] = expression_attribute_names
            
            if limit:
                scan_params['Limit'] = limit
            
            response = table.scan(**scan_params)
            items = response.get('Items', [])
            
            # Handle pagination
            while 'LastEvaluatedKey' in response:
                scan_params['ExclusiveStartKey'] = response['LastEvaluatedKey']
                response = table.scan(**scan_params)
                items.extend(response.get('Items', []))
            
            return items
        except ClientError as e:
            logger.error(f"Error scanning {table_name}: {e}")
            return []
    
    def update_item(
        self,
        table_name: str,
        key: Dict[str, Any],
        update_expression: str,
        expression_attribute_values: Dict[str, Any],
        expression_attribute_names: Optional[Dict[str, str]] = None
    ) -> bool:
        """
        Update item in DynamoDB table.
        
        Args:
            table_name: Name of the table
            key: Primary key of the item
            update_expression: Update expression
            expression_attribute_values: Expression attribute values
            expression_attribute_names: Expression attribute names (optional)
        
        Returns:
            True if successful, False otherwise
        """
        try:
            table = self.get_table(table_name)
            
            update_params = {
                'Key': key,
                'UpdateExpression': update_expression,
                'ExpressionAttributeValues': expression_attribute_values
            }
            
            if expression_attribute_names:
                update_params['ExpressionAttributeNames'] = expression_attribute_names
            
            table.update_item(**update_params)
            logger.info(f"Successfully updated item in {table_name}")
            return True
        except ClientError as e:
            logger.error(f"Error updating item in {table_name}: {e}")
            return False
    
    def delete_item(self, table_name: str, key: Dict[str, Any]) -> bool:
        """
        Delete item from DynamoDB table.
        
        Args:
            table_name: Name of the table
            key: Primary key of the item
        
        Returns:
            True if successful, False otherwise
        """
        try:
            table = self.get_table(table_name)
            table.delete_item(Key=key)
            logger.info(f"Successfully deleted item from {table_name}")
            return True
        except ClientError as e:
            logger.error(f"Error deleting item from {table_name}: {e}")
            return False
    
    def batch_write(self, table_name: str, items: List[Dict[str, Any]]) -> bool:
        """
        Batch write items to DynamoDB table.
        
        Args:
            table_name: Name of the table
            items: List of items to write
        
        Returns:
            True if successful, False otherwise
        """
        try:
            table = self.get_table(table_name)
            
            # DynamoDB batch_write has a limit of 25 items
            batch_size = 25
            for i in range(0, len(items), batch_size):
                batch = items[i:i + batch_size]
                with table.batch_writer() as writer:
                    for item in batch:
                        writer.put_item(Item=item)
            
            logger.info(f"Successfully batch wrote {len(items)} items to {table_name}")
            return True
        except ClientError as e:
            logger.error(f"Error batch writing to {table_name}: {e}")
            return False


# Global DynamoDB client instance
db_client = DynamoDBClient()


def batch_write_items(table, items: List[Dict[str, Any]]) -> bool:
    """
    Batch write items to a DynamoDB table.
    
    Args:
        table: DynamoDB table resource
        items: List of items to write
    
    Returns:
        True if successful, False otherwise
    """
    try:
        # DynamoDB batch_write has a limit of 25 items
        batch_size = 25
        total_items = len(items)
        
        for i in range(0, total_items, batch_size):
            batch = items[i:i + batch_size]
            with table.batch_writer() as writer:
                for item in batch:
                    writer.put_item(Item=item)
            
            # Progress indicator
            if (i + batch_size) % 100 == 0 or (i + batch_size) >= total_items:
                logger.info(f"Wrote {min(i + batch_size, total_items)}/{total_items} items to {table.name}")
        
        logger.info(f"Successfully batch wrote {total_items} items to {table.name}")
        return True
    except ClientError as e:
        logger.error(f"Error batch writing to {table.name}: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error batch writing to {table.name}: {e}")
        return False
