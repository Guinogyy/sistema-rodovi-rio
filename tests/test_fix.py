from src.booking_dialog import BookingDialog
from PyQt6.QtWidgets import QApplication, QMessageBox
import sys
import datetime
from unittest.mock import MagicMock, patch

def test_delete_booking_signature():
    app = QApplication(sys.argv)
    
    # Mock data to avoid DB connection in test
    dialog = BookingDialog(datetime.date.today(), 1, 1)
    
    # Mock QMessageBox to prevent actual popup
    with patch.object(QMessageBox, 'question', return_value=QMessageBox.StandardButton.No) as mock_msg:
        # Simulate Button Click (passes checked=False)
        print("Testing Button Click (Signal)...")
        try:
            dialog.delete_booking(False)
            print("Button Click passed (No TypeError).")
        except TypeError as e:
            print(f"FAILED: {e}")
            
        # Verify prompt was default
        args, kwargs = mock_msg.call_args
        # args[2] is text
        assert args[2] == "Tem certeza que deseja cancelar esta reserva?"
        
        # Simulate Manual Call (Unblock)
        print("Testing Manual Call (Unblock)...")
        dialog.delete_booking(prompt="Custom Message")
        
        # Verify prompt was custom
        args, kwargs = mock_msg.call_args
        assert args[2] == "Custom Message"
        
        print("Manual Call passed.")

if __name__ == "__main__":
    test_delete_booking_signature()
