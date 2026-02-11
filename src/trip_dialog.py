from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QComboBox, 
                             QPushButton, QHBoxLayout, QMessageBox)
from PyQt6.QtCore import Qt
from database import Trip, Driver, db

class TripDialog(QDialog):
    def __init__(self, trip_date, bus_id, parent=None):
        super().__init__(parent)
        self.trip_date = trip_date
        self.bus_id = bus_id 
        
        self.setWindowTitle("Definir Motoristas")
        self.setFixedSize(350, 300)
        
        self.init_ui()
        self.load_data()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        info = QLabel(f"Data: {self.trip_date.strftime('%d/%m/%Y')}")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info.setStyleSheet("font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(info)
        
        # Driver 1
        layout.addWidget(QLabel("Motorista 1:"))
        self.driver_combo = QComboBox()
        layout.addWidget(self.driver_combo)

        # Driver 2
        layout.addWidget(QLabel("Motorista 2 (Opcional):"))
        self.driver_2_combo = QComboBox()
        layout.addWidget(self.driver_2_combo)
        
        layout.addStretch()
        
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Salvar")
        save_btn.clicked.connect(self.save_trip)
        save_btn.setStyleSheet("background-color: #1976D2; color: white; font-weight: bold; padding: 8px;")
        
        cancel_btn = QPushButton("Cancelar")
        cancel_btn.clicked.connect(self.reject)
        
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

    def load_data(self):
        try:
            db.connect(reuse_if_open=True)
            
            # Load Drivers
            drivers = list(Driver.select())
            
            self.driver_combo.addItem("Selecione...", None)
            self.driver_2_combo.addItem("Nenhum", None)
            
            for d in drivers:
                self.driver_combo.addItem(d.name, d.id)
                self.driver_2_combo.addItem(d.name, d.id)
            
            # Load Current Trip Info
            trip = Trip.get_or_none(Trip.trip_date == self.trip_date, Trip.bus_id == self.bus_id)
            if trip:
                # Set Driver 1
                if trip.registered_driver_id:
                    index = self.driver_combo.findData(trip.registered_driver_id)
                    if index >= 0:
                        self.driver_combo.setCurrentIndex(index)
                
                # Set Driver 2
                if trip.registered_driver_2_id:
                    index = self.driver_2_combo.findData(trip.registered_driver_2_id)
                    if index >= 0:
                        self.driver_2_combo.setCurrentIndex(index)
                
        except Exception as e:
            print(f"Error loading dialog data: {e}")
        finally:
            if not db.is_closed():
                db.close()

    def save_trip(self):
        driver_id = self.driver_combo.currentData()
        driver_2_id = self.driver_2_combo.currentData()
        
        try:
            db.connect(reuse_if_open=True)
            trip, created = Trip.get_or_create(
                trip_date=self.trip_date,
                bus_id=self.bus_id,
                defaults={
                    'registered_bus_id': self.bus_id,
                    'registered_driver_id': driver_id,
                    'registered_driver_2_id': driver_2_id
                }
            )
            
            if not created:
                trip.registered_driver_id = driver_id
                trip.registered_driver_2_id = driver_2_id
                trip.registered_bus_id = self.bus_id 
                trip.save()
            else:
                pass
                
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Erro ao salvar: {e}")
        finally:
            if not db.is_closed():
                db.close()
