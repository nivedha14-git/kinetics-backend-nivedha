"""
Google Sheets node for reading data from Google Sheets.

Node type: google.sheets.read
Inputs:
  - spreadsheet_id: The ID of the Google Spreadsheet
  - sheet_name: The name of the sheet within the spreadsheet
  - range: Optional A1 notation range (e.g., "A1:D10")
Outputs:
  - headers: List of column headers (first row)
  - rows: List of data rows
  - row_count: Number of data rows
"""
from typing import Any

from src.nodes.base import NodeExecutor
from src.services import google_auth
from src.db import database as db


class GoogleSheetsReadNode(NodeExecutor):
    """Read data from a Google Sheet."""
    
    node_type = "google.sheets.read"
    
    async def execute(self, input_data: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
        """
        Execute the Google Sheets read node.
        
        Args:
            input_data: Data from previous node (not used directly)
            config: Node configuration with spreadsheet_id, sheet_name, and optional range
            
        Returns:
            Dict with headers, rows, and row_count
        """
        spreadsheet_id = config.get("spreadsheet_id")
        sheet_name = config.get("sheet_name")
        range_notation = config.get("range")
        
        if not spreadsheet_id:
            raise ValueError("spreadsheet_id is required")
        if not sheet_name:
            raise ValueError("sheet_name is required")
        
        # Get Google credentials from database
        cred = await db.get_google_credential()
        if not cred:
            raise ValueError("Google account not connected. Please sign in with Google in Settings.")
        
        try:
            # Get valid credentials (auto-refresh if needed)
            credentials = google_auth.get_valid_credentials(cred)
            
            # Read data from sheet
            data = google_auth.read_sheet_data(
                credentials=credentials,
                spreadsheet_id=spreadsheet_id,
                sheet_name=sheet_name,
                range_notation=range_notation
            )
            
            # Update tokens if refreshed
            if credentials.token != cred["access_token"]:
                await db.save_google_credential(
                    credential_id=cred["id"],
                    user_email=cred["user_email"],
                    access_token=credentials.token,
                    refresh_token=cred["refresh_token"],
                    token_expiry=credentials.expiry.isoformat() if credentials.expiry else ""
                )
            
            return {
                "headers": data.get("headers", []),
                "rows": data.get("rows", []),
                "row_count": len(data.get("rows", [])),
                "spreadsheet_id": spreadsheet_id,
                "sheet_name": sheet_name
            }
            
        except Exception as e:
            raise ValueError(f"Failed to read Google Sheet: {str(e)}")


# Node registry entry
NODES = {
    "google.sheets.read": GoogleSheetsReadNode,
}
