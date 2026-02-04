from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import User, Doctor, Department, Appointment
from datetime import datetime

bp = Blueprint('patient', __name__, url_prefix='/patient')

def check_doctor_availability(doctor, date_obj, time_obj):
    """
    Helper function to check if a doctor is available at a specific date and time.
    Returns an error message string if unavailable, or None if available.
    """
    # First check specific daily schedule
    day_of_week = date_obj.weekday() # 0=Monday
    daily_schedule = None
    from app.models import DoctorAvailability
    daily_schedule = DoctorAvailability.query.filter_by(doctor_id=doctor.id, day_of_week=day_of_week).first()
    
    if daily_schedule:
        if not daily_schedule.is_available:
            return f'Doctor is not available on {date_obj.strftime("%A")}s'
            
        if not (daily_schedule.start_time <= time_obj <= daily_schedule.end_time):
            return f'Doctor is only available between {daily_schedule.start_time.strftime("%I:%M %p")} and {daily_schedule.end_time.strftime("%I:%M %p")} on {date_obj.strftime("%A")}s'
            
    # Fallback to general availability string if no specific schedule
    elif doctor.availability and ' - ' in doctor.availability:
        try:
            start_str, end_str = doctor.availability.split(' - ')
            # Handle AM/PM format
            start_dt = datetime.strptime(start_str, '%I:%M %p').time()
            end_dt = datetime.strptime(end_str, '%I:%M %p').time()
            
            if not (start_dt <= time_obj <= end_dt):
                return f'Doctor is only available between {start_str} and {end_str}'
        except ValueError:
            pass # Skip validation if format is unexpected
            
    return None

@bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'patient':
        return "Access Denied", 403
    
    # Get unique specializations
    specializations = db.session.query(Doctor.specialization).distinct().all()
    specializations = [s[0] for s in specializations if s[0]]
    
    # Build query
    doctors_query = Doctor.query.join(User)

    # Date and Time Filter
    date_str = request.args.get('date')
    time_str = request.args.get('time')
    
    if date_str and time_str:
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
            time_obj = datetime.strptime(time_str, '%H:%M').time()
            day_of_week = date_obj.weekday()
            
            from app.models import DoctorAvailability
            doctors_query = doctors_query.join(DoctorAvailability).filter(
                DoctorAvailability.day_of_week == day_of_week,
                DoctorAvailability.is_available == True,
                DoctorAvailability.start_time <= time_obj,
                DoctorAvailability.end_time >= time_obj
            )
        except ValueError:
            pass # Ignore invalid inputs

    # Text Search Filter
    query_str = request.args.get('query')
    if query_str:
        search = f"%{query_str}%"
        doctors_query = doctors_query.filter(
            (User.username.like(search)) | 
            (Doctor.specialization.like(search)) |
            (Doctor.availability.like(search))
        )
        
    doctors = doctors_query.all()

    # Ensure patient profile exists
    if not current_user.patient_profile:
         return "Patient profile not found", 404
         
    my_appointments = Appointment.query.filter_by(patient_id=current_user.patient_profile.id).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    
    return render_template('patient/dashboard.html', 
                           specializations=specializations, 
                           doctors=doctors,
                           appointments=my_appointments)

