import unittest
import sys
import os
import datetime
from peewee import SqliteDatabase

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from bus_layout import get_seat_layout
from database import Booking, db

# Use a test database
test_db = SqliteDatabase(':memory:')

class TestBusSystem(unittest.TestCase):
    def setUp(self):
        # Bind model to test db
        test_db.bind([Booking])
        test_db.connect()
        test_db.create_tables([Booking])

    def tearDown(self):
        test_db.drop_tables([Booking])
        test_db.close()

    def test_seat_layout_structure(self):
        """Verify the seat layout logic"""
        l_rows, r_rows = get_seat_layout()
        
        # Check basic dimensions
        self.assertEqual(len(l_rows), 11)
        self.assertEqual(len(r_rows), 11)
        
        # Check total seats
        total_seats = sum(len(row) for row in l_rows) + sum(len(row) for row in r_rows)
        self.assertEqual(total_seats, 44)
        
        # Check specific positions based on user requirements
        # Right side bottom (last row in render list) should be [2, 1] (Aisle, Window)
        # Note: get_seat_layout returns [Top ... Bottom]
        # So Bottom is the last element.
        right_bottom = r_rows[-1]
        self.assertEqual(right_bottom, [2, 1]) # Seat 1 is Window (Odd)
        
        # Left side bottom should be [23, 24] (Window, Aisle)
        left_bottom = l_rows[-1]
        self.assertEqual(left_bottom, [23, 24]) # Seat 23 is Window (Odd)

    def test_booking_persistence(self):
        """Test creating and retrieving bookings"""
        date = datetime.date(2023, 10, 26)
        
        # Create a booking
        Booking.create(
            trip_date=date,
            seat_number=1,
            passenger_name="John Doe",
            passenger_rg="123456",
            price=50.0
        )
        
        # Verify it exists
        booking = Booking.get(Booking.trip_date == date, Booking.seat_number == 1)
        self.assertEqual(booking.passenger_name, "John Doe")
        
        # Verify checking another date returns nothing
        other_date = datetime.date(2023, 10, 27)
        count = Booking.select().where(Booking.trip_date == other_date).count()
        self.assertEqual(count, 0)
        
        # Verify double booking is prevented (Constraint)
        with self.assertRaises(Exception): # Peewee raises specific error, usually IntegrityError
            Booking.create(
                trip_date=date,
                seat_number=1,
                passenger_name="Jane Doe"
            )

    def test_delete_booking(self):
        date = datetime.date(2023, 10, 26)
        Booking.create(trip_date=date, seat_number=5, passenger_name="Test")
        
        booking = Booking.get(Booking.seat_number == 5)
        booking.delete_instance()
        
        with self.assertRaises(Exception): # DoesNotExist
            Booking.get(Booking.seat_number == 5)

if __name__ == '__main__':
    unittest.main()
