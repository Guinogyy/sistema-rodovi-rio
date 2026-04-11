import sys
import datetime
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QMessageBox,
                             QScrollArea, QFrame, QSplashScreen)
from PyQt6.QtCore import QDate, Qt, QTimer
from PyQt6.QtGui import QIcon, QPixmap
from qt_material import apply_stylesheet
from database import Trip, Bus, Driver, db, initialize_db
from bus_widget import BusWidget
from trip_dialog import TripDialog
from registration_dialog import RegistrationDialog
from report_dialog import ReportDialog
from utils import resource_path

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sistema de Reservas - Rodoviária")
        self.setGeometry(100, 100, 1000, 750)
        
        # Icon
        logo_path = resource_path(os.path.join('assets', 'logo.png'))
        if os.path.exists(logo_path):
            self.setWindowIcon(QIcon(logo_path))

        # Central Widget
        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget") 
        # Set dark background as requested (black/dark grey)
        central_widget.setStyleSheet("QWidget#CentralWidget { background-color: #121212; }")
        self.setCentralWidget(central_widget)
        
        # Main Layout (Vertical)
        # Header (Controls) -> Body (Images + Bus)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10) 
        
        # --- HEADER (Controls Only) ---
        header_container = QFrame()
        header_container.setStyleSheet("""
            QFrame {
                background-color: rgba(255, 255, 255, 200); 
                border-radius: 10px; 
                border: 1px solid rgba(255, 255, 255, 100);
                color: #333;
            }
        """)
        header_container.setMaximumHeight(100) # Keep compact
        
        header_layout = QVBoxLayout(header_container)
        header_layout.setContentsMargins(10, 5, 10, 5)
        
        # Date Navigation Row
        row1_layout = QHBoxLayout()
        row1_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.current_qdate = QDate.currentDate()

        self.prev_day_btn = QPushButton("< Dia Anterior")
        self.prev_day_btn.setStyleSheet("""
            QPushButton {
                background-color: #1976D2; color: white; border-radius: 4px; padding: 5px 15px; font-weight: bold; font-size: 14px;
            }
            QPushButton:hover { background-color: #115293; }
        """)
        self.prev_day_btn.clicked.connect(self.go_prev_day)
        
        self.date_display_label = QLabel(self.get_date_string())
        self.date_display_label.setStyleSheet("font-weight: bold; font-size: 20px; color: #333; margin: 0 20px; background: transparent; border: none;")
        self.date_display_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.next_day_btn = QPushButton("Próximo Dia >")
        self.next_day_btn.setStyleSheet("""
            QPushButton {
                background-color: #1976D2; color: white; border-radius: 4px; padding: 5px 15px; font-weight: bold; font-size: 14px;
            }
            QPushButton:hover { background-color: #115293; }
        """)
        self.next_day_btn.clicked.connect(self.go_next_day)
        
        row1_layout.addWidget(self.prev_day_btn)
        row1_layout.addWidget(self.date_display_label)
        row1_layout.addWidget(self.next_day_btn)
        
        # Actions Layout (to the right of date, or maybe below)
        row2_layout = QHBoxLayout()
        row2_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.manage_btn = QPushButton("Gerenciar")
        self.manage_btn.setStyleSheet("""
            QPushButton {
                background-color: #00796B;
                color: white; 
                border-radius: 4px; 
                padding: 5px 15px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #004D40; }
        """)
        self.manage_btn.clicked.connect(self.open_registration)

        self.print_btn = QPushButton("Imprimir Lista")
        self.print_btn.setStyleSheet("""
            QPushButton {
                background-color: #5D4037; 
                color: white; 
                border-radius: 4px; 
                padding: 5px 15px;
                font-size: 13px;
                font-weight: bold;
                margin-left: 5px;
            }
            QPushButton:hover { background-color: #3E2723; }
        """)
        self.print_btn.clicked.connect(self.open_report)
        
        row2_layout.addWidget(self.manage_btn)
        row2_layout.addWidget(self.print_btn)
        
        header_layout.addLayout(row1_layout)
        header_layout.addLayout(row2_layout)
        
        main_layout.addWidget(header_container)
        
        # --- BODY AREA ---
        body_layout = QHBoxLayout()
        
        # Center: Bus Widget
        center_widget_area = QVBoxLayout()
        
        # Labels for Front/Back
        label_style = "font-style: italic; color: white; font-weight: bold; font-size: 14px; background-color: rgba(50,50,50,200); border-radius: 5px; padding: 4px;"
        back_label = QLabel("Fundo do Ônibus")
        back_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        back_label.setStyleSheet(label_style)
        
        self.bus_widget = BusWidget()
        scroll = QScrollArea()
        scroll.setWidget(self.bus_widget)
        scroll.setWidgetResizable(True)
        scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scroll.setStyleSheet("background: transparent; border: none;")
        scroll.viewport().setStyleSheet("background: transparent;")
        
        # Restrict width to make it 'compact' / 'narrow' as requested
        scroll.setFixedWidth(550) 
        
        center_widget_area.addWidget(back_label)
        center_widget_area.addWidget(scroll)
        center_widget_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Assemble Body
        # Centered Layout
        body_layout.addStretch()
        body_layout.addLayout(center_widget_area)
        body_layout.addStretch()
        
        main_layout.addLayout(body_layout)
        
        # Initial Load
        self.load_bookings()
        
        # Auto-Refresh Timer (Real-time sync)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_bookings)
        self.timer.start(5000) 

    def get_date_string(self):
        return f"VIAGEM DO DIA: {self.current_qdate.toString('dd/MM/yyyy')}"
        
    def go_prev_day(self):
        while True:
            self.current_qdate = self.current_qdate.addDays(-1)
            if self.current_qdate.dayOfWeek() in (4, 5):
                break
        self.date_display_label.setText(self.get_date_string())
        self.on_filter_changed()

    def go_next_day(self):
        while True:
            self.current_qdate = self.current_qdate.addDays(1)
            if self.current_qdate.dayOfWeek() in (4, 5):
                break
        self.date_display_label.setText(self.get_date_string())
        self.on_filter_changed()
        
    def get_selected_bus_id(self):
        # We now assume a hardcoded bus_id of 1 for all trips
        return 1

    def open_registration(self):
        dlg = RegistrationDialog(self)
        dlg.exec()
        self.load_bookings()

    def on_filter_changed(self):
        self.load_bookings()

    def load_bookings(self):
        qdate = self.current_qdate
        py_date = datetime.date(qdate.year(), qdate.month(), qdate.day())
        bus_id = self.get_selected_bus_id()

        if not bus_id:

            self.bus_widget.refresh_seats(py_date, -1) 
            return

        # Ensure we always use the fixed bus_id
        bus_id = self.get_selected_bus_id()

        # Refresh Bus View
        self.bus_widget.refresh_seats(py_date, bus_id)

    def open_report(self):
        qdate = self.current_qdate
        py_date = datetime.date(qdate.year(), qdate.month(), qdate.day())
        bus_id = self.get_selected_bus_id()
        
        if not bus_id:
            QMessageBox.warning(self, "Aviso", "Selecione um ônibus primeiro.")
            return
            
        dlg = ReportDialog(py_date, bus_id, self)
        dlg.exec()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    apply_stylesheet(app, theme='light_blue.xml')
    
    # Splash Screen
    logo_path = resource_path(os.path.join('assets', 'logo.png'))
    splash = None
    if os.path.exists(logo_path):
        pixmap = QPixmap(logo_path)
        if not pixmap.isNull():
            pixmap = pixmap.scaledToWidth(400, Qt.TransformationMode.SmoothTransformation)
            splash = QSplashScreen(pixmap, Qt.WindowType.WindowStaysOnTopHint)
            splash.show()
            splash.showMessage("Iniciando Sistema...", Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignCenter, Qt.GlobalColor.white)
            app.processEvents()

    if splash:
        splash.showMessage("Conectando ao Banco de Dados...", Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignCenter, Qt.GlobalColor.white)
        app.processEvents()
        
    initialize_db()
    
    if splash:
        splash.showMessage("Carregando Interface...", Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignCenter, Qt.GlobalColor.white)
        app.processEvents()
    
    window = MainWindow()
    window.showMaximized()
    
    if splash:
        splash.finish(window)
        
    sys.exit(app.exec())
