from PyQt6.QtWidgets import QWidget, QGridLayout, QPushButton, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QSizePolicy
from PyQt6.QtCore import Qt
from bus_layout import get_seat_layout
from database import Booking, Bus, db
from booking_dialog import BookingDialog

class SeatButton(QPushButton):
    def __init__(self, seat_number):
        super().__init__(str(seat_number))
        self.seat_number = seat_number
        self.setFixedSize(50, 50)
        self.status = "free" # "occupied", "blocked", "free"
        self.update_style()
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_status(self, status):
        self.status = status
        self.update_style()

    def update_style(self):
        # Modern CSS for seat look
        if self.status == "occupied":
            # Red
            color_top = "#e57373"
            color_bottom = "#c62828"
            border_color = "#b71c1c"
        elif self.status == "blocked":
            # Grey
            color_top = "#BDBDBD"
            color_bottom = "#616161"
            border_color = "#424242"
        else:
            # Green/Free
            color_top = "#81c784"
            color_bottom = "#2e7d32"
            border_color = "#1b5e20"

        style = f"""
            QPushButton {{
                background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {color_top}, stop:1 {color_bottom});
                color: white;
                font-weight: bold;
                border: 2px solid {border_color};
                border-radius: 8px; 
                border-top-left-radius: 15px; 
                border-top-right-radius: 15px;
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: {color_top}; 
                border: 2px solid white;
            }}
            QPushButton:pressed {{
                background-color: {color_bottom};
            }}
        """
        self.setStyleSheet(style)

class BusWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.current_date = None
        self.current_bus_id = 1
        self.buttons = {} # Map seat_number -> SeatButton
        self.seat_layout_container = None
        self.bus_frame = None
        self.init_ui()

    def init_ui(self):
        self.bus_frame = QFrame()
        self.bus_frame.setObjectName("BusFrame")
        self.bus_frame.setStyleSheet("""
            #BusFrame {
                background-color: rgba(30, 40, 50, 180); 
                border: 2px solid rgba(255, 255, 255, 50);
                border-radius: 20px;
                padding: 20px;
            }
        """)
        
        self.bus_layout = QVBoxLayout(self.bus_frame)
        self.bus_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.seat_layout_container = QHBoxLayout()
        self.seat_layout_container.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bus_layout.addLayout(self.seat_layout_container)
        
        self.driver_label = QLabel("MOTORISTA")
        self.driver_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.driver_label.setStyleSheet("""
            color: #FFFFFF; 
            font-weight: bold; 
            background-color: #1976D2;
            border-radius: 5px; 
            padding: 8px; 
            margin-top: 20px;
            margin-left: 0px; 
        """)
        
        self.driver_container = QHBoxLayout()
        self.driver_container.addStretch()
        self.driver_container.addWidget(self.driver_label)
        self.driver_container.addSpacing(20)
        
        self.bus_layout.addLayout(self.driver_container)
        
        main_layout = QVBoxLayout(self)
        main_layout.addWidget(self.bus_frame)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.render_layout(44)

    def render_layout(self, total_seats):
        for btn in self.buttons.values():
            btn.setParent(None)
            btn.deleteLater()
        self.buttons.clear()
        
        while self.seat_layout_container.count():
            item = self.seat_layout_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self.clear_layout(item.layout())
        
        l_rows, r_rows = get_seat_layout(total_seats)
        
        left_column_layout = QVBoxLayout()
        left_column_layout.setSpacing(15)
        for row in l_rows:
            row_layout = QHBoxLayout()
            for seat_num in row:
                btn = SeatButton(seat_num)
                btn.clicked.connect(lambda checked, s=seat_num: self.on_seat_clicked(s))
                self.buttons[seat_num] = btn
                row_layout.addWidget(btn)
            left_column_layout.addLayout(row_layout)

        right_column_layout = QVBoxLayout()
        right_column_layout.setSpacing(15)
        for row in r_rows:
            row_layout = QHBoxLayout()
            for seat_num in row:
                btn = SeatButton(seat_num)
                btn.clicked.connect(lambda checked, s=seat_num: self.on_seat_clicked(s))
                self.buttons[seat_num] = btn
                row_layout.addWidget(btn)
            right_column_layout.addLayout(row_layout)

        self.seat_layout_container.addLayout(left_column_layout)
        self.seat_layout_container.addSpacing(60) 
        self.seat_layout_container.addLayout(right_column_layout)

    def clear_layout(self, layout):
        if layout is None: return
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self.clear_layout(item.layout())

    def refresh_seats(self, trip_date, bus_id=1):
        if self.current_bus_id != bus_id:
             seat_count = 44 
             if bus_id and bus_id > 0:
                 try:
                     db.connect(reuse_if_open=True)
                     bus = Bus.get_or_none(Bus.id == bus_id)
                     if bus:
                         seat_count = bus.seat_count or 44
                 except Exception:
                     pass
                 finally:
                     if not db.is_closed():
                        db.close()
             
             self.render_layout(seat_count)
             self.current_bus_id = bus_id

        self.current_date = trip_date
        
        if not bus_id or bus_id == -1:
            return

        try:
            db.connect(reuse_if_open=True)
            bookings = Booking.select().where(
                (Booking.trip_date == trip_date) & 
                (Booking.bus_id == bus_id)
            )
            
            # Reset all to free first
            for btn in self.buttons.values():
                btn.set_status("free")
                
            for b in bookings:
                if b.seat_number in self.buttons:
                    if b.status == 'blocked':
                        self.buttons[b.seat_number].set_status("blocked")
                    else:
                        self.buttons[b.seat_number].set_status("occupied")
                        
        except Exception as e:
            print(f"Error fetching bookings: {e}")
        finally:
            if not db.is_closed():
                db.close()

    def on_seat_clicked(self, seat_num):
        if not self.current_date:
            return
            
        dialog = BookingDialog(self.current_date, seat_num, self.current_bus_id, self)
        if dialog.exec():
            self.refresh_seats(self.current_date, self.current_bus_id)
