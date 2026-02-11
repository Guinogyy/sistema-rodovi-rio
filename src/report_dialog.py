from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QFileDialog
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextDocument
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog
from database import Booking, Bus, Trip, Driver, db
from utils import resource_path
import datetime
import os

class ReportDialog(QDialog):
    def __init__(self, trip_date, bus_id, parent=None):
        super().__init__(parent)
        self.trip_date = trip_date
        self.bus_id = bus_id
        
        self.setWindowTitle("Lista de Passageiros")
        self.resize(700, 800)
        self.setStyleSheet("background-color: white;")
        
        layout = QVBoxLayout(self)
        
        self.editor = QTextEdit()
        self.editor.setReadOnly(True)
        # Use a print-friendly font size
        self.editor.setStyleSheet("font-family: Arial, Helvetica, sans-serif; font-size: 14pt; color: black;")
        layout.addWidget(self.editor)
        
        btn_print = QPushButton("Imprimir / Salvar PDF")
        btn_print.setStyleSheet("""
            background-color: #00796B; color: white; padding: 10px; font-weight: bold; border-radius: 5px; font-size: 14px;
        """)
        btn_print.clicked.connect(self.print_report)
        layout.addWidget(btn_print)
        
        self.generate_report()

    def generate_report(self):
        try:
            db.connect(reuse_if_open=True)
            
            # Fetch Data
            bus = Bus.get_or_none(Bus.id == self.bus_id)
            trip = Trip.get_or_none(Trip.trip_date == self.trip_date, Trip.bus_id == self.bus_id)
            bookings = Booking.select().where(
                (Booking.trip_date == self.trip_date) & 
                (Booking.bus_id == self.bus_id)
            ).order_by(Booking.seat_number)
            
            # Header Info
            bus_str = f"{bus.number} ({bus.plate})" if bus else "N/A"
            
            d1 = "..."
            d2 = ""
            
            if trip:
                if trip.registered_driver:
                    d1 = f"{trip.registered_driver.name} ({trip.registered_driver.phone or ''})"
                elif trip.driver_name:
                    d1 = trip.driver_name
                else:
                    d1 = "Não definido"
                
                if trip.registered_driver_2:
                    d2 = f" <br> <b>MOTORISTA 2:</b> {trip.registered_driver_2.name} ({trip.registered_driver_2.phone or ''})"
                elif trip.driver_name_2:
                    d2 = f" <br> <b>MOTORISTA 2:</b> {trip.driver_name_2}"
            else:
                d1 = "Não definido"
            
            # Logo Path (as URI for HTML)
            logo_path = resource_path(os.path.join('assets', 'logo.png')).replace('\\', '/')
            logo_html = ""
            if os.path.exists(logo_path):
                logo_html = f"<img src='file:///{logo_path}' width='100'>"
            
            # HTML Construction
            # Styles: black text, red title, bigger fonts
            html = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial; font-size: 14pt; color: black; }}
                    h2 {{ color: red; }}
                    table {{ border-collapse: collapse; width: 100%; }}
                    th, td {{ border: 1px solid black; padding: 5px; text-align: left; font-size: 12pt; }}
                    th {{ background-color: #f2f2f2; }}
                </style>
            </head>
            <body>
                <table style="border: none;">
                    <tr style="border: none;">
                        <td style="border: none;" width="120">{logo_html}</td>
                        <td style="border: none;">
                            <h2 align="center">LISTA DE PASSAGEIROS</h2>
                            <p align="center"><b>DATA:</b> {self.trip_date.strftime('%d/%m/%Y')}</p>
                        </td>
                    </tr>
                </table>
                <hr>
                <p><b>ÔNIBUS:</b> {bus_str}</p>
                <p><b>MOTORISTA 1:</b> {d1} {d2}</p>
                <hr>
                <br>
                <table>
                    <tr>
                        <th width="10%">Assento</th>
                        <th width="35%">Nome</th>
                        <th width="15%">RG</th>
                        <th width="20%">Embarque</th>
                        <th width="20%">Destino</th>
                    </tr>
            """
            
            total_sold = 0
            
            for b in bookings:
                if b.status == 'blocked':
                    passenger_display = "--- BLOQUEADO ---"
                    style = "color: gray; font-style: italic;"
                else:
                    passenger_display = b.passenger_name
                    style = ""
                    
                html += f"""
                <tr style="{style}">
                    <td align="center">{b.seat_number}</td>
                    <td>{passenger_display}</td>
                    <td>{b.passenger_rg or ''}</td>
                    <td>{b.boarding_location or ''}</td>
                    <td>{b.destination or ''}</td>
                </tr>
                """
                if b.status == 'sold':
                    total_sold += 1
            
            html += f"""
                </table>
                <br>
                <p><b>Total de Passageiros:</b> {total_sold}</p>
            </body>
            </html>
            """
            
            self.editor.setHtml(html)
            
        except Exception as e:
            self.editor.setPlainText(f"Erro ao gerar relatório: {e}")
        finally:
            if not db.is_closed():
                db.close()

    def print_report(self):
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dialog = QPrintDialog(printer, self)
        
        if dialog.exec() == QPrintDialog.DialogCode.Accepted:
            self.editor.print(printer)
