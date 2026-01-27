"""
Google OAuth 2.0 service for authentication and token management.

Handles OAuth flow for Google Sheets API access:
- Generate authorization URL
- Exchange authorization code for tokens
- Refresh expired access tokens
- Get valid credentials for API calls
"""
import os
import json
from typing import Any
from datetime import datetime, timedelta

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build

# OAuth 2.0 scopes for Google Sheets
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/drive.readonly",
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
]


def get_client_config() -> dict[str, Any]:
    """Get OAuth client configuration from environment variables."""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback")
    
    if not client_id or not client_secret:
        raise ValueError("GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET must be set")
    
    return {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [redirect_uri],
        }
    }


def get_google_auth_url(state: str | None = None) -> str:
    """
    Generate Google OAuth authorization URL.
    
    Args:
        state: Optional state parameter for CSRF protection
        
    Returns:
        Authorization URL to redirect user to
    """
    config = get_client_config()
    redirect_uri = config["web"]["redirect_uris"][0]
    
    flow = Flow.from_client_config(
        config,
        scopes=GOOGLE_SCOPES,
        redirect_uri=redirect_uri
    )
    
    auth_url, _ = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent',
        state=state
    )
    
    return auth_url


def exchange_code_for_tokens(code: str) -> dict[str, Any]:
    """
    Exchange authorization code for access and refresh tokens.
    
    Args:
        code: Authorization code from OAuth callback
        
    Returns:
        Dict with access_token, refresh_token, token_expiry, and user_email
    """
    config = get_client_config()
    redirect_uri = config["web"]["redirect_uris"][0]
    
    flow = Flow.from_client_config(
        config,
        scopes=GOOGLE_SCOPES,
        redirect_uri=redirect_uri
    )
    
    flow.fetch_token(code=code)
    credentials = flow.credentials
    
    # Get user email from ID token or userinfo
    user_email = ""
    if credentials.id_token:
        # ID token contains email claim
        user_email = credentials.id_token.get("email", "")
    
    if not user_email:
        # Fallback: fetch from userinfo endpoint
        try:
            service = build('oauth2', 'v2', credentials=credentials)
            user_info = service.userinfo().get().execute()
            user_email = user_info.get("email", "")
        except Exception:
            pass
    
    return {
        "access_token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_expiry": credentials.expiry.isoformat() if credentials.expiry else "",
        "user_email": user_email,
    }


def refresh_access_token(refresh_token: str) -> dict[str, Any]:
    """
    Refresh an expired access token.
    
    Args:
        refresh_token: The refresh token
        
    Returns:
        Dict with new access_token and token_expiry
    """
    import google.auth.transport.requests
    
    config = get_client_config()
    credentials = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=config["web"]["client_id"],
        client_secret=config["web"]["client_secret"],
    )
    
    request = google.auth.transport.requests.Request()
    credentials.refresh(request)
    
    return {
        "access_token": credentials.token,
        "token_expiry": credentials.expiry.isoformat() if credentials.expiry else "",
    }


def get_valid_credentials(credential_data: dict[str, Any]) -> Credentials:
    """
    Get valid Google credentials, refreshing if needed.
    
    Args:
        credential_data: Dict with access_token, refresh_token, token_expiry
        
    Returns:
        Valid Credentials object
    """
    config = get_client_config()
    
    # Parse token expiry
    expiry = None
    if credential_data.get("token_expiry"):
        expiry = datetime.fromisoformat(credential_data["token_expiry"])
    
    credentials = Credentials(
        token=credential_data["access_token"],
        refresh_token=credential_data["refresh_token"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=config["web"]["client_id"],
        client_secret=config["web"]["client_secret"],
        expiry=expiry,
    )
    
    # Refresh if expired or about to expire (within 5 minutes)
    if credentials.expired or (credentials.expiry and credentials.expiry < datetime.utcnow() + timedelta(minutes=5)):
        import google.auth.transport.requests
        request = google.auth.transport.requests.Request()
        credentials.refresh(request)
    
    return credentials


def list_spreadsheets(credentials: Credentials) -> list[dict[str, Any]]:
    """
    List user's Google Spreadsheets.
    
    Args:
        credentials: Valid Google credentials
        
    Returns:
        List of spreadsheet info dicts with id, name
    """
    service = build('drive', 'v3', credentials=credentials)
    
    results = service.files().list(
        q="mimeType='application/vnd.google-apps.spreadsheet'",
        pageSize=100,
        fields="files(id, name)"
    ).execute()
    
    files = results.get('files', [])
    return [{"id": f["id"], "name": f["name"]} for f in files]


def list_sheets_in_spreadsheet(credentials: Credentials, spreadsheet_id: str) -> list[dict[str, Any]]:
    """
    List sheets within a spreadsheet.
    
    Args:
        credentials: Valid Google credentials
        spreadsheet_id: The spreadsheet ID
        
    Returns:
        List of sheet info dicts with id, title
    """
    service = build('sheets', 'v4', credentials=credentials)
    
    spreadsheet = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    
    sheets = []
    for sheet in spreadsheet.get('sheets', []):
        props = sheet.get('properties', {})
        sheets.append({
            "id": props.get('sheetId'),
            "title": props.get('title', 'Untitled'),
        })
    
    return sheets


def read_sheet_data(
    credentials: Credentials, 
    spreadsheet_id: str, 
    sheet_name: str,
    range_notation: str | None = None
) -> dict[str, Any]:
    """
    Read data from a Google Sheet.
    
    Args:
        credentials: Valid Google credentials
        spreadsheet_id: The spreadsheet ID
        sheet_name: Name of the sheet to read
        range_notation: Optional A1 notation range (e.g., "A1:D10")
        
    Returns:
        Dict with headers and rows
    """
    service = build('sheets', 'v4', credentials=credentials)
    
    # Build range string
    if range_notation:
        sheet_range = f"'{sheet_name}'!{range_notation}"
    else:
        sheet_range = f"'{sheet_name}'"
    
    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=sheet_range
    ).execute()
    
    values = result.get('values', [])
    
    if not values:
        return {"headers": [], "rows": []}
    
    # First row as headers
    headers = values[0] if values else []
    rows = values[1:] if len(values) > 1 else []
    
    return {
        "headers": headers,
        "rows": rows,
    }
