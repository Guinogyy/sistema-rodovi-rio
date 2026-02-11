from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, 
                             QWidget, QListWidget, QPushButton, QLineEdit, QLabel, 
                             QFormLayout, QMessageBox, QListWidgetItem, QSpinBox)
from database import Bus, Driver

class RegistrationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gerenciar Cadastros")
        self.resize(600, 400)
        self.setStyleSheet("background-color: white; color: black;")
        
        layout = QVBoxLayout(self)
        
        self.tabs = QTabWidget()
        self.tabs.addTab(self.create_bus_tab(), "Ônibus")
        self.tabs.addTab(self.create_driver_tab(), "Motoristas")
        
        layout.addWidget(self.tabs)
        
    def create_bus_tab(self):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        
        # Left: List
        self.bus_list = QListWidget()
        self.bus_list.itemClicked.connect(self.on_bus_selected)
        layout.addWidget(self.bus_list)
        
        # Right: Form
        form_layout = QVBoxLayout()
        
        self.bus_number_input = QLineEdit()
        self.bus_number_input.setPlaceholderText("Número (Ex: 1001)")
        
        self.bus_plate_input = QLineEdit()
        self.bus_plate_input.setPlaceholderText("Placa")
        
        self.bus_seats_input = QSpinBox()
        self.bus_seats_input.setRange(10, 100)
        self.bus_seats_input.setValue(44)
        
        form = QFormLayout()
        form.addRow("Número:", self.bus_number_input)
        form.addRow("Placa:", self.bus_plate_input)
        form.addRow("Lugares:", self.bus_seats_input)
        
        form_layout.addLayout(form)
        
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Adicionar")
        add_btn.clicked.connect(self.add_bus)
        del_btn = QPushButton("Remover Selecionado")
        del_btn.setStyleSheet("background-color: #ffcccc;")
        del_btn.clicked.connect(self.delete_bus)
        
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(del_btn)
        form_layout.addLayout(btn_layout)
        form_layout.addStretch()
        
        layout.addLayout(form_layout)
        
        self.refresh_bus_list()
        return widget

    def create_driver_tab(self):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        
        # Left: List
        self.driver_list = QListWidget()
        layout.addWidget(self.driver_list)
        
        # Right: Form
        form_layout = QVBoxLayout()
        
        self.driver_name_input = QLineEdit()
        self.driver_name_input.setPlaceholderText("Nome Completo")
        self.driver_phone_input = QLineEdit()
        self.driver_phone_input.setPlaceholderText("Telefone")
        
        form = QFormLayout()
        form.addRow("Nome:", self.driver_name_input)
        form.addRow("Telefone:", self.driver_phone_input)
        
        form_layout.addLayout(form)
        
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("Adicionar")
        add_btn.clicked.connect(self.add_driver)
        del_btn = QPushButton("Remover Selecionado")
        del_btn.setStyleSheet("background-color: #ffcccc;")
        del_btn.clicked.connect(self.delete_driver)
        
        btn_layout.addWidget(add_btn)
        btn_layout.addWidget(del_btn)
        form_layout.addLayout(btn_layout)
        form_layout.addStretch()
        
        layout.addLayout(form_layout)
        
        self.refresh_driver_list()
        return widget

    # --- Bus Logic ---
    def refresh_bus_list(self):
        self.bus_list.clear()
        for bus in Bus.select():
            item = QListWidgetItem(f"Bus {bus.number} - {bus.plate} ({bus.seat_count} lug)")
            item.setData(100, bus.id) # Store ID
            self.bus_list.addItem(item)
            
    def on_bus_selected(self, item):
        pass # Could populate form for editing

    def add_bus(self):
        number = self.bus_number_input.text().strip()
        plate = self.bus_plate_input.text().strip()
        seats = self.bus_seats_input.value()
        
        if not number or not plate:
            QMessageBox.warning(self, "Erro", "Preencha número e placa.")
            return
            
        try:
            Bus.create(number=number, plate=plate, seat_count=seats)
            self.bus_number_input.clear()
            self.bus_plate_input.clear()
            self.bus_seats_input.setValue(44)
            self.refresh_bus_list()
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))

    def delete_bus(self):
        item = self.bus_list.currentItem()
        if not item:
            return
        
        bus_id = item.data(100)
        if QMessageBox.question(self, "Confirmar", "Tem certeza?") == QMessageBox.StandardButton.Yes:
            Bus.delete_by_id(bus_id)
            self.refresh_bus_list()

    # --- Driver Logic ---
    def refresh_driver_list(self):
        self.driver_list.clear()
        for driver in Driver.select():
            item = QListWidgetItem(f"{driver.name} ({driver.phone or ''})")
            item.setData(100, driver.id)
            self.driver_list.addItem(item)

    def add_driver(self):
        name = self.driver_name_input.text().strip()
        phone = self.driver_phone_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Erro", "Preencha o nome.")
            return
            
        try:
            Driver.create(name=name, phone=phone)
            self.driver_name_input.clear()
            self.driver_phone_input.clear()
            self.refresh_driver_list()
        except Exception as e:
            QMessageBox.critical(self, "Erro", str(e))

    def delete_driver(self):
        item = self.driver_list.currentItem()
        if not item:
            return
            
        driver_id = item.data(100)
        if QMessageBox.question(self, "Confirmar", "Tem certeza?") == QMessageBox.StandardButton.Yes:
            Driver.delete_by_id(driver_id)
            self.refresh_driver_list()
