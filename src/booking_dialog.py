import os
import datetime
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QLineEdit, 
                             QPushButton, QHBoxLayout, QMessageBox, QDoubleSpinBox)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QTextDocument
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog
from database import Booking, Bus, db
from utils import resource_path

class BookingDialog(QDialog):
    def __init__(self, trip_date, seat_number=None, bus_id=None, booking_record=None, parent=None):
        super().__init__(parent)
        self.trip_date = trip_date
        self.seat_number = seat_number
        self.bus_id = bus_id
        self.booking_record = booking_record
        self.bus_info_text = f"ID: {bus_id}" if bus_id else "A DEFINIR"
        
        # Estilo visual do diálogo
        self.setStyleSheet("""
            QDialog {
                background-color: white;
                border: 3px solid #D32F2F;
                border-radius: 20px;
            }
            QLabel {
                font-size: 14px;
                color: #333;
                font-weight: bold;
            }
            QLineEdit, QDoubleSpinBox {
                font-size: 14px;
                padding: 5px;
                border: 1px solid #ccc;
                border-radius: 5px;
            }
        """)
        
        self.load_bus_info()
        self.init_ui()
        self.load_data()

    def load_bus_info(self):
        if not self.bus_id:
            self.bus_info_text = "A DEFINIR"
            return
        try:
            db.connect(reuse_if_open=True)
            bus = Bus.get_or_none(Bus.id == self.bus_id)
            if bus:
                # Exibe número e placa do ônibus
                self.bus_info_text = f"{bus.number} ({bus.plate})"
        except Exception as e:
            print(f"Erro ao carregar info do ônibus: {e}")
        finally:
            if not db.is_closed():
                db.close()

    def init_ui(self):
        seat_display = self.seat_number if self.seat_number else "A DEFINIR"
        self.setWindowTitle(f"Reserva - Assento {seat_display}")
        self.setFixedSize(450, 680)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Cabeçalho com informações da viagem
        info_label = QLabel(f"DATA: {self.trip_date.strftime('%d/%m/%Y')}  |  ÔNIBUS: {self.bus_info_text}  |  ASSENTO: {seat_display}")
        info_label.setStyleSheet("font-size: 16px; color: #1976D2; border-bottom: 2px solid #1976D2; padding-bottom: 5px;")
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info_label)
        
        def add_field(label_text, widget):
            lbl = QLabel(label_text)
            layout.addWidget(lbl)
            layout.addWidget(widget)

        self.name_edit = QLineEdit()
        add_field("NOME DO PASSAGEIRO:", self.name_edit) # [cite: 7]
        
        self.rg_edit = QLineEdit()
        add_field("RG:", self.rg_edit) # [cite: 8]
        
        self.phone_edit = QLineEdit()
        add_field("TELEFONE:", self.phone_edit) # [cite: 9]
        
        self.price_spin = QDoubleSpinBox()
        self.price_spin.setPrefix("R$ ")
        self.price_spin.setMaximum(1000.0)
        add_field("VALOR:", self.price_spin) # [cite: 10]
        
        self.dest_edit = QLineEdit()
        add_field("DESTINO:", self.dest_edit) # [cite: 5]
        
        self.boarding_edit = QLineEdit()
        add_field("EMBARQUE:", self.boarding_edit) # [cite: 6]
        
        self.seller_edit = QLineEdit()
        add_field("CORRETOR:", self.seller_edit) # [cite: 11]
        
        layout.addStretch()
        
        # Layout de Botões
        btn_layout = QHBoxLayout()
        self.print_btn = QPushButton("IMPRIMIR PASSAGEM")
        self.print_btn.setStyleSheet("background-color: #F57F17; color: white; font-weight: bold; padding: 10px;")
        self.print_btn.clicked.connect(self.print_ticket)
        self.print_btn.setVisible(False)
        btn_layout.addWidget(self.print_btn)
        
        main_btn_layout = QHBoxLayout()
        self.cancel_res_btn = QPushButton("CANCELAR")
        self.cancel_res_btn.setStyleSheet("background-color: #D32F2F; color: white; padding: 10px;")
        self.cancel_res_btn.clicked.connect(self.delete_booking)
        self.cancel_res_btn.setVisible(False)

        self.block_btn = QPushButton("BLOQUEAR")
        self.block_btn.setStyleSheet("background-color: #616161; color: white; padding: 10px;")
        self.block_btn.clicked.connect(self.block_seat)
        
        self.close_btn = QPushButton("FECHAR")
        self.close_btn.clicked.connect(self.reject)
        
        self.save_btn = QPushButton("SALVAR")
        self.save_btn.setStyleSheet("background-color: #1976D2; color: white; padding: 10px;")
        self.save_btn.clicked.connect(self.save_booking)
        
        main_btn_layout.addWidget(self.block_btn)
        main_btn_layout.addWidget(self.cancel_res_btn)
        main_btn_layout.addWidget(self.close_btn)
        main_btn_layout.addWidget(self.save_btn)
        
        layout.addLayout(btn_layout)
        layout.addLayout(main_btn_layout)

    def load_data(self):
        try:
            db.connect(reuse_if_open=True)
            if not self.booking_record and self.seat_number and self.bus_id:
                self.booking_record = Booking.get_or_none(
                    Booking.trip_date == self.trip_date,
                    Booking.seat_number == self.seat_number,
                    Booking.bus_id == self.bus_id
                )
            
            if self.booking_record:
                seat_display = self.booking_record.seat_number if self.booking_record.seat_number else "A DEFINIR"
                status_text = "(BLOQUEADO)" if self.booking_record.status == 'blocked' else "(OCUPADO)"
                self.setWindowTitle(f"Detalhes - Assento {seat_display} {status_text}")
                self.name_edit.setText(self.booking_record.passenger_name)
                self.rg_edit.setText(self.booking_record.passenger_rg or "")
                self.phone_edit.setText(self.booking_record.passenger_phone or "")
                self.price_spin.setValue(float(self.booking_record.price or 0.0))
                self.dest_edit.setText(self.booking_record.destination or "")
                self.boarding_edit.setText(self.booking_record.boarding_location or "")
                self.seller_edit.setText(self.booking_record.seller_name or "")
                
                self.cancel_res_btn.setVisible(True)
                self.save_btn.setText("ATUALIZAR")
                
                if self.booking_record.status == 'blocked':
                    self.block_btn.setText("DESBLOQUEAR")
                    self.print_btn.setVisible(False)
                else:
                    self.block_btn.setVisible(False) 
                    self.print_btn.setVisible(True)
        finally:
            if not db.is_closed():
                db.close()

    def save_booking(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Aviso", "O nome é obrigatório.")
            return

        try:
            db.connect(reuse_if_open=True)
            if self.booking_record:
                self.booking_record.passenger_name = name
                self.booking_record.passenger_rg = self.rg_edit.text()
                self.booking_record.passenger_phone = self.phone_edit.text()
                self.booking_record.price = self.price_spin.value()
                self.booking_record.destination = self.dest_edit.text()
                self.booking_record.boarding_location = self.boarding_edit.text()
                self.booking_record.seller_name = self.seller_edit.text()
                self.booking_record.save()
            else:
                Booking.create(
                    trip_date=self.trip_date,
                    seat_number=self.seat_number, # Can be None
                    bus_id=self.bus_id, # Can be None
                    passenger_name=name,
                    passenger_rg=self.rg_edit.text(),
                    passenger_phone=self.phone_edit.text(),
                    price=self.price_spin.value(),
                    destination=self.dest_edit.text(),
                    boarding_location=self.boarding_edit.text(),
                    seller_name=self.seller_edit.text()
                )
            self.accept()
        finally:
            if not db.is_closed():
                db.close()

    def block_seat(self):
        if self.booking_record and self.booking_record.status == 'blocked':
            self.delete_booking(prompt="Deseja desbloquear este assento?")
        else:
            try:
                db.connect(reuse_if_open=True)
                Booking.create(
                    trip_date=self.trip_date,
                    seat_number=self.seat_number,
                    bus_id=self.bus_id,
                    passenger_name="BLOQUEADO",
                    status='blocked'
                )
                self.accept()
            finally:
                if not db.is_closed():
                    db.close()

    def delete_booking(self, checked=False, prompt="Tem certeza que deseja cancelar esta reserva?"):
        reply = QMessageBox.question(self, "Confirmar", prompt, QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                db.connect(reuse_if_open=True)
                if self.booking_record:
                    self.booking_record.delete_instance()
                    self.accept()
            finally:
                if not db.is_closed():
                    db.close()

    def print_ticket(self):
        if not self.booking_record:
            return

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dialog = QPrintDialog(printer, self)
        
        if dialog.exec() == QPrintDialog.DialogCode.Accepted:
            # Caminho da Logo Corrigido
            logo_path = resource_path(os.path.join('assets', 'logo.png')).replace('\\', '/')
            logo_html = ""
            if os.path.exists(logo_path):
                # CORREÇÃO: Usando logo_path em vez de logo_html dentro da string
                logo_html = f"<img src='file:///{logo_path}' width='50' style='display:block; margin: 0 auto;'>"
            
            seat_display = self.booking_record.seat_number if self.booking_record.seat_number else "A DEFINIR"
            bus_display = self.bus_info_text

            # Montagem do HTML para impressão
            html = f"""
            <html>
            <body style="font-family: monospace; font-size: 10pt; width: 100%;">
                <center>
                    {logo_html}
                    <h3>TRANS MAGALHAES</h3>
                    <p>Comprovante de Embarque</p>
                </center>
                <hr style="border-top: 1px dashed black;">
                <p><b>Data da Viagem:</b> {self.trip_date.strftime('%d/%m/%Y')}</p>
                <p><b>Onibus:</b> {bus_display}</p>
                <p><b>Destino:</b> {self.booking_record.destination or '--'}</p>
                <p><b>Embarque:</b> {self.booking_record.boarding_location or '--'}</p>
                <hr style="border-top: 1px dashed black;">
                <h2 align="center">POLTRONA: {seat_display}</h2>
                <hr style="border-top: 1px dashed black;">
                <p><b>Passageiro:</b> {self.booking_record.passenger_name}</p>
                <p><b>RG:</b> {self.booking_record.passenger_rg or '--'}</p>
                <p><b>Telefone:</b> {self.booking_record.passenger_phone or '--'}</p>
                <br>
                <p><b>Valor:</b> R$ {self.booking_record.price or 0.0:.2f}</p>
                <p><b>Corretor:</b> {self.booking_record.seller_name or '--'}</p>
                <p><b>Data Venda:</b> {datetime.datetime.now().strftime('%d/%m/%Y %H:%M')}</p>
                <hr style="border-top: 1px dashed black;">
                <center><p>Boa Viagem!</p></center>
            </body>
            </html>
            """
            
            doc = QTextDocument()
            doc.setHtml(html)
            doc.print(printer)