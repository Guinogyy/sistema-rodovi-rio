import os
import datetime
from flask import Flask, request, jsonify
from peewee import IntegrityError
from database import Booking, Bus, db, initialize_db

app = Flask(__name__)

# Temporary in-memory state store for conversation tracking.
# In a real production app, this should be a DB table or Redis.
# Structure: { phone_number: { "state": "IDLE", "date": None, "seat": None, "name": None, "rg": None } }
user_sessions = {}

# We assume standard 44 seats for all trips
TOTAL_SEATS = 44

def get_next_thursday_or_friday(choice):
    """
    choice = 1 (Thursday), 2 (Friday)
    Returns the datetime.date of the next Thursday or Friday.
    """
    today = datetime.date.today()
    days_ahead = 0

    # 3 = Thursday, 4 = Friday in Python's weekday() (0 is Monday)
    target_weekday = 3 if choice == '1' else 4

    days_ahead = target_weekday - today.weekday()
    if days_ahead < 0:
        days_ahead += 7

    return today + datetime.timedelta(days=days_ahead)

def get_available_seats(trip_date):
    """Returns a list of available seat numbers for the given date."""
    try:
        db.connect(reuse_if_open=True)
        # We assume bus_id = 1
        bookings = Booking.select().where(
            (Booking.trip_date == trip_date) &
            (Booking.bus_id == 1)
        )
        occupied_seats = [b.seat_number for b in bookings]
        all_seats = list(range(1, TOTAL_SEATS + 1))
        available = [s for s in all_seats if s not in occupied_seats]
        return available
    finally:
        if not db.is_closed():
            db.close()

def make_booking(phone, trip_date, seat, name, rg):
    try:
        db.connect(reuse_if_open=True)
        # Verify if seat is still available
        existing = Booking.get_or_none(
            Booking.trip_date == trip_date,
            Booking.bus_id == 1,
            Booking.seat_number == seat
        )
        if existing:
            return False, "Ops, parece que a poltrona foi ocupada agorinha! Por favor, comece de novo."

        Booking.create(
            trip_date=trip_date,
            bus_id=1,
            seat_number=seat,
            passenger_name=name,
            passenger_rg=rg,
            seller_name="Vendedor WhatsApp" # Track where it came from
        )
        return True, "Reserva confirmada com sucesso!"
    except Exception as e:
        print(f"Error creating booking: {e}")
        return False, "Erro no sistema ao fazer a reserva."
    finally:
        if not db.is_closed():
            db.close()

@app.route('/webhook', methods=['POST'])
def webhook():
    """
    Endpoint for WhatsApp API providers (e.g., Z-API, Evolution API).
    The exact payload format will depend on the chosen provider.
    We'll assume a generic format here.
    """
    data = request.json

    # Adapt these fields depending on the exact WhatsApp API provider
    if not data or 'message' not in data or 'phone' not in data:
        return jsonify({"status": "error", "message": "Invalid payload"}), 400

    phone = data['phone']
    text = str(data['message']).strip()

    # Initialize session if not exists
    if phone not in user_sessions:
        user_sessions[phone] = {"state": "IDLE", "date": None, "seat": None, "name": None, "rg": None}

    session = user_sessions[phone]
    response_text = ""

    if text.lower() in ['cancelar', 'sair', 'voltar']:
        user_sessions[phone] = {"state": "IDLE", "date": None, "seat": None, "name": None, "rg": None}
        response_text = "Operação cancelada. Quando quiser fazer uma reserva, é só mandar 'Oi'."

    elif session["state"] == "IDLE":
        response_text = "Olá! Bem-vindo ao sistema de reservas.\nPara qual dia você deseja vender?\n1 - Próxima Quinta-feira\n2 - Próxima Sexta-feira\n\n(Digite 1 ou 2)"
        session["state"] = "ASK_DAY"

    elif session["state"] == "ASK_DAY":
        if text in ['1', '2']:
            target_date = get_next_thursday_or_friday(text)
            session["date"] = target_date

            avail_seats = get_available_seats(target_date)
            if not avail_seats:
                response_text = f"O ônibus para o dia {target_date.strftime('%d/%m/%Y')} está lotado! Escolha outro dia ou digite 'cancelar'."
                session["state"] = "IDLE"
            else:
                seats_str = ", ".join(map(str, avail_seats))
                response_text = f"Para {target_date.strftime('%d/%m/%Y')}, temos {len(avail_seats)} poltronas livres.\n\nDisponíveis: {seats_str}\n\nDigite o número da poltrona que deseja reservar:"
                session["state"] = "ASK_SEAT"
        else:
            response_text = "Opção inválida. Digite 1 para Quinta-feira ou 2 para Sexta-feira."

    elif session["state"] == "ASK_SEAT":
        if text.isdigit():
            seat = int(text)
            avail_seats = get_available_seats(session["date"])

            if seat in avail_seats:
                session["seat"] = seat
                response_text = f"Poltrona {seat} selecionada! Agora, digite o NOME COMPLETO do passageiro:"
                session["state"] = "ASK_NAME"
            else:
                response_text = "Esta poltrona não está disponível ou é inválida. Por favor, digite outro número da lista acima."
        else:
            response_text = "Por favor, digite apenas o NÚMERO da poltrona."

    elif session["state"] == "ASK_NAME":
        if len(text) > 2:
            session["name"] = text
            response_text = "Certo. Agora, digite o RG do passageiro:"
            session["state"] = "ASK_RG"
        else:
            response_text = "Nome muito curto. Por favor, digite o nome completo."

    elif session["state"] == "ASK_RG":
        session["rg"] = text

        # Make booking
        success, msg = make_booking(
            phone,
            session["date"],
            session["seat"],
            session["name"],
            session["rg"]
        )

        response_text = msg
        # Reset session
        user_sessions[phone] = {"state": "IDLE", "date": None, "seat": None, "name": None, "rg": None}

    # Format the response back to the provider.
    # Usually you would send an HTTP POST request back to the WhatsApp API here.
    # For now, we return it as JSON for demonstration.
    return jsonify({
        "status": "success",
        "reply": response_text
    })

if __name__ == '__main__':
    initialize_db()
    # Run the server on port 5000
    app.run(host='0.0.0.0', port=5000, debug=False)
