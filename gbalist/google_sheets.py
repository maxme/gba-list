"""The few calls of the Google Sheets API that "sync" needs."""
from urllib.parse import quote

from .data import DataError

BASE = "https://sheets.googleapis.com/v4/spreadsheets/"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


class Sheets:
    def __init__(self, spreadsheet_id, session, account=""):
        self.url = BASE + quote(spreadsheet_id, safe="")
        self.session, self.account = session, account

    @classmethod
    def with_key(cls, spreadsheet_id, key_path):
        """Connect with the key file of a Google service account."""
        if not key_path.exists():
            raise DataError(f"Clé Google absente : {key_path} (voir « Mettre à jour la feuille » dans le README)")
        try:
            from google.auth.transport.requests import AuthorizedSession
            from google.oauth2 import service_account
        except ImportError:
            raise DataError("Bibliothèques Google absentes : pip install -r requirements.txt")
        try:
            credentials = service_account.Credentials.from_service_account_file(str(key_path), scopes=SCOPES)
        except (ValueError, KeyError) as error:
            raise DataError(f"{key_path.name} n'est pas une clé de compte de service : {error}")
        return cls(spreadsheet_id, AuthorizedSession(credentials), credentials.service_account_email)

    def _call(self, method, url, **options):
        try:
            response = self.session.request(method, url, timeout=120, **options)
        except Exception as error:  # network and authentication errors come in many types
            raise DataError(f"Google Sheets injoignable : {error}")
        if response.status_code >= 400:
            try:
                message = response.json()["error"]["message"]
            except (ValueError, KeyError, TypeError):
                message = response.reason
            hint = ""
            if response.status_code in (403, 404):
                hint = f"\nPartagez la feuille (rôle Éditeur) avec {self.account or 'le compte de service'}."
            raise DataError(f"Google Sheets a répondu {response.status_code} : {message}{hint}")
        return response.json()

    def sheet(self, title):
        """Identifier and filter of one tab."""
        answer = self._call("GET", self.url,
                            params={"fields": "sheets(properties(sheetId,title),basicFilter(range))"})
        for sheet in answer.get("sheets", []):
            if sheet["properties"]["title"] == title:
                return {"id": sheet["properties"].get("sheetId", 0),
                        "filter": sheet.get("basicFilter", {}).get("range")}
        raise DataError(f"La feuille n'a pas d'onglet « {title} »")

    def titles(self):
        """Names of the tabs."""
        answer = self._call("GET", self.url, params={"fields": "sheets(properties(title))"})
        return [sheet["properties"]["title"] for sheet in answer.get("sheets", [])]

    def read(self, title):
        """All cells of a tab; formulas are returned as formulas."""
        area = quote("'" + title.replace("'", "''") + "'", safe="")
        answer = self._call("GET", f"{self.url}/values/{area}", params={"valueRenderOption": "FORMULA"})
        return answer.get("values", [])

    def batch(self, requests):
        """Apply a list of changes: all of them, or none if one is refused."""
        self._call("POST", self.url + ":batchUpdate", json={"requests": requests})
