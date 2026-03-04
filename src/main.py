import sys
import datetime
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QDateEdit, QPushButton, QMessageBox, 
                             QScrollArea, QComboBox, QFrame, QSplashScreen, QStackedWidget, QListWidget, QListWidgetItem)
from PyQt6.QtCore import QDate, Qt, QTimer
from PyQt6.QtGui import QIcon, QPixmap, QFont
from qt_material import apply_stylesheet
from database import Trip, Bus, Driver, db, initialize_db
from bus_widget import BusWidget
from day_list_widget import DayListWidget
from trip_dialog import TripDialog
from registration_dialog import RegistrationDialog
from report_dialog import ReportDialog
from utils import resource_path

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sistema de Reservas - Rodoviária")
        self.setGeometry(100, 100, 1200, 800)
        
        # Icon
        logo_path = resource_path(os.path.join('assets', 'logo.png'))
        if os.path.exists(logo_path):
            self.setWindowIcon(QIcon(logo_path))

        # Central Widget & Main Layout
        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget") 
        central_widget.setStyleSheet("QWidget#CentralWidget { background-color: #121212; }")
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- SIDEBAR (Menu Lateral) ---
        sidebar_widget = QWidget()
        sidebar_widget.setFixedWidth(250)
        sidebar_widget.setStyleSheet("background-color: #1E1E1E; border-right: 1px solid #333;")
        sidebar_layout = QVBoxLayout(sidebar_widget)
        sidebar_layout.setContentsMargins(10, 20, 10, 20)

        logo_label = QLabel("TRANS MAGALHAES")
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_label.setStyleSheet("color: white; font-size: 20px; font-weight: bold; border: none; margin-bottom: 20px;")
        sidebar_layout.addWidget(logo_label)

        self.sidebar_list = QListWidget()
        self.sidebar_list.setStyleSheet("""
            QListWidget { background-color: transparent; border: none; }
            QListWidget::item { color: #BDBDBD; padding: 15px; font-size: 16px; border-radius: 5px; margin-bottom: 5px; }
            QListWidget::item:selected { background-color: #1976D2; color: white; font-weight: bold; }
            QListWidget::item:hover:!selected { background-color: #333; }
        """)
        
        item_list = QListWidgetItem("Lista do Dia")
        item_map = QListWidgetItem("Mapa do Ônibus")
        self.sidebar_list.addItem(item_list)
        self.sidebar_list.addItem(item_map)
        self.sidebar_list.setCurrentRow(0)
        self.sidebar_list.currentRowChanged.connect(self.change_page)

        sidebar_layout.addWidget(self.sidebar_list)

        self.manage_btn = QPushButton("Gerenciar Cadastros")
        self.manage_btn.setStyleSheet("""
            QPushButton {
                background-color: #333; color: white; font-size: 14px; font-weight: bold; padding: 15px; border-radius: 5px;
            }
            QPushButton:hover { background-color: #555; }
        """)
        self.manage_btn.clicked.connect(self.open_registration)
        sidebar_layout.addStretch()
        sidebar_layout.addWidget(self.manage_btn)

        # --- CONTENT AREA (Stacked Widget) ---
        self.stacked_widget = QStackedWidget()

        # Page 0: Lista do Dia
        self.day_list_page = DayListWidget(self)
        self.stacked_widget.addWidget(self.day_list_page)

        # Page 1: Mapa do Ônibus
        self.bus_map_page = self.create_bus_map_page()
        self.stacked_widget.addWidget(self.bus_map_page)

        main_layout.addWidget(sidebar_widget)
        main_layout.addWidget(self.stacked_widget)
        
        # Initial Load
        self.load_bus_list()
        self.on_filter_changed() # Trigger initial load for map

        # Auto-Refresh Timer (Real-time sync)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_data)
        self.timer.start(5000)

    def create_bus_map_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)

        # --- HEADER PARA MAPA DO ÔNIBUS ---
        header_container = QFrame()
        header_container.setStyleSheet("""
            QFrame { background-color: rgba(255, 255, 255, 200); border-radius: 10px; color: #333; }
        """)
        header_container.setMaximumHeight(100)
        header_layout = QVBoxLayout(header_container)
        
        row1_layout = QHBoxLayout()
        date_label = QLabel("Data:")
        date_label.setStyleSheet("font-weight: bold; border: none; background: transparent;")

        self.map_date_edit = QDateEdit()
        self.map_date_edit.setCalendarPopup(True)
        self.map_date_edit.setDate(QDate.currentDate())
        self.map_date_edit.setDisplayFormat("dd/MM/yyyy")
        self.map_date_edit.dateChanged.connect(self.on_filter_changed)
        self.map_date_edit.setStyleSheet("color: black; background: white; padding: 2px;")

        bus_label = QLabel("Ônibus:")
        bus_label.setStyleSheet("font-weight: bold; margin-left: 15px; border: none; background: transparent;")

        self.bus_combo = QComboBox()
        self.bus_combo.currentIndexChanged.connect(self.on_filter_changed)
        self.bus_combo.setStyleSheet("color: black; background: white; padding: 2px; min-width: 150px;")

        row1_layout.addWidget(date_label)
        row1_layout.addWidget(self.map_date_edit)
        row1_layout.addWidget(bus_label)
        row1_layout.addWidget(self.bus_combo)
        row1_layout.addStretch()

        row2_layout = QHBoxLayout()
        self.driver_label = QLabel("Motorista: ---")
        self.driver_label.setStyleSheet("font-size: 13px; color: #D32F2F; font-weight: bold; border: none; background: transparent;")
        self.plate_label = QLabel("Placa: ---")
        self.plate_label.setStyleSheet("font-size: 13px; color: #1976D2; font-weight: bold; margin-left: 15px; border: none; background: transparent;")
        
        self.edit_trip_btn = QPushButton("Alterar Viagem / Definir Motorista")
        self.edit_trip_btn.setStyleSheet("""
            QPushButton { background-color: #333; color: white; border-radius: 4px; padding: 5px 10px; font-weight: bold; }
            QPushButton:hover { background-color: #555; }
        """)
        self.edit_trip_btn.clicked.connect(self.open_trip_dialog)

        self.print_btn = QPushButton("Imprimir Lista")
        self.print_btn.setStyleSheet("""
            QPushButton { background-color: #5D4037; color: white; border-radius: 4px; padding: 5px 10px; font-weight: bold; }
            QPushButton:hover { background-color: #3E2723; }
        """)
        self.print_btn.clicked.connect(self.open_report)
        
        row2_layout.addWidget(self.driver_label)
        row2_layout.addWidget(self.plate_label)
        row2_layout.addStretch()
        row2_layout.addWidget(self.edit_trip_btn)
        row2_layout.addWidget(self.print_btn)
        
        header_layout.addLayout(row1_layout)
        header_layout.addLayout(row2_layout)
        layout.addWidget(header_container)
        
        # --- CORPO DO MAPA DO ÔNIBUS ---
        body_layout = QHBoxLayout()
        center_widget_area = QVBoxLayout()
        back_label = QLabel("Fundo do Ônibus")
        back_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        back_label.setStyleSheet("font-style: italic; color: white; font-weight: bold; font-size: 14px; background-color: rgba(50,50,50,200); border-radius: 5px; padding: 4px;")
        
        self.bus_widget = BusWidget()
        scroll = QScrollArea()
        scroll.setWidget(self.bus_widget)
        scroll.setWidgetResizable(True)
        scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scroll.setStyleSheet("background: transparent; border: none;")
        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.setFixedWidth(550) 
        
        center_widget_area.addWidget(back_label)
        center_widget_area.addWidget(scroll)
        center_widget_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        body_layout.addStretch()
        body_layout.addLayout(center_widget_area)
        body_layout.addStretch()
        
        layout.addLayout(body_layout)
        return page

    def change_page(self, index):
        self.stacked_widget.setCurrentIndex(index)
        self.refresh_data()

    def refresh_data(self):
        if self.stacked_widget.currentIndex() == 0:
            self.day_list_page.load_passengers()
        else:
            self.on_filter_changed()

    def load_bus_list(self):
        current_id = self.get_selected_bus_id()
        self.bus_combo.blockSignals(True)
        self.bus_combo.clear()
        
        buses = list(Bus.select())
        if not buses:
             self.bus_combo.addItem("Nenhum ônibus cadastrado", None)
             self.bus_combo.setEnabled(False)
        else:
            self.bus_combo.setEnabled(True)
            for bus in buses:
                # Format: "1001 - ABC-1234"
                display_text = f"{bus.number} - {bus.plate}"
                self.bus_combo.addItem(display_text, bus.id)
                
            # Restore selection if possible
            if current_id:
                for i in range(self.bus_combo.count()):
                    if self.bus_combo.itemData(i) == current_id:
                        self.bus_combo.setCurrentIndex(i)
                        break
        
        self.bus_combo.blockSignals(False)

    def get_selected_bus_id(self):
        # Returns the DB ID of the selected bus
        if self.bus_combo.currentIndex() == -1:
            return None
        return self.bus_combo.currentData()

    def open_registration(self):
        dlg = RegistrationDialog(self)
        # We need to detect if changes were made. 
        # For simplicity, we just reload when the dialog closes.
        dlg.exec()
        
        # Always refresh list after closing the dialog
        self.load_bus_list()
        self.load_bookings()

    def on_filter_changed(self):
        if hasattr(self, 'map_date_edit'):
            self.load_bookings_map()

    def load_bookings_map(self):
        qdate = self.map_date_edit.date()
        py_date = datetime.date(qdate.year(), qdate.month(), qdate.day())
        bus_id = self.get_selected_bus_id()

        if not bus_id:
            # Clear view if no bus selected
            self.driver_label.setText("Motorista: ---")
            self.plate_label.setText("Placa: ---")
            # Maybe clear seats or show empty
            self.bus_widget.refresh_seats(py_date, -1) 
            return

        # Check Trip Info (Driver/Plate)
        self.load_trip_info(py_date, bus_id)

        # Refresh Bus View
        self.bus_widget.refresh_seats(py_date, bus_id)

    def load_trip_info(self, trip_date, bus_id):
        try:
            db.connect(reuse_if_open=True)
            trip = Trip.get_or_none(Trip.trip_date == trip_date, Trip.bus_id == bus_id)
            
            driver_name = "Não definido"
            plate_info = "---"
            
            # Logic: Check registered relations first, fallback to legacy text fields
            if trip:
                d1 = "..."
                d2 = ""
                
                if trip.registered_driver:
                    d1 = trip.registered_driver.name
                elif trip.driver_name:
                    d1 = trip.driver_name
                else:
                    d1 = "Não definido"
                
                if trip.registered_driver_2:
                    d2 = f" / {trip.registered_driver_2.name}"
                elif trip.driver_name_2:
                    d2 = f" / {trip.driver_name_2}"
                
                driver_name = d1 + d2
                
                bus = Bus.get_or_none(Bus.id == bus_id)
                if bus:
                    plate_info = bus.plate
            else:
                 bus = Bus.get_or_none(Bus.id == bus_id)
                 if bus:
                     plate_info = bus.plate
            
            self.driver_label.setText(f"Motorista: {driver_name}")
            self.plate_label.setText(f"Placa: {plate_info}")
                
        except Exception as e:
            print(f"Error loading trip info: {e}")
        finally:
            if not db.is_closed():
                db.close()

    def open_trip_dialog(self):
        qdate = self.map_date_edit.date()
        py_date = datetime.date(qdate.year(), qdate.month(), qdate.day())
        bus_id = self.get_selected_bus_id()
        
        if not bus_id:
            QMessageBox.warning(self, "Aviso", "Selecione um ônibus primeiro.")
            return
        
        dlg = TripDialog(py_date, bus_id, self)
        if dlg.exec():
            self.load_trip_info(py_date, bus_id)

    def open_report(self):
        qdate = self.map_date_edit.date()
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
