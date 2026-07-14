import uuid
import re
from urllib.parse import unquote
from markupsafe import Markup, escape
from datetime import datetime, date
from sqlalchemy import or_, cast, String
from flask import render_template, redirect, request, make_response, flash, session, abort, jsonify, send_from_directory
from flask_login import LoginManager, login_user, login_required, current_user
from functools import wraps
from flask import current_app as app
from .models import *
from application.reminder import get_cached, set_cached, invalidate_cached
from application.tasks import export_booking_hist_csv, EXPORT_FOLDER

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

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

@app.template_filter('highlight')
def highlight(text, search_query):
    if text is None:
        return ''
    text_str=str(text)
    if not search_query:
        return escape(text_str)
    pattern=re.compile(f'({re.escape(search_query)})', re.IGNORECASE)
    parts=pattern.split(text_str)

    result=''
    for i, part in enumerate(parts):
        if i%2==1:
            result += f'<mark>{escape(part)}</mark>'
        else:
            result += str(escape(part))
    return Markup(result)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('pwd')
        User_Staff = UnifiedUser.query.filter_by(email=email).first()
        
        if User_Staff and User_Staff.check_password(password):
            if User_Staff.role == "staff" and User_Staff.status != "Active":
                return render_template('login_p.html')
            login_user(User_Staff)
            if User_Staff.role == "admin":
                return redirect("/admin_dash_tnt")
            elif User_Staff.role == "staff":
                return redirect(f"/staff_dash/{User_Staff.id}")
            else:
                return redirect(f"/user_dash?id={User_Staff.id}")
        else:
            return render_template('login_p.html')
        
    return render_template('login.html')


