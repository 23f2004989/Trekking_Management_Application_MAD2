from .database import db
import uuid

class Trek(db.Model):
    __tablename__ = 'trek'
    trek_id = db.Column(db.String(), primary_key=True)
    Trek_name = db.Column(db.String(), nullable=False)
    location = db.Column(db.String(), nullable=False)
    difficulty = db.Column(db.String(), nullable=False)
    duration = db.Column(db.String(), nullable=False)
    available_slots = db.Column(db.String(), nullable=True)
    assigned_staff = db.Column(db.String(), nullable=True)
    status = db.Column(db.String(), nullable=True)
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True) 
    user_id = db.Column(db.String(), db.ForeignKey("user.id"))
    extra_activities = db.Column(db.String(), nullable=True)
    is_visible = db.Column(db.Boolean(), nullable=False, default=True) 
    booking = db.relationship('Booking', back_populates='trek')
    details = db.relationship('Details', back_populates='trek', uselist=False)
    comcan = db.relationship("Comcan", back_populates="trek_r")
    slots = db.relationship('TrekSlot',back_populates='trek',cascade='all, delete-orphan',order_by='TrekSlot.start_date')


class TrekSlot(db.Model):
    __tablename__ = 'trek_slot'
    slot_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    trek_id = db.Column(db.String(), db.ForeignKey('trek.trek_id'), nullable=False) 
    slot_name = db.Column(db.String(), nullable=False)        
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    assigned_staff = db.Column(db.String(), nullable=True)    
    status = db.Column(db.String(), nullable=True, default='Pending')
    updated_by = db.Column(db.String(), nullable=True)
    max_participants = db.Column(db.Integer, default=30)
    is_visible = db.Column(db.Boolean(), nullable=False, default=True) 
    trek = db.relationship('Trek', back_populates='slots')

class Booking(db.Model):
    __tablename__ = 'booking'
    bid = db.Column(db.Integer(), primary_key=True, autoincrement=True)
    user_id = db.Column(db.String(), db.ForeignKey('user.id'), nullable=False)
    trek_id = db.Column(db.String(), db.ForeignKey('trek.trek_id'), nullable=False)
    comcan_id = db.Column(db.String(), db.ForeignKey("comcan.c_id"), nullable=True)
    booking_status = db.Column(db.String(), nullable=False)
    booking_date = db.Column(db.Date, nullable=False)
    slot = db.Column(db.String(), nullable=False) 
    Payment_status = db.Column(db.String(), nullable=False)
    is_visible = db.Column(db.Boolean(), nullable=False, default=True)
    trek = db.relationship('Trek', back_populates='booking')
    user = db.relationship('User', back_populates='booking')
    comcan_r = db.relationship("Comcan")    

class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.String(), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(), nullable=False, unique=True)
    email = db.Column(db.String(), nullable=False, unique=True)
    password = db.Column(db.String(), nullable=False)
    phone = db.Column(db.Integer(), nullable=False)
    status = db.Column(db.String(), nullable=True)
    booking_history = db.Column(db.String(), nullable=True)
    type = db.Column(db.String(), nullable=False, default='User')
    booking = db.relationship('Booking', back_populates='user')

class Staff(db.Model):
    __tablename__ = "staff"
    id = db.Column(db.String(), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(), nullable=False, unique=True)
    email = db.Column(db.String(), nullable=False, unique=True)
    password = db.Column(db.String(), nullable=False)
    phone = db.Column(db.Integer(), nullable=False)
    assigned_treks = db.Column(db.String(), nullable=True)
    status = db.Column(db.String(), nullable=True)
    bstatus = db.Column(db.String(), nullable=True, default='Active')
    is_visible = db.Column(db.Boolean(), nullable=False, default=True)
    type = db.Column(db.String(), nullable=False, default="Staff")
    comcan_treks = db.relationship("Comcan", back_populates="comcan_staff")

class Details(db.Model):
    __tablename__ = "details"    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    trek_id = db.Column(db.String(), db.ForeignKey('trek.trek_id'), nullable=False)
    details = db.Column(db.String(), nullable=True)
    trek = db.relationship('Trek', back_populates='details')

class Comcan(db.Model):
    __tablename__ = "comcan"
    c_id = db.Column(db.String(), primary_key=True)
    trek_id = db.Column(db.String(), db.ForeignKey("trek.trek_id"), nullable=True)
    C_trek_name = db.Column(db.String(), nullable=False)
    location = db.Column(db.String(), nullable=False)
    difficulty = db.Column(db.String(), nullable=False)
    duration = db.Column(db.String(), nullable=False)
    available_slots = db.Column(db.String(), nullable=True)
    assigned_staff = db.Column(db.String(), db.ForeignKey("staff.id"), nullable=True)
    user_id = db.Column(db.String(), db.ForeignKey("user.id"))
    status = db.Column(db.String(), nullable=False)
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    extra_activities = db.Column(db.String(), nullable=True)
    is_visible = db.Column(db.Boolean(), nullable=False, default=True)
    trek_r = db.relationship("Trek", back_populates="comcan")
    comcan_staff = db.relationship("Staff", back_populates="comcan_treks")

class StaffAvailability(db.Model):
    __tablename__ = 'staff_availability'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    staff_id = db.Column(db.String(), db.ForeignKey('staff.id'), nullable=False)
    slot_name = db.Column(db.String(), nullable=False)
    is_available = db.Column(db.Boolean(), nullable=False, default=False)