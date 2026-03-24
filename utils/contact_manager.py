from config.setting import *
from ui.popups.custom_message_box import CustomMessageBox
import json
def delete_contact(self, name, number):
        """Remove contact from JSON file and return success status"""
        contacts = self.load_contacts_from_file()
        original_count = len(contacts)
        
        # Filter out the contact to delete
        contacts = [contact for contact in contacts if not (contact["name"] == name and contact["number"] == number)]
        
        # Check if contact was actually removed
        if len(contacts) == original_count:
            print(f"Contact {name} not found in contacts list")  # Debug
            msg = CustomMessageBox("Error", f"Contact {name} not found in contacts list.", "error", self)
            msg.exec_()
            return False
        
        try:
            with open(CONTACTS_FILE, 'w') as f:
                json.dump(contacts, f, indent=4)
            print(f"Successfully deleted contact: {name}")  # Debug
            msg = CustomMessageBox("Success", f"Deleted contact: {name}", "info", self)
            msg.exec_()
            return True
        except Exception as e:
            print(f"Failed to delete contact: {str(e)}")  # Debug
            msg = CustomMessageBox("Error", f"Failed to delete contact: {str(e)}", "error", self)
            msg.exec_()
            return False

