import uuid
import re
from urllib.parse import unquote
from markupsafe import Markup, escape
from datetime import datetime, date
from sqlalchemy import or_, cast, String
from flask import render_template, redirect, request, make_response, flash, session, abort, jsonify, send_from_directory, get_flashed_messages
from flask_login import LoginManager, login_user, login_required, current_user
from functools import wraps
from flask import current_app as app
from .models import *
from application.reminder import get_cached, set_cached, invalidate_cached
from application.tasks import export_booking_hist_csv, EXPORT_FOLDER

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login_page"

@login_manager.user_loader
def load_user(user_id):
    return UnifiedUser.query.get(int(user_id))

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect("/login")

            if current_user.role not in roles:
                # Send them to their own dashboard instead of a blank 403
                if current_user.role == "admin":
                    return redirect("/admin_dash_tnt")
                elif current_user.role == "staff":
                    return redirect(f"/staff_dash/{current_user.id}")
                else:
                    return redirect(f"/user_dash?id={current_user.id}")

            return f(*args, **kwargs)
        return decorated_function
    return decorator

def get_free_staff(start_date, end_date):
    all_staff = Staff.query.filter_by(is_visible=True).all()
    if not start_date or not end_date:
        return all_staff
    busy_staff_ids=set()
    overlapping_slots = TrekSlot.query.filter(
        TrekSlot.is_visible==True, TrekSlot.status.notin_(['Completed','Cancelled','Closed']), TrekSlot.start_date<=end_date, TrekSlot.end_date>=start_date,
        ).all()
    
    for slot in overlapping_slots:
        if slot.assigned_staff:
            for sid in slot.assigned_staff.split(','):
                busy_staff_ids.add(sid.strip())

    free = [s for s in all_staff if s.id not in busy_staff_ids]
    return free

def sync_trek_summary(trek):
    active_slots=[s for s in trek.slots if s.is_visible]
    if not active_slots:
        trek.available_slots = None
        trek.assigned_staff = None
        trek.status = None
        trek.start_date = None
        trek.end_date = None
        return
    
    priority={'Started': 0, 'Open': 1, 'Approved': 2, 'Pending': 3, 'Closed': 4, 'Completed': 5}
    active_slots.sort(key=lambda s: (priority.get(s.status, 9), s.start_date or datetime.max.date()))
    chosen = active_slots[0]

    trek.available_slots = chosen.slot_name
    trek.assigned_staff = chosen.assigned_staff
    trek.status = chosen.status
    trek.start_date = chosen.start_date
    trek.end_date = chosen.end_date

def apply_search(query, search_query,*columns):
    if not search_query:
        return query
    like = f"%{search_query}%"
    return query.filter(or_(*[col.ilike(like) for col in columns]))

@app.route('/treks')
def list_treks():
    cache_key = 'treks:all'
    cached = get_cached(cache_key)
    if cached:
        return jsonify(cached)

    treks = Trek.query.filter_by(is_visible=True).all()
    data = [{
        'trek_id':t.trek_id,
        'Trek_name':t.Trek_name,
        'location':t.location,
        'status':t.status,
    } for t in treks]

    set_cached(cache_key, data, ttl_seconds=300)
    return jsonify(data)

@app.route('/export_bookings', methods=['POST'])
@login_required
def export_bookings():
    task = export_booking_hist_csv.delay(current_user.id)
    return  jsonify({'task_id': task.id}), 202

@app.route('/export_status/<task_id>')
@login_required
def export_status(task_id):
    task = export_booking_hist_csv.AsyncResult(task_id)

    if task.state == 'PENDING':
        return jsonify({'state':'PENDING'})
    elif task.state == 'SUCCESS':
        return jsonify({'state':'SUCCESS', 'filename': task.result['filename']})
    elif task.state == 'FAILURE':
        return jsonify({'state':'FAILURE', 'error': str(task.info)})
    else:
        return jsonify({'state': task.state})

@app.route('/download_export/<filename>')
@login_required
def download_export(filename):
    return send_from_directory(EXPORT_FOLDER, filename, as_attachment=True)

@app.route('/')
def home():
    return render_template("home.html")

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json(silent=True)
    email = data.get('email')
    password = data.get('pwd')
    User_Staff = UnifiedUser.query.filter_by(email=email).first()

    if User_Staff and User_Staff.check_password(password):
        if User_Staff.role == "staff" and User_Staff.status != "Active":
            return jsonify({"error": "Staff account not active"}), 403
        login_user(User_Staff)
        if User_Staff.role == "admin":
            redirect_url = "/admin_dash_tnt"
        elif User_Staff.role == "staff":
            redirect_url = f"/staff_dash/{User_Staff.id}"
        else:
            redirect_url = f"/user_dash?id={User_Staff.id}"
        return jsonify({"success": True, "redirect": redirect_url})
    else:
        return jsonify({"error": "Invalid email or password"}), 401

@app.route("/login")
def login_page():
    return render_template("index.html", page="login", user_id=None)

@app.route("/api/payment_page", methods=["POST"])
def api_payment_page():
    data = request.get_json()
    trek_id      = data.get("trek_id")
    user_id      = data.get("user_id")
    slot         = data.get("slot")
    booking_date = data.get("booking_date")

    redirect_url = f"/user_dash?id={user_id}"

    return jsonify({"success": True, "redirect": redirect_url})

