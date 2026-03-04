from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                             QTableWidget, QTableWidgetItem, QHeaderView, QLabel, QDateEdit, QMessageBox)
from PyQt6.QtCore import Qt, QDate
import datetime
from database import Booking, db
from booking_dialog import BookingDialog

class DayListWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        # Header: Date Selection & New Sale Button
        header_layout = QHBoxLayout()

        date_label = QLabel("Data da Viagem:")
        date_label.setStyleSheet("font-size: 16px; font-weight: bold; color: white;")

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        self.date_edit.setStyleSheet("font-size: 16px; padding: 5px;")
        self.date_edit.dateChanged.connect(self.load_passengers)

        self.new_sale_btn = QPushButton("NOVA VENDA (SEM POLTRONA)")
        self.new_sale_btn.setStyleSheet("""
            QPushButton {
                background-color: #2E7D32;
                color: white;
                font-size: 16px;
                font-weight: bold;
                padding: 10px 20px;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #1B5E20; }
        """)
        self.new_sale_btn.clicked.connect(self.open_new_sale)

        header_layout.addWidget(date_label)
        header_layout.addWidget(self.date_edit)
        header_layout.addStretch()
        header_layout.addWidget(self.new_sale_btn)

        layout.addLayout(header_layout)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["Passageiro", "Poltrona", "Ônibus ID", "Destino", "Corretor"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                color: black;
                font-size: 14px;
            }
            QHeaderView::section {
                background-color: #1976D2;
                color: white;
                font-weight: bold;
                font-size: 14px;
            }
        """)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.cellDoubleClicked.connect(self.open_edit_sale)

        layout.addWidget(self.table)

        self.load_passengers()

    def get_selected_date(self):
        qdate = self.date_edit.date()
        return datetime.date(qdate.year(), qdate.month(), qdate.day())

    def load_passengers(self):
        current_date = self.get_selected_date()
        self.table.setRowCount(0)

        try:
            db.connect(reuse_if_open=True)
            bookings = Booking.select().where(Booking.trip_date == current_date)

            for row_idx, b in enumerate(bookings):
                self.table.insertRow(row_idx)

                # Hidden ID for editing
                item_name = QTableWidgetItem(b.passenger_name)
                item_name.setData(Qt.ItemDataRole.UserRole, b.id)

                self.table.setItem(row_idx, 0, item_name)

                seat_display = str(b.seat_number) if b.seat_number else "A DEFINIR"
                self.table.setItem(row_idx, 1, QTableWidgetItem(seat_display))

                bus_display = str(b.bus_id) if b.bus_id else "A DEFINIR"
                self.table.setItem(row_idx, 2, QTableWidgetItem(bus_display))

                self.table.setItem(row_idx, 3, QTableWidgetItem(b.destination or ""))
                self.table.setItem(row_idx, 4, QTableWidgetItem(b.seller_name or ""))

        except Exception as e:
            print(f"Error loading passengers: {e}")
        finally:
            if not db.is_closed():
                db.close()

    def open_new_sale(self):
        current_date = self.get_selected_date()
        dialog = BookingDialog(current_date, seat_number=None, bus_id=None, parent=self)
        if dialog.exec():
            self.load_passengers()

    def open_edit_sale(self, row, column):
        item = self.table.item(row, 0)
        if not item: return
        booking_id = item.data(Qt.ItemDataRole.UserRole)

        try:
            db.connect(reuse_if_open=True)
            booking = Booking.get_or_none(Booking.id == booking_id)
            if booking:
                dialog = BookingDialog(
                    trip_date=booking.trip_date,
                    seat_number=booking.seat_number,
                    bus_id=booking.bus_id,
                    booking_record=booking,
                    parent=self
                )
                if dialog.exec():
                    self.load_passengers()
        except Exception as e:
            QMessageBox.warning(self, "Erro", f"Não foi possível abrir a reserva: {e}")
        finally:
            if not db.is_closed():
                db.close()