@bp.route('/book/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
def book_appointment(doctor_id):
    if current_user.role != 'patient':
        return "Access Denied", 403
    
    doctor = Doctor.query.get_or_404(doctor_id)
    
    if request.method == 'POST':
        date_str = request.form['date']
        time_str = request.form['time']
        
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
            time_obj = datetime.strptime(time_str, '%H:%M').time()
        except ValueError:
            flash('Invalid date or time format', 'danger')
            return redirect(url_for('patient.book_appointment', doctor_id=doctor_id))
        
        # Check end date>start date
        if date_obj < datetime.now().date():
            flash('Cannot book appointments in the past.', 'danger')
            return redirect(url_for('patient.book_appointment', doctor_id=doctor_id))

        # Check availability range
        availability_msg = check_doctor_availability(doctor, date_obj, time_obj)
        if availability_msg:
            flash(availability_msg, 'danger')
            return redirect(url_for('patient.book_appointment', doctor_id=doctor_id))

        # Checking availability
        existing = Appointment.query.filter_by(doctor_id=doctor_id, date=date_obj, time=time_obj).first()
        if existing:
            flash('This slot is already booked. Please choose another.', 'danger')
            return redirect(url_for('patient.book_appointment', doctor_id=doctor_id))
        
        appointment = Appointment(patient_id=current_user.patient_profile.id,
                                  doctor_id=doctor_id,
                                  date=date_obj,
                                  time=time_obj,
                                  status='Booked')
        db.session.add(appointment)
        db.session.commit()
        
        flash('Appointment booked successfully!', 'success')
        return redirect(url_for('patient.dashboard'))
        
    return render_template('patient/book_appointment.html', doctor=doctor, today=datetime.now().strftime('%Y-%m-%d'))

@bp.route('/cancel_appointment/<int:id>')
@login_required
def cancel_appointment(id):
    if current_user.role != 'patient':
        return "Access Denied", 403
    
    appointment = Appointment.query.get_or_404(id)
    
    if appointment.patient_id != current_user.patient_profile.id:
        return "Access Denied", 403
        
    if appointment.status == 'Completed':
        flash('Cannot cancel a completed appointment', 'warning')
        return redirect(url_for('patient.dashboard'))

    db.session.delete(appointment)
    db.session.commit()
    
    flash('Appointment cancelled successfully', 'success')
    return redirect(url_for('patient.dashboard'))

@bp.route('/reschedule/<int:id>', methods=['GET', 'POST'])
@login_required
def reschedule_appointment(id):
    if current_user.role != 'patient':
        return "Access Denied", 403
        
    appointment = Appointment.query.get_or_404(id)
    
    if appointment.patient_id != current_user.patient_profile.id:
        return "Access Denied", 403
        
    if appointment.status == 'Completed':
        flash('Cannot reschedule a completed appointment', 'warning')
        return redirect(url_for('patient.dashboard'))
        
    doctor = appointment.doctor
    
    if request.method == 'POST':
        date_str = request.form['date']
        time_str = request.form['time']
        
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
            time_obj = datetime.strptime(time_str, '%H:%M').time()
        except ValueError:
            flash('Invalid date or time format', 'danger')
            return redirect(url_for('patient.reschedule_appointment', id=id))
        # Check if date is in the past
        if date_obj < datetime.now().date():
            flash('Cannot reschedule to the past.', 'danger')
            return redirect(url_for('patient.reschedule_appointment', id=id))

        # Check availability range
        availability_msg = check_doctor_availability(doctor, date_obj, time_obj)
        if availability_msg:
            flash(availability_msg, 'danger')
            return redirect(url_for('patient.reschedule_appointment', id=id)) 

        # Check availability (excluding current appointment)
        existing = Appointment.query.filter(
            Appointment.doctor_id == doctor.id,
            Appointment.date == date_obj,
            Appointment.time == time_obj,
            Appointment.id != id
        ).first()
        
        if existing:
            flash('This slot is already booked. Please choose another.', 'danger')
            return redirect(url_for('patient.reschedule_appointment', id=id))
            
        appointment.date = date_obj
        appointment.time = time_obj
        appointment.status = 'Rescheduled'
        db.session.commit()
        
        flash('Appointment rescheduled successfully!', 'success')
        return redirect(url_for('patient.dashboard'))

    return render_template('patient/reschedule_appointment.html', appointment=appointment, doctor=doctor, today=datetime.now().strftime('%Y-%m-%d'))

@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if current_user.role != 'patient':
        return "Access Denied", 403
        
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        contact_info = request.form['contact_info']
        
        # Check if username exists and belongs to another user
        existing_user = User.query.filter_by(username=username).first()
        if existing_user and existing_user.id != current_user.id:
            flash('Username already exists', 'danger')
            return redirect(url_for('patient.profile'))
            
        current_user.username = username
        current_user.email = email
        current_user.patient_profile.contact_info = contact_info
        
        if request.form.get('password'):
            current_user.set_password(request.form['password'])
            
        db.session.commit()
        flash('Profile updated successfully', 'success')
        return redirect(url_for('patient.profile'))
        
    return render_template('patient/profile.html')
