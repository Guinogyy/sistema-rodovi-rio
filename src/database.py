import os
from peewee import *
from playhouse.db_url import connect
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Hardcoded connection string for production/compiled .exe usage
DEFAULT_DATABASE_URL = "postgresql://neondb_owner:npg_id49szHcmVJW@ep-green-poetry-actqyuqg-pooler.sa-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

# Get the database URL from environment or use the hardcoded default
database_url = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)

try:
    db = connect(database_url)
except Exception as e:
    print(f"Error connecting to database: {e}")
    raise e

class BaseModel(Model):
    class Meta:
        database = db

class Bus(BaseModel):
    number = CharField(unique=True) 
    plate = CharField()
    description = CharField(null=True) 
    seat_count = IntegerField(default=44) 

class Driver(BaseModel):
    name = CharField()
    phone = CharField(null=True)
    rg = CharField(null=True)

class Booking(BaseModel):
    trip_date = DateField()
    seat_number = IntegerField(null=True)
    bus_id = IntegerField(null=True, default=1)
    passenger_name = CharField()
    passenger_rg = CharField(null=True)
    passenger_phone = CharField(null=True)
    price = FloatField(null=True)
    destination = CharField(null=True)
    boarding_location = CharField(null=True) 
    seller_name = CharField(null=True) # New Field: Vendedor
    status = CharField(default='sold') 

    # Unique constraints will be handled partially or logically

class Trip(BaseModel):
    trip_date = DateField()
    bus_id = IntegerField() 
    registered_bus = ForeignKeyField(Bus, backref='trips', null=True, on_delete='SET NULL')
    registered_driver = ForeignKeyField(Driver, backref='trips', null=True, on_delete='SET NULL')
    registered_driver_2 = ForeignKeyField(Driver, backref='trips_2', null=True, on_delete='SET NULL') 
    driver_name = CharField(null=True)
    driver_name_2 = CharField(null=True) 
    plate = CharField(null=True)

    class Meta:
        indexes = (
            (('trip_date', 'bus_id'), True),
        )

def initialize_db():
    try:
        db.connect()
        
        # Create new tables
        db.create_tables([Bus, Driver], safe=True)
        
        # Check Bus Table for 'seat_count'
        if db.table_exists('bus'):
            columns = [c.name for c in db.get_columns('bus')]
            if 'seat_count' not in columns:
                try:
                    db.execute_sql('ALTER TABLE bus ADD COLUMN seat_count INTEGER DEFAULT 44')
                except Exception as e:
                    print(f"Error adding column seat_count: {e}")
                    db.rollback()

        # Check/Create Booking Table
        if db.table_exists('booking'):
            columns = [c.name for c in db.get_columns('booking')]
            if 'bus_id' not in columns:
                try:
                    db.execute_sql('ALTER TABLE booking ADD COLUMN bus_id INTEGER DEFAULT 1')
                except Exception as e:
                    print(f"Error adding column bus_id: {e}")
                    db.rollback()
            if 'status' not in columns:
                try:
                    db.execute_sql("ALTER TABLE booking ADD COLUMN status VARCHAR DEFAULT 'sold'")
                except Exception as e:
                    print(f"Error adding column status: {e}")
                    db.rollback()
            if 'boarding_location' not in columns:
                try:
                    db.execute_sql("ALTER TABLE booking ADD COLUMN boarding_location VARCHAR")
                except Exception as e:
                    print(f"Error adding column boarding_location: {e}")
                    db.rollback()
            if 'seller_name' not in columns:
                try:
                    db.execute_sql("ALTER TABLE booking ADD COLUMN seller_name VARCHAR")
                except Exception as e:
                    print(f"Error adding column seller_name: {e}")
                    db.rollback()

            # --- MIGRATION: FIX UNIQUE CONSTRAINT AND NULLABILITY ---
            try:
                db.execute_sql('DROP INDEX IF EXISTS booking_trip_date_seat_number')
                db.execute_sql('ALTER TABLE booking DROP CONSTRAINT IF EXISTS booking_trip_date_seat_number')
                db.execute_sql('DROP INDEX IF EXISTS booking_trip_date_seat_number_bus_id')
                db.execute_sql('ALTER TABLE booking DROP CONSTRAINT IF EXISTS booking_trip_date_seat_number_bus_id')
                db.execute_sql('ALTER TABLE booking ALTER COLUMN seat_number DROP NOT NULL')
                db.execute_sql('ALTER TABLE booking ALTER COLUMN bus_id DROP NOT NULL')
                # Create a partial unique index to prevent double booking on real seats, but allow multiple NULL seats
                db.execute_sql('CREATE UNIQUE INDEX IF NOT EXISTS booking_trip_bus_seat_idx ON booking (trip_date, bus_id, seat_number) WHERE seat_number IS NOT NULL AND bus_id IS NOT NULL')
            except Exception as e:
                print(f"Migration warning: {e}")
                db.rollback()

        else:
            db.create_tables([Booking], safe=True)
            
        # Check/Create Trip Table
        if db.table_exists('trip'):
            columns = [c.name for c in db.get_columns('trip')]
            if 'registered_bus_id' not in columns:
                 try:
                     db.execute_sql('ALTER TABLE trip ADD COLUMN registered_bus_id INTEGER')
                 except Exception:
                     db.rollback()
            if 'registered_driver_id' not in columns:
                 try:
                     db.execute_sql('ALTER TABLE trip ADD COLUMN registered_driver_id INTEGER')
                 except Exception:
                     db.rollback()
            if 'registered_driver_2_id' not in columns:
                 try:
                     db.execute_sql('ALTER TABLE trip ADD COLUMN registered_driver_2_id INTEGER')
                 except Exception:
                     db.rollback()
            if 'driver_name_2' not in columns:
                 try:
                     db.execute_sql('ALTER TABLE trip ADD COLUMN driver_name_2 VARCHAR')
                 except Exception:
                     db.rollback()
        else:
            db.create_tables([Trip], safe=True)
            
        # Seed initial data
        if Bus.select().count() == 0:
            Bus.create(number="001", plate="ABC-1234", description="Padrão", seat_count=44)
            Bus.create(number="002", plate="XYZ-9876", description="Extra", seat_count=50)
            
        db.close()
        print("Database initialized successfully.")
    except Exception as e:
        print(f"Database initialization failed: {e}")

if __name__ == "__main__":
    initialize_db()