@app.route("/register_admin", methods=["GET","POST"])
def register_newstaff():
    if request.method == "POST":
        sname = request.form.get("username")
        email = request.form.get("email")
        phone = request.form.get("phone")
        password = request.form.get("pwd")
        sf_name = Staff.query.filter_by(username=sname).first()
        s_email = Staff.query.filter_by(email=email).first()
        if sf_name or s_email:
            return render_template("already_exist.html")
        else:
            new_staff = Staff(username=sname, email=email, phone=phone,
                            assigned_treks="", status="Active", is_visible=True)
            new_staff.set_password(password)
            db.session.add(new_staff)
            db.session.commit()
            return redirect("/admin_dash_uas")
        
    return render_template("admin_register_staff.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        sname = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("pwd")
        phone = int(request.form.get("pno")) if request.form.get("pno") else None    

        user_name = User.query.filter_by(username=sname).first()
        user_email = User.query.filter_by(email=email).first()
        if user_name or user_email:
            return render_template("already_exist.html")
        else:
            new_user = User(username=sname, email=email, phone=phone, status="Active", is_visible=True)
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()
            return redirect("/login")

    return render_template("register.html")

@app.route("/admin_dash_tnt")
@login_required
@role_required("admin")
def admin():
    db.session.expire_all()
    search_query=request.args.get('search','').strip()
    all_trek = apply_search(Trek.query, search_query, Trek.trek_id, Trek.Trek_name, Trek.location, Trek.difficulty,Trek.duration, cast(Trek.start_date, String), cast(Trek.end_date, String), Trek.available_slots, Trek.assigned_staff, Trek.status, Trek.extra_activities).all()
    treks = Trek.query.filter_by(is_visible=True).all()
    all_staff = Staff.query.filter_by(is_visible=True).all()

    staff_lookup = {str(s.id): s.username for s in Staff.query.all()}

    total_treks = Trek.query.filter_by(is_visible=True).count()
    total_u = User.query.filter_by(role="user").count()
    total_s = Staff.query.filter_by(is_visible=True).count()
    total_bookings = Booking.query.filter_by(is_visible=True).count()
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
        
    return render_template('admin_dash_tnt.html',treks=treks,all_trek=all_trek,all_staff=all_staff,staff_lookup=staff_lookup,total_treks=total_treks,total_u=total_u,total_s=total_s,total_bookings=total_bookings,search_query=search_query,slot_availability=slot_availability)

@app.route("/user_dash")
@login_required
@role_required("user")
def userdash():
    uid = request.args.get("id")
    search_query = request.args.get("search", "").strip()

    this_user = User.query.filter_by(id=uid).first()

    if not this_user:
        return "User not found", 404

    all_comcan = Comcan.query.all()

    # Base query
    query = (
        TrekSlot.query
        .join(Trek, TrekSlot.trek_id == Trek.trek_id)
        .filter(
            TrekSlot.status == "Open",
            TrekSlot.is_visible == True
        )
    )

    # Apply search only if user typed something
    if search_query:
        query = apply_search(query,search_query,Trek.Trek_name,Trek.location,Trek.difficulty,Trek.duration)

    # Get the final results
    all_slots = query.all()

    return render_template("user_at.html", this_user=this_user, all_slots=all_slots, all_comcan=all_comcan, search_query=search_query)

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
def admin_dash_uas():
    db.session.expire_all()
    db.session.commit()
    search_query=request.args.get('search','').strip()
    all_staff = apply_search(Staff.query,search_query,Staff.id,Staff.username,Staff.email,Staff.phone,Staff.assigned_treks,Staff.status)
    all_users=apply_search(User.query.filter_by(role="user"), search_query, User.id, User.username, User.email, User.phone)
    all_treks=Trek.query.all()
    total_treks = Trek.query.filter_by(is_visible=True).count()
    total_u = User.query.filter_by(role="user").count()
    total_s = Staff.query.filter_by(is_visible=True).count()
    total_bookings = Booking.query.filter_by(is_visible=True).count()
    return render_template("admin_dash_uas.html",all_users=all_users,all_staff=all_staff,all_treks=all_treks,total_treks=total_treks,total_u=total_u,total_s=total_s,total_bookings=total_bookings,search_query=search_query)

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
    return render_template("admin_dash_bookedt.html",all_bookings=all_bookings,total_treks=total_treks,total_u=total_u,total_s=total_s,total_bookings=total_bookings,search_query=search_query)

@app.route("/user_approved_treks/<string:uid>")
@login_required
def approved_treks(uid):
    db.session.expire_all()

    this_user=User.query.filter_by(id=uid).first()
    paid_book = Booking.query.filter_by(Payment_status="paid",user_id=uid).all()
    trek_data=[]

    for book in paid_book:
        trek=Trek.query.filter_by(trek_id=book.trek_id).first()
        staff=Staff.query.filter_by(id=trek.assigned_staff).first() if trek else None
        trek_data.append({"bookings": book, "trek": trek, "staff": staff}) 
        
    return render_template("user_approved_treks.html",this_user=this_user,trek_data=trek_data)

@app.route("/payment_page")
def payment_page():
    trek_id      = request.args.get("trek_id")
    user_id      = request.args.get("user_id")
    slot         = request.args.get("slot")
    booking_date = request.args.get("booking_date")

    return render_template(
        "user_payment.html",
        trek_id=trek_id,
        user_id=user_id,
        slot=slot,
        booking_date=booking_date
    )

@app.route("/update/<string:p_id>", methods=["GET","POST"])
def update(p_id):
    profile=Staff.query.filter_by(id=p_id).first()
    if request.method == "POST":
        email= request.form.get("email")
        phone= request.form.get("phone")
        profile.email=email
        profile.phone=int(phone)
        db.session.commit()
        return redirect(f"/staff_dash/{p_id}")
    return render_template("update_staff_profile.html",profile=profile)

@app.route("/update_trek/<string:t_id>", methods=["GET", "POST"])
def update_trek(t_id):
    trek = Trek.query.filter_by(trek_id=t_id).first()
    if trek is None:
        return "Trek not found", 404

    if request.method == "POST":

        trek.Trek_name = request.form.get("name")
        trek.difficulty = request.form.get("dif")
        trek.location = request.form.get("loc")
        trek.duration = request.form.get("dur_trek")
        trek.extra_activities = request.form.get("ea_trek")
        details_text = request.form.get("dtrek")
        if trek.details is None:
            trek.details = Details(details=details_text, trek=trek) 
        else:
            trek.details.details = details_text
        db.session.commit()

        invalidate_cached('treks:all')
        invalidate_cached(f'trek:{t_id}')
        return redirect("/admin_dash_tnt")

    return render_template("admin_update_trek.html", trek=trek)

@app.route("/update_user", methods=["GET", "POST"])
def update_user():
    pu_id = request.args.get("id")
    profile_u = User.query.filter_by(id=pu_id).first()

    if not profile_u:
        return "User not found", 404

    if request.method == "POST":
        email = request.form.get("email")
        phone = request.form.get("phone")
        profile_u.email = email
        profile_u.phone = int(phone)
        db.session.commit()
        return redirect(f"/user_dash?id={pu_id}")

    return render_template("user_update_profile.html", 
                           profile_u=profile_u, 
                           this_user=profile_u)  

@app.route('/update_user_status/<int:user_id>', methods=['POST'])
@login_required
@role_required('admin')
def update_user_status(user_id):
    user = User.query.get_or_404(user_id)

    new_status = request.form.get('status')
    if new_status not in ('Active', 'Deactivated'):
        return redirect('/admin_dash_uas')  # use your actual admin route name

    user.status = new_status
    db.session.commit()

    return redirect('/admin_dash_uas') 

@app.route("/create_trek", methods=['GET','POST'])
def create():
    if request.method == "POST":
        trek_id = request.form.get("trek_id")
        tname = request.form.get("name")
        tloc = request.form.get("loc")
        diff = request.form.get("dif")
        dur = request.form.get("dur_trek")
        dtrek = request.form.get("dtrek")
        ea_trek = request.form.get("ea_trek")
        status_t=request.form.get("sdate")
        at=Trek.query.filter_by(Trek_name=tname).first()
        ti=Trek.query.filter_by(trek_id=trek_id).first()
        if at or ti:
            return render_template("already_exist.html")
        else:
            new_trek = Trek(trek_id=trek_id,location=tloc,Trek_name=tname,difficulty=diff,duration=dur,status=status_t,extra_activities=ea_trek)
            new_details=Details(trek_id=trek_id,details=dtrek)
            db.session.add(new_trek)
            db.session.add(new_details)
            db.session.commit()

            invalidate_cached('treks:all')
            invalidate_cached(f'trek:{trek_id}')
            return redirect("/admin_dash_tnt")
    return render_template("admin_create_trek.html") 


@app.route('/remove/<string:table_type>/<string:item_id>', methods=['POST'])
def remove_item(table_type, item_id):
    model_mapping = {'staff': Staff,'trek': Trek}
    tt = model_mapping.get(table_type)   
    if tt:
        item = tt.query.get(item_id)
        if item:
            item.is_visible=False
            db.session.commit()
            if tt == Trek:
                invalidate_cached('treks:all')
                invalidate_cached(f'trek:{item_id}')

    if tt == Staff:
        return redirect("/admin_dash_uas")
    elif tt == Trek:
        return redirect("/admin_dash_tnt")
    
    return redirect("/admin_dash_uas")

@app.route("/remove_participant/<string:trek_id>/<string:user_id>", methods=["POST"])
def remove_participant(trek_id, user_id):
    slot_name = request.form.get("slot", "").strip()

    booking = Booking.query.filter_by(
        trek_id=trek_id, user_id=user_id, slot=slot_name
    ).first()

    if not booking:
        return redirect(f"/trek_participants/{trek_id}?slot={slot_name}")

    db.session.delete(booking)
    db.session.commit()
    return redirect(f"/trek_participants/{trek_id}?slot={slot_name}")

@app.route("/update_trek_info/<string:trek_id>", methods=['POST'])
def update_trek_info(trek_id):
    db.session.expire_all()
    
    trek = Trek.query.get(trek_id)
    if not trek:
        return redirect("/admin_dash_tnt")
        
    
    slot_name = request.form.get('availability')
    assigned_staff_ids = request.form.getlist('assigned_staff')
    assigned_staff = ','.join(assigned_staff_ids)
    status = request.form.get('status')
    max_participants = int(request.form.get('max_participants', 30))
    
    start_date_str = request.form.get('start_date')
    end_date_str = request.form.get('end_date')    
    start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str and start_date_str.strip() else None
    end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str and end_date_str.strip() else None

    invalid_staff = []
    for staff_id in assigned_staff_ids:
        availability = StaffAvailability.query.filter_by(staff_id=staff_id, slot_name=slot_name, is_available=True).first()
        if not availability:
            staff=Staff.query.get(staff_id)
            name=staff.username if staff else staff_id
            invalid_staff.append(name)
    if invalid_staff:
        flash(f"Cannot assign: {', '.join(invalid_staff)} - not available for {slot_name}", "danger")
        return redirect("/admin_dash_tnt")

        
    try:
        existing=TrekSlot.query.filter_by(trek_id=trek_id,slot_name=slot_name,start_date=start_date,end_date=end_date,is_visible=True).first()

        if existing:
            existing.assigned_staff=assigned_staff
            existing.status=status
        else:
            new_slot=TrekSlot(trek_id=trek_id,slot_name=slot_name,start_date=start_date,end_date=end_date,assigned_staff=assigned_staff,status=status,max_participants=max_participants)
            db.session.add(new_slot)
        
        db.session.flush()
        sync_trek_summary(trek)
        db.session.commit()

        invalidate_cached('treks:all')
        invalidate_cached(f'trek:{trek_id}')
    except Exception as e:
        db.session.rollback()
    
    response = make_response(redirect("/admin_dash_tnt"))
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    
    return response
        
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
        
    return render_template('admin_start_assign_trek.html',all_trekslot=all_trekslot, all_treks=all_treks,all_booking=all_booking,all_staff=all_staff,all_user=all_user,slot_availability=slot_availability)

@app.route("/view_completed_treks")
def view_completed_treks():
    db.session.expire_all()
    db.session.commit()
    this_user = UnifiedUser.query.filter_by(role="admin").first()
    all_trek = Trek.query.all()

    # Get only completed trek IDs from the Trek table
    completed_slots=TrekSlot.query.filter(
        or_(
            TrekSlot.status.ilike("completed"),
            TrekSlot.status.ilike("closed")
        )
    ).all()    

    return render_template("admin_th_completed.html", completed_slots=completed_slots, this_user=this_user, all_trek=all_trek)

@app.route("/add_comcan_details", methods=['POST'])
def add_comcan_details():
    trek_id_input = request.form.get('trek_id', '').strip()
    raw_details = request.form.get('details', '').strip()
    ref_start_date_str = request.form.get('ref_start_date', '').strip()

    if not trek_id_input:
        return redirect("/view_completed_treks")

    try:
        selected_trek = Trek.query.get(trek_id_input)
        if not selected_trek:
            selected_trek = Trek.query.filter_by(Trek_name=trek_id_input).first()

        if selected_trek:
            if not raw_details:
                raw_details = "Version Record Entry"

            unique_token = str(uuid.uuid4())[:6]
            forced_primary_key = f"{selected_trek.trek_id}_rec_{unique_token}"
            final_status_string = f"{raw_details} __(v-{unique_token})"

            # Parse the string into a real date object so it matches slot.start_date
            ref_start_date = (
                datetime.strptime(ref_start_date_str, "%Y-%m-%d").date()
                if ref_start_date_str else None
            )

            new_history_row = Comcan(
                c_id=forced_primary_key,
                trek_id=selected_trek.trek_id,
                status=final_status_string,
                C_trek_name=selected_trek.Trek_name,
                user_id=selected_trek.user_id,  
                location=selected_trek.location,
                difficulty=selected_trek.difficulty,
                duration=selected_trek.duration,
                available_slots=selected_trek.available_slots,
                assigned_staff=selected_trek.assigned_staff,
                start_date=ref_start_date,
                end_date=selected_trek.end_date,
                extra_activities=selected_trek.extra_activities,
                is_visible=1
            )

            db.session.add(new_history_row)
            db.session.commit()
            
    except Exception as e:
        db.session.rollback()
        

    return redirect("/view_completed_treks")

@app.route("/staff_dash/<string:sid>", methods=['GET', 'POST'])
@login_required
@role_required("staff")
def staffdash(sid):
    this_stf = Staff.query.filter_by(id=sid).first()
    if not this_stf:
        return "Staff not found", 404

    all_slots = TrekSlot.query.filter_by(is_visible=True).all()

    assigned_slots = [
        slot for slot in all_slots
        if slot.assigned_staff and sid in [s.strip() for s in slot.assigned_staff.split(',')]
    ]

    ongoing_treks = []
    completed_slots = []

    for slot in assigned_slots:
        trek = Trek.query.get(slot.trek_id)
        if not trek:
            continue

        # Count participants for this trek and slot
        participant_count = Booking.query.filter_by(
            trek_id=slot.trek_id,
            slot=slot.slot_name,
            is_visible=True
        ).count()

        entry = {
            "trek": trek,
            "trek_id": slot.trek_id,
            "slot_name": slot.slot_name,
            "start_date": slot.start_date,
            "end_date": slot.end_date,
            "slot_id": slot.slot_id,
            "status": slot.status,
            "participant_count": participant_count
        }

        if slot.status in ("Completed", "Closed"):
            completed_slots.append(entry)
        else:
            ongoing_treks.append(entry)

    my_availability = {
        a.slot_name: bool(a.is_available)
        for a in StaffAvailability.query.filter_by(staff_id=sid).all()
    }

    
    return render_template(
        "staff_dash.html",
        this_stf=this_stf,
        ongoing_treks=ongoing_treks,
        completed_slots=completed_slots,
        my_availability=my_availability
    )


@app.route("/update_staff_bstatus/<string:staff_id>", methods=['POST'])
def update_staff_bstatus(staff_id):
    staff = Staff.query.get(staff_id)
    if staff:
        staff.status = request.form.get('bstatus')
        db.session.commit()

    return redirect("/admin_dash_uas")
    

@app.route("/update_trek_status/<trek_id>/<stf_id>", methods=['POST'])
def update_trek_status(trek_id, stf_id):
    new_status = request.form.get('status_sc')
    
    slot_id = request.form.get('slot_id')
    
    if slot_id:
        assigned_slot = TrekSlot.query.filter_by(
            slot_id=slot_id, 
            trek_id=trek_id, 
            is_visible=True
        ).first()
    else:
        all_slots = TrekSlot.query.filter_by(trek_id=trek_id, is_visible=True).all()
        assigned_slot = next(
            (s for s in all_slots if s.assigned_staff and stf_id in [x.strip() for x in s.assigned_staff.split(',')]),
            None
        )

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

    if stf_id == 'admin':
        return redirect('/admin_dash_tnt')
    return redirect(f"/staff_dash/{stf_id}")

@app.route("/update_booking_status/<string:bid>", methods=["POST"])
def update_booking_status(bid):
    booking = Booking.query.get(bid)
    if not booking:
        return redirect("/admin_dash_bookedt")

    new_status = request.form.get("actions")
    new_payment = request.form.get("actionp")

    if new_status is not None:
        booking.booking_status = new_status
    if new_payment is not None:
        booking.Payment_status = new_payment

    db.session.commit()
    return redirect("/admin_dash_bookedt")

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
def userbook():
    uid=request.args.get("id")
    this_user = User.query.filter_by(id=uid).first()
    if not this_user:
        return "User not found", 404
    
    this_booking=Booking.query.filter_by(user_id=uid).all()

    return render_template("user_book.html", this_user=this_user, this_booking=this_booking)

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
def usercompleted():

    comid = request.args.get("id")
    this_user = User.query.filter_by(id=comid).first()
    if not this_user:
        return "User not found", 404

    completedbookings = (
        db.session.query(Booking, Trek, TrekSlot)
        .join(Trek, Booking.trek_id == Trek.trek_id)
        .join(TrekSlot, (TrekSlot.trek_id == Booking.trek_id) & (TrekSlot.slot_name == Booking.slot))
        .filter(
            Booking.user_id == comid,
            TrekSlot.status == "Completed"
        )
        .all()
    )

    return render_template("user_comp.html", this_user=this_user, completedbookings=completedbookings)


@app.route("/view_user_his/<string:trekid>")
def view_user_his(trekid):
    db.session.expire_all()

    uid = request.args.get("uid")
    this_user = User.query.filter_by(id=uid).first()
    all_trek = Trek.query.filter_by(trek_id=trekid).all()
    det = Details.query.filter_by(trek_id=trekid).all()

    this_trek = Trek.query.filter_by(trek_id=trekid).first()
    com = this_trek.comcan if this_trek else None

    completed_slots = TrekSlot.query.filter(
        TrekSlot.trek_id == trekid,
        or_(
            TrekSlot.status.like("'Completed'"),
            TrekSlot.status.like("'Closed'"),
            TrekSlot.status.ilike("completed"),   # handles clean values too
            TrekSlot.status.ilike("closed")
        )
    ).all()

    return render_template("user_view_history.html", completed_slots=completed_slots, this_user=this_user, all_trek=all_trek, com=com, det=det)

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


@app.route('/set_availability/<staff_id>/<slot_name>/<status>', methods=['POST'])
def set_availability(staff_id, slot_name, status):
    slot_name = unquote(slot_name).strip().strip("'\'")
    is_avail = status == 'true'

    existing = StaffAvailability.query.filter_by(
        staff_id=staff_id,
        slot_name=slot_name
    ).first()

    if existing:
        existing.is_available = is_avail
    else:
        db.session.add(StaffAvailability(
            staff_id=staff_id,
            slot_name=slot_name,
            is_available=is_avail
        ))

    db.session.commit()
    return redirect(f'/staff_dash/{staff_id}')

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
def trek_participants(trek_id):
    slot_name = request.args.get("slot", "").strip()
    
    this_trek = Trek.query.filter_by(trek_id=trek_id).first()
    this_detail = Details.query.filter_by(trek_id=trek_id).first()
    
    # Get the specific slot
    this_slot = TrekSlot.query.filter_by(
        trek_id=trek_id, 
        slot_name=slot_name, 
        is_visible=True
    ).first()

    bookings = Booking.query.filter_by(trek_id=trek_id, slot=slot_name).all()

    user_ids = [b.user_id for b in bookings]
    users = User.query.filter(User.id.in_(user_ids)).all()
    user_map = {u.id: u for u in users}

    assigned_staff = []
    if this_slot and this_slot.assigned_staff:
        staff_ids = [s.strip() for s in this_slot.assigned_staff.split(',')]
        assigned_staff = Staff.query.filter(Staff.id.in_(staff_ids)).all()

    return render_template("admin_staff_user_list.html",
                           this_trek=this_trek,
                           this_slot=this_slot,
                           bookings=bookings,
                           user_map=user_map,
                           this_detail=this_detail,
                           assigned_staff=assigned_staff)

@app.route("/book_trek_action", methods=["POST"])
def book_trek_action():
    data = request.get_json()
    user_id      = data.get("user_id")
    trek_id      = data.get("trek_id")
    booking_date = data.get("booking_date")
    slot         = data.get("slot")

    trek_slot = TrekSlot.query.filter_by(trek_id=trek_id, slot_name=slot).first()
    if trek_slot is None:
        return jsonify({"error":"Slot not found"}), 404

    existing_booking = Booking.query.filter_by(
        user_id=user_id,
        trek_id=trek_id,
        slot=slot,
        is_visible=True
    ).first()

    if existing_booking:
        return jsonify({"error": "already_booked", "trek_id": trek_id, "slot": slot})

    current_count = Booking.query.filter_by(
        trek_id=trek_id,
        slot=slot,
        is_visible=True
    ).count()

    if current_count >= trek_slot.max_participants:
        return jsonify({"error": "booking_full", "trek_id": trek_id, "slot": slot})

    new_booking = Booking(
        user_id        = user_id,
        trek_id        = trek_id,
        comcan_id      = None,
        booking_status = "Booked",
        booking_date   = date.fromisoformat(booking_date),
        slot           = slot,
        Payment_status = "unpaid",
        is_visible     = True,
    )
    db.session.add(new_booking)
    db.session.commit()

    return jsonify({"message": "success", "user_id": user_id})

@app.route("/detail_trek/<tid>")
def detail_trek(tid):
    cache_key = f'trek:{tid}'
    cached = get_cached(cache_key)
    if cached:
        detail = cached
    else:
        d = Details.query.filter_by(trek_id=tid).first()
        detail = {'trek_id': d.trek_id, 'details': d.details} if d else None
        set_cached(cache_key, detail, ttl_seconds=300)
    return render_template("admin_trek_details.html", detail=detail)
