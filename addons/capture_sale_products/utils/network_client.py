# -*- coding: utf-8 -*-
import base64
import json
import logging
import time
import requests

from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


# === Global Constants ===
PARSEUR_BASE_URL = "https://api.parseur.com"
PARSEUR_API_UPLOAD = f"{PARSEUR_BASE_URL}/parser/{{mailbox_id}}/upload"
PARSEUR_API_DOCUMENT = f"{PARSEUR_BASE_URL}/document/{{document_id}}"

API_TOKEN = "5be72061f01d2116d5b24b57e266ade7991a700f"
MAILBOX_ID = "120169"


# === Low-Level Rest Interface ===
class RestNetwork:

    @staticmethod
    def _default_headers(token=None, is_json=True):
        headers = {}
        if token:
            headers['Authorization'] = f'Token {token}'
        if is_json:
            headers['Accept'] = 'application/json'
        else:
            headers['Accept'] = 'application/x-www-form-urlencoded'
        return headers

    @staticmethod
    def post(api_url, headers=None, files=None, data=None, params=None):
        try:
            response = requests.post(
                api_url,
                headers=headers,
                files=files,
                data=data,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            _logger.error(f"POST request failed: {str(e)}")
            raise UserError(f"POST request failed: {str(e)}")

    @staticmethod
    def get(api_url, headers=None, params=None):
        try:
            response = requests.get(
                api_url,
                headers=headers,
                params=params,
                timeout=30
            )
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            _logger.error(f"GET request failed: {str(e)}")
            raise UserError(f"GET request failed: {str(e)}")


# === High-Level API Client ===
class NetworkClient:

    def __init__(self):
        if not API_TOKEN or not MAILBOX_ID:
            raise UserError("API token or mailbox ID is missing.")
        self.headers = RestNetwork._default_headers(token=API_TOKEN)
        self.mailbox_id = MAILBOX_ID

    def upload_document_to_parseur(self, attachment_data, filename, mimetype, params):
        url = PARSEUR_API_UPLOAD.format(mailbox_id=self.mailbox_id)
        files = {'file': (filename, attachment_data, mimetype)}

        _logger.info(f"Uploading file to Parseur: {filename}")
        response = RestNetwork.post(api_url=url, headers=self.headers, files=files, params=params)

        response_data = response.json()
        document_id = (
            response_data.get('DocumentID') or
            response_data.get('attachments', [{}])[0].get('DocumentID')
        )

        if not document_id:
            raise UserError("Upload succeeded but no document ID returned.")

        _logger.info(f"Document uploaded successfully. ID: {document_id}")
        return document_id

    def poll_parseur_document(self, document_id, max_retries=10, delay=3):
        url = PARSEUR_API_DOCUMENT.format(document_id=document_id)
        result_data = None

        time.sleep(2)  # Initial wait
        for attempt in range(max_retries):
            response = RestNetwork.get(api_url=url, headers=self.headers)

            if response.status_code == 200:
                doc_json = response.json()
                status = doc_json.get('status')
                _logger.info(f"Attempt {attempt + 1}: Document status = {status}")

                if status == 'PARSEDOK' and doc_json.get('result'):
                    try:
                        result_data = json.loads(doc_json.get('result', '{}'))
                        break
                    except Exception as e:
                        raise UserError(f"Could not parse result as JSON: {str(e)}")
            elif response.status_code == 404:
                raise UserError("Document not found in Parseur.")

            time.sleep(delay)

        if not result_data:
            raise UserError("Document not ready or failed to parse after waiting.")

        return result_data

    def retry_document(self, document_id):
        
        url = f"{PARSEUR_BASE_URL}/document/{document_id}/process"
        _logger.info(f"Requesting Parseur to reprocess document {document_id} via {url}")
        response = RestNetwork.post(api_url=url, headers=self.headers)
        # Parseur docs: returns 200 with JSON notifying processing started
        if response.status_code not in (200, 201):
            raise UserError(f"Parseur reprocess request failed: {response.status_code} - {response.text}")
        try:
            return response.json()
        except Exception:
            return {'notification_set': {'info': ['Document reprocessing requested']}}

    def fetch_document_data(self, document_id):
        # Parseur document reparsing, get reparsed information
        
        url = f"{PARSEUR_BASE_URL}/parser/{self.mailbox_id}/document/{document_id}/data"
        _logger.info(f"Fetching data for Parseur document: {document_id}")

        response = RestNetwork.get(api_url=url, headers=self.headers)
        if response.status_code != 200:
            raise UserError(f"Could not fetch data: {response.text}")

        return response.json()

    def get_document(self, document_id):
        # NEW: Get document metadata & result via GET /document/{id}
        # Returns the full JSON returned by Parseur for the document.
        
        url = PARSEUR_API_DOCUMENT.format(document_id=document_id)
        _logger.info(f"GET document from Parseur: {document_id} via {url}")
        response = RestNetwork.get(api_url=url, headers=self.headers)
        return response.json()
