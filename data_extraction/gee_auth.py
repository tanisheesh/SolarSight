"""Google Earth Engine authentication and connection handler."""

import ee
import time
import logging
import os
import json
import tempfile
from typing import Optional, Dict, Any
from pathlib import Path


class GEEAuthenticator:
    """Handles Google Earth Engine authentication and connection management."""

    def __init__(self, service_account_key: Optional[str] = None, project_id: Optional[str] = None):
        self.service_account_key = service_account_key or os.getenv('GEE_SERVICE_ACCOUNT_KEY')
        self.project_id = project_id or os.getenv('GEE_PROJECT_ID')
        self.is_authenticated = False
        self.logger = logging.getLogger(__name__)
        self._temp_key_file = None

        # If running on Streamlit Cloud, pull credentials from st.secrets
        try:
            import streamlit as st
            if hasattr(st, 'secrets') and 'gee_service_account_key' in st.secrets:
                key_dict = dict(st.secrets['gee_service_account_key'])
                tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
                json.dump(key_dict, tmp)
                tmp.flush()
                self._temp_key_file = tmp.name
                self.service_account_key = self._temp_key_file
            if hasattr(st, 'secrets') and 'GEE_PROJECT_ID' in st.secrets and not self.project_id:
                self.project_id = st.secrets['GEE_PROJECT_ID']
        except Exception:
            pass
        
    def authenticate(self, max_retries: int = 3, retry_delay: float = 2.0) -> bool:
        """
        Authenticate with Google Earth Engine using available methods.
        
        Args:
            max_retries: Maximum number of authentication attempts
            retry_delay: Delay between retry attempts in seconds
            
        Returns:
            bool: True if authentication successful, False otherwise
        """
        for attempt in range(max_retries):
            try:
                if self.service_account_key and Path(self.service_account_key).exists():
                    self._authenticate_service_account()
                else:
                    self._authenticate_interactive()
                    
                # Validate connection
                if self._validate_connection():
                    self.is_authenticated = True
                    self.logger.info("GEE authentication successful")
                    return True
                    
            except Exception as e:
                self.logger.warning(f"Authentication attempt {attempt + 1} failed: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay * (2 ** attempt))  # Exponential backoff
                    
        self.logger.error("All authentication attempts failed")
        return False
        
    def _authenticate_service_account(self) -> None:
        """Authenticate using service account credentials."""
        self.logger.info("Attempting service account authentication")
        credentials = ee.ServiceAccountCredentials(None, self.service_account_key)
        if self.project_id:
            ee.Initialize(credentials, project=self.project_id)
        else:
            ee.Initialize(credentials)
        
    def _authenticate_interactive(self) -> None:
        """Authenticate using interactive method."""
        self.logger.info("Attempting interactive authentication")
        try:
            if self.project_id:
                ee.Initialize(project=self.project_id)
            else:
                ee.Initialize()
        except Exception as e:
            if "no project found" in str(e).lower():
                raise RuntimeError(
                    "GEE project ID required. Set GEE_PROJECT_ID environment variable "
                    "or pass project_id parameter. Get project ID from: "
                    "https://console.cloud.google.com/"
                )
            # If initialization fails, try to authenticate first
            ee.Authenticate()
            if self.project_id:
                ee.Initialize(project=self.project_id)
            else:
                ee.Initialize()
            
    def _validate_connection(self) -> bool:
        """
        Validate GEE connection by performing a simple operation.
        
        Returns:
            bool: True if connection is valid, False otherwise
        """
        try:
            # Simple test operation - get info about a well-known dataset (using latest version)
            test_collection = ee.ImageCollection('MODIS/061/MOD11A1')
            size = test_collection.size()
            # Force computation to test connection
            size.getInfo()
            return True
        except Exception as e:
            self.logger.error(f"Connection validation failed: {str(e)}")
            return False
            
    def get_connection_info(self) -> Dict[str, Any]:
        """
        Get information about the current GEE connection.
        
        Returns:
            dict: Connection information including authentication status
        """
        info = {
            'authenticated': self.is_authenticated,
            'service_account_used': self.service_account_key is not None,
            'project_id': self.project_id,
            'connection_valid': False
        }
        
        if self.is_authenticated:
            info['connection_valid'] = self._validate_connection()
            
        return info
        
    def ensure_authenticated(self) -> None:
        """
        Ensure GEE is authenticated, authenticate if not already done.
        
        Raises:
            RuntimeError: If authentication fails
        """
        if not self.is_authenticated:
            if not self.authenticate():
                raise RuntimeError("Failed to authenticate with Google Earth Engine")


def get_authenticated_ee(service_account_key: Optional[str] = None, project_id: Optional[str] = None) -> GEEAuthenticator:
    """
    Convenience function to get an authenticated GEE instance.
    
    Args:
        service_account_key: Path to service account JSON key file
        project_id: Google Cloud Project ID
        
    Returns:
        GEEAuthenticator: Authenticated GEE instance
        
    Raises:
        RuntimeError: If authentication fails
    """
    authenticator = GEEAuthenticator(service_account_key, project_id)
    authenticator.ensure_authenticated()
    return authenticator