"""Keychain stand-in for tests: entries live in the JSON file named by FAKE_KEYRING_FILE"""
import json
import os

from keyring.backend import KeyringBackend


class FileKeyring(KeyringBackend):
    priority = 1

    def _read(self):
        try:
            with open(os.environ["FAKE_KEYRING_FILE"], encoding="utf-8") as handle:
                return json.load(handle)
        except FileNotFoundError:
            return {}

    def get_password(self, service, username):
        return self._read().get(f"{service}/{username}")

    def set_password(self, service, username, password):
        entries = self._read()
        entries[f"{service}/{username}"] = password
        with open(os.environ["FAKE_KEYRING_FILE"], "w", encoding="utf-8") as handle:
            json.dump(entries, handle)

    def delete_password(self, service, username):
        entries = self._read()
        entries.pop(f"{service}/{username}", None)
        with open(os.environ["FAKE_KEYRING_FILE"], "w", encoding="utf-8") as handle:
            json.dump(entries, handle)
