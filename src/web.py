import os
import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from peewee import IntegrityError
from database import Booking, db, initialize_db
from bus_layout import get_seat_layout

app = Flask(__name__)
app.secret_key = "super_secret_mobile_key" # Required for flash messages

TOTAL_SEATS = 44

def get_upcoming_dates(num_dates=4):
    """Returns a list of the next `num_dates` Thursdays and Fridays."""
    dates = []
    today = datetime.date.today()
    # If today is Thu (3) or Fri (4), include it if we want, let's include it.
    current = today
    while len(dates) < num_dates:
        if current.dayOfWeek() if hasattr(current, 'dayOfWeek') else current.weekday() in (3, 4):
            dates.append(current)
        current += datetime.timedelta(days=1)
    return dates

@app.route('/')
def index():
    dates = get_upcoming_dates(6)
    return render_template('index.html', dates=dates)

@app.route('/map/<date_str>')
def seat_map(date_str):
    try:
        trip_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return "Data inválida", 400

    left_rows, right_rows = get_seat_layout(TOTAL_SEATS)

    occupied_seats = set()
    blocked_seats = set()

    try:
        db.connect(reuse_if_open=True)
        bookings = Booking.select().where(
            (Booking.trip_date == trip_date) &
            (Booking.bus_id == 1)
        )
        for b in bookings:
            if b.status == 'blocked':
                blocked_seats.add(b.seat_number)
            else:
                occupied_seats.add(b.seat_number)
    finally:
        if not db.is_closed():
            db.close()

    return render_template(
        'map.html',
        date=trip_date,
        date_str=date_str,
        left_rows=left_rows,
        right_rows=right_rows,
        occupied_seats=occupied_seats,
        blocked_seats=blocked_seats
    )

@app.route('/book/<date_str>/<int:seat>', methods=['GET', 'POST'])
def book_seat(date_str, seat):
    try:
        trip_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return "Data inválida", 400

    if request.method == 'POST':
        name = request.form.get('name')
        rg = request.form.get('rg')
        dest = request.form.get('dest')
        boarding = request.form.get('boarding')

        if not name:
            flash("O nome é obrigatório!", "error")
            return redirect(request.url)

        try:
            db.connect(reuse_if_open=True)
            existing = Booking.get_or_none(
                Booking.trip_date == trip_date,
                Booking.bus_id == 1,
                Booking.seat_number == seat
            )
            if existing:
                flash("Ops, esta poltrona já foi ocupada!", "error")
                return redirect(url_for('seat_map', date_str=date_str))

            Booking.create(
                trip_date=trip_date,
                bus_id=1,
                seat_number=seat,
                passenger_name=name,
                passenger_rg=rg,
                destination=dest,
                boarding_location=boarding,
                seller_name="Vendedor Mobile"
            )
            flash(f"Reserva da poltrona {seat} confirmada!", "success")
            return redirect(url_for('seat_map', date_str=date_str))
        except Exception as e:
            flash(f"Erro ao salvar: {str(e)}", "error")
            return redirect(request.url)
        finally:
            if not db.is_closed():
                db.close()

    return render_template('book.html', date=trip_date, date_str=date_str, seat=seat)

if __name__ == '__main__':
    initialize_db()
    app.run(host='0.0.0.0', port=5000, debug=False)
