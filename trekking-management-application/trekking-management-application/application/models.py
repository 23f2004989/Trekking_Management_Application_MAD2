from .database import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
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
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    extra_activities = db.Column(db.String(), nullable=True)
    is_visible = db.Column(db.Boolean(), nullable=False, default=True) 
    booking = db.relationship('Booking', back_populates='trek')
    details = db.relationship('Details', back_populates='trek', uselist=False)
    comcan = db.relationship("Comcan", back_populates="trek_r")
    slots = db.relationship('TrekSlot',back_populates='trek',cascade='all, delete-orphan',order_by='TrekSlot.start_date')

class UnifiedUser(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String, unique=True, nullable=False)
    email = db.Column(db.String, unique = True, nullable = False)
    password_hash = db.Column(db.String, nullable=False)
    role = db.Column(db.String, nullable=False)
    #Role specific fields
    phone = db.Column(db.Integer, nullable=True)#for user and admin
    admid = db.Column(db.String, nullable=True)#for admin
    assigned_treks = db.Column(db.String, nullable=True)#for staff
    __mapper_args__ = {"polymorphic_on": role}

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Admin(UnifiedUser):
    __mapper_args__ = {"polymorphic_identity": "admin"}

class User(UnifiedUser):
    __tablename__ = 'user'
    __mapper_args__ = {"polymorphic_identity": "user"}
    id = db.Column(db.Integer, db.ForeignKey('unified_user.id'), primary_key=True)
    status = db.Column(db.String(), nullable=True, default='Active')
    is_visible = db.Column(db.Boolean(), nullable=False, default=True)
    booking = db.relationship('Booking', back_populates='user')
    treks = db.relationship('Trek', backref='user', lazy=True)
    comcan_r = db.relationship("Comcan", backref="user", lazy=True)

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
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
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

class Staff(UnifiedUser):
    __tablename__ = "staff"
    __mapper_args__ = {"polymorphic_identity": "staff"}
    id = db.Column(db.Integer, db.ForeignKey('unified_user.id'), primary_key=True)
    status = db.Column(db.String(), nullable=True, default='Active')
    is_visible = db.Column(db.Boolean(), nullable=False, default=True)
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
    assigned_staff = db.Column(db.Integer, db.ForeignKey("staff.id"), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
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
    staff_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=False)
    slot_name = db.Column(db.String(), nullable=False)
    is_available = db.Column(db.Boolean(), nullable=False, default=False)