@app.route("/register_admin")
@login_required
@role_required("admin")
def register_admin_page():
    return render_template("index.html", page="register_admin", user_id=current_user.id)


@app.route("/api/admin/register_staff", methods=["POST"])
@login_required
@role_required("admin")
def api_register_staff():
    data = request.get_json(silent=True) or {}
    sname = data.get("username")
    email = data.get("email")
    pno = data.get("pno")
    pwd = data.get("pwd")

    sf_name = Staff.query.filter_by(username=sname).first()
    s_email = Staff.query.filter_by(email=email).first()
    if sf_name or s_email:
        return jsonify({"error": "already_exist"}), 409

    new_staff = Staff(username=sname, email=email, phone=pno,
                       assigned_treks="", status="Active", is_visible=True)
    new_staff.set_password(pwd)
    db.session.add(new_staff)
    db.session.commit()
    return jsonify({"success": True, "redirect": "/admin_dash_uas"}), 201

@app.route("/api/register", methods=["POST"])
def api_register():
    data=request.get_json()
    sname = data.get("username")
    email = data.get("email")
    password = data.get("pwd")
    phone = int(data.get("pno")) if data.get("pno") else None    

    user_name = User.query.filter_by(username=sname).first()
    user_email = User.query.filter_by(email=email).first()
    if user_name or user_email:
        return jsonify({"error": "already_exist"}), 409
    
    new_user = User(username=sname, email=email, phone=phone, status="Active", is_visible=True)
    new_user.set_password(password)
    db.session.add(new_user)

    try:
        db.session.commit()
        return jsonify({"success": True, "redirect": "/login"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/register')
def register():
    return render_template("index.html", page="register" )

@app.route("/api/admin/dashboard")      
@login_required
@role_required("admin")
def admin_dashboard_api():                
    db.session.expire_all()
    search_query = request.args.get('search', '').strip()

    # 2. one query: search AND visibility together
    all_trek = apply_search(
        Trek.query.filter_by(is_visible=True),
        search_query,
        Trek.trek_id, Trek.Trek_name, Trek.location, Trek.difficulty, Trek.duration,
        cast(Trek.start_date, String), cast(Trek.end_date, String),
        Trek.available_slots, Trek.assigned_staff, Trek.status, Trek.extra_activities
    ).all()

    staff_lookup = {str(s.id): s.username for s in Staff.query.all()}

    total_treks = Trek.query.filter_by(is_visible=True).count()
    total_u = User.query.filter_by(role="user").count()
    total_s = Staff.query.filter_by(is_visible=True).count()
    total_bookings = Booking.query.filter_by(is_visible=True).count()

    slot_availability = {}
    for slot_name in ['Slot 1', 'Slot 2', 'Slot 3']:
        available_staff = db.session.query(Staff).join(
            StaffAvailability, StaffAvailability.staff_id == Staff.id
        ).filter(
            StaffAvailability.slot_name == slot_name,
            StaffAvailability.is_available == 1
        ).all()
        # 4. serialize to plain dicts
        slot_availability[slot_name] = [
            {"id": s.id, "username": s.username} for s in available_staff
        ]

    # 3. serialize treks + nested slots
    def serialize_slot(slot):
        return {
            "slot_id": slot.slot_id,
            "slot_name": slot.slot_name,
            "start_date": slot.start_date.isoformat() if slot.start_date else None,
            "end_date": slot.end_date.isoformat() if slot.end_date else None,
            "assigned_staff": slot.assigned_staff,
            "status": slot.status,
            "max_participants": slot.max_participants,
            "is_visible": slot.is_visible,
        }

    def serialize_trek(trek):
        return {
            "trek_id": trek.trek_id,
            "Trek_name": trek.Trek_name,
            "location": trek.location,
            "difficulty": trek.difficulty,
            "duration": trek.duration,
            "extra_activities": trek.extra_activities,
            "is_visible": trek.is_visible,
            "details": {"details": trek.details.details} if trek.details else None,
            "slots": [serialize_slot(s) for s in trek.slots],  # confirm relationship name below
        }

    treks_json = [serialize_trek(t) for t in all_trek]

    # 5. flashes, popped from session and formatted for the frontend
    flash_messages = [
        {"category": category, "text": text}
        for category, text in get_flashed_messages(with_categories=True)
    ]

    return jsonify(
        treks=treks_json,
        staff_lookup=staff_lookup,
        total_treks=total_treks,
        total_u=total_u,
        total_s=total_s,
        total_bookings=total_bookings,
        slot_availability=slot_availability,
        flash_messages=flash_messages,
    )

@app.route("/admin_dash_tnt")
@login_required
@role_required("admin")
def admin_dash_page():
    return render_template("index.html", page="admin_dash_tnt", user_id=current_user.id)
    
@app.route("/payment_page")
@login_required
def payment_p():
    return render_template("index.html", page="payment", user_id=request.args.get("user_id"))

@app.route("/user_dash")
@login_required
def user_dash_page():
    return render_template("index.html", page="dash", user_id=request.args.get("id"))

@app.route("/api/user_dash")
@login_required
@role_required("user")
def api_userdash():
    uid = request.args.get("id")
    search_query = request.args.get("search", "").strip()

    this_user = User.query.filter_by(id=uid).first()
    if not this_user:
        return jsonify({"error": "User not found"}), 404

    query = (
        TrekSlot.query
        .join(Trek, TrekSlot.trek_id == Trek.trek_id)
        .filter(
            TrekSlot.status == "Open",
            TrekSlot.is_visible == True
        )
    )

    if search_query:
        query = apply_search(query, search_query, Trek.Trek_name, Trek.location, Trek.difficulty, Trek.duration)

    all_slots = query.all()

    slot_data = [{
        "trek_id": ts.trek_id,
        "trek_name": ts.trek.Trek_name,
        "difficulty": ts.trek.difficulty,
        "location": ts.trek.location,
        "duration": ts.trek.duration,
        "start_date": ts.start_date.strftime('%Y-%m-%d') if ts.start_date else None,
        "end_date": ts.end_date.strftime('%Y-%m-%d') if ts.end_date else None,
        "status": ts.status,
        "slot_name": ts.slot_name,
        "slot_id": ts.slot_id
    } for ts in all_slots]

    return jsonify(slot_data)

@app.route("/admin_dash_uas")
@login_required
@role_required("admin")
def admin_dash_uas_page():
    return render_template("index.html", page="admin_dash_uas", user_id=current_user.id)

@app.route("/api/admin/uas")
@login_required
@role_required("admin")
def api_admin_uas():
    db.session.expire_all()
    search_query = request.args.get('search', '').strip()

    all_staff = apply_search(
        Staff.query.filter_by(is_visible=True), search_query,
        Staff.id, Staff.username, Staff.email, Staff.phone, Staff.assigned_treks, Staff.status
    ).all()
    all_users = apply_search(
        User.query.filter_by(role="user"), search_query,
        User.id, User.username, User.email, User.phone
    ).all()

    total_treks = Trek.query.filter_by(is_visible=True).count()
    total_u = User.query.filter_by(role="user").count()
    total_s = Staff.query.filter_by(is_visible=True).count()
    total_bookings = Booking.query.filter_by(is_visible=True).count()

    staff_json = [{
        "id": s.id, "username": s.username, "email": s.email,
        "phone": s.phone, "assigned_treks": s.assigned_treks, "status": s.status
    } for s in all_staff]

    users_json = [{
        "id": u.id, "username": u.username, "email": u.email,
        "phone": u.phone, "status": u.status
    } for u in all_users]

    return jsonify(
        all_staff=staff_json,
        all_users=users_json,
        total_treks=total_treks,
        total_u=total_u,
        total_s=total_s,
        total_bookings=total_bookings
    )

@app.route("/whoami")
@login_required
def whoami():
    return {"id": current_user.id, "role": current_user.role, "type": type(current_user).__name__}



@app.route("/admin_dash_bookedt")
@login_required
@role_required("admin")
def admin_bookedt():
    db.session.expire_all()
    db.session.commit()
    search_query = request.args.get("search","").strip()
    all_bookings = apply_search(Booking.query.filter_by(is_visible=True), search_query, Booking.bid, Booking.user_id, Booking.trek_id, Booking.booking_status, Booking.Payment_status, Booking.booking_date)    
    total_treks = Trek.query.filter_by(is_visible=True).count()
    total_u = User.query.filter_by(role="user").count()
    total_s = Staff.query.filter_by(is_visible=True).count()
    total_bookings = Booking.query.filter_by(is_visible=True).count()
    return render_template("index.html", page="admin_dash_bookedt", user_id=current_user.id)

@app.route("/api/admin/staff/<string:staff_id>/status", methods=['POST'])
@login_required
@role_required('admin')
def api_update_staff_status(staff_id):
    staff = Staff.query.get(staff_id)
    if not staff:
        return jsonify({"error": "not_found"}), 404
    data = request.get_json(silent=True) or {}
    staff.status = data.get('bstatus')
    db.session.commit()
    return jsonify({"success": True})

@app.route("/api/admin/booking/<string:bid>/status", methods=["POST"])
@login_required
@role_required("admin")
def api_update_booking_status(bid):
    booking = Booking.query.get(bid)
    if not booking:
        return jsonify({"error": "not_found"}), 404

    data = request.get_json(silent=True) or {}
    new_status = data.get("actions")
    new_payment = data.get("actionp")

    if new_status is not None:
        booking.booking_status = new_status
    if new_payment is not None:
        booking.Payment_status = new_payment

    db.session.commit()
    return jsonify({"success": True})

@app.route("/api/admin/bookings")
@login_required
@role_required("admin")
def api_admin_bookings():
    db.session.expire_all()
    search_query = request.args.get("search", "").strip()

    all_bookings = apply_search(
        Booking.query.filter_by(is_visible=True), search_query,
        Booking.bid, Booking.user_id, Booking.trek_id,
        Booking.booking_status, Booking.Payment_status,
        cast(Booking.booking_date, String)
    ).all()

    total_treks = Trek.query.filter_by(is_visible=True).count()
    total_u = User.query.filter_by(role="user").count()
    total_s = Staff.query.filter_by(is_visible=True).count()
    total_bookings = Booking.query.filter_by(is_visible=True).count()

    def serialize_booking(b):
        trek = Trek.query.filter_by(trek_id=b.trek_id).first()
        user = User.query.filter_by(id=b.user_id).first()
        return {
            "bid": b.bid,
            "user_id": b.user_id,
            "username": user.username if user else None,
            "trek_id": b.trek_id,
            "trek_name": trek.Trek_name if trek else None,
            "slot": b.slot,
            "booking_date": b.booking_date.strftime('%Y-%m-%d') if b.booking_date else None,
            "booking_status": b.booking_status,
            "payment_status": b.Payment_status,
        }

    return jsonify(
        all_bookings=[serialize_booking(b) for b in all_bookings],
        total_treks=total_treks,
        total_u=total_u,
        total_s=total_s,
        total_bookings=total_bookings,
    )

@app.route("/user_approved_treks/<string:uid>")
@login_required
def approved_treks_page(uid):
    return render_template("index.html", page="approved", user_id=uid)

@app.route("/update_user/<string:sid>")
@login_required
def update_user(sid):
    return render_template("index.html", page="user_profile", user_id=sid)  

@app.route("/update/<string:p_id>")
@login_required
def update_staff_page(p_id):
    return render_template("index.html", page="staff_update", user_id=p_id)

@app.route("/api/user/<string:sid>/profile", methods=["GET", "POST"])
@login_required
def api_update_user_profile(sid):
    profile_u = User.query.filter_by(id=sid).first()
    if not profile_u:
        return jsonify({"error": "not_found"}), 404
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        profile_u.email = data.get("email")
        profile_u.phone = int(data.get("phone")) if data.get("phone") else None
        db.session.commit()
        return jsonify({"success": True})
    return jsonify({"id": profile_u.id, "username": profile_u.username, "email": profile_u.email, "phone": profile_u.phone})

@app.route("/api/staff/<string:p_id>/profile", methods=["GET", "POST"])
@login_required
def api_update_staff_profile(p_id):
    profile = Staff.query.filter_by(id=p_id).first()
    if not profile:
        return jsonify({"error": "not_found"}), 404
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        profile.email = data.get("email")
        profile.phone = int(data.get("phone")) if data.get("phone") else None
        db.session.commit()
        return jsonify({"success": True})
    return jsonify({"id": profile.id, "username": profile.username, "email": profile.email, "phone": profile.phone})

@app.route("/update_trek/<string:t_id>")
@login_required
@role_required("admin")
def update_trek_page(t_id):
    return render_template("index.html", page="update_trek", user_id=current_user.id)


@app.route("/api/admin/trek/<string:t_id>/details", methods=["GET", "POST"])
@login_required
@role_required("admin")
def api_update_trek_details(t_id):
    trek = Trek.query.filter_by(trek_id=t_id).first()
    if not trek:
        return jsonify({"error": "not_found"}), 404

    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        trek.Trek_name = data.get("name")
        trek.difficulty = data.get("dif")
        trek.location = data.get("loc")
        trek.duration = data.get("dur_trek")
        trek.extra_activities = data.get("ea_trek")
        details_text = data.get("dtrek")

        if trek.details is None:
            trek.details = Details(details=details_text, trek=trek)
        else:
            trek.details.details = details_text

        db.session.commit()
        invalidate_cached('treks:all')
        invalidate_cached(f'trek:{t_id}')
        return jsonify({"success": True})

    return jsonify({
        "trek_id": trek.trek_id,
        "name": trek.Trek_name,
        "loc": trek.location,
        "dif": trek.difficulty,
        "dur_trek": trek.duration,
        "ea_trek": trek.extra_activities,
        "dtrek": trek.details.details if trek.details else "",
    })

@app.route("/create_trek")
@login_required
@role_required("admin")
def create_trek_page():
    return render_template("index.html", page="create_trek", user_id=current_user.id)


@app.route("/api/admin/trek/create", methods=["POST"])
@login_required
@role_required("admin")
def api_create_trek():
    data = request.get_json(silent=True) 
    trek_id = data.get("trek_id")
    tname = data.get("name")
    tloc = data.get("loc")
    diff = data.get("dif")
    dur = data.get("dur_trek")
    dtrek = data.get("dtrek")
    ea_trek = data.get("ea_trek")
    status_t = data.get("sdate")

    at = Trek.query.filter_by(Trek_name=tname).first()
    ti = Trek.query.filter_by(trek_id=trek_id).first()
    if at or ti:
        return jsonify({"error": "already_exist"}), 409

    new_trek = Trek(
        trek_id=trek_id, location=tloc, Trek_name=tname, difficulty=diff,
        duration=dur, status=status_t, extra_activities=ea_trek
    )
    new_details = Details(trek_id=trek_id, details=dtrek)
    db.session.add(new_trek)
    db.session.add(new_details)
    db.session.commit()

    invalidate_cached('treks:all')
    invalidate_cached(f'trek:{trek_id}')

    return jsonify({"success": True, "redirect": "/admin_dash_tnt"}), 201

@app.route("/api/admin/trek/<string:trek_id>/remove", methods=["POST"])
@login_required
@role_required("admin")
def api_remove_trek(trek_id):
    trek = Trek.query.get(trek_id)
    if not trek:
        return jsonify({"error": "not_found"}), 404
    trek.is_visible = False
    db.session.commit()
    invalidate_cached('treks:all')
    invalidate_cached(f'trek:{trek_id}')
    return jsonify({"success": True})


@app.route("/api/admin/slot/<int:slot_id>/remove", methods=["POST"])
@login_required
@role_required("admin")
def api_remove_slot(slot_id):
    slot = TrekSlot.query.get(slot_id)
    if not slot:
        return jsonify({"error": "not_found"}), 404
    slot.is_visible = False
    db.session.flush()
    sync_trek_summary(slot.trek)
    db.session.commit()
    invalidate_cached('treks:all')
    invalidate_cached(f'trek:{slot.trek_id}')
    return jsonify({"success": True})

@app.route("/api/admin/trek/<string:trek_id>/update_info", methods=["POST"])
@login_required
@role_required("admin")
def api_update_trek_info(trek_id):
    db.session.expire_all()
    trek = Trek.query.get(trek_id)
    if not trek:
        return jsonify({"error": "not_found"}), 404

    data = request.get_json(silent=True) or {}
    slot_name = data.get('availability')
    assigned_staff_ids = (data.get('assigned_staff') or '').split(',') if data.get('assigned_staff') else []
    assigned_staff = data.get('assigned_staff', '')
    status = data.get('status', 'Pending')
    max_participants = int(data.get('max_participants', 30))

    start_date_str = data.get('start_date')
    end_date_str = data.get('end_date')
    start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else None
    end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str else None

    invalid_staff = []
    for staff_id in assigned_staff_ids:
        staff_id = staff_id.strip()
        if not staff_id:
            continue
        availability = StaffAvailability.query.filter_by(staff_id=staff_id, slot_name=slot_name, is_available=True).first()
        if not availability:
            staff = Staff.query.get(staff_id)
            invalid_staff.append(staff.username if staff else staff_id)
    if invalid_staff:
        return jsonify({"error": f"Cannot assign: {', '.join(invalid_staff)} - not available for {slot_name}"}), 400

    try:
        existing = TrekSlot.query.filter_by(trek_id=trek_id, slot_name=slot_name, start_date=start_date, end_date=end_date, is_visible=True).first()
        if existing:
            existing.assigned_staff = assigned_staff
            existing.status = status
        else:
            new_slot = TrekSlot(trek_id=trek_id, slot_name=slot_name, start_date=start_date, end_date=end_date,
                                 assigned_staff=assigned_staff, status=status, max_participants=max_participants)
            db.session.add(new_slot)

        db.session.flush()
        sync_trek_summary(trek)
        db.session.commit()
        invalidate_cached('treks:all')
        invalidate_cached(f'trek:{trek_id}')
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

    return jsonify({"success": True})
        
@app.route("/api/admin/trek_participants/<string:trek_id>")
@login_required
@role_required("admin","staff")
def api_trek_participants(trek_id):
    slot_name = request.args.get("slot", "").strip()
    this_trek = Trek.query.filter_by(trek_id=trek_id).first()
    if not this_trek:
        return jsonify({"error": "not_found"}), 404

    this_slot = TrekSlot.query.filter_by(trek_id=trek_id, slot_name=slot_name, is_visible=True).first()
    bookings = Booking.query.filter_by(trek_id=trek_id, slot=slot_name).all()
    user_ids = [b.user_id for b in bookings]
    users = {u.id: u for u in User.query.filter(User.id.in_(user_ids)).all()}

    assigned_staff = []
    if this_slot and this_slot.assigned_staff:
        staff_ids = [s.strip() for s in this_slot.assigned_staff.split(',')]
        assigned_staff = Staff.query.filter(Staff.id.in_(staff_ids)).all()

    return jsonify(
        trek_name=this_trek.Trek_name,
        slot_name=this_slot.slot_name if this_slot else slot_name,
        start_date=this_slot.start_date.strftime('%Y-%m-%d') if this_slot and this_slot.start_date else None,
        end_date=this_slot.end_date.strftime('%Y-%m-%d') if this_slot and this_slot.end_date else None,
        assigned_staff=[{"username": s.username, "phone": s.phone, "email": s.email} for s in assigned_staff],
        bookings=[{
            "user_id": b.user_id,
            "username": users[b.user_id].username if b.user_id in users else "Unknown",
            "phone": users[b.user_id].phone if b.user_id in users else None,
            "email": users[b.user_id].email if b.user_id in users else None,
        } for b in bookings],
    )

@app.route("/api/admin/remove_participant/<string:trek_id>/<string:user_id>", methods=["POST"])
@login_required
@role_required("admin")
def api_remove_participant(trek_id, user_id):
    data = request.get_json(silent=True) or {}
    slot_name = (data.get("slot") or "").strip()
    booking = Booking.query.filter_by(trek_id=trek_id, user_id=user_id, slot=slot_name).first()
    if not booking:
        return jsonify({"error": "not_found"}), 404
    db.session.delete(booking)
    db.session.commit()
    return jsonify({"success": True})

@app.route("/admin_start_trek", methods=['GET'])
def start_trek_ad():
    all_trekslot=TrekSlot.query.filter_by(status="Started").all()
    all_treks=Trek.query.filter_by(status="Started").all()
    all_booking=Booking.query.filter_by(is_visible=True).all()
    all_staff=Staff.query.filter_by().all()
    all_user=User.query.all()
    slot_availability = {}
    for slot_name in ['Slot 1', 'Slot 2', 'Slot 3']:
        available_staff = db.session.query(Staff).join(
            StaffAvailability,
            StaffAvailability.staff_id == Staff.id
        ).filter(
            StaffAvailability.slot_name == slot_name,
            StaffAvailability.is_available == 1  
        ).all()
        slot_availability[slot_name] = available_staff
        
    return render_template('index.html',all_trekslot=all_trekslot, all_treks=all_treks,all_booking=all_booking,all_staff=all_staff,all_user=all_user,slot_availability=slot_availability)

@app.route("/view_completed_treks")
@login_required
@role_required("admin")
def view_completed_treks_page():
    return render_template("index.html", page="view_completed", user_id=current_user.id)


@app.route("/api/admin/completed_treks")
@login_required
@role_required("admin")
def api_view_completed_treks():
    db.session.expire_all()
    completed_slots = TrekSlot.query.filter(
        or_(TrekSlot.status.ilike("completed"), TrekSlot.status.ilike("closed"))
    ).all()

    def serialize(slot):
        trek = Trek.query.get(slot.trek_id)
        matched = [c.status for c in (trek.comcan if trek else []) if c.start_date == slot.start_date]
        return {
            "trek_id": slot.trek_id,
            "trek_name": trek.Trek_name if trek else None,
            "location": trek.location if trek else None,
            "duration": trek.duration if trek else None,
            "start_date": slot.start_date.strftime('%Y-%m-%d') if slot.start_date else None,
            "end_date": slot.end_date.strftime('%Y-%m-%d') if slot.end_date else None,
            "slot_name": slot.slot_name,
            "comcan_status": matched,
        }

    return jsonify([serialize(s) for s in completed_slots])


@app.route("/api/admin/add_comcan_details", methods=["POST"])
@login_required
@role_required("admin")
def api_add_comcan_details():
    data = request.get_json(silent=True) or {}
    trek_id_input = (data.get('trek_id') or '').strip()
    raw_details = (data.get('details') or '').strip()
    ref_start_date_str = (data.get('ref_start_date') or '').strip()

    if not trek_id_input:
        return jsonify({"error": "trek_id required"}), 400

    try:
        selected_trek = Trek.query.get(trek_id_input) or Trek.query.filter_by(Trek_name=trek_id_input).first()
        if not selected_trek:
            return jsonify({"error": "not_found"}), 404

        if not raw_details:
            raw_details = "Version Record Entry"
        unique_token = str(uuid.uuid4())[:6]
        forced_primary_key = f"{selected_trek.trek_id}_rec_{unique_token}"
        final_status_string = f"{raw_details} __(v-{unique_token})"
        ref_start_date = datetime.strptime(ref_start_date_str, "%Y-%m-%d").date() if ref_start_date_str else None

        new_history_row = Comcan(
            c_id=forced_primary_key, trek_id=selected_trek.trek_id, status=final_status_string,
            C_trek_name=selected_trek.Trek_name, user_id=selected_trek.user_id, location=selected_trek.location,
            difficulty=selected_trek.difficulty, duration=selected_trek.duration,
            available_slots=selected_trek.available_slots, assigned_staff=selected_trek.assigned_staff,
            start_date=ref_start_date, end_date=selected_trek.end_date,
            extra_activities=selected_trek.extra_activities, is_visible=1
        )
        db.session.add(new_history_row)
        db.session.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@app.route("/staff_dash/<string:sid>")
@login_required
@role_required("staff")
def staff_dash_page(sid):
    return render_template("index.html", page="staff_dash", user_id=sid)


@app.route("/api/staff_dash/<string:sid>")
@login_required
@role_required("staff")
def api_staff_dash(sid):
    this_stf = Staff.query.filter_by(id=sid).first()
    if not this_stf:
        return jsonify({"error": "Staff not found"}), 404

    all_slots = TrekSlot.query.filter_by(is_visible=True).all()
    assigned_slots = [
        s for s in all_slots
        if s.assigned_staff and sid in [x.strip() for x in s.assigned_staff.split(',')]
    ]

    ongoing_treks, completed_slots = [], []
    for slot in assigned_slots:
        trek = Trek.query.get(slot.trek_id)
        if not trek:
            continue
        participant_count = Booking.query.filter_by(trek_id=slot.trek_id, slot=slot.slot_name, is_visible=True).count()
        entry = {
            "trek_id": slot.trek_id, "trek_name": trek.Trek_name,
            "slot_name": slot.slot_name, "slot_id": slot.slot_id,
            "start_date": slot.start_date.strftime('%Y-%m-%d') if slot.start_date else None,
            "end_date": slot.end_date.strftime('%Y-%m-%d') if slot.end_date else None,
            "status": slot.status, "participant_count": participant_count,
        }
        (completed_slots if slot.status in ("Completed", "Closed") else ongoing_treks).append(entry)

    my_availability = {a.slot_name: bool(a.is_available) for a in StaffAvailability.query.filter_by(staff_id=sid).all()}

    return jsonify(
        this_stf={"id": this_stf.id, "username": this_stf.username, "email": this_stf.email, "phone": this_stf.phone},
        ongoing_treks=ongoing_treks, completed_slots=completed_slots,
        my_availability=my_availability, slot_names=['Slot 1', 'Slot 2', 'Slot 3'],
    )
    

@app.route("/api/staff/trek_status/<trek_id>/<stf_id>", methods=['POST'])
@login_required
def api_update_trek_status(trek_id, stf_id):
    data = request.get_json(silent=True) or {}
    new_status = data.get('status_sc')
    slot_id = data.get('slot_id')

    if slot_id:
        assigned_slot = TrekSlot.query.filter_by(slot_id=slot_id, trek_id=trek_id, is_visible=True).first()
    else:
        all_slots = TrekSlot.query.filter_by(trek_id=trek_id, is_visible=True).all()
        assigned_slot = next((s for s in all_slots if s.assigned_staff and stf_id in [x.strip() for x in s.assigned_staff.split(',')]), None)

    if assigned_slot:
        assigned_slot.status = new_status
        assigned_slot.updated_by = stf_id
        sync_trek_summary(assigned_slot.trek)

    trek = Trek.query.get(trek_id)
    if trek:
        all_slots = TrekSlot.query.filter_by(trek_id=trek_id, is_visible=True).all()
        all_statuses = set(s.status for s in all_slots)
        if len(all_statuses) == 1:
            trek.status = all_statuses.pop()

    db.session.commit()
    invalidate_cached('treks:all')
    invalidate_cached(f'trek:{trek_id}')
    return jsonify({"success": True})

@app.route("/remove_trek_slot/<int:slot_id>", methods=['POST'])
def remove_trek_slot(slot_id):
    slot=TrekSlot.query.get(slot_id)
    if slot:
        slot.is_visible=False
        db.session.flush()
        sync_trek_summary(slot.trek)
        db.session.commit()

        invalidate_cached('treks:all')
        invalidate_cached(f'trek:{slot.trek_id}')
    return redirect("/admin_dash_tnt")

@app.route("/user_book")
@login_required
def user_book_page():
    return render_template("index.html", page="booked", user_id=request.args.get("id"))

@app.route("/api/user_book")
@login_required
def api_userbook():
    uid = request.args.get("id")
    this_user = User.query.filter_by(id=uid).first()
    if not this_user:
        return jsonify({"error": "User not found"}), 404

    this_booking = Booking.query.filter_by(user_id=uid).all()

    booking_data = [{
        "trek_id": b.trek_id,
        "trek_name": b.trek.Trek_name if b.trek else None,
        "booking_date": b.booking_date.strftime('%Y-%m-%d') if b.booking_date else None,
        "booking_status": b.booking_status,
        "payment_status": b.Payment_status
    } for b in this_booking]

    return jsonify(booking_data)

@app.route("/user_completed")
@login_required
def user_completed_page():
    return render_template("index.html", page="completed", user_id=request.args.get("id"))


@app.route("/view_user_his/<string:trekid>")
@login_required
def view_user_his_page(trekid):
    return render_template("index.html", page="user_view_history", user_id=request.args.get("uid"))


@app.route("/api/user_view_history/<string:trekid>")
@login_required
def api_view_user_his(trekid):
    db.session.expire_all()
    this_trek = Trek.query.filter_by(trek_id=trekid).first()
    if not this_trek:
        return jsonify({"error": "not_found"}), 404

    det = Details.query.filter_by(trek_id=trekid).all()
    com = this_trek.comcan[0] if this_trek.comcan else None

    completed_slots = TrekSlot.query.filter(
        TrekSlot.trek_id == trekid,
        or_(TrekSlot.status.ilike("completed"), TrekSlot.status.ilike("closed"))
    ).all()

    def serialize(slot):
        return {
            "trek_id": slot.trek_id,
            "trek_name": this_trek.Trek_name,
            "location": this_trek.location,
            "duration": this_trek.duration,
            "start_date": slot.start_date.strftime('%Y-%m-%d') if slot.start_date else None,
            "end_date": slot.end_date.strftime('%Y-%m-%d') if slot.end_date else None,
            "status": slot.status.strip("'") if slot.status else None,
            "details": [d.details for d in det],
            "comcan_status": com.status if com else None,
        }

    return jsonify([serialize(s) for s in completed_slots])


@app.route("/api/user_completed/<int:user_id>")
@login_required
def api_user_completed(user_id):
    completedbookings = (
        db.session.query(Booking, Trek, TrekSlot)
        .join(Trek, Booking.trek_id == Trek.trek_id)
        .join(TrekSlot, (TrekSlot.trek_id == Booking.trek_id) & (TrekSlot.slot_name == Booking.slot))
        .filter(Booking.user_id == user_id, TrekSlot.status == "Completed")
        .all()
    )
    result = [
        {
            "booking": {"booking_date": str(booking.booking_date)},
            "trek": {"trek_id": trek.trek_id, "Trek_name": trek.Trek_name, "location": trek.location},
            "slot": {"start_date": str(slot.start_date), "end_date": str(slot.end_date), "status": slot.status}
        }
        for booking, trek, slot in completedbookings
    ]
    return jsonify(result)

@app.route("/api/user_approved_treks/<string:uid>")
@login_required
def api_approved_treks(uid):
    db.session.expire_all()

    paid_book = Booking.query.filter_by(Payment_status="paid", user_id=uid).all()
    trek_data = []

    for book in paid_book:
        trek = Trek.query.filter_by(trek_id=book.trek_id).first()
        staff = Staff.query.filter_by(id=trek.assigned_staff).first() if trek else None

        trek_data.append({
            "trek": {
                "trek_id": trek.trek_id,
                "Trek_name": trek.Trek_name,
                "start_date": trek.start_date.strftime('%Y-%m-%d') if trek.start_date else None,
                "end_date": trek.end_date.strftime('%Y-%m-%d') if trek.end_date else None,
            } if trek else None,
            "bookings": {
                "slot": book.slot
            },
            "staff": {
                "username": staff.username,
                "phone": staff.phone
            } if staff else None
        })

    return jsonify(trek_data)

@app.route("/debug_completed/<string:trekid>")
def debug_completed(trekid):
    slots = TrekSlot.query.filter(TrekSlot.trek_id == trekid).all()
    result = []
    for s in slots:
        result.append({
            "slot_id": s.slot_id,
            "status_raw": repr(s.status),
            "matches_completed": s.status.strip().strip("'").lower() == "completed",
            "matches_closed": s.status.strip().strip("'").lower() == "closed",
        })
    return {"slots": result}

@app.route("/fix_slot_status")
def fix_slot_status():
    slots = TrekSlot.query.all()
    for slot in slots:
        if slot.status:
            slot.status = slot.status.strip().strip("'")
    db.session.commit()
    return "Fixed!"

@app.route("/debug_user")
def debug_user():
    users = User.query.all()
    return {"users": [{"id": u.id, "role": u.role} for u in users]}

from urllib.parse import unquote


@app.route('/api/staff/availability/<staff_id>/<slot_name>', methods=['POST'])
@login_required
def api_set_availability(staff_id, slot_name):
    slot_name = unquote(slot_name).strip().strip("'\"")
    data = request.get_json(silent=True) or {}
    is_avail = bool(data.get('is_available'))

    existing = StaffAvailability.query.filter_by(staff_id=staff_id, slot_name=slot_name).first()
    if existing:
        existing.is_available = is_avail
    else:
        db.session.add(StaffAvailability(staff_id=staff_id, slot_name=slot_name, is_available=is_avail))
    db.session.commit()
    return jsonify({"success": True})

@app.route('/debug_availability/<staff_id>')
def debug_availability(staff_id):
    records = StaffAvailability.query.filter_by(staff_id=staff_id).all()
    return {
        "records": [
            {
                "slot_name": a.slot_name,
                "slot_name_repr": repr(a.slot_name),
                "is_available": a.is_available,
                "is_available_type": str(role(a.is_available)),
                "is_available_repr": repr(a.is_available)
            }
            for a in records
        ]
    }

@app.route('/fix_slot_names')
def fix_slot_names():
    with db.engine.connect() as conn:
        conn.execute(db.text("UPDATE staff_availability SET slot_name = REPLACE(REPLACE(slot_name, \"'\", ''), '\"', '')"))
        conn.commit()
    return "Fixed! Now check /debug_availability/<id>"

@app.route("/trek_participants/<string:trek_id>")
@login_required
@role_required("admin", "staff")
def trek_participants_page(trek_id):
    return render_template("index.html", page="trek_participants", user_id=current_user.id)

@app.route("/book_trek_action", methods=["POST"])
@login_required
def book_trek_action():
    data = request.get_json()
    user_id      = data.get("user_id")
    trek_id      = data.get("trek_id")
    booking_date = data.get("booking_date")
    slot         = data.get("slot")

    try:
        # lock the slot row so concurrent requests serialize here
        trek_slot = TrekSlot.query.filter_by(
            trek_id=trek_id, slot_name=slot
        ).with_for_update().first()

        if trek_slot is None:
            return jsonify({"error": "Slot not found"}), 404

        existing_booking = Booking.query.filter_by(
            user_id=user_id, trek_id=trek_id, slot=slot, is_visible=True
        ).first()
        if existing_booking:
            db.session.rollback()
            return jsonify({"error": "already_booked", "trek_id": trek_id, "slot": slot})

        current_count = Booking.query.filter_by(
            trek_id=trek_id, slot=slot, is_visible=True
        ).count()

        if current_count >= trek_slot.max_participants:
            db.session.rollback()
            return jsonify({"error": "booking_full", "trek_id": trek_id, "slot": slot})

        new_booking = Booking(
            user_id=user_id, trek_id=trek_id, comcan_id=None,
            booking_status="Booked", booking_date=date.fromisoformat(booking_date),
            slot=slot, Payment_status="unpaid", is_visible=True,
        )
        db.session.add(new_booking)
        db.session.commit()
        return jsonify({"message": "success", "user_id": user_id})

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@app.route("/detail_trek/<string:tid>")
def detail_trek_page(tid):
    return render_template("index.html", page="admin_trek_details", user_id=None)


@app.route("/api/trek/<string:tid>/detail")
def api_detail_trek(tid):
    cache_key = f'trek:{tid}'
    cached = get_cached(cache_key)
    if cached:
        return jsonify(cached)
    d = Details.query.filter_by(trek_id=tid).first()
    if not d:
        return jsonify({"error": "not_found"}), 404
    detail = {'trek_id': d.trek_id, 'details': d.details}
    set_cached(cache_key, detail, ttl_seconds=300)
    return jsonify(detail)
