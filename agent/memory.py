import json
import os

class MemoryManager:
    def __init__(self, storage_path="data/memory.json"):
        self.storage_path = storage_path
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        self.memory = self._load_memory()

    def _load_memory(self):
        if os.path.exists(self.storage_path):
            with open(self.storage_path, "r") as f:
                return json.load(f)
        return {"sessions": {}, "patients": {}}

    def save_memory(self):
        with open(self.storage_path, "w") as f:
            json.dump(self.memory, f, indent=2)

    def get_patient_pref(self, patient_id):
        return self.memory["patients"].get(patient_id, {"preferred_language": "English"})

    def update_patient_pref(self, patient_id, language):
        if patient_id not in self.memory["patients"]:
            self.memory["patients"][patient_id] = {}
        self.memory["patients"][patient_id]["preferred_language"] = language
        self.save_memory()

    def get_session_history(self, session_id):
        return self.memory["sessions"].get(session_id, [])

    def add_to_session(self, session_id, message):
        if session_id not in self.memory["sessions"]:
            self.memory["sessions"][session_id] = []
        self.memory["sessions"][session_id].append(message)
        self.save_memory()
